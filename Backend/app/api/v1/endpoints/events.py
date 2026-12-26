import uuid
from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import Session, col, func, or_, select

from app import models
from app.core.dependencies import CurrentStartup, CurrentStudent, PageDep, SessionDep
from app.models import Event, StudentEventLink

router = APIRouter(prefix="/events", tags=["events"])


def present(session: Session, events: Sequence[Event]) -> list[models.EventPublic]:
    """Attach attendee counts, using one query for the whole list."""
    counts = dict(
        session.exec(
            select(StudentEventLink.event_id, func.count())
            .where(col(StudentEventLink.event_id).in_([event.id for event in events]))
            .group_by(StudentEventLink.event_id)
        ).all()
    )
    return [
        models.EventPublic.model_validate(
            {
                **event.model_dump(),
                "startup": event.startup,
                "attendee_count": counts.get(event.id, 0),
            }
        )
        for event in events
    ]


def get_event_or_404(
    session: Session, event_id: uuid.UUID, lock: bool = False
) -> Event:
    """`lock` holds the event row until commit, so its places can't be oversold."""
    query = select(Event).where(Event.id == event_id)
    if lock:
        query = query.with_for_update(of=Event).execution_options(
            populate_existing=True
        )
    event = session.exec(query).first()
    if not event or not event.startup.is_active:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def get_own_event(
    session: Session, event_id: uuid.UUID, startup: models.Startup, lock: bool = False
) -> Event:
    event = get_event_or_404(session, event_id, lock)
    if event.startup_id != startup.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This event belongs to another startup",
        )
    return event


def count_attendees(session: Session, event: Event) -> int:
    return session.exec(
        select(func.count()).where(StudentEventLink.event_id == event.id)
    ).one()


def to_stored(values: dict[str, Any]) -> dict[str, Any]:
    """Drop the UTC marker from validated times; the database stores naive UTC."""
    for key in ("start_time", "end_time"):
        if key in values:
            values[key] = values[key].replace(tzinfo=None)
    return values


def ensure_ends_after_start(event: Event) -> None:
    if event.end_time <= event.start_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="The event must end after it starts",
        )


@router.get("/", response_model=list[models.EventPublic])
def list_events(
    session: SessionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    startup_id: uuid.UUID | None = None,
):
    """Events that have not ended yet, soonest first."""
    query = (
        select(Event)
        .join(models.Startup)
        .where(models.Startup.is_active, Event.end_time >= models.utc_now())
    )
    if q:
        query = query.where(
            or_(
                col(Event.name).icontains(q, autoescape=True),
                col(Event.description).icontains(q, autoescape=True),
                col(models.Startup.name).icontains(q, autoescape=True),
            )
        )
    if startup_id is not None:
        query = query.where(Event.startup_id == startup_id)
    events = session.exec(
        query.order_by(Event.start_time, Event.id).offset(page.skip).limit(page.limit)
    ).all()
    return present(session, events)


@router.get("/mine", response_model=list[models.EventPublic])
def list_my_events(startup: CurrentStartup, session: SessionDep, page: PageDep):
    events = session.exec(
        select(Event)
        .where(Event.startup_id == startup.id)
        .order_by(col(Event.start_time).desc(), Event.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
    return present(session, events)


@router.get("/attending", response_model=list[models.EventPublic])
def list_attending(
    student: CurrentStudent,
    session: SessionDep,
    page: PageDep,
    event_id: uuid.UUID | None = None,
):
    query = (
        select(Event)
        .join(StudentEventLink)
        .where(StudentEventLink.student_id == student.id)
    )
    if event_id is not None:
        query = query.where(Event.id == event_id)
    events = session.exec(
        query.order_by(col(Event.start_time).desc(), Event.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
    return present(session, events)


@router.post(
    "/", response_model=models.EventPublic, status_code=status.HTTP_201_CREATED
)
def create_event(
    data: models.EventCreate, startup: CurrentStartup, session: SessionDep
):
    event = Event(**to_stored(data.model_dump()), startup_id=startup.id)
    ensure_ends_after_start(event)
    session.add(event)
    session.commit()
    session.refresh(event)
    return present(session, [event])[0]


@router.get("/{event_id}", response_model=models.EventPublic)
def get_event(event_id: uuid.UUID, session: SessionDep):
    return present(session, [get_event_or_404(session, event_id)])[0]


@router.patch("/{event_id}", response_model=models.EventPublic)
def update_event(
    event_id: uuid.UUID,
    data: models.EventUpdate,
    startup: CurrentStartup,
    session: SessionDep,
):
    event = get_own_event(session, event_id, startup, lock=True)
    attendees = count_attendees(session, event)
    if data.capacity is not None and data.capacity < attendees:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{attendees} students have already signed up",
        )
    event.sqlmodel_update(to_stored(data.model_dump(exclude_unset=True)))
    ensure_ends_after_start(event)
    session.add(event)
    session.commit()
    session.refresh(event)
    return present(session, [event])[0]


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: uuid.UUID, startup: CurrentStartup, session: SessionDep):
    session.delete(get_own_event(session, event_id, startup))
    session.commit()


@router.get("/{event_id}/attendees", response_model=list[models.StudentPublic])
def list_attendees(
    event_id: uuid.UUID, startup: CurrentStartup, session: SessionDep, page: PageDep
):
    event = get_own_event(session, event_id, startup)
    return session.exec(
        select(models.Student)
        .join(StudentEventLink)
        .where(StudentEventLink.event_id == event.id, models.Student.is_active)
        .order_by(models.Student.last_name, models.Student.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.put("/{event_id}/attendance", response_model=models.EventPublic)
def attend(event_id: uuid.UUID, student: CurrentStudent, session: SessionDep):
    """Sign up. Doing it twice has no further effect."""
    event = get_event_or_404(session, event_id, lock=True)
    if not session.get(StudentEventLink, (student.id, event.id)):
        if event.end_time < models.utc_now():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="This event has ended"
            )
        if (
            event.capacity is not None
            and count_attendees(session, event) >= event.capacity
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="This event is full"
            )
        session.add(StudentEventLink(student_id=student.id, event_id=event.id))
    session.commit()
    return present(session, [event])[0]


@router.delete("/{event_id}/attendance", status_code=status.HTTP_204_NO_CONTENT)
def cancel_attendance(
    event_id: uuid.UUID, student: CurrentStudent, session: SessionDep
):
    link = session.get(StudentEventLink, (student.id, event_id))
    if link:
        session.delete(link)
        session.commit()
