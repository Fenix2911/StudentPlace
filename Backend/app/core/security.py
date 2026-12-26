"""Password hashing and access tokens."""

import datetime
import uuid

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import settings

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return _hasher.verify(hashed_password, password)
    except (VerificationError, InvalidHashError):
        return False


def create_access_token(
    account_id: uuid.UUID, role: str, expires_delta: datetime.timedelta | None = None
) -> str:
    lifetime = expires_delta or datetime.timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": str(account_id),
        "role": role,
        "exp": datetime.datetime.now(datetime.timezone.utc) + lifetime,
    }
    return jwt.encode(
        payload, settings.SECRET_KEY.get_secret_value(), algorithm=settings.ALGORITHM
    )


def decode_access_token(token: str) -> tuple[uuid.UUID, str] | None:
    """Return (account id, role), or None if the token is invalid or expired."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return uuid.UUID(payload["sub"]), payload["role"]
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
