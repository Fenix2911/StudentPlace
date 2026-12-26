from sqlmodel import select

from app.models import Startup, Student


def visible_students(viewer: Student | Startup):
    """Query for the students this account may look up."""
    query = select(Student).where(Student.is_active)
    if isinstance(viewer, Startup):
        query = query.where(Student.is_discoverable)
    return query
