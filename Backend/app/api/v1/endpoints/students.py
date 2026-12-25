import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import col

from app import models
from app.core.dependencies import CurrentAccount, CurrentStudent, PageDep, SessionDep
from app.db.helpers import save
from app.services.skills import get_or_create_skills
from app.services.students import visible_students
from app.services.teams import hand_over_teams

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/", response_model=list[models.StudentPublic])
def list_students(
    account: CurrentAccount,
    session: SessionDep,
    page: PageDep,
    skill: Annotated[str | None, Query(max_length=50)] = None,
):
    """Browse students. Startups only see students who made themselves discoverable."""
    query = visible_students(account)
    if skill:
        query = query.where(
            col(models.Student.skills).any(models.Skill.key == skill.strip().lower())
        )
    return session.exec(
        query.order_by(models.Student.last_name, models.Student.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.patch("/me", response_model=models.StudentPrivate)
def update_me(data: models.StudentUpdate, student: CurrentStudent, session: SessionDep):
    changes = data.model_dump(exclude_unset=True)
    if "skills" in changes:
        student.skills = get_or_create_skills(session, changes.pop("skills"))
    student.sqlmodel_update(changes)
    save(session, student, conflict="Could not save your profile, please try again")
    return student


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(student: CurrentStudent, session: SessionDep):
    """Permanently delete the signed-in student's account.

    Their teams pass to the longest-standing other member, if there is one.
    """
    hand_over_teams(session, student)
    session.delete(student)
    session.commit()


@router.get("/{student_id}", response_model=models.StudentPublic)
def get_student(student_id: uuid.UUID, account: CurrentAccount, session: SessionDep):
    student = session.exec(
        visible_students(account).where(models.Student.id == student_id)
    ).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student
