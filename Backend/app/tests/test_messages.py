import pytest

CONVERSATIONS = "/api/v1/conversations"


@pytest.fixture(name="chat")
def chat_fixture(make_student, make_startup, post_opportunity, apply):
    """An application with nothing said yet: (student, startup, messages url)."""
    student, startup = make_student(), make_startup()
    application = apply(student, post_opportunity(startup))
    return student, startup, f"/api/v1/applications/{application['id']}/messages"


@pytest.fixture(name="send")
def send_fixture(client):
    def send(url, headers, body):
        response = client.post(url, headers=headers, json={"body": body})
        assert response.status_code == 201, response.text
        return response.json()

    return send


def test_both_sides_can_talk(client, chat, send):
    student, startup, url = chat
    send(url, startup, "Free on Monday?")
    send(url, student, "Yes!")
    messages = client.get(url, headers=student).json()
    assert [(m["sender"], m["body"]) for m in messages] == [
        ("startup", "Free on Monday?"),
        ("student", "Yes!"),
    ]
    assert client.get(url, headers=startup).json() == messages


def test_unread_counts(client, chat, send):
    student, startup, url = chat
    assert client.get(CONVERSATIONS, headers=student).json() == []
    send(url, startup, "One")
    send(url, startup, "Two")

    (theirs,) = client.get(CONVERSATIONS, headers=student).json()
    assert theirs["unread_count"] == 2
    assert theirs["last_message"]["body"] == "Two"
    (own,) = client.get(CONVERSATIONS, headers=startup).json()
    assert own["unread_count"] == 0

    # The sender opening the chat does not mark their own messages as read
    client.post(url + "/read", headers=startup)
    assert client.get(CONVERSATIONS, headers=student).json()[0]["unread_count"] == 2
    assert client.post(url + "/read", headers=student).status_code == 204
    assert client.get(CONVERSATIONS, headers=student).json()[0]["unread_count"] == 0
    assert all(m["read_at"] for m in client.get(url, headers=startup).json())


def test_conversations_are_ordered_by_activity(
    client, make_student, make_startup, post_opportunity, apply, send
):
    startup = make_startup()
    opportunity = post_opportunity(startup)
    urls = [
        f"/api/v1/applications/{apply(make_student(name), opportunity)['id']}/messages"
        for name in ("anna", "piotr")
    ]
    send(urls[0], startup, "Hi Anna")
    send(urls[1], startup, "Hi Piotr")
    send(urls[0], startup, "Anna again")
    chats = client.get(CONVERSATIONS, headers=startup).json()
    names = [chat["application"]["student"]["first_name"] for chat in chats]
    assert names == ["Anna", "Piotr"]


def test_older_messages_can_be_paged(client, chat, send):
    student, _, url = chat
    for number in range(5):
        send(url, student, str(number))
    latest = client.get(url, headers=student, params={"limit": 2}).json()
    assert [m["body"] for m in latest] == ["3", "4"]
    older = client.get(
        url, headers=student, params={"limit": 2, "before": latest[0]["created_at"]}
    ).json()
    assert [m["body"] for m in older] == ["1", "2"]


def test_outsiders_are_kept_out(client, chat, make_student, make_startup):
    _, _, url = chat
    for headers in (make_student("piotr"), make_startup("other")):
        assert client.get(url, headers=headers).status_code == 404
        sent = client.post(url, headers=headers, json={"body": "Hi"})
        assert sent.status_code == 404
        assert client.post(url + "/read", headers=headers).status_code == 404


def test_withdrawing_closes_the_chat(client, chat, send):
    student, startup, url = chat
    send(url, student, "Bye")
    client.post(url.replace("/messages", "/withdraw"), headers=student)
    response = client.post(url, headers=startup, json={"body": "Wait"})
    assert response.status_code == 409
    assert len(client.get(url, headers=startup).json()) == 1


def test_blank_message_is_rejected(client, chat):
    student, _, url = chat
    response = client.post(url, headers=student, json={"body": "   "})
    assert response.status_code == 422
