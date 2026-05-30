# app/core/dependencies.py
from datetime import datetime, timedelta, timezone
from typing import Optional, Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlmodel import Session, select
from argon2 import PasswordHasher
from app import models
from app.db.session import get_session
from app.core.config import settings

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

# TODO generate JWT Token dependecy + auth users


def get_user(
    email: str, session: Session = Depends(get_session)
) -> Optional[models.Student]:
    statement = select(models.Student).where(models.Student.email == email)
    result = session.exec(statement)
    return result.first()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    secret = (
        settings.SECRET_KEY.get_secret_value()
        if hasattr(settings, "SECRET_KEY")
        else None
    )
    if not secret:
        raise RuntimeError("SECRET_KEY not configured in settings")
    algorithm = getattr(settings, "ALGORITHM", "HS256")
    encoded_jwt = jwt.encode(to_encode, secret, algorithm=algorithm)
    return encoded_jwt


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: Session = Depends(get_session),
) -> models.Student:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        secret = (
            settings.SECRET_KEY.get_secret_value()
            if hasattr(settings, "SECRET_KEY")
            else None
        )
        if not secret:
            raise credentials_exception
        algorithm = getattr(settings, "ALGORITHM", "HS256")
        payload = jwt.decode(token, secret, algorithms=[algorithm])
        email: str | None = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(email, session)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[models.Student, Depends(get_current_user)],
) -> models.Student:
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user"
        )
    return current_user


def encrypt_password(password: str) -> str:
    ph = PasswordHasher()
    hashed_password = ph.hash(password)
    return hashed_password


def verify_password(password: str, user: models.Student) -> bool:
    ph = PasswordHasher()
    return ph.verify(user.hashed_password, password)
