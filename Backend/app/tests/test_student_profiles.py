import pytest

ME = "/api/v1/students/me"


def update(client, headers, **fields):
    response = client.patch(ME, headers=headers, json=fields)
    assert response.status_code == 200, response.text
    return response.json()


def test_profile_round_trip(client, make_student):
    headers = make_student()
    fields = {
        "bio": "I like robots",
        "field_of_study": "Robotics",
        "graduation_year": 2028,
        "github_url": "https://github.com/anna",
        "is_discoverable": True,
        "skills": ["Python", "React"],
    }
    assert update(client, headers, **fields).items() >= fields.items()
    # Fields that are not sent stay as they were
    assert update(client, headers, bio=None).items() >= {**fields, "bio": None}.items()


def test_skills_are_shared_case_insensitively(client, make_student):
    anna, piotr = make_student("anna"), make_student("piotr")
    update(client, anna, skills=["Python", "python", " React "])
    profile = update(client, piotr, skills=["PYTHON"])
    assert profile["skills"] == ["Python"]
    assert client.get("/api/v1/skills/").json() == ["Python", "React"]
    assert client.get("/api/v1/skills/?q=RE").json() == ["React"]


def test_skills_can_be_replaced_and_cleared(client, make_student):
    headers = make_student()
    update(client, headers, skills=["Python", "React"])
    assert update(client, headers, skills=["Go"])["skills"] == ["Go"]
    assert update(client, headers, skills=[])["skills"] == []


@pytest.mark.parametrize(
    "fields",
    [
        {"skills": None},
        {"skills": [""]},
        {"skills": [str(n) for n in range(31)]},
        {"github_url": "javascript:alert(1)"},
        {"graduation_year": 12},
        {"is_discoverable": None},
    ],
)
def test_invalid_profile_is_rejected(client, make_student, fields):
    response = client.patch(ME, headers=make_student(), json=fields)
    assert response.status_code == 422


def test_filter_students_by_skill(client, make_student):
    anna, piotr = make_student("anna"), make_student("piotr")
    update(client, anna, skills=["Python"])
    update(client, piotr, skills=["React"])
    found = client.get("/api/v1/students/?skill=python", headers=anna).json()
    assert [student["first_name"] for student in found] == ["Anna"]


def test_startups_only_see_discoverable_students(
    client, university, make_student, make_startup
):
    student, startup = make_student(), make_startup()
    student_id = client.get("/api/v1/auth/me", headers=student).json()["id"]
    lists = ["/api/v1/students/", f"/api/v1/university/{university.id}/students"]
    detail = f"/api/v1/students/{student_id}"

    for url in lists:
        assert client.get(url, headers=startup).json() == []
    assert client.get(detail, headers=startup).status_code == 404

    update(client, student, is_discoverable=True)
    for url in lists:
        assert len(client.get(url, headers=startup).json()) == 1
    assert client.get(detail, headers=startup).status_code == 200


def test_account_with_skills_can_be_deleted(client, make_student):
    headers = make_student()
    update(client, headers, skills=["Python"])
    assert client.delete(ME, headers=headers).status_code == 204
