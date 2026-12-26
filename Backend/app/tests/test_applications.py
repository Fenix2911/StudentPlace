import pytest

APPLICATIONS = "/api/v1/applications/"


def received_url(opportunity) -> str:
    return f"/api/v1/opportunities/{opportunity['id']}/applications"


@pytest.fixture(name="startup")
def startup_fixture(make_startup):
    return make_startup()


@pytest.fixture(name="student")
def student_fixture(make_student):
    return make_student()


@pytest.fixture(name="opportunity")
def opportunity_fixture(startup, post_opportunity):
    return post_opportunity(startup)


def test_application_reaches_the_startup(client, startup, student, opportunity, apply):
    application = apply(student, opportunity)
    assert application["status"] == "submitted"
    assert client.get(APPLICATIONS + "mine", headers=student).json() == [application]
    (received,) = client.get(received_url(opportunity), headers=startup).json()
    assert received == application
    assert received["student"]["email"] == "anna@uot.edu"
    assert received["cover_letter"] == "Hire me"


def test_cannot_apply_twice(client, student, opportunity, apply):
    apply(student, opportunity)
    again = client.post(received_url(opportunity), headers=student, json={})
    assert again.status_code == 409


def test_cannot_apply_to_closed_opportunity(client, startup, student, opportunity):
    client.patch(
        f"/api/v1/opportunities/{opportunity['id']}",
        headers=startup,
        json={"status": "closed"},
    )
    response = client.post(received_url(opportunity), headers=student, json={})
    assert response.status_code == 409


def test_startups_cannot_apply(client, startup, opportunity):
    response = client.post(received_url(opportunity), headers=startup, json={})
    assert response.status_code == 403


def test_startup_decides(client, startup, student, opportunity, apply):
    url = APPLICATIONS + apply(student, opportunity)["id"]
    for decision in ("reviewing", "accepted"):
        response = client.patch(url, headers=startup, json={"status": decision})
        assert response.status_code == 200
        assert client.get(url, headers=student).json()["status"] == decision
    accepted = client.get(
        received_url(opportunity), headers=startup, params={"status": "accepted"}
    )
    assert len(accepted.json()) == 1
    submitted = client.get(
        received_url(opportunity), headers=startup, params={"status": "submitted"}
    )
    assert submitted.json() == []


def test_startup_cannot_withdraw_for_the_student(
    client, startup, student, opportunity, apply
):
    url = APPLICATIONS + apply(student, opportunity)["id"]
    response = client.patch(url, headers=startup, json={"status": "withdrawn"})
    assert response.status_code == 422
    assert client.post(url + "/withdraw", headers=startup).status_code == 403


def test_student_cannot_accept_themselves(client, student, opportunity, apply):
    url = APPLICATIONS + apply(student, opportunity)["id"]
    response = client.patch(url, headers=student, json={"status": "accepted"})
    assert response.status_code == 403


def test_withdraw_and_apply_again(client, startup, student, opportunity, apply):
    first = apply(student, opportunity)
    url = APPLICATIONS + first["id"]
    withdrawn = client.post(url + "/withdraw", headers=student)
    assert withdrawn.json()["status"] == "withdrawn"
    decision = client.patch(url, headers=startup, json={"status": "accepted"})
    assert decision.status_code == 409

    second = apply(student, opportunity, cover_letter="Changed my mind")
    assert second["id"] == first["id"]
    assert second["status"] == "submitted"
    assert second["cover_letter"] == "Changed my mind"


def test_rejected_application_cannot_be_withdrawn_to_reapply(
    client, startup, student, opportunity, apply
):
    url = APPLICATIONS + apply(student, opportunity)["id"]
    client.patch(url, headers=startup, json={"status": "rejected"})
    assert client.post(url + "/withdraw", headers=student).status_code == 409


def test_outsiders_see_nothing(
    client, student, opportunity, apply, make_student, make_startup
):
    url = APPLICATIONS + apply(student, opportunity)["id"]
    other_student, other_startup = make_student("piotr"), make_startup("other")
    for headers in (other_student, other_startup):
        assert client.get(url, headers=headers).status_code == 404
    decision = client.patch(url, headers=other_startup, json={"status": "rejected"})
    assert decision.status_code == 404
    listing = client.get(received_url(opportunity), headers=other_startup)
    assert listing.status_code == 403


def test_deleting_the_student_removes_their_applications(
    client, startup, student, opportunity, apply
):
    apply(student, opportunity)
    assert client.delete("/api/v1/students/me", headers=student).status_code == 204
    assert client.get(received_url(opportunity), headers=startup).json() == []


def test_find_own_application_for_one_opportunity(
    client, startup, student, opportunity, apply, post_opportunity
):
    other = post_opportunity(startup, "Other role")
    application = apply(student, opportunity)
    url = APPLICATIONS + "mine"
    found = client.get(
        url, headers=student, params={"opportunity_id": opportunity["id"]}
    )
    assert found.json() == [application]
    none = client.get(url, headers=student, params={"opportunity_id": other["id"]})
    assert none.json() == []
