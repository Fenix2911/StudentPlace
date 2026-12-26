import datetime

import pytest

URL = "/api/v1/opportunities/"


def titles(client, headers=None, url=URL, **params):
    response = client.get(url, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return [opportunity["title"] for opportunity in response.json()]


def days_from_now(days: int) -> str:
    today = datetime.datetime.now(datetime.timezone.utc).date()
    return str(today + datetime.timedelta(days=days))


def test_post_and_read(client, make_startup, post_opportunity):
    created = post_opportunity(
        make_startup(), skills=["Python"], is_remote=True, compensation="40 PLN/h"
    )
    assert created["startup"]["name"] == "Rocketly"
    assert created["status"] == "open"
    assert created["accepts_applications"] is True
    assert created["created_at"].endswith("Z")
    assert client.get(URL + created["id"]).json() == created
    assert client.get(URL).json() == [created]


def test_only_startups_can_post(client, make_student):
    body = {"title": "x", "description": "y", "type": "project"}
    assert client.post(URL, json=body).status_code == 401
    assert client.post(URL, json=body, headers=make_student()).status_code == 403


@pytest.mark.parametrize(
    "fields", [{"type": "volunteer"}, {"title": " "}, {"deadline": "soon"}]
)
def test_invalid_opportunity_is_rejected(client, make_startup, fields):
    body = {"title": "x", "description": "y", "type": "project", **fields}
    assert client.post(URL, json=body, headers=make_startup()).status_code == 422


def test_filters(client, make_startup, post_opportunity):
    rocketly, greenly = make_startup("rocketly"), make_startup("greenly")
    first = post_opportunity(rocketly, "Backend intern", skills=["Python"])
    post_opportunity(greenly, "Designer", type="project", is_remote=True)

    assert titles(client) == ["Designer", "Backend intern"]
    assert titles(client, q="BACKEND") == ["Backend intern"]
    assert titles(client, q="greenly") == ["Designer"]
    assert titles(client, type="project") == ["Designer"]
    assert titles(client, remote=False) == ["Backend intern"]
    assert titles(client, skill="python") == ["Backend intern"]
    startup_id = first["startup"]["id"]
    assert titles(client, startup_id=startup_id) == ["Backend intern"]
    assert titles(client, limit=1, skip=1) == ["Backend intern"]


def test_closed_and_expired_leave_the_public_list(
    client, make_startup, post_opportunity
):
    headers = make_startup()
    closed = post_opportunity(headers, "Closed")
    client.patch(URL + closed["id"], headers=headers, json={"status": "closed"})
    expired = post_opportunity(headers, "Expired", deadline=days_from_now(-1))
    post_opportunity(headers, "Last day", deadline=days_from_now(0))

    assert titles(client) == ["Last day"]
    assert titles(client, headers, URL + "mine") == ["Last day", "Expired", "Closed"]
    detail = client.get(URL + expired["id"]).json()
    assert detail["accepts_applications"] is False


def test_update_keeps_omitted_fields(client, make_startup, post_opportunity):
    headers = make_startup()
    created = post_opportunity(headers, skills=["Python"], location="Warsaw")
    updated = client.patch(
        URL + created["id"], headers=headers, json={"title": "New", "location": None}
    ).json()
    assert updated == {**created, "title": "New", "location": None}
    updated = client.patch(
        URL + created["id"], headers=headers, json={"skills": ["Go"]}
    ).json()
    assert updated["skills"] == ["Go"]


def test_only_owner_can_change_it(client, make_startup, post_opportunity):
    owner, other = make_startup("owner"), make_startup("other")
    url = URL + post_opportunity(owner)["id"]
    assert client.patch(url, headers=other, json={"title": "x"}).status_code == 403
    assert client.delete(url, headers=other).status_code == 403
    assert client.delete(url, headers=owner).status_code == 204
    assert client.get(url).status_code == 404


def test_deleting_a_startup_removes_its_opportunities(
    client, make_startup, post_opportunity
):
    headers = make_startup()
    post_opportunity(headers, skills=["Python"])
    assert client.delete("/api/v1/startups/me", headers=headers).status_code == 204
    assert titles(client) == []
