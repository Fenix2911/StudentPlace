import pytest

RECOMMENDATIONS = "/api/v1/students/me/recommendations"


@pytest.fixture(name="skilled")
def skilled_fixture(client, make_student):
    def make(name, *skills, is_discoverable=True):
        headers = make_student(name)
        response = client.patch(
            "/api/v1/students/me",
            headers=headers,
            json={"skills": skills, "is_discoverable": is_discoverable},
        )
        assert response.status_code == 200, response.text
        return headers

    return make


def test_recommendations_are_ranked_by_coverage(
    client, skilled, make_startup, post_opportunity
):
    student, startup = skilled("anna", "Python", "SQL"), make_startup()
    post_opportunity(startup, "Half", skills=["Python", "Go"])
    post_opportunity(startup, "None", skills=["Go"])
    post_opportunity(startup, "Full", skills=["SQL", "python"])
    post_opportunity(startup, "No skills listed")

    found = client.get(RECOMMENDATIONS, headers=student).json()
    assert [(m["opportunity"]["title"], m["matched_skills"]) for m in found] == [
        ("Full", ["Python", "SQL"]),
        ("Half", ["Python"]),
    ]


def test_recommendations_skip_closed_and_applied(
    client, skilled, make_startup, post_opportunity, apply
):
    student, startup = skilled("anna", "Python"), make_startup()
    closed = post_opportunity(startup, "Closed", skills=["Python"])
    client.patch(
        f"/api/v1/opportunities/{closed['id']}",
        headers=startup,
        json={"status": "closed"},
    )
    apply(student, post_opportunity(startup, "Applied", skills=["Python"]))
    assert client.get(RECOMMENDATIONS, headers=student).json() == []


def test_matches_rank_discoverable_students_who_have_not_applied(
    client, skilled, make_startup, post_opportunity, apply
):
    startup = make_startup()
    opportunity = post_opportunity(startup, skills=["Python", "SQL"])
    skilled("one", "Python")
    skilled("both", "Python", "SQL", "Go")
    skilled("none", "Go")
    skilled("hidden", "Python", "SQL", is_discoverable=False)
    apply(skilled("applied", "Python"), opportunity)

    url = f"/api/v1/opportunities/{opportunity['id']}/matches"
    found = client.get(url, headers=startup).json()
    assert [(m["student"]["first_name"], m["matched_skills"]) for m in found] == [
        ("Both", ["Python", "SQL"]),
        ("One", ["Python"]),
    ]
    assert "email" not in found[0]["student"]


def test_matches_are_private_to_the_owner(
    client, make_student, make_startup, post_opportunity
):
    opportunity = post_opportunity(make_startup("owner"), skills=["Python"])
    url = f"/api/v1/opportunities/{opportunity['id']}/matches"
    assert client.get(url, headers=make_startup("other")).status_code == 403
    assert client.get(url, headers=make_student()).status_code == 403
