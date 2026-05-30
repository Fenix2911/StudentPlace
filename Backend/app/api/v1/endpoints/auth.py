from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from app import models
from app.core.dependencies import (
    get_current_active_user,
    encrypt_password,
    verify_password,
)
from app.db.session import get_session

router = APIRouter(prefix="/auth", tags=["auth"])


class MeResponse(BaseModel):
    access_token: str
    token_type: str | Literal["bearer"]


@router.get("/me", response_model=models.StudentPublic)
def read_users_me(current_user: models.Student = Depends(get_current_active_user)):
    return models.Student.model_validate(current_user)


@router.post("/register", response_model=models.StudentPublic)
def register_user(
    new_user: models.StudentCreate, session: Session = Depends(get_session)
) -> models.Student:
    statement = select(models.Student).where(models.Student.email == new_user.email)
    db_user = session.exec(statement).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    try:
        new_db_user = models.Student(
            first_name=new_user.first_name,
            last_name=new_user.last_name,
            email=new_user.email,
            hashed_password=encrypt_password(new_user.password),
            university_id=new_user.university_id,
        )
        session.add(new_db_user)
        session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    session.refresh(new_db_user)
    return new_db_user


@router.post("/login", response_model=models.StudentPublic)
def login_user(
    login_credentials: models.LoginData, session: Session = Depends(get_session)
) -> models.StudentPublic:
    db_user = session.exec(
        select(models.Student).where(models.Student.email == login_credentials.email)
    ).first()

    if not db_user:
        raise HTTPException(status_code=400, detail="Invalid email")
    if not verify_password(password=login_credentials.password, user=db_user):
        raise HTTPException(status_code=401, detail="Invalid password")
    db_user.is_active = True
    return db_user


@router.get("/logout", response_model=models.StudentPublic)
def logout_user(session: Session = Depends(get_session)):
    db_user = session.exec(
        select(models.Student).where(models.Student.email == session.user)
    ).first()
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email")
    db_user.is_active = False
    session.commit()
    session.refresh(db_user)
    return db_user
