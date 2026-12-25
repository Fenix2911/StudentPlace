import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app import models
from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/token")

SessionDep = Annotated[Session, Depends(get_session)]


class Page:
    """Offset pagination shared by all list endpoints."""

    def __init__(
        self,
        skip: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ):
        self.skip = skip
        self.limit = limit


PageDep = Annotated[Page, Depends()]


def get_current_student(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> models.Student:
    claims = decode_access_token(token)
    if claims and claims[1] == "student":
        student = session.get(models.Student, claims[0])
        if student and student.is_active:
            return student
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


CurrentStudent = Annotated[models.Student, Depends(get_current_student)]


def require_admin(x_admin_key: Annotated[str | None, Header()] = None) -> None:
    """Allow only requests carrying ADMIN_API_KEY; closed if none is configured."""
    expected = settings.ADMIN_API_KEY
    if (
        expected is None
        or not expected.get_secret_value()
        or x_admin_key is None
        or not secrets.compare_digest(
            x_admin_key.encode(), expected.get_secret_value().encode()
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin key required"
        )


AdminOnly = Depends(require_admin)
