import hashlib
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from tests.conftest import TEST_TOKENS
from tutor.create_learner import create_learner
from tutor.models import Conversation, Learner


def test_tokens_are_stored_as_sha256_hashes(engine: Engine, session: Session) -> None:
    token = create_learner("New learner", engine)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

    learner = session.scalars(select(Learner).where(Learner.token_hash == token_hash)).one()

    assert len(token) == 43
    assert learner.name == "New learner"
    assert learner.token_hash == token_hash
    assert token not in learner.token_hash


def test_missing_or_unknown_token_returns_401_with_bearer_challenge(
    client: TestClient,
) -> None:
    conversation_path = f"/conversations/{uuid.uuid4()}"
    missing = client.get(conversation_path, headers={"Authorization": ""})
    unknown = client.get(
        conversation_path,
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    for response in (missing, unknown):
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


def test_conversation_access_is_limited_to_its_learner(
    client: TestClient,
    session: Session,
    learner: Learner,
    engine: Engine,
) -> None:
    conversation = Conversation(title="Private", learner_id=learner.id)
    session.add(conversation)
    session.flush()
    conversation_id = conversation.id
    other_token = create_learner("Other learner", engine)
    headers = {"Authorization": f"Bearer {other_token}"}

    assert client.get(f"/conversations/{conversation_id}", headers=headers).status_code == 404
    assert (
        client.post(
            f"/conversations/{conversation_id}/messages",
            json={"content": "Can I read this?"},
            headers=headers,
        ).status_code
        == 404
    )
    assert client.delete(f"/conversations/{conversation_id}", headers=headers).status_code == 404


def test_public_endpoints_do_not_require_authentication(client: TestClient) -> None:
    headers = {"Authorization": ""}

    assert client.get("/health", headers=headers).status_code == 200
    assert client.get("/lessons", headers=headers).status_code == 200
    assert client.get("/search", params={"q": "anything"}, headers=headers).status_code == 200
    assert (
        client.get("/search/hybrid", params={"q": "anything"}, headers=headers).status_code == 200
    )


def test_reranking_requires_a_valid_learner_token(client: TestClient) -> None:
    for value in ("", "Bearer unknown"):
        response = client.get(
            "/search/hybrid",
            params={"q": "integer division", "rerank": "true"},
            headers={"Authorization": value},
        )
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"


def test_answer_and_run_endpoints_require_authentication(client: TestClient) -> None:
    headers = {"Authorization": ""}

    assert client.post("/answers", json={"question": "why?"}, headers=headers).status_code == 401
    assert client.post("/run", json={"code": "print(1)"}, headers=headers).status_code == 401


def test_known_test_token_fixture_is_hashed(learner: Learner) -> None:
    assert learner.token_hash == hashlib.sha256(TEST_TOKENS[learner.id].encode("utf-8")).hexdigest()
