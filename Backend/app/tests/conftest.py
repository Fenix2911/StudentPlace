import datetime
import uuid
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker
import pytest
from app import models
import app

SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(name="session")
def session_fixture():
    """
    Tworzy nową bazę danych przed każdym testem
    i usuwa ją po jego zakończeniu.
    """
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(name="client")
def client_fixture(session):
    def override_get_db():
        yield session

    # Nadpisujemy zależność
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    # Czyścimy nadpisania po teście
    app.dependency_overrides.clear()


@pytest.fixture(name="student")
def student_fixture():
    return models.Student(
        id=uuid.uuid4(),
        first_name="John",
        last_name="Doe",
        email="",
        hashed_password="",
        is_active=True,
        created_at=datetime.datetime.now(tz=datetime.timezone.utc),
        updated_at=datetime.datetime.now(tz=datetime.timezone.utc),
        university_id=uuid.uuid4(),
    )


@pytest.fixture(name="university")
def university_fixture():
    return models.University(
        id=uuid.uuid4(),
        name="University of Example",
        code="EXAMPLE",
        domain="example.com",
        created_at=datetime.datetime.now(tz=datetime.timezone.utc),
        updated_at=datetime.datetime.now(tz=datetime.timezone.utc),
    )
