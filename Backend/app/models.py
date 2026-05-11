import datetime
import uuid
from sqlmodel import Field, Relationship, SQLModel


class Student(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid7, primary_key=True)
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str = Field(min_length=1, max_length=255)
    email: str = Field(min_length=5, max_length=255, unique=True, index=True)
    hashed_password: str = Field(min_length=8, max_length=255)
    created_at: datetime.datetime = Field(
       default_factory=datetime.datetime.now
    )
    updated_at: datetime.datetime = Field(
       default_factory=datetime.datetime.now
    )
    events: list["Event"] = Relationship(back_populates="attendees")
    university_id: uuid.UUID = Field(foreign_key="university.id")
    university: "University" = Relationship(back_populates="students")


class University(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid7, primary_key=True)
    name: str = Field(min_length=5, max_length=255, unique=True, index=True)
    code: str = Field(min_length=3, max_length=255, unique=True, index=True)
    students: list["Student"] = Relationship(back_populates="university")
    created_at: datetime.datetime = Field(default_factory=datetime.datetime.now)
    updated_at: datetime.datetime = Field(default_factory=datetime.datetime.now)
    domain: str = Field(min_length=3, max_length=255, unique=True, index=True)


class StudentEventLink(SQLModel, table=True):
    student_id: uuid.UUID = Field(foreign_key="student.id", primary_key=True)
    event_id: uuid.UUID = Field(foreign_key="event.id", primary_key=True)


class Event(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid7, primary_key=True)
    name: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=3, max_length=255)
    date: datetime.datetime
    start_time: datetime.datetime
    end_time: datetime.datetime
    location: str | None = Field(default=None)
    created_at: datetime.datetime = Field(default_factory=datetime.datetime.now)
    updated_at: datetime.datetime = Field(default_factory=datetime.datetime.now)
    attendees: list["Student"] = Relationship(
        back_populates="events", link_model=StudentEventLink
    )
