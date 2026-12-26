import datetime

import pytest
from sqlmodel import select

from app import models
from app.core.security import create_access_token
from app.tests.conftest import PASSWORD


@pytest.fixture(name="registration")
def registration_fixture(university):
    return {
        "first_name": "Anna",
        "last_name": "Nowak",
        "email": "anna@uot.edu",
        "password": PASSWORD,
        "university_id": str(university.id),
    }


def test_register_returns_profile_without_password(client, registration):
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 201
    assert response.json()["email"] == "anna@uot.edu"
    assert "password" not in response.text


def test_register_accepts_university_subdomain(client, registration):
    registration["email"] = "anna@student.uot.edu"
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 201


@pytest.mark.parametrize("email", ["anna@gmail.com", "anna@notuot.edu"])
def test_register_rejects_email_outside_university(client, registration, email):
    registration["email"] = email
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "field,value",
    [("email", "not-an-email"), ("password", "short"), ("first_name", "")],
)
def test_register_rejects_invalid_fields(client, registration, field, value):
    registration[field] = value
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 422


def test_register_rejects_unknown_university(client, registration):
    registration["university_id"] = "00000000-0000-0000-0000-000000000000"
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 404


def test_register_rejects_duplicate_email_ignoring_case(client, registration):
    client.post("/api/v1/auth/register", json=registration)
    registration["email"] = "ANNA@uot.edu"
    response = client.post("/api/v1/auth/register", json=registration)
    assert response.status_code == 409


def test_login_token_works_on_me(client, make_student):
    headers = make_student("anna")
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "anna@uot.edu"
    assert response.json()["role"] == "student"


def test_oauth_form_login_for_swagger(client, make_student):
    make_student("anna")
    response = client.post(
        "/api/v1/auth/token", data={"username": "anna@uot.edu", "password": PASSWORD}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_wrong_password_and_unknown_email_look_the_same(client, make_student):
    make_student("anna")
    wrong = client.post(
        "/api/v1/auth/login", json={"email": "anna@uot.edu", "password": "nope"}
    )
    unknown = client.post(
        "/api/v1/auth/login", json={"email": "who@uot.edu", "password": "nope"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_deactivated_account_is_locked_out(client, session, make_student):
    headers = make_student("anna")
    student = session.exec(select(models.Student)).one()
    student.is_active = False
    session.add(student)
    session.commit()
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    response = client.post(
        "/api/v1/auth/login", json={"email": "anna@uot.edu", "password": PASSWORD}
    )
    assert response.status_code == 401


def test_bad_and_expired_tokens_are_rejected(client, session, make_student):
    make_student("anna")
    student = session.exec(select(models.Student)).one()
    expired = create_access_token(
        student.id, "student", expires_delta=datetime.timedelta(minutes=-1)
    )
    for token in ("garbage", expired):
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401


def test_change_password(client, make_student):
    headers = make_student("anna")
    url = "/api/v1/auth/change-password"
    wrong = client.post(
        url,
        headers=headers,
        json={"current_password": "nope", "new_password": "another-password"},
    )
    assert wrong.status_code == 400
    changed = client.post(
        url,
        headers=headers,
        json={"current_password": PASSWORD, "new_password": "another-password"},
    )
    assert changed.status_code == 204
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "anna@uot.edu", "password": "another-password"},
    )
    assert login.status_code == 200
