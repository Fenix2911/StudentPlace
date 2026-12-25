from app.seed import PASSWORD, seed


def test_seed_gives_a_working_demo(client, session):
    assert seed(session) is True
    assert seed(session) is False

    login = client.post(
        "/api/v1/auth/login", json={"email": "anna@demo.edu", "password": PASSWORD}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    for path in (
        "opportunities/",
        "events/",
        "teams/",
        "conversations",
        "applications/mine",
        "students/me/recommendations",
    ):
        response = client.get(f"/api/v1/{path}", headers=headers)
        assert response.status_code == 200, response.text
        assert response.json(), f"{path} is empty"
