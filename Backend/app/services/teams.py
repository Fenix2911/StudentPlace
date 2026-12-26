from sqlmodel import Session, select

from app.models import (
    MemberStatus,
    Student,
    StudentPublic,
    Team,
    TeamMemberPublic,
    TeamPublic,
)


def present(team: Team, viewer: Student) -> TeamPublic:
    """The team as `viewer` may see it: requests and emails are not for everyone."""
    is_owner = team.owner_id == viewer.id
    is_member = any(
        member.student_id == viewer.id and member.status == MemberStatus.member
        for member in team.members
    )
    return TeamPublic(
        **team.model_dump(),
        wanted_skills=team.wanted_skills,
        members=[
            TeamMemberPublic(
                student=StudentPublic.model_validate(member.student),
                status=member.status,
                email=member.student.email if is_member else None,
            )
            for member in team.members
            if member.status == MemberStatus.member
            or is_owner
            or member.student_id == viewer.id
        ],
    )


def hand_over_teams(session: Session, student: Student) -> None:
    """Give away or delete the teams a student owns, before they are deleted."""
    owned = session.exec(select(Team).where(Team.owner_id == student.id)).all()
    for team in owned:
        successor = next(
            (
                member
                for member in team.members
                if member.status == MemberStatus.member
                and member.student_id != student.id
            ),
            None,
        )
        if successor:
            team.owner_id = successor.student_id
            session.add(team)
        else:
            session.delete(team)
    session.flush()
