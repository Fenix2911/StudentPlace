import uuid

from fastapi import APIRouter, Depends, HTTPException
from app import models
from app.db.session import get_session
from sqlmodel import Session, select

router = APIRouter(prefix="/university", tags=["university"])


@router.get("/")
def get_universities(session: Session = Depends(get_session)):
    universities = session.exec(select(models.University)).all()
    return list(universities)


@router.post("/")
def create_university(
    new_university: models.UniversityCreate, session: Session = Depends(get_session)
):
    db_university = models.University(**new_university.model_dump())
    session.add(db_university)
    session.commit()
    session.refresh(db_university)
    return db_university


@router.put("/{university_id}")
def update_university(
    university_id: uuid.UUID,
    update_data: models.UniversityUpdate,
    session: Session = Depends(get_session),
):
    db_university = session.get(models.University, university_id)
    if not db_university:
        raise HTTPException(status_code=404, detail="University not found")
    try:
        db_university.name = update_data.name
        db_university.code = update_data.code
        db_university.domain = update_data.domain
        session.add(db_university)
        session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    session.refresh(db_university)
    return db_university


@router.get("/{university_id}/students")
def get_university_students(
    university_id: uuid.UUID, session: Session = Depends(get_session)
):
    db_students = session.exec(
        select(models.Student).where(models.Student.university_id == university_id)
    ).all()
    return db_students
