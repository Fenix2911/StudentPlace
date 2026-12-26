import uuid


def test_directory_requires_login(client):
    assert client.get("/api/v1/students/").status_code == 401


def test_directory_hides_private_fields(client, make_student):
    headers = make_student("anna")
    response = client.get("/api/v1/students/", headers=headers)
    assert response.status_code == 200
    (student,) = response.json()
    assert student["first_name"] == "Anna"
    assert "email" not in student
    assert "hashed_password" not in student


def test_get_student(client, make_student):
    headers = make_student("anna")
    student_id = client.get("/api/v1/auth/me", headers=headers).json()["id"]
    response = client.get(f"/api/v1/students/{student_id}", headers=headers)
    assert response.status_code == 200
    missing = client.get(f"/api/v1/students/{uuid.uuid4()}", headers=headers)
    assert missing.status_code == 404


def test_update_own_profile(client, make_student):
    headers = make_student("anna")
    response = client.patch(
        "/api/v1/students/me", headers=headers, json={"last_name": "Zielinska"}
    )
    assert response.status_code == 200
    assert response.json()["last_name"] == "Zielinska"
    assert response.json()["first_name"] == "Anna"


def test_update_rejects_null_for_required_field(client, make_student):
    headers = make_student("anna")
    response = client.patch(
        "/api/v1/students/me", headers=headers, json={"last_name": None}
    )
    assert response.status_code == 422


def test_delete_own_account(client, make_student):
    headers = make_student("anna")
    assert client.delete("/api/v1/students/me", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
