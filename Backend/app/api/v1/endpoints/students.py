from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select

from app.core.dependencies import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
)
from app.core.config import settings
from app.db.session import get_session
from app.models import Token, StudentPublic, Student

router = APIRouter(prefix="/students", tags=["students"])


@router.post("/token", response_model=Token)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    """
    Uzyskaj access token podając email jako `username` i `password` (OAuth2PasswordRequestForm).
    Zwraca {"access_token": "...", "token_type": "bearer"}.
    """
    user = authenticate_user(form_data.username, form_data.password, session)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/users/me/", response_model=StudentPublic)
def read_users_me(current_user: Student = Depends(get_current_active_user)):
    """
    Zwraca informacje o aktualnie zalogowanym uzytkowniku.
    """
    return current_user

@router.get("/")
async def read_users(skip: int = 0, limit: int = 100, session: Session = Depends(get_session)):
    db_users = session.exec(select(Student).offset(skip).limit(limit)).all()
    return db_users