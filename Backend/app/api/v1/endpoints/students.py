import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select

from app import models
from app.core.dependencies import (
    CurrentStudent,
    PageDep,
    SessionDep,
    get_current_student,
)

router = APIRouter(prefix="/students", tags=["students"])


@router.get(
    "/",
    response_model=list[models.StudentPublic],
    dependencies=[Depends(get_current_student)],
)
def list_students(session: SessionDep, page: PageDep):
    return session.exec(
        select(models.Student)
        .where(models.Student.is_active)
        .order_by(models.Student.last_name, models.Student.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()


@router.patch("/me", response_model=models.StudentPrivate)
def update_me(data: models.StudentUpdate, student: CurrentStudent, session: SessionDep):
    student.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(student)
    session.commit()
    session.refresh(student)
    return student


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(student: CurrentStudent, session: SessionDep):
    """Permanently delete the signed-in student's account."""
    session.delete(student)
    session.commit()


@router.get(
    "/{student_id}",
    response_model=models.StudentPublic,
    dependencies=[Depends(get_current_student)],
)
def get_student(student_id: uuid.UUID, session: SessionDep):
    student = session.get(models.Student, student_id)
    if not student or not student.is_active:
        raise HTTPException(status_code=404, detail="Student not found")
    return student
