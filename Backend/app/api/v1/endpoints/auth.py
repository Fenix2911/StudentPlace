from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select

from app import models
from app.core.dependencies import ACCOUNT_MODELS, Account, CurrentAccount, SessionDep
from app.core.security import create_access_token, hash_password, verify_password
from app.db.helpers import save

router = APIRouter(prefix="/auth", tags=["auth"])


def find_account(session: Session, email: str) -> tuple[Account, str] | None:
    """Look an email up across students and startups; returns (account, role)."""
    for role, model in ACCOUNT_MODELS.items():
        account = session.exec(select(model).where(model.email == email)).first()
        if account:
            return account, role
    return None


def ensure_email_is_free(session: Session, email: str) -> None:
    # The unique indexes only cover one table each; login needs it across both.
    if find_account(session, email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )


def authenticate(session: Session, email: str, password: str) -> models.Token:
    account, role = find_account(session, email.lower()) or (None, None)
    # One answer for every failure, so it can't be used to discover accounts.
    if (
        account is None
        or not verify_password(password, account.hashed_password)
        or not account.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return models.Token(access_token=create_access_token(account.id, role), role=role)


def belongs_to_domain(email: str, domain: str) -> bool:
    """True for the domain itself and its subdomains (e.g. student.uni.edu)."""
    host = email.rsplit("@", 1)[1].lower()
    domain = domain.lower()
    return host == domain or host.endswith(f".{domain}")


@router.post(
    "/register",
    response_model=models.StudentPrivate,
    status_code=status.HTTP_201_CREATED,
)
def register_student(new_user: models.StudentCreate, session: SessionDep):
    """Create a student account using an email address from their university."""
    university = session.get(models.University, new_user.university_id)
    if not university:
        raise HTTPException(status_code=404, detail="University not found")
    if not belongs_to_domain(new_user.email, university.domain):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Use your {university.name} email address (@{university.domain})",
        )
    ensure_email_is_free(session, new_user.email)
    student = models.Student(
        **new_user.model_dump(exclude={"password"}),
        hashed_password=hash_password(new_user.password),
    )
    save(session, student, conflict="Email already registered")
    return student


@router.post(
    "/register/startup",
    response_model=models.StartupPrivate,
    status_code=status.HTTP_201_CREATED,
)
def register_startup(new_startup: models.StartupCreate, session: SessionDep):
    """Create a startup account. It can be used straight away, but is unverified."""
    ensure_email_is_free(session, new_startup.email)
    startup = models.Startup(
        **new_startup.model_dump(exclude={"password"}),
        hashed_password=hash_password(new_startup.password),
    )
    save(session, startup, conflict="Startup name or email already registered")
    return startup


@router.post("/login", response_model=models.Token)
def login(credentials: models.LoginData, session: SessionDep):
    return authenticate(session, credentials.email, credentials.password)


@router.post("/token", response_model=models.Token)
def login_with_form(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep
):
    """OAuth2 form login, used by the Authorize button in the API docs."""
    return authenticate(session, form.username, form.password)


@router.get("/me", response_model=models.StudentPrivate | models.StartupPrivate)
def read_me(current_user: CurrentAccount):
    return current_user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    data: models.PasswordChange, current_user: CurrentAccount, session: SessionDep
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(data.new_password)
    session.add(current_user)
    session.commit()
