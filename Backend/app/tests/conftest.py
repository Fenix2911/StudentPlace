import os

# Settings are read at import time, so these must be set before importing the app.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["ADMIN_API_KEY"] = "test-admin-key"

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app import models
from app.core import security
from app.db.session import get_session
from app.main import app

# Production-strength hashing would dominate the run time of the suite.
security._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)

ADMIN_HEADERS = {"X-Admin-Key": "test-admin-key"}
PASSWORD = "correct-horse-battery"

# Set TEST_DATABASE_URL to run the suite against a real PostgreSQL database.
# Its tables are dropped after every test, so never point it at real data.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")


@pytest.fixture(name="engine", scope="session")
def engine_fixture():
    if not TEST_DATABASE_URL.startswith("sqlite"):
        return create_engine(TEST_DATABASE_URL)

    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


@pytest.fixture(name="session")
def session_fixture(engine):
    """Create a fresh schema for every test and drop it afterwards."""
    SQLModel.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            yield session
    finally:
        SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
def client_fixture(engine, session):
    def new_session():
        # One session per request, as in production, so uncommitted changes are lost.
        with Session(engine) as request_session:
            yield request_session

    app.dependency_overrides[get_session] = new_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="university")
def university_fixture(session) -> models.University:
    university = models.University(
        name="University of Testing", code="UOT", domain="uot.edu"
    )
    session.add(university)
    session.commit()
    session.refresh(university)
    return university


@pytest.fixture(name="make_student")
def make_student_fixture(client, university):
    """Register and log in a student; returns their auth headers."""

    def make(name: str = "anna", **overrides) -> dict[str, str]:
        email = f"{name}@uot.edu"
        response = client.post(
            "/api/v1/auth/register",
            json={
                "first_name": name.capitalize(),
                "last_name": "Kowalska",
                "email": email,
                "password": PASSWORD,
                "university_id": str(university.id),
                **overrides,
            },
        )
        assert response.status_code == 201, response.text
        return login(client, email)

    return make


@pytest.fixture(name="make_startup")
def make_startup_fixture(client):
    """Register and log in a startup; returns its auth headers."""

    def make(name: str = "rocketly", **overrides) -> dict[str, str]:
        email = f"team@{name}.io"
        response = client.post(
            "/api/v1/auth/register/startup",
            json={
                "name": name.capitalize(),
                "email": email,
                "password": PASSWORD,
                **overrides,
            },
        )
        assert response.status_code == 201, response.text
        return login(client, email)

    return make


@pytest.fixture(name="post_opportunity")
def post_opportunity_fixture(client):
    """Post an opportunity as a startup; returns the created opportunity."""

    def post(headers: dict[str, str], title: str = "Backend intern", **overrides):
        response = client.post(
            "/api/v1/opportunities/",
            headers=headers,
            json={
                "title": title,
                "description": "Build things with us",
                "type": "internship",
                **overrides,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return post


@pytest.fixture(name="apply")
def apply_fixture(client):
    """Apply to an opportunity as a student; returns the created application."""

    def apply(headers: dict[str, str], opportunity: dict, cover_letter="Hire me"):
        response = client.post(
            f"/api/v1/opportunities/{opportunity['id']}/applications",
            headers=headers,
            json={"cover_letter": cover_letter},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return apply


def login(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
