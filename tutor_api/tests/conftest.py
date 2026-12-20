import hashlib
import os
import secrets
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import Any, cast

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://tutor:tutor@localhost:5432/tutor_test"
)
# Set before any tutor module reads its settings, so tests can never touch the real database.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SANDBOX_WARMUP"] = "false"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from langchain_core.callbacks import BaseCallbackHandler, CallbackManagerForLLMRun  # noqa: E402
from langchain_core.language_models import BaseChatModel  # noqa: E402
from langchain_core.messages import AIMessage, BaseMessage  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatResult  # noqa: E402
from langchain_core.runnables import Runnable, RunnableConfig  # noqa: E402
from langchain_core.tools import BaseTool  # noqa: E402
from pydantic import PrivateAttr  # noqa: E402
from sqlalchemy import Engine, create_engine, make_url, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from tutor.agent import get_chat_model  # noqa: E402
from tutor.answers import AnswerDraft, get_generator  # noqa: E402
from tutor.config import get_settings  # noqa: E402
from tutor.course_loader import LessonRecord, read_course, upsert_lessons  # noqa: E402
from tutor.db import get_engine, get_session, get_session_factory  # noqa: E402
from tutor.embeddings import get_embedder  # noqa: E402
from tutor.hybrid import get_reranker, tokenize  # noqa: E402
from tutor.main import app  # noqa: E402
from tutor.models import EMBEDDING_DIMENSIONS, Learner  # noqa: E402
from tutor.sandbox import RunResult, get_sandbox  # noqa: E402

TEST_TOKENS: dict[int, str] = {}


