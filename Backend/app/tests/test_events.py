import datetime

import pytest

URL = "/api/v1/events/"


def hours_from_now(hours: float) -> str:
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    return (now + datetime.timedelta(hours=hours)).isoformat()


@pytest.fixture(name="post_event")
def post_event_fixture(client):
    def post(headers, name="Hack night", **overrides):
        response = client.post(
            URL,
            headers=headers,
            json={
                "name": name,
                "description": "Bring a laptop",
                "start_time": hours_from_now(24),
                "end_time": hours_from_now(27),
                **overrides,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return post


def names(response):
    assert response.status_code == 200, response.text
    return [event["name"] for event in response.json()]


def test_create_and_read(client, make_startup, post_event):
    event = post_event(make_startup(), capacity=10, location="Warsaw")
    assert event["startup"]["name"] == "Rocketly"
    assert event["attendee_count"] == 0
    assert client.get(URL + event["id"]).json() == event
    assert client.get(URL).json() == [event]


def test_times_are_converted_to_utc(client, make_startup, post_event):
    event = post_event(
        make_startup(),
        start_time="2099-06-01T12:00:00+02:00",
        end_time="2099-06-01T14:00:00+02:00",
    )
    assert event["start_time"] == "2099-06-01T10:00:00Z"
    assert client.get(URL + event["id"]).json()["end_time"] == "2099-06-01T12:00:00Z"


def test_public_list_hides_past_events(client, make_startup, post_event):
    headers = make_startup()
    post_event(headers, "Later", start_time=hours_from_now(25))
    post_event(headers, "Now", start_time=hours_from_now(-1))
    past = {"start_time": hours_from_now(-3), "end_time": hours_from_now(-1)}
    post_event(headers, "Past", **past)
    assert names(client.get(URL)) == ["Now", "Later"]
    assert names(client.get(URL, params={"q": "LATER"})) == ["Later"]
    assert names(client.get(URL + "mine", headers=headers)) == ["Later", "Now", "Past"]


def test_event_must_end_after_it_starts(client, make_startup, post_event):
    headers = make_startup()
    event = post_event(headers)
    response = client.patch(
        URL + event["id"], headers=headers, json={"end_time": hours_from_now(1)}
    )
    assert response.status_code == 422
    assert client.get(URL + event["id"]).json() == event


def test_sign_up_and_cancel(client, make_student, make_startup, post_event):
    student, startup = make_student(), make_startup()
    event = post_event(startup)
    attendance = URL + event["id"] + "/attendance"

    for _ in range(2):  # repeating is harmless
        response = client.put(attendance, headers=student)
        assert response.status_code == 200
        assert response.json()["attendee_count"] == 1
    assert names(client.get(URL + "attending", headers=student)) == ["Hack night"]
    (attendee,) = client.get(URL + event["id"] + "/attendees", headers=startup).json()
    assert attendee["first_name"] == "Anna"
    assert "email" not in attendee

    for _ in range(2):
        assert client.delete(attendance, headers=student).status_code == 204
    assert client.get(URL + event["id"]).json()["attendee_count"] == 0


def test_capacity_is_enforced(client, make_student, make_startup, post_event):
    startup = make_startup()
    event = post_event(startup, capacity=1)
    url = URL + event["id"]
    first, second = make_student("anna"), make_student("piotr")
    assert client.put(url + "/attendance", headers=first).status_code == 200
    assert client.put(url + "/attendance", headers=second).status_code == 409
    # Someone already signed up is not told that the event is full
    assert client.put(url + "/attendance", headers=first).status_code == 200

    client.patch(url, headers=startup, json={"capacity": 2})
    assert client.put(url + "/attendance", headers=second).status_code == 200
    shrink = client.patch(url, headers=startup, json={"capacity": 1})
    assert shrink.status_code == 409


def test_cannot_sign_up_for_past_event(client, make_student, make_startup, post_event):
    past = {"start_time": hours_from_now(-3), "end_time": hours_from_now(-1)}
    event = post_event(make_startup(), **past)
    response = client.put(URL + event["id"] + "/attendance", headers=make_student())
    assert response.status_code == 409


def test_permissions(client, make_student, make_startup, post_event):
    owner, other, student = make_startup("owner"), make_startup("other"), make_student()
    url = URL + post_event(owner)["id"]
    for headers in (other, student):
        assert client.patch(url, headers=headers, json={}).status_code == 403
        assert client.delete(url, headers=headers).status_code == 403
        assert client.get(url + "/attendees", headers=headers).status_code == 403
    assert client.put(url + "/attendance", headers=other).status_code == 403


def test_event_with_attendees_can_be_deleted(
    client, make_student, make_startup, post_event
):
    student, startup = make_student(), make_startup()
    url = URL + post_event(startup)["id"]
    client.put(url + "/attendance", headers=student)
    assert client.delete(url, headers=startup).status_code == 204
    assert client.get(URL + "attending", headers=student).json() == []
    assert client.delete("/api/v1/students/me", headers=student).status_code == 204


def test_check_attendance_of_one_event(client, make_student, make_startup, post_event):
    student, startup = make_student(), make_startup()
    going, not_going = post_event(startup, "Going"), post_event(startup, "Not going")
    client.put(URL + going["id"] + "/attendance", headers=student)

    def attending(event):
        params = {"event_id": event["id"]}
        return names(client.get(URL + "attending", headers=student, params=params))

    assert attending(going) == ["Going"]
    assert attending(not_going) == []
