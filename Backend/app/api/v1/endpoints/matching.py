import uuid

from fastapi import APIRouter

from app import models
from app.api.v1.endpoints.opportunities import get_own_opportunity
from app.core.dependencies import CurrentStartup, CurrentStudent, PageDep, SessionDep
from app.services import matching

router = APIRouter(tags=["matching"])


@router.get(
    "/students/me/recommendations", response_model=list[models.OpportunityMatch]
)
def recommendations(student: CurrentStudent, session: SessionDep, page: PageDep):
    """Open opportunities that need at least one of your skills, best match first."""
    return matching.recommend_opportunities(session, student, page.skip, page.limit)


@router.get(
    "/opportunities/{opportunity_id}/matches",
    response_model=list[models.StudentMatch],
)
def matches(
    opportunity_id: uuid.UUID,
    startup: CurrentStartup,
    session: SessionDep,
    page: PageDep,
):
    """Discoverable students with at least one needed skill, best match first."""
    opportunity = get_own_opportunity(session, opportunity_id, startup)
    return matching.suggest_students(
        session, startup, opportunity, page.skip, page.limit
    )
