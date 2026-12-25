import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import Session, col, or_, select

from app import models
from app.core.dependencies import CurrentStudent, PageDep, SessionDep
from app.db.helpers import save
from app.models import MemberStatus, Team, TeamMember
from app.services.skills import get_or_create_skills
from app.services.teams import present

router = APIRouter(prefix="/teams", tags=["teams"])

CONFLICT = "Could not save the team, please try again"


def get_team_or_404(session: Session, team_id: uuid.UUID) -> Team:
    team = session.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    return team


def get_own_team(session: Session, team_id: uuid.UUID, student: models.Student) -> Team:
    team = get_team_or_404(session, team_id)
    if team.owner_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team owner can do this",
        )
    return team


@router.get("/", response_model=list[models.TeamPublic])
def list_teams(
    student: CurrentStudent,
    session: SessionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    skill: Annotated[str | None, Query(max_length=50)] = None,
):
    """Teams looking for people, newest first."""
    query = select(Team).where(Team.is_recruiting)
    if q:
        query = query.where(
            or_(
                col(Team.name).icontains(q, autoescape=True),
                col(Team.description).icontains(q, autoescape=True),
            )
        )
    if skill:
        query = query.where(
            col(Team.wanted_skills).any(models.Skill.key == skill.strip().lower())
        )
    teams = session.exec(
        query.order_by(col(Team.created_at).desc(), Team.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
    return [present(team, student) for team in teams]


@router.get("/mine", response_model=list[models.TeamPublic])
def list_my_teams(student: CurrentStudent, session: SessionDep, page: PageDep):
    """Teams you are in, plus those you asked to join."""
    teams = session.exec(
        select(Team)
        .join(TeamMember)
        .where(TeamMember.student_id == student.id)
        .order_by(col(Team.created_at).desc(), Team.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
    return [present(team, student) for team in teams]


@router.post("/", response_model=models.TeamPublic, status_code=status.HTTP_201_CREATED)
def create_team(data: models.TeamCreate, student: CurrentStudent, session: SessionDep):
    team = Team(**data.model_dump(exclude={"wanted_skills"}), owner_id=student.id)
    team.wanted_skills = get_or_create_skills(session, data.wanted_skills)
    team.members = [TeamMember(student_id=student.id, status=MemberStatus.member)]
    save(session, team, conflict=CONFLICT)
    return present(team, student)


@router.get("/{team_id}", response_model=models.TeamPublic)
def get_team(team_id: uuid.UUID, student: CurrentStudent, session: SessionDep):
    return present(get_team_or_404(session, team_id), student)


@router.patch("/{team_id}", response_model=models.TeamPublic)
def update_team(
    team_id: uuid.UUID,
    data: models.TeamUpdate,
    student: CurrentStudent,
    session: SessionDep,
):
    team = get_own_team(session, team_id, student)
    changes = data.model_dump(exclude_unset=True)
    if "owner_id" in changes:
        successor = session.get(TeamMember, (team.id, data.owner_id))
        if not successor or successor.status != MemberStatus.member:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The new owner must already be a member",
            )
    if "wanted_skills" in changes:
        team.wanted_skills = get_or_create_skills(session, changes.pop("wanted_skills"))
    team.sqlmodel_update(changes)
    save(session, team, conflict=CONFLICT)
    return present(team, student)


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: uuid.UUID, student: CurrentStudent, session: SessionDep):
    session.delete(get_own_team(session, team_id, student))
    session.commit()


@router.post("/{team_id}/join", response_model=models.TeamPublic)
def ask_to_join(team_id: uuid.UUID, student: CurrentStudent, session: SessionDep):
    """Ask the owner to let you in. Asking twice has no further effect."""
    team = get_team_or_404(session, team_id)
    if not session.get(TeamMember, (team.id, student.id)):
        if not team.is_recruiting:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This team is not looking for new members",
            )
        request = TeamMember(
            team_id=team.id, student_id=student.id, status=MemberStatus.requested
        )
        save(session, request, conflict="You already asked to join this team")
        session.refresh(team)
    return present(team, student)


@router.put("/{team_id}/members/{student_id}", response_model=models.TeamPublic)
def accept_member(
    team_id: uuid.UUID,
    student_id: uuid.UUID,
    student: CurrentStudent,
    session: SessionDep,
):
    """Accept a join request. Nobody can be added without having asked."""
    team = get_own_team(session, team_id, student)
    member = session.get(TeamMember, (team.id, student_id))
    if not member:
        raise HTTPException(status_code=404, detail="Join request not found")
    member.status = MemberStatus.member
    session.add(member)
    session.commit()
    session.refresh(team)
    return present(team, student)


@router.delete(
    "/{team_id}/members/{student_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_member(
    team_id: uuid.UUID,
    student_id: uuid.UUID,
    student: CurrentStudent,
    session: SessionDep,
):
    """Leave, cancel your own request or, as the owner, decline or remove someone."""
    team = get_team_or_404(session, team_id)
    if student.id not in (student_id, team.owner_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team owner can remove other people",
        )
    if student_id == team.owner_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hand the team over to another member or delete it first",
        )
    member = session.get(TeamMember, (team.id, student_id))
    if member:
        session.delete(member)
        session.commit()
