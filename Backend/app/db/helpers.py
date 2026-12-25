from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel


def save(session: Session, record: SQLModel, conflict: str) -> None:
    """Commit a record, answering 409 with `conflict` if a constraint is violated."""
    session.add(record)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=conflict
        ) from error
    session.refresh(record)
