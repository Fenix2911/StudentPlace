import uuid

from fastapi import APIRouter, HTTPException, status
from sqlmodel import Session, col, select

from app import models
from app.api.v1.endpoints.opportunities import (
    get_opportunity_or_404,
    get_own_opportunity,
)
from app.core.dependencies import (
    Account,
    CurrentAccount,
    CurrentStartup,
    CurrentStudent,
    PageDep,
    SessionDep,
)
from app.db.helpers import save
from app.models import ApplicationStatus

router = APIRouter(tags=["applications"])

ALREADY_APPLIED = "You have already applied to this opportunity"


def get_visible_application(
    session: Session, application_id: uuid.UUID, account: Account
) -> models.Application:
    """Only the student and the startup involved can tell an application exists."""
    application = session.get(models.Application, application_id)
    if not application or account.id not in (
        application.student_id,
        application.opportunity.startup_id,
    ):
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@router.post(
    "/opportunities/{opportunity_id}/applications",
    response_model=models.ApplicationPublic,
    status_code=status.HTTP_201_CREATED,
)
def apply(
    opportunity_id: uuid.UUID,
    data: models.ApplicationCreate,
    student: CurrentStudent,
    session: SessionDep,
):
    opportunity = get_opportunity_or_404(session, opportunity_id)
    if not opportunity.accepts_applications:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This opportunity no longer accepts applications",
        )
    application = session.exec(
        select(models.Application).where(
            models.Application.student_id == student.id,
            models.Application.opportunity_id == opportunity.id,
        )
    ).first()
    if application is None:
        application = models.Application(
            student_id=student.id, opportunity_id=opportunity.id
        )
    elif application.status != ApplicationStatus.withdrawn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=ALREADY_APPLIED
        )
    application.status = ApplicationStatus.submitted
    application.cover_letter = data.cover_letter
    save(session, application, conflict=ALREADY_APPLIED)
    return application


@router.get(
    "/opportunities/{opportunity_id}/applications",
    response_model=list[models.ApplicationPublic],
)
def list_received(
    opportunity_id: uuid.UUID,
    startup: CurrentStartup,
    session: SessionDep,
    page: PageDep,
    status: ApplicationStatus | None = None,
):
    opportunity = get_own_opportunity(session, opportunity_id, startup)
    query = select(models.Application).where(
        models.Application.opportunity_id == opportunity.id
    )
    if status is not None:
        query = query.where(models.Application.status == status)
    return session.exec(
        query.order_by(col(models.Application.created_at), models.Application.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.get("/applications/mine", response_model=list[models.ApplicationPublic])
def list_mine(
    student: CurrentStudent,
    session: SessionDep,
    page: PageDep,
    opportunity_id: uuid.UUID | None = None,
):
    query = select(models.Application).where(
        models.Application.student_id == student.id
    )
    if opportunity_id is not None:
        query = query.where(models.Application.opportunity_id == opportunity_id)
    return session.exec(
        query.order_by(col(models.Application.created_at).desc(), models.Application.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.get("/applications/{application_id}", response_model=models.ApplicationPublic)
def get_application(
    application_id: uuid.UUID, account: CurrentAccount, session: SessionDep
):
    return get_visible_application(session, application_id, account)


@router.patch("/applications/{application_id}", response_model=models.ApplicationPublic)
def decide(
    application_id: uuid.UUID,
    data: models.ApplicationDecision,
    startup: CurrentStartup,
    session: SessionDep,
):
    application = get_visible_application(session, application_id, startup)
    if application.status == ApplicationStatus.withdrawn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The student withdrew this application",
        )
    application.status = ApplicationStatus(data.status)
    session.add(application)
    session.commit()
    session.refresh(application)
    return application


@router.post(
    "/applications/{application_id}/withdraw", response_model=models.ApplicationPublic
)
def withdraw(application_id: uuid.UUID, student: CurrentStudent, session: SessionDep):
    application = get_visible_application(session, application_id, student)
    if application.status == ApplicationStatus.rejected:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This application has already been rejected",
        )
    application.status = ApplicationStatus.withdrawn
    session.add(application)
    session.commit()
    session.refresh(application)
    return application
