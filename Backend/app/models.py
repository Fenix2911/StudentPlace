import datetime
import uuid
from enum import Enum
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    HttpUrl,
    StringConstraints,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy import Index, UniqueConstraint, false
from sqlmodel import Field, Relationship, SQLModel


def utc_now() -> datetime.datetime:
    """Current time as naive UTC, which is how every timestamp is stored."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def enum_column(enum: type[Enum]) -> SAEnum:
    """Store an enum as its text value, so adding a member needs no migration."""
    return SAEnum(
        enum,
        native_enum=False,
        length=32,
        values_callable=lambda members: [member.value for member in members],
    )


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


SkillName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
SkillList = Annotated[list[SkillName], Field(max_length=30)]


def _skill_names(value: object) -> object:
    if isinstance(value, list):
        return [item.name if isinstance(item, Skill) else item for item in value]
    return value


SkillNames = Annotated[list[str], BeforeValidator(_skill_names)]


class PublicModel(BaseModel):
    """Base for API responses built from database rows."""

    model_config = ConfigDict(from_attributes=True)


class StudentEventLink(SQLModel, table=True):
    student_id: uuid.UUID = Field(
        foreign_key="student.id", primary_key=True, ondelete="CASCADE"
    )
    event_id: uuid.UUID = Field(
        foreign_key="event.id", primary_key=True, ondelete="CASCADE", index=True
    )


class StudentSkillLink(SQLModel, table=True):
    student_id: uuid.UUID = Field(
        foreign_key="student.id", primary_key=True, ondelete="CASCADE"
    )
    skill_id: uuid.UUID = Field(
        foreign_key="skill.id", primary_key=True, ondelete="CASCADE", index=True
    )


class Skill(SQLModel, table=True):
    """A skill shared by everyone who lists it, so profiles can be compared."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    # Lowercase name: "React" and "react" are the same skill.
    key: str = Field(max_length=50, unique=True, index=True)
    # Shown to people, spelled as it was first entered.
    name: str = Field(max_length=50)


class Student(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=5, max_length=255, unique=True, index=True)
    hashed_password: str = Field(min_length=8, max_length=255)
    is_active: bool = Field(default=True)
    bio: str | None = Field(default=None, max_length=5000)
    field_of_study: str | None = Field(default=None, max_length=255)
    graduation_year: int | None = Field(default=None)
    github_url: str | None = Field(default=None, max_length=255)
    linkedin_url: str | None = Field(default=None, max_length=255)
    portfolio_url: str | None = Field(default=None, max_length=255)
    # Startups can only find students who switched this on.
    is_discoverable: bool = Field(
        default=False, sa_column_kwargs={"server_default": false()}
    )
    skills: list[Skill] = Relationship(
        link_model=StudentSkillLink,
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "Skill.key"},
    )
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
    bio: str | None
    field_of_study: str | None
    graduation_year: int | None
    github_url: str | None
    linkedin_url: str | None
    portfolio_url: str | None
    skills: SkillNames


class StudentPrivate(StudentPublic):
    """What a student sees about themselves."""

    role: Literal["student"] = "student"
    email: str
    is_discoverable: bool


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
    bio: LongText | None = None
    field_of_study: Name | None = None
    graduation_year: Annotated[int, Field(ge=1950, le=2100)] | None = None
    github_url: Url | None = None
    linkedin_url: Url | None = None
    portfolio_url: Url | None = None
    is_discoverable: bool = None
    skills: SkillList = None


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


class StartupSummary(PublicModel):
    """Just enough to label something with the startup behind it."""

    id: uuid.UUID
    name: str
    is_verified: bool


class StartupPublic(StartupSummary):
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


class OpportunityType(str, Enum):
    internship = "internship"
    part_time = "part_time"
    full_time = "full_time"
    project = "project"
    cofounder = "cofounder"


class OpportunityStatus(str, Enum):
    open = "open"
    closed = "closed"


class OpportunitySkillLink(SQLModel, table=True):
    opportunity_id: uuid.UUID = Field(
        foreign_key="opportunity.id", primary_key=True, ondelete="CASCADE"
    )
    skill_id: uuid.UUID = Field(
        foreign_key="skill.id", primary_key=True, ondelete="CASCADE", index=True
    )


