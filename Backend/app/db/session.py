from logging import DEBUG

from sqlmodel import create_engine, Session
from app.core.config import settings
from dotenv import load_dotenv
import os
load_dotenv()

engine = create_engine(
    str(settings.DATABASE_URL),
    echo=settings.DEBUG,
    pool_pre_ping=True
)

def get_session():
    """
    Generator sesji bazy danych (Dependency Injection).
    Automatycznie otwiera i ZAMYKA połączenie po wykonaniu zapytania przez endpoint.
    """
    with Session(engine) as session:
        yield session