import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import Session, col, or_, select

from app import models
from app.core.dependencies import CurrentStartup, PageDep, SessionDep
from app.db.helpers import save
from app.services.opportunities import open_opportunities
from app.services.skills import get_or_create_skills

router = APIRouter(prefix="/opportunities", tags=["opportunities"])

CONFLICT = "Could not save the opportunity, please try again"


def get_opportunity_or_404(
    session: Session, opportunity_id: uuid.UUID
) -> models.Opportunity:
    opportunity = session.get(models.Opportunity, opportunity_id)
    if not opportunity or not opportunity.startup.is_active:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return opportunity


def get_own_opportunity(
    session: Session, opportunity_id: uuid.UUID, startup: models.Startup
) -> models.Opportunity:
    opportunity = get_opportunity_or_404(session, opportunity_id)
    if opportunity.startup_id != startup.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This opportunity belongs to another startup",
        )
    return opportunity


@router.get("/", response_model=list[models.OpportunityPublic])
def list_opportunities(
    session: SessionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    type: models.OpportunityType | None = None,
    remote: bool | None = None,
    skill: Annotated[str | None, Query(max_length=50)] = None,
    startup_id: uuid.UUID | None = None,
):
    """Open opportunities, newest first. `q` searches title, text and startup name."""
    query = open_opportunities()
    if q:
        query = query.where(
            or_(
                col(models.Opportunity.title).icontains(q, autoescape=True),
                col(models.Opportunity.description).icontains(q, autoescape=True),
                col(models.Startup.name).icontains(q, autoescape=True),
            )
        )
    if type is not None:
        query = query.where(models.Opportunity.type == type)
    if remote is not None:
        query = query.where(models.Opportunity.is_remote == remote)
    if skill:
        query = query.where(
            col(models.Opportunity.skills).any(
                models.Skill.key == skill.strip().lower()
            )
        )
    if startup_id is not None:
        query = query.where(models.Opportunity.startup_id == startup_id)
    return session.exec(
        query.order_by(col(models.Opportunity.created_at).desc(), models.Opportunity.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.get("/mine", response_model=list[models.OpportunityPublic])
def list_my_opportunities(startup: CurrentStartup, session: SessionDep, page: PageDep):
    return session.exec(
        select(models.Opportunity)
        .where(models.Opportunity.startup_id == startup.id)
        .order_by(col(models.Opportunity.created_at).desc(), models.Opportunity.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.post(
    "/",
    response_model=models.OpportunityPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_opportunity(
    data: models.OpportunityCreate, startup: CurrentStartup, session: SessionDep
):
    opportunity = models.Opportunity(
        **data.model_dump(exclude={"skills"}), startup_id=startup.id
    )
    opportunity.skills = get_or_create_skills(session, data.skills)
    save(session, opportunity, conflict=CONFLICT)
    return opportunity


@router.get("/{opportunity_id}", response_model=models.OpportunityPublic)
def get_opportunity(opportunity_id: uuid.UUID, session: SessionDep):
    return get_opportunity_or_404(session, opportunity_id)


@router.patch("/{opportunity_id}", response_model=models.OpportunityPublic)
def update_opportunity(
    opportunity_id: uuid.UUID,
    data: models.OpportunityUpdate,
    startup: CurrentStartup,
    session: SessionDep,
):
    opportunity = get_own_opportunity(session, opportunity_id, startup)
    changes = data.model_dump(exclude_unset=True)
    if "skills" in changes:
        opportunity.skills = get_or_create_skills(session, changes.pop("skills"))
    opportunity.sqlmodel_update(changes)
    save(session, opportunity, conflict=CONFLICT)
    return opportunity


@router.delete("/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opportunity(
    opportunity_id: uuid.UUID, startup: CurrentStartup, session: SessionDep
):
    session.delete(get_own_opportunity(session, opportunity_id, startup))
    session.commit()
