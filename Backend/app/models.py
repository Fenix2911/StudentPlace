import datetime
import uuid
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    HttpUrl,
    StringConstraints,
)
from sqlmodel import Field, Relationship, SQLModel


def utc_now() -> datetime.datetime:
    """Current time as naive UTC, which is how every timestamp is stored."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _as_utc(value: datetime.datetime) -> datetime.datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=datetime.timezone.utc)
    return value.astimezone(datetime.timezone.utc)


def _check_url(value: str) -> str:
    # Links are shown to other members, so only web addresses are allowed
    # (never e.g. "javascript:").
    HttpUrl(value)
    return value


# Timezone-aware UTC in the API. Naive values are read as UTC.
UTCDatetime = Annotated[datetime.datetime, AfterValidator(_as_utc)]
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
Label = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=140)
]
LongText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]
Email = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Domain = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=255,
        pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$",
    ),
]


Url = Annotated[str, AfterValidator(_check_url), StringConstraints(max_length=255)]


class PublicModel(BaseModel):
    """Base for API responses built from database rows."""

    model_config = ConfigDict(from_attributes=True)


class StudentEventLink(SQLModel, table=True):
    student_id: uuid.UUID = Field(foreign_key="student.id", primary_key=True)
    event_id: uuid.UUID = Field(foreign_key="event.id", primary_key=True)


class Student(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=5, max_length=255, unique=True, index=True)
    hashed_password: str = Field(min_length=8, max_length=255)
    is_active: bool = Field(default=True)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    events: list["Event"] = Relationship(
        back_populates="attendees",
        link_model=StudentEventLink,
    )
    university_id: uuid.UUID = Field(foreign_key="university.id")
    university: "University" = Relationship(back_populates="students")


class StudentPublic(PublicModel):
    """What other members see. Contact details stay private."""

    id: uuid.UUID
    first_name: str
    last_name: str
    university_id: uuid.UUID


class StudentPrivate(StudentPublic):
    """What a student sees about themselves."""

    role: Literal["student"] = "student"
    email: str


class StudentCreate(BaseModel):
    first_name: Name
    last_name: Name
    email: Email
    password: Password
    university_id: uuid.UUID


# In update schemas, `= None` only marks a field as omittable: an explicit null is
# rejected unless the type allows it, and routes apply only the fields that were sent.
class StudentUpdate(BaseModel):
    first_name: Name = None
    last_name: Name = None


class University(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(min_length=5, max_length=255, unique=True, index=True)
    code: str = Field(min_length=3, max_length=255, unique=True, index=True)
    students: list["Student"] = Relationship(back_populates="university")
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    domain: str = Field(min_length=3, max_length=255, unique=True, index=True)


class UniversityPublic(PublicModel):
    id: uuid.UUID
    name: str
    code: str
    domain: str


UniversityName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=5, max_length=255)
]
UniversityCode = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=255)
]


class UniversityCreate(BaseModel):
    name: UniversityName
    code: UniversityCode
    domain: Domain


class UniversityUpdate(BaseModel):
    name: UniversityName = None
    code: UniversityCode = None
    domain: Domain = None


class Startup(SQLModel, table=True):
    """A startup, which signs in with its own account."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(max_length=255, unique=True, index=True)
    email: str = Field(max_length=255, unique=True, index=True)
    hashed_password: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    tagline: str | None = Field(default=None, max_length=140)
    description: str | None = Field(default=None, max_length=5000)
    industry: str | None = Field(default=None, max_length=100, index=True)
    location: str | None = Field(default=None, max_length=255)
    website: str | None = Field(default=None, max_length=255)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )


class StartupPublic(PublicModel):
    id: uuid.UUID
    name: str
    is_verified: bool
    tagline: str | None
    description: str | None
    industry: str | None
    location: str | None
    website: str | None


class StartupPrivate(StartupPublic):
    """What a startup sees about itself."""

    role: Literal["startup"] = "startup"
    email: str


class StartupProfile(BaseModel):
    """Optional profile fields, shared by registration and updates."""

    tagline: ShortText | None = None
    description: LongText | None = None
    industry: Label | None = None
    location: Name | None = None
    website: Url | None = None


class StartupCreate(StartupProfile):
    name: Name
    email: Email
    password: Password


class StartupUpdate(StartupProfile):
    name: Name = None


class StartupVerification(BaseModel):
    is_verified: bool


class Event(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=3, max_length=255)
    date: datetime.datetime
    start_time: datetime.datetime
    end_time: datetime.datetime
    location: str | None = Field(default=None)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    attendees: list["Student"] = Relationship(
        back_populates="events", link_model=StudentEventLink
    )


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    role: Literal["student", "startup"]


class LoginData(BaseModel):
    email: Email
    password: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: Password