class Opportunity(SQLModel, table=True):
    """A role or project a startup is offering to students."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    startup_id: uuid.UUID = Field(
        foreign_key="startup.id", ondelete="CASCADE", index=True
    )
    title: str = Field(max_length=140)
    description: str = Field(max_length=5000)
    type: OpportunityType = Field(sa_type=enum_column(OpportunityType))
    status: OpportunityStatus = Field(
        default=OpportunityStatus.open, sa_type=enum_column(OpportunityStatus)
    )
    location: str | None = Field(default=None, max_length=255)
    is_remote: bool = Field(default=False)
    compensation: str | None = Field(default=None, max_length=100)
    deadline: datetime.date | None = Field(default=None)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    startup: Startup = Relationship(sa_relationship_kwargs={"lazy": "joined"})
    skills: list[Skill] = Relationship(
        link_model=OpportunitySkillLink,
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "Skill.key"},
    )

    @property
    def accepts_applications(self) -> bool:
        return self.status == OpportunityStatus.open and (
            self.deadline is None or self.deadline >= utc_now().date()
        )


class OpportunityPublic(PublicModel):
    id: uuid.UUID
    startup: StartupSummary
    title: str
    description: str
    type: OpportunityType
    status: OpportunityStatus
    location: str | None
    is_remote: bool
    compensation: str | None
    deadline: datetime.date | None
    accepts_applications: bool
    skills: SkillNames
    created_at: UTCDatetime


class OpportunityCreate(BaseModel):
    title: ShortText
    description: LongText
    type: OpportunityType
    location: Name | None = None
    is_remote: bool = False
    compensation: Label | None = None
    deadline: datetime.date | None = None
    skills: SkillList = []


class OpportunityUpdate(BaseModel):
    title: ShortText = None
    description: LongText = None
    type: OpportunityType = None
    status: OpportunityStatus = None
    location: Name | None = None
    is_remote: bool = None
    compensation: Label | None = None
    deadline: datetime.date | None = None
    skills: SkillList = None


class OpportunityMatch(BaseModel):
    opportunity: OpportunityPublic
    matched_skills: list[str]


class StudentMatch(BaseModel):
    student: StudentPublic
    matched_skills: list[str]


class ApplicationStatus(str, Enum):
    submitted = "submitted"
    reviewing = "reviewing"
    accepted = "accepted"
    rejected = "rejected"
    withdrawn = "withdrawn"


class Application(SQLModel, table=True):
    """A student's application. There is at most one per student and opportunity."""

    __table_args__ = (UniqueConstraint("student_id", "opportunity_id"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    student_id: uuid.UUID = Field(foreign_key="student.id", ondelete="CASCADE")
    opportunity_id: uuid.UUID = Field(
        foreign_key="opportunity.id", ondelete="CASCADE", index=True
    )
    cover_letter: str | None = Field(default=None, max_length=5000)
    status: ApplicationStatus = Field(
        default=ApplicationStatus.submitted, sa_type=enum_column(ApplicationStatus)
    )
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    student: Student = Relationship(sa_relationship_kwargs={"lazy": "joined"})
    opportunity: Opportunity = Relationship(sa_relationship_kwargs={"lazy": "joined"})


class Applicant(StudentPublic):
    """Applying shares the student's email address with the startup."""

    email: str


class ApplicationPublic(PublicModel):
    id: uuid.UUID
    opportunity: OpportunityPublic
    student: Applicant
    cover_letter: str | None
    status: ApplicationStatus
    created_at: UTCDatetime
    updated_at: UTCDatetime


class ApplicationCreate(BaseModel):
    cover_letter: LongText | None = None


class ApplicationDecision(BaseModel):
    """The statuses a startup may set; withdrawing is up to the student."""

    status: Literal["reviewing", "accepted", "rejected"]


class Role(str, Enum):
    student = "student"
    startup = "startup"


class Message(SQLModel, table=True):
    """A chat message between the student and the startup of one application."""

    __table_args__ = (Index("ix_message_conversation", "application_id", "created_at"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    application_id: uuid.UUID = Field(foreign_key="application.id", ondelete="CASCADE")
    sender: Role = Field(sa_type=enum_column(Role))
    body: str = Field(max_length=5000)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    # When the other side read it
    read_at: datetime.datetime | None = Field(default=None)


class MessagePublic(PublicModel):
    id: uuid.UUID
    sender: Role
    body: str
    created_at: UTCDatetime
    read_at: UTCDatetime | None


class MessageCreate(BaseModel):
    body: LongText


class Conversation(BaseModel):
    application: ApplicationPublic
    last_message: MessagePublic
    unread_count: int


class MemberStatus(str, Enum):
    requested = "requested"
    member = "member"


class TeamSkillLink(SQLModel, table=True):
    team_id: uuid.UUID = Field(
        foreign_key="team.id", primary_key=True, ondelete="CASCADE"
    )
    skill_id: uuid.UUID = Field(
        foreign_key="skill.id", primary_key=True, ondelete="CASCADE", index=True
    )


class TeamMember(SQLModel, table=True):
    """Someone in a team, or asking to join it. The owner is a member too."""

    team_id: uuid.UUID = Field(
        foreign_key="team.id", primary_key=True, ondelete="CASCADE"
    )
    student_id: uuid.UUID = Field(
        foreign_key="student.id", primary_key=True, ondelete="CASCADE", index=True
    )
    status: MemberStatus = Field(sa_type=enum_column(MemberStatus))
    created_at: datetime.datetime = Field(default_factory=utc_now)
    student: Student = Relationship(sa_relationship_kwargs={"lazy": "joined"})


class Team(SQLModel, table=True):
    """Students looking for co-founders or teammates."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="student.id", index=True)
    name: str = Field(max_length=140)
    description: str = Field(max_length=5000)
    is_recruiting: bool = Field(default=True)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    wanted_skills: list[Skill] = Relationship(
        link_model=TeamSkillLink,
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "Skill.key"},
    )
    members: list[TeamMember] = Relationship(
        sa_relationship_kwargs={
            "lazy": "selectin",
            "order_by": "TeamMember.created_at",
            "passive_deletes": "all",
        }
    )


class TeamMemberPublic(BaseModel):
    student: StudentPublic
    status: MemberStatus
    # Only filled in for people in the same team
    email: str | None


class TeamPublic(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str
    is_recruiting: bool
    wanted_skills: SkillNames
    # Join requests are only listed for the owner and the person asking
    members: list[TeamMemberPublic]
    created_at: UTCDatetime


class TeamCreate(BaseModel):
    name: ShortText
    description: LongText
    wanted_skills: SkillList = []


class TeamUpdate(BaseModel):
    name: ShortText = None
    description: LongText = None
    is_recruiting: bool = None
    wanted_skills: SkillList = None
    # Hands the team over to another member
    owner_id: uuid.UUID = None


class Event(SQLModel, table=True):
    """A workshop, meetup or similar, hosted by a startup for students."""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    startup_id: uuid.UUID = Field(
        foreign_key="startup.id", ondelete="CASCADE", index=True
    )
    name: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=3, max_length=5000)
    start_time: datetime.datetime = Field(index=True)
    end_time: datetime.datetime
    location: str | None = Field(default=None)
    # None means unlimited
    capacity: int | None = Field(default=None)
    created_at: datetime.datetime = Field(default_factory=utc_now)
    updated_at: datetime.datetime = Field(
        default_factory=utc_now, sa_column_kwargs={"onupdate": utc_now}
    )
    startup: Startup = Relationship(sa_relationship_kwargs={"lazy": "joined"})
    attendees: list["Student"] = Relationship(
        back_populates="events", link_model=StudentEventLink
    )


EventName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=255)
]
EventDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=5000)
]
Capacity = Annotated[int, Field(ge=1, le=100_000)]


class EventPublic(PublicModel):
    id: uuid.UUID
    startup: StartupSummary
    name: str
    description: str
    start_time: UTCDatetime
    end_time: UTCDatetime
    location: str | None
    capacity: int | None
    attendee_count: int


class EventCreate(BaseModel):
    name: EventName
    description: EventDescription
    start_time: UTCDatetime
    end_time: UTCDatetime
    location: Name | None = None
    capacity: Capacity | None = None


class EventUpdate(BaseModel):
    name: EventName = None
    description: EventDescription = None
    start_time: UTCDatetime = None
    end_time: UTCDatetime = None
    location: Name | None = None
    capacity: Capacity | None = None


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
