# app/core/dependencies.py
from datetime import datetime, timedelta, timezone
from typing import Optional, Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlmodel import Session, select

from app import models
from app.db.session import get_session
from app.core.config import settings

# Ustawienia algorytmu hashowania: Argon2 (wymaga argon2-cffi)
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Token URL ? zmie� je�li Tw�j endpoint tokena ma inn� �cie�k�
# Je�li token endpoint jest np. /api/v1/students/token, ustaw tokenUrl="/api/v1/students/token"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Dummy hash aby zapobiec r�nicom czasowym przy nieistniej�cym u�ytkowniku
DUMMY_HASH = pwd_context.hash("dummypassword")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def get_user(email: str, session: Session = Depends(get_session)) -> Optional[models.Student]:
    """
    Pobiera uzytkownika (Student) po emailu.
    Uwaga: session.get() działa dla PK; tu wyszukujemy po unique email.
    """
    statement = select(models.Student).where(models.Student.email == email)
    result = session.exec(statement)
    return result.first()

def authenticate_user(email: str, password: str, session: Session) -> Optional[models.Student]:
    """
    Zwraca obiekt Student je�li dane poprawne, w przeciwnym razie None.
    """
    user = get_user(email, session)
    if not user:
        # por�wnanie z dummy hash, by ujednolici� czas odpowiedzi
        verify_password(password, DUMMY_HASH)
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    # SECRET_KEY w settings jest typu SecretStr ? wydobywamy warto��
    secret = settings.SECRET_KEY.get_secret_value() if hasattr(settings, "SECRET_KEY") else None
    if not secret:
        raise RuntimeError("SECRET_KEY not configured in settings")
    algorithm = getattr(settings, "ALGORITHM", "HS256")
    encoded_jwt = jwt.encode(to_encode, secret, algorithm=algorithm)
    return encoded_jwt

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: Session = Depends(get_session)) -> models.Student:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        secret = settings.SECRET_KEY.get_secret_value() if hasattr(settings, "SECRET_KEY") else None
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

async def get_current_active_user(current_user: Annotated[models.Student, Depends(get_current_user)]) -> models.Student:
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    return current_user