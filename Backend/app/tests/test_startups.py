import pytest

from app.tests.conftest import ADMIN_HEADERS, PASSWORD


def names(response):
    assert response.status_code == 200, response.text
    return [startup["name"] for startup in response.json()]


def test_startup_can_register_and_log_in(client, make_startup):
    headers = make_startup("rocketly", industry="Space")
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["role"] == "startup"
    assert me["industry"] == "Space"
    assert me["is_verified"] is False


def test_startup_cannot_verify_itself(client, make_startup):
    headers = make_startup("rocketly", is_verified=True)
    client.patch("/api/v1/startups/me", headers=headers, json={"is_verified": True})
    me = client.get("/api/v1/auth/me", headers=headers).json()
    assert me["is_verified"] is False
    url = f"/api/v1/startups/{me['id']}/verification"
    assert client.put(url, headers=headers, json={"is_verified": True}).status_code == (
        403
    )


def test_admin_verifies_startup(client, make_startup):
    headers = make_startup("rocketly")
    startup_id = client.get("/api/v1/auth/me", headers=headers).json()["id"]
    url = f"/api/v1/startups/{startup_id}/verification"
    response = client.put(url, headers=ADMIN_HEADERS, json={"is_verified": True})
    assert response.status_code == 200
    assert names(client.get("/api/v1/startups/?verified=true")) == ["Rocketly"]
    assert names(client.get("/api/v1/startups/?verified=false")) == []


def test_email_is_unique_across_students_and_startups(client, make_student):
    make_student("anna")
    response = client.post(
        "/api/v1/auth/register/startup",
        json={"name": "Copycat", "email": "anna@uot.edu", "password": PASSWORD},
    )
    assert response.status_code == 409


def test_duplicate_name_conflicts(client, make_startup):
    make_startup("rocketly")
    other = make_startup("other")
    response = client.patch(
        "/api/v1/startups/me", headers=other, json={"name": "Rocketly"}
    )
    assert response.status_code == 409


def test_search_and_filter(client, make_startup):
    make_startup("rocketly", industry="Space", tagline="Cheap launches")
    make_startup("greenly", industry="Climate", description="100% clean")
    url = "/api/v1/startups/"
    assert names(client.get(url)) == ["Greenly", "Rocketly"]
    assert names(client.get(url, params={"q": "LAUNCH"})) == ["Rocketly"]
    assert names(client.get(url, params={"industry": "climate"})) == ["Greenly"]
    # "%" is searched for literally, not treated as a wildcard
    assert names(client.get(url, params={"q": "%"})) == ["Greenly"]


def test_public_profile_hides_private_fields(client, make_startup):
    make_startup("rocketly")
    (startup,) = client.get("/api/v1/startups/").json()
    profile = client.get(f"/api/v1/startups/{startup['id']}").json()
    assert profile == startup
    assert "email" not in profile
    assert "hashed_password" not in profile


def test_update_can_clear_optional_but_not_required_fields(client, make_startup):
    headers = make_startup("rocketly", tagline="Hi")
    url = "/api/v1/startups/me"
    cleared = client.patch(url, headers=headers, json={"tagline": None})
    assert cleared.json()["tagline"] is None
    assert client.patch(url, headers=headers, json={"name": None}).status_code == 422


@pytest.mark.parametrize("website", ["javascript:alert(1)", "not a url"])
def test_website_must_be_a_web_address(client, make_startup, website):
    headers = make_startup("rocketly")
    response = client.patch(
        "/api/v1/startups/me", headers=headers, json={"website": website}
    )
    assert response.status_code == 422


def test_roles_cannot_use_each_others_endpoints(client, make_student, make_startup):
    student, startup = make_student(), make_startup()
    body = {"location": "Warsaw"}
    assert (
        client.patch("/api/v1/startups/me", headers=student, json=body).status_code
        == 403
    )
    assert (
        client.patch("/api/v1/students/me", headers=startup, json={}).status_code == 403
    )


def test_delete_startup(client, make_startup):
    headers = make_startup()
    assert client.delete("/api/v1/startups/me", headers=headers).status_code == 204
    assert names(client.get("/api/v1/startups/")) == []
