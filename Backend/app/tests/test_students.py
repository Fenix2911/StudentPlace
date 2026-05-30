from fastapi.testclient import TestClient
from app.main import app
from app import models

client = TestClient(app)


def test_get_all_students():
    response = client.get("/api/v1/students")
    data = response.json()
    assert response.status_code == 200
    assert len(data) > 0


def test_get_student_details(student: models.Student):
    response = client.get(f"/api/v1/students/{student.id}")
    data = response.json()
    assert response.status_code == 200
    assert data["first_name"] == student.first_name
    assert data["last_name"] == student.last_name
    assert data["email"] == student.email
