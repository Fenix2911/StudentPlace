import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.db.session import get_session
from app import models

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/")
async def read_users(
    skip: int = 0,
    limit: int = 100,
    session: Session = Depends(get_session),
):
    db_users = session.exec(select(models.Student).offset(skip).limit(limit)).all()
    return db_users


@router.get("/{student_id}", response_model=models.StudentPublic)
def get_student(student_id: uuid.UUID, session: Session = Depends(get_session)):
    db_student = session.get(models.Student, student_id)
    if not db_student:
        raise HTTPException(status_code=404, detail="Student not found")
    return db_student