class FakeEmbedder:
    """Stands in for the real model: instant, offline, and it records what it was asked to embed.

    Each text gets a vector that depends only on the text, so equal texts get equal vectors.
    """

    def __init__(self, model_name: str = "fake-model") -> None:
        self.model_name = model_name
        self.embedded: list[str] = []

    def _vector(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [digest[i % len(digest)] / 255 for i in range(EMBEDDING_DIMENSIONS)]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        self.embedded.extend(texts)
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeReranker:
    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        self.calls.append((query, list(passages)))
        query_tokens = tokenize(query)
        scores = []
        for passage in passages:
            passage_tokens = set(tokenize(passage))
            scores.append(float(sum(token in passage_tokens for token in query_tokens)))
        return scores


class FakeGenerator:
    def __init__(self) -> None:
        self.result: AnswerDraft | Exception = AnswerDraft(
            answer="A supported answer [1].",
            citation_ids=[1],
            insufficient_context=False,
        )
        self.calls: list[tuple[str, str]] = []
        self.configs: list[RunnableConfig | None] = []

    def generate(
        self, question: str, context: str, config: RunnableConfig | None = None
    ) -> AnswerDraft:
        self.calls.append((question, context))
        self.configs.append(config)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


class FakeTraceClient:
    def __init__(self) -> None:
        self.observations: list[tuple[str, str]] = []
        self.propagated: list[tuple[str, str | None, list[str]]] = []

    @contextmanager
    def start_as_current_observation(self, *, as_type: str, name: str) -> Iterator[None]:
        self.observations.append((as_type, name))
        yield

    @contextmanager
    def propagate_attributes(
        self, *, user_id: str, session_id: str | None, tags: list[str]
    ) -> Iterator[None]:
        self.propagated.append((user_id, session_id, tags))
        yield

    def get_current_trace_id(self) -> str:
        return "t-1"

    def flush(self) -> None:
        pass

    def shutdown(self) -> None:
        pass


class FakeTraceCallback(BaseCallbackHandler):
    pass


class FakeSandbox:
    def __init__(self) -> None:
        self.result = RunResult(0, "45\n", "", None, False)
        self.error: Exception | None = None
        self.calls: list[str] = []

    def run(self, code: str) -> RunResult:
        self.calls.append(code)
        if self.error is not None:
            raise self.error
        return self.result


class ScriptedChatModel(BaseChatModel):
    _responses: list[AIMessage | Exception] = PrivateAttr(default_factory=list)
    _received_messages: list[list[BaseMessage]] = PrivateAttr(default_factory=list)
    _bound_states: list[bool] = PrivateAttr(default_factory=list)
    _bound_for_next_invoke: bool = PrivateAttr(default=False)

    def __init__(self, responses: Sequence[AIMessage | Exception] = ()) -> None:
        super().__init__()
        self._responses = list(responses)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    @property
    def received_messages(self) -> list[list[BaseMessage]]:
        return self._received_messages

    @property
    def bound_states(self) -> list[bool]:
        return self._bound_states

    def queue(self, *messages: AIMessage | Exception) -> None:
        self._responses.extend(messages)

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type[Any] | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        self._bound_for_next_invoke = True
        return cast(Runnable[Any, AIMessage], self)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        self._received_messages.append(list(messages))
        self._bound_states.append(self._bound_for_next_invoke)
        self._bound_for_next_invoke = False
        if not self._responses:
            raise AssertionError("No scripted chat response remains.")
        message = self._responses.pop(0)
        if isinstance(message, Exception):
            raise message
        if message.usage_metadata is None:
            message = message.model_copy(
                update={
                    "usage_metadata": {
                        "input_tokens": 11,
                        "output_tokens": 7,
                        "total_tokens": 18,
                    }
                }
            )
        if "model_name" not in message.response_metadata:
            message = message.model_copy(
                update={
                    "response_metadata": {
                        **message.response_metadata,
                        "model_name": "scripted",
                    }
                }
            )
        return ChatResult(generations=[ChatGeneration(message=message)])


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """A freshly created test database with every migration applied."""
    url = make_url(TEST_DATABASE_URL)
    if not (url.database or "").endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL must name a database ending in _test.")

    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()

    command.upgrade(Config("alembic.ini"), "head")
    yield get_engine()
    get_engine().dispose()


@pytest.fixture
def learner(engine: Engine) -> Learner:
    token = secrets.token_urlsafe(32)
    with Session(engine, expire_on_commit=False) as session, session.begin():
        record = Learner(
            name="Test learner",
            token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        )
        session.add(record)
        session.flush()
        session.refresh(record)
        TEST_TOKENS[record.id] = token
    return record


@pytest.fixture
def auth_headers(learner: Learner) -> dict[str, str]:
    return {"Authorization": f"Bearer {TEST_TOKENS[learner.id]}"}


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose work is rolled back after the test, so tests cannot affect each other."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def event_log() -> list[str]:
    return []


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def reranker() -> FakeReranker:
    return FakeReranker()


@pytest.fixture
def generator() -> FakeGenerator:
    return FakeGenerator()


@pytest.fixture
def trace_client() -> FakeTraceClient:
    return FakeTraceClient()


@pytest.fixture
def trace_callback() -> FakeTraceCallback:
    return FakeTraceCallback()


@pytest.fixture
def sandbox() -> FakeSandbox:
    return FakeSandbox()


@pytest.fixture
def scripted_model() -> ScriptedChatModel:
    return ScriptedChatModel()


@pytest.fixture
def client(
    session: Session,
    embedder: FakeEmbedder,
    reranker: FakeReranker,
    generator: FakeGenerator,
    sandbox: FakeSandbox,
    scripted_model: ScriptedChatModel,
    auth_headers: dict[str, str],
    event_log: list[str],
) -> Iterator[TestClient]:
    def use_test_session() -> Iterator[Session]:
        yield session
        session.commit()

    app.dependency_overrides[get_session] = use_test_session

    # Endpoints and agent tools that use the session factory must see the same
    # uncommitted test data, so the factory yields the shared rollback session
    # without closing it. Logical open/close events are still recorded, so a
    # test can assert no session is open while the model runs.
    @contextmanager
    def recording_session() -> Iterator[Session]:
        event_log.append("open")
        try:
            yield session
        finally:
            event_log.append("close")

    app.dependency_overrides[get_session_factory] = lambda: recording_session
    app.dependency_overrides[get_embedder] = lambda: embedder
    app.dependency_overrides[get_reranker] = lambda: reranker
    app.dependency_overrides[get_generator] = lambda: generator
    app.dependency_overrides[get_chat_model] = lambda: scripted_model
    app.dependency_overrides[get_sandbox] = lambda: sandbox
    with TestClient(app, headers=auth_headers) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def course_records() -> list[LessonRecord]:
    settings = get_settings()
    return read_course(settings.course_content_dir, settings.course_catalog_file)


@pytest.fixture
def course(session: Session, course_records: list[LessonRecord]) -> list[LessonRecord]:
    """The real 24-lesson course, loaded into the test database."""
    upsert_lessons(session, course_records)
    session.commit()
    return course_records
