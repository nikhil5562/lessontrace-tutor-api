import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tutor.models import Conversation, Learner, Message


def create_conversation(client: TestClient, **body: str) -> dict[str, object]:
    response = client.post("/conversations", json={"title": "Why does my loop stop?", **body})
    assert response.status_code == 201
    created: dict[str, object] = response.json()
    return created


def test_create_conversation_without_a_lesson(client: TestClient) -> None:
    created = create_conversation(client)

    uuid.UUID(str(created["id"]))
    assert created["title"] == "Why does my loop stop?"
    assert created["concept_id"] is None
    assert created["messages"] == []
    assert client.get(f"/conversations/{created['id']}").json() == created


@pytest.mark.usefixtures("course")
def test_create_conversation_about_a_lesson(client: TestClient) -> None:
    created = create_conversation(client, concept_id="break")

    assert created["concept_id"] == "break"


@pytest.mark.usefixtures("course")
def test_create_conversation_is_404_for_an_unknown_lesson(
    client: TestClient, session: Session
) -> None:
    response = client.post("/conversations", json={"title": "Help", "concept_id": "no_such"})

    assert response.status_code == 404
    assert response.json() == {"detail": "No lesson has that concept_id."}
    assert session.scalar(select(func.count()).select_from(Conversation)) == 0


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"title": "x" * 201}])
def test_create_conversation_rejects_an_invalid_title(
    client: TestClient, body: dict[str, str]
) -> None:
    response = client.post("/conversations", json=body)

    assert response.status_code == 422


def test_messages_are_stored_as_learner_messages_in_the_order_sent(client: TestClient) -> None:
    conversation_id = create_conversation(client)["id"]

    first = client.post(f"/conversations/{conversation_id}/messages", json={"content": "First"})
    second = client.post(f"/conversations/{conversation_id}/messages", json={"content": "Second"})

    assert first.status_code == 201
    assert first.json()["role"] == "learner"
    assert first.json()["content"] == "First"
    messages = client.get(f"/conversations/{conversation_id}").json()["messages"]
    assert messages == [first.json(), second.json()]


@pytest.mark.parametrize("content", ["", "x" * 4001])
def test_add_message_rejects_invalid_content(client: TestClient, content: str) -> None:
    conversation_id = create_conversation(client)["id"]

    response = client.post(f"/conversations/{conversation_id}/messages", json={"content": content})

    assert response.status_code == 422


def test_unknown_conversation_is_404(client: TestClient) -> None:
    unknown = uuid.uuid4()

    assert client.get(f"/conversations/{unknown}").status_code == 404
    assert client.delete(f"/conversations/{unknown}").status_code == 404
    response = client.post(f"/conversations/{unknown}/messages", json={"content": "Hello"})
    assert response.status_code == 404
    assert response.json() == {"detail": "No conversation has that id."}


def test_a_conversation_id_that_is_not_a_uuid_is_422(client: TestClient) -> None:
    assert client.get("/conversations/not-a-uuid").status_code == 422


def test_delete_removes_the_conversation_and_its_messages(
    client: TestClient, session: Session
) -> None:
    conversation_id = create_conversation(client)["id"]
    client.post(f"/conversations/{conversation_id}/messages", json={"content": "Hello"})

    response = client.delete(f"/conversations/{conversation_id}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/conversations/{conversation_id}").status_code == 404
    assert session.scalar(select(func.count()).select_from(Message)) == 0


def test_the_database_rejects_a_message_role_it_does_not_know(
    session: Session, learner: Learner
) -> None:
    conversation = Conversation(title="Roles", learner_id=learner.id)
    session.add(conversation)
    session.add(Message(conversation=conversation, role="admin", content="Hello"))

    with pytest.raises(IntegrityError, match="messages_role_check"):
        session.flush()
