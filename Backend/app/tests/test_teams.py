import pytest

URL = "/api/v1/teams/"


@pytest.fixture(name="post_team")
def post_team_fixture(client):
    def post(headers, name="Robot club", **overrides):
        response = client.post(
            URL,
            headers=headers,
            json={"name": name, "description": "We build robots", **overrides},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return post


def my_id(client, headers) -> str:
    return client.get("/api/v1/auth/me", headers=headers).json()["id"]


def member_names(team) -> list[tuple[str, str]]:
    return [(m["student"]["first_name"], m["status"]) for m in team["members"]]


@pytest.fixture(name="joined")
def joined_fixture(client, make_student, post_team):
    """A team with a second member: (owner, member, member id, team url)."""
    owner, member = make_student("anna"), make_student("piotr")
    url = URL + post_team(owner)["id"]
    member_id = my_id(client, member)
    client.post(url + "/join", headers=member)
    response = client.put(f"{url}/members/{member_id}", headers=owner)
    assert response.status_code == 200, response.text
    return owner, member, member_id, url


def test_creator_owns_the_team(client, make_student, post_team):
    headers = make_student()
    team = post_team(headers, wanted_skills=["Python"])
    assert team["owner_id"] == my_id(client, headers)
    assert team["wanted_skills"] == ["Python"]
    assert member_names(team) == [("Anna", "member")]
    assert client.get(URL + "mine", headers=headers).json() == [team]


def test_startups_have_no_access(client, make_startup):
    assert client.get(URL, headers=make_startup()).status_code == 403


def test_search(client, make_student, post_team):
    headers = make_student()
    post_team(headers, "Robot club", wanted_skills=["Python"])
    post_team(headers, "Climate app", description="Save CO2")
    full = post_team(headers, "Full house")
    client.patch(URL + full["id"], headers=headers, json={"is_recruiting": False})

    def names(**params):
        response = client.get(URL, headers=headers, params=params)
        return [team["name"] for team in response.json()]

    assert names() == ["Climate app", "Robot club"]
    assert names(q="co2") == ["Climate app"]
    assert names(skill="python") == ["Robot club"]


def test_join_request_flow(client, make_student, post_team):
    owner, asker = make_student("anna"), make_student("piotr")
    outsider = make_student("ola")
    url = URL + post_team(owner)["id"]
    asker_id = my_id(client, asker)

    for _ in range(2):  # repeating is harmless
        asked = client.post(url + "/join", headers=asker).json()
    assert member_names(asked) == [("Anna", "member"), ("Piotr", "requested")]
    # A pending request reveals no emails and is not public
    assert {m["email"] for m in asked["members"]} == {None}
    seen_by_outsider = client.get(url, headers=outsider).json()
    assert member_names(seen_by_outsider) == [("Anna", "member")]

    # Only the owner can accept
    accept = f"{url}/members/{asker_id}"
    assert client.put(accept, headers=asker).status_code == 403
    assert client.put(accept, headers=owner).status_code == 200

    team = client.get(url, headers=asker).json()
    assert member_names(team) == [("Anna", "member"), ("Piotr", "member")]
    assert team["members"][0]["email"] == "anna@uot.edu"
    hidden = client.get(url, headers=outsider).json()
    assert {m["email"] for m in hidden["members"]} == {None}


def test_owner_cannot_add_someone_who_did_not_ask(client, make_student, post_team):
    owner, other = make_student("anna"), make_student("piotr")
    url = URL + post_team(owner)["id"]
    response = client.put(f"{url}/members/{my_id(client, other)}", headers=owner)
    assert response.status_code == 404


def test_cannot_ask_to_join_when_not_recruiting(client, make_student, post_team):
    owner = make_student("anna")
    url = URL + post_team(owner)["id"]
    client.patch(url, headers=owner, json={"is_recruiting": False})
    response = client.post(url + "/join", headers=make_student("piotr"))
    assert response.status_code == 409


def test_leaving_and_removing(client, joined, make_student):
    owner, member, member_id, url = joined
    member_url = f"{url}/members/{member_id}"
    assert client.delete(member_url, headers=make_student("ola")).status_code == 403
    assert client.delete(member_url, headers=member).status_code == 204
    assert member_names(client.get(url, headers=owner).json()) == [("Anna", "member")]
    owner_url = f"{url}/members/{my_id(client, owner)}"
    assert client.delete(owner_url, headers=owner).status_code == 409


def test_handing_over_the_team(client, joined, make_student):
    owner, member, member_id, url = joined
    stranger_id = my_id(client, make_student("ola"))
    to_stranger = client.patch(url, headers=owner, json={"owner_id": stranger_id})
    assert to_stranger.status_code == 409
    handed = client.patch(url, headers=owner, json={"owner_id": member_id})
    assert handed.json()["owner_id"] == member_id
    assert client.patch(url, headers=owner, json={"name": "x"}).status_code == 403


def test_team_survives_when_its_owner_deletes_their_account(client, joined):
    owner, member, member_id, url = joined
    assert client.delete("/api/v1/students/me", headers=owner).status_code == 204
    team = client.get(url, headers=member).json()
    assert team["owner_id"] == member_id
    assert member_names(team) == [("Piotr", "member")]


def test_team_without_other_members_goes_with_its_owner(
    client, make_student, post_team
):
    owner, other = make_student("anna"), make_student("piotr")
    url = URL + post_team(owner, wanted_skills=["Python"])["id"]
    client.post(url + "/join", headers=other)
    assert client.delete("/api/v1/students/me", headers=owner).status_code == 204
    assert client.get(url, headers=other).status_code == 404


def test_only_owner_can_edit_or_delete(client, joined):
    owner, member, _, url = joined
    assert client.patch(url, headers=member, json={"name": "x"}).status_code == 403
    assert client.delete(url, headers=member).status_code == 403
    assert client.delete(url, headers=owner).status_code == 204
    assert client.get(url, headers=owner).status_code == 404
