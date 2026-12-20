from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tutor import main
from tutor.config import Settings
from tutor.db import get_session
from tutor.main import app
from tutor.sandbox import RunResult, sandbox_ready


def test_health_is_live_without_a_database_query(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_is_ok_when_the_database_answers(client: TestClient) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_ready_waits_for_sandbox_warmup(client: TestClient) -> None:
    sandbox_ready.clear()

    starting = client.get("/ready")

    assert starting.status_code == 503
    assert starting.json() == {"status": "starting"}

    sandbox_ready.set()
    ready = client.get("/ready")

    assert ready.status_code == 200
    assert ready.json() == {"status": "ok", "database": "ok"}


def test_failed_sandbox_warmup_still_sets_ready_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailedSandbox:
        def __init__(self, _wasi_python_dir: Path, _timeout_s: float) -> None:
            pass

        def run(self, _code: str) -> RunResult:
            raise RuntimeError("warm-up failed")

    monkeypatch.setattr(main, "get_settings", lambda: Settings(sandbox_warmup=True))
    monkeypatch.setattr(main, "WasiSandbox", FailedSandbox)
    sandbox_ready.clear()

    with TestClient(app):
        assert sandbox_ready.wait(timeout=2)

    assert sandbox_ready.is_set()


def test_ready_is_503_when_the_database_is_unreachable(client: TestClient) -> None:
    unreachable = create_engine("postgresql+psycopg://tutor:tutor@localhost:1/tutor")

    def use_unreachable_database() -> Iterator[Session]:
        with Session(unreachable) as session:
            yield session

    app.dependency_overrides[get_session] = use_unreachable_database

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "The database is not reachable."}
