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


Account = models.Student | models.Startup

ACCOUNT_MODELS: dict[str, type[Account]] = {
    "student": models.Student,
    "startup": models.Startup,
}


def get_current_account(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> Account:
    """The signed-in student or startup."""
    claims = decode_access_token(token)
    if claims and claims[1] in ACCOUNT_MODELS:
        account = session.get(ACCOUNT_MODELS[claims[1]], claims[0])
        if account and account.is_active:
            return account
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )


CurrentAccount = Annotated[Account, Depends(get_current_account)]


def get_current_student(account: CurrentAccount) -> models.Student:
    if not isinstance(account, models.Student):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only students can do this"
        )
    return account


def get_current_startup(account: CurrentAccount) -> models.Startup:
    if not isinstance(account, models.Startup):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only startups can do this"
        )
    return account


CurrentStudent = Annotated[models.Student, Depends(get_current_student)]
CurrentStartup = Annotated[models.Startup, Depends(get_current_startup)]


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
