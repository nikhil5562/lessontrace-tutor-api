import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from tests.conftest import FakeGenerator, FakeSandbox
from tutor.budget import BudgetExceeded, reserve, settle
from tutor.config import Settings
from tutor.create_learner import create_learner
from tutor.models import Learner, UsageRecord


def _set_budget_settings(
    monkeypatch: pytest.MonkeyPatch,
    *,
    rate_limit_per_minute: int = 10,
    daily_token_budget: int = 60_000,
) -> None:
    settings = Settings(
        rate_limit_per_minute=rate_limit_per_minute,
        daily_token_budget=daily_token_budget,
    )
    monkeypatch.setattr("tutor.budget.get_settings", lambda: settings)


def test_eleventh_run_request_is_rate_limited_with_retry_after(
    client: TestClient,
    sandbox: FakeSandbox,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_budget_settings(monkeypatch, rate_limit_per_minute=10)

    responses = [client.post("/run", json={"code": "print(1)"}) for _ in range(11)]

    assert [response.status_code for response in responses] == [200] * 10 + [429]
    assert int(responses[-1].headers["retry-after"]) >= 1
    assert len(sandbox.calls) == 10


def test_reranking_uses_the_shared_rate_limit_but_not_the_token_budget(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, session: Session, learner: Learner
) -> None:
    _set_budget_settings(monkeypatch, rate_limit_per_minute=1)
    params = {"q": "division", "rerank": "true"}
    assert client.get("/search/hybrid", params=params).status_code == 200
    record = session.scalars(select(UsageRecord).where(UsageRecord.learner_id == learner.id)).one()
    assert (record.kind, record.reserved_tokens) == ("rerank", 0)
    blocked = client.get("/search/hybrid", params=params)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1
    assert client.post("/run", json={"code": "print(1)"}).status_code == 429
    assert client.get("/search/hybrid", params={"q": "division"}).status_code == 200


def test_answer_budget_exhaustion_returns_429_before_generation(
    client: TestClient,
    generator: FakeGenerator,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=1)

    response = client.post("/answers", json={"question": "What does // do?"})

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1
    assert generator.calls == []


def test_settled_usage_replaces_the_reservation(
    engine: Engine, learner: Learner, monkeypatch: pytest.MonkeyPatch, session: Session
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=100)

    usage_id = reserve(engine, learner.id, "answer", 80)
    settle(engine, usage_id, input_tokens=10, output_tokens=20)
    second_usage_id = reserve(engine, learner.id, "answer", 70)

    settled = session.get(UsageRecord, usage_id)
    second = session.get(UsageRecord, second_usage_id)
    assert settled is not None
    assert (settled.input_tokens, settled.output_tokens) == (10, 20)
    assert second is not None
    assert second.input_tokens is None
    assert second.output_tokens is None


def test_unsettled_reservation_still_counts(
    engine: Engine, learner: Learner, monkeypatch: pytest.MonkeyPatch, session: Session
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=100)
    usage_id = reserve(engine, learner.id, "answer", 80)

    with pytest.raises(BudgetExceeded) as error:
        reserve(engine, learner.id, "answer", 30)

    reservation = session.get(UsageRecord, usage_id)
    assert error.value.retry_after_s >= 1
    assert reservation is not None
    assert reservation.reserved_tokens == 80
    assert reservation.input_tokens is None


def test_budget_is_isolated_between_learners(
    engine: Engine, learner: Learner, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=100)
    other_token = create_learner("Other learner", engine)
    other_hash = hashlib.sha256(other_token.encode("utf-8")).hexdigest()
    with Session(engine) as other_session:
        other_id = other_session.scalar(select(Learner.id).where(Learner.token_hash == other_hash))
    assert other_id is not None

    reserve(engine, learner.id, "answer", 80)

    assert reserve(engine, other_id, "answer", 80) > 0


def test_yesterdays_usage_does_not_count_toward_todays_budget(
    engine: Engine, learner: Learner, monkeypatch: pytest.MonkeyPatch
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=10)
    with Session(engine) as session, session.begin():
        session.add(
            UsageRecord(
                learner_id=learner.id,
                kind="answer",
                reserved_tokens=100,
                created_at=datetime.now(UTC) - timedelta(days=1),
            )
        )

    assert reserve(engine, learner.id, "answer", 10) > 0


def test_zero_token_run_is_still_recorded_without_budget_reservation(
    engine: Engine, learner: Learner, monkeypatch: pytest.MonkeyPatch, session: Session
) -> None:
    _set_budget_settings(monkeypatch, daily_token_budget=0)

    usage_id = reserve(engine, learner.id, "run", 0)

    record = session.get(UsageRecord, usage_id)
    assert record is not None
    assert record.kind == "run"
    assert record.reserved_tokens == 0
