import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func
from sqlmodel import Session, col, or_, select

from app import models
from app.core.dependencies import AdminOnly, CurrentStartup, PageDep, SessionDep
from app.db.helpers import save

router = APIRouter(prefix="/startups", tags=["startups"])

SearchText = Annotated[str | None, Query(max_length=100)]


def get_startup_or_404(session: Session, startup_id: uuid.UUID) -> models.Startup:
    startup = session.get(models.Startup, startup_id)
    if not startup or not startup.is_active:
        raise HTTPException(status_code=404, detail="Startup not found")
    return startup


@router.get("/", response_model=list[models.StartupPublic])
def list_startups(
    session: SessionDep,
    page: PageDep,
    q: SearchText = None,
    industry: SearchText = None,
    verified: bool | None = None,
):
    """Browse startups. `q` searches the name, tagline and description."""
    query = select(models.Startup).where(models.Startup.is_active)
    if q:
        query = query.where(
            or_(
                col(models.Startup.name).icontains(q, autoescape=True),
                col(models.Startup.tagline).icontains(q, autoescape=True),
                col(models.Startup.description).icontains(q, autoescape=True),
            )
        )
    if industry:
        query = query.where(func.lower(models.Startup.industry) == industry.lower())
    if verified is not None:
        query = query.where(models.Startup.is_verified == verified)
    return session.exec(
        query.order_by(models.Startup.name).offset(page.skip).limit(page.limit)
    ).all()


@router.patch("/me", response_model=models.StartupPrivate)
def update_me(data: models.StartupUpdate, startup: CurrentStartup, session: SessionDep):
    startup.sqlmodel_update(data.model_dump(exclude_unset=True))
    save(session, startup, conflict="Startup name already taken")
    return startup


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(startup: CurrentStartup, session: SessionDep):
    """Permanently delete the signed-in startup's account."""
    session.delete(startup)
    session.commit()


@router.get("/{startup_id}", response_model=models.StartupPublic)
def get_startup(startup_id: uuid.UUID, session: SessionDep):
    return get_startup_or_404(session, startup_id)


@router.put(
    "/{startup_id}/verification",
    response_model=models.StartupPublic,
    dependencies=[AdminOnly],
)
def set_verification(
    startup_id: uuid.UUID, data: models.StartupVerification, session: SessionDep
):
    startup = get_startup_or_404(session, startup_id)
    startup.is_verified = data.is_verified
    session.add(startup)
    session.commit()
    session.refresh(startup)
    return startup
