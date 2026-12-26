import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import case, col, func, select, update

from app import models
from app.api.v1.endpoints.applications import get_visible_application
from app.core.dependencies import Account, CurrentAccount, PageDep, SessionDep
from app.models import Application, ApplicationStatus, Message, Role

router = APIRouter(tags=["messages"])


def role_of(account: Account) -> Role:
    return Role.student if isinstance(account, models.Student) else Role.startup


@router.get("/conversations", response_model=list[models.Conversation])
def list_conversations(account: CurrentAccount, session: SessionDep, page: PageDep):
    """Applications with at least one message, most recently active first."""
    role = role_of(account)
    unread = case(
        ((Message.sender != role) & col(Message.read_at).is_(None), 1), else_=0
    )
    summary = (
        select(
            Message.application_id,
            func.max(Message.created_at).label("last_at"),
            func.sum(unread).label("unread_count"),
        )
        .join(Application)
        .group_by(Message.application_id)
    )
    if role == Role.student:
        summary = summary.where(Application.student_id == account.id)
    else:
        summary = summary.join(models.Opportunity).where(
            models.Opportunity.startup_id == account.id
        )
    summary = summary.subquery()
    rows = session.exec(
        select(Application, summary.c.unread_count)
        .join(summary, summary.c.application_id == Application.id)
        .order_by(summary.c.last_at.desc(), Application.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
    return [
        models.Conversation(
            application=models.ApplicationPublic.model_validate(application),
            last_message=models.MessagePublic.model_validate(
                session.exec(
                    select(Message)
                    .where(Message.application_id == application.id)
                    .order_by(col(Message.created_at).desc())
                    .limit(1)
                ).one()
            ),
            unread_count=unread_count,
        )
        for application, unread_count in rows
    ]


@router.get(
    "/applications/{application_id}/messages",
    response_model=list[models.MessagePublic],
)
def list_messages(
    application_id: uuid.UUID,
    account: CurrentAccount,
    session: SessionDep,
    before: models.UTCDatetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    """The latest messages in reading order. `before` pages back through older ones."""
    application = get_visible_application(session, application_id, account)
    query = select(Message).where(Message.application_id == application.id)
    if before is not None:
        query = query.where(Message.created_at < before.replace(tzinfo=None))
    latest = session.exec(
        query.order_by(col(Message.created_at).desc()).limit(limit)
    ).all()
    return latest[::-1]


@router.post(
    "/applications/{application_id}/messages",
    response_model=models.MessagePublic,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    application_id: uuid.UUID,
    data: models.MessageCreate,
    account: CurrentAccount,
    session: SessionDep,
):
    application = get_visible_application(session, application_id, account)
    if application.status == ApplicationStatus.withdrawn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This application was withdrawn, so the chat is closed",
        )
    message = Message(
        application_id=application.id, sender=role_of(account), body=data.body
    )
    session.add(message)
    session.commit()
    session.refresh(message)
    return message


@router.post(
    "/applications/{application_id}/messages/read",
    status_code=status.HTTP_204_NO_CONTENT,
)
def mark_as_read(
    application_id: uuid.UUID, account: CurrentAccount, session: SessionDep
):
    application = get_visible_application(session, application_id, account)
    session.exec(
        update(Message)
        .where(
            col(Message.application_id) == application.id,
            col(Message.sender) != role_of(account),
            col(Message.read_at).is_(None),
        )
        .values(read_at=models.utc_now())
    )
    session.commit()
