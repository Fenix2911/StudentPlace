import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select

from app import models
from app.core.dependencies import AdminOnly, PageDep, SessionDep, get_current_account
from app.db.helpers import save

router = APIRouter(prefix="/university", tags=["university"])

CONFLICT = "A university with this name, code or domain already exists"


@router.get("/", response_model=list[models.UniversityPublic])
def get_universities(session: SessionDep):
    return session.exec(
        select(models.University).order_by(models.University.name)
    ).all()


@router.post(
    "/",
    response_model=models.UniversityPublic,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AdminOnly],
)
def create_university(new_university: models.UniversityCreate, session: SessionDep):
    university = models.University(**new_university.model_dump())
    save(session, university, conflict=CONFLICT)
    return university


@router.put(
    "/{university_id}",
    response_model=models.UniversityPublic,
    dependencies=[AdminOnly],
)
def update_university(
    university_id: uuid.UUID, data: models.UniversityUpdate, session: SessionDep
):
    university = session.get(models.University, university_id)
    if not university:
        raise HTTPException(status_code=404, detail="University not found")
    university.sqlmodel_update(data.model_dump(exclude_unset=True))
    save(session, university, conflict=CONFLICT)
    return university


@router.get(
    "/{university_id}/students",
    response_model=list[models.StudentPublic],
    dependencies=[Depends(get_current_account)],
)
def get_university_students(
    university_id: uuid.UUID, session: SessionDep, page: PageDep
):
    return session.exec(
        select(models.Student)
        .where(models.Student.university_id == university_id, models.Student.is_active)
        .order_by(models.Student.last_name, models.Student.id)
        .offset(page.skip)
        .limit(page.limit)
    ).all()
