from typing import Annotated

from fastapi import APIRouter, Query
from sqlmodel import col, select

from app.core.dependencies import SessionDep
from app.models import Skill

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("/", response_model=list[str])
def suggest_skills(
    session: SessionDep, q: Annotated[str, Query(max_length=50)] = ""
) -> list[str]:
    """Existing skill names containing `q`, for autocomplete."""
    return list(
        session.exec(
            select(Skill.name)
            .where(col(Skill.key).contains(q.strip().lower(), autoescape=True))
            .order_by(Skill.key)
            .limit(20)
        ).all()
    )
