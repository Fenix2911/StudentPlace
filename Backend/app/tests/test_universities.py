from app.tests.conftest import ADMIN_HEADERS

PAYLOAD = {"name": "Example University", "code": "EXU", "domain": "EXU.edu"}


def test_anyone_can_list_universities(client, university):
    response = client.get("/api/v1/university/")
    assert response.status_code == 200
    assert [u["name"] for u in response.json()] == [university.name]


def test_only_admin_can_create(client):
    assert client.post("/api/v1/university/", json=PAYLOAD).status_code == 403
    wrong = client.post(
        "/api/v1/university/", json=PAYLOAD, headers={"X-Admin-Key": "wrong"}
    )
    assert wrong.status_code == 403
    created = client.post("/api/v1/university/", json=PAYLOAD, headers=ADMIN_HEADERS)
    assert created.status_code == 201
    assert created.json()["domain"] == "exu.edu"


def test_duplicate_university_conflicts(client):
    client.post("/api/v1/university/", json=PAYLOAD, headers=ADMIN_HEADERS)
    again = client.post("/api/v1/university/", json=PAYLOAD, headers=ADMIN_HEADERS)
    assert again.status_code == 409


def test_partial_update_keeps_other_fields(client, university):
    response = client.put(
        f"/api/v1/university/{university.id}",
        json={"name": "Renamed University"},
        headers=ADMIN_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed University"
    assert response.json()["domain"] == "uot.edu"


def test_university_students_hide_private_fields(client, university, make_student):
    headers = make_student("anna")
    url = f"/api/v1/university/{university.id}/students"
    assert client.get(url).status_code == 401
    (student,) = client.get(url, headers=headers).json()
    assert "hashed_password" not in student
    assert "email" not in student
