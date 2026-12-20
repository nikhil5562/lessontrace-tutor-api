import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.exceptions import OutputParserException
from langchain_core.runnables import RunnableConfig
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.conftest import (
    FakeEmbedder,
    FakeGenerator,
    FakeReranker,
    FakeTraceCallback,
    FakeTraceClient,
)
from tutor.answers import (
    ABSTENTION,
    AnswerDraft,
    InvalidAnswer,
    generate_answer,
    get_generator,
    make_meta_chat_model,
)
from tutor.config import Settings
from tutor.course_loader import LessonRecord
from tutor.hybrid import HybridHit
from tutor.main import app
from tutor.models import Learner, Lesson, LessonChunk, UsageRecord
from tutor.tracing import trace_request, tracing_callbacks


def _hits(count: int = 2) -> list[HybridHit]:
    return [
        HybridHit(
            chunk_id=index,
            concept_id=f"concept-{index}",
            lesson_title=f"Lesson {index}",
            unit_id="unit",
            heading=f"Heading {index}",
            content=f"Chunk text {index}",
            score=1.0 / index,
        )
        for index in range(1, count + 1)
    ]


def test_generate_answer_without_hits_abstains_without_calling_generator(
    generator: FakeGenerator,
) -> None:
    assert generate_answer(generator, "question", []) == (ABSTENTION, [], True)
    assert generator.calls == []


def test_generate_answer_forwards_runnable_config(generator: FakeGenerator) -> None:
    config: RunnableConfig = {"callbacks": []}

    generate_answer(generator, "question", _hits(), config=config)

    assert generator.configs == [config]


def test_meta_chat_model_uses_configured_completion_limit() -> None:
    settings = Settings(meta_api_key=SecretStr("test-key"), meta_max_completion_tokens=2345)

    model = make_meta_chat_model(settings)

    assert model.max_tokens == 2345


def test_insufficient_context_returns_abstention_and_no_citations(
    generator: FakeGenerator,
) -> None:
    generator.result = AnswerDraft(
        answer="Unsupported response.",
        citation_ids=[],
        insufficient_context=True,
    )

    assert generate_answer(generator, "question", _hits()) == (ABSTENTION, [], True)


def test_valid_answer_returns_sorted_citation_ids(generator: FakeGenerator) -> None:
    generator.result = AnswerDraft(
        answer="x [1] y [2]",
        citation_ids=[2, 1],
        insufficient_context=False,
    )

    assert generate_answer(generator, "question", _hits()) == ("x [1] y [2]", [1, 2], False)


@pytest.mark.parametrize(
    "answer",
    [
        "`items[0]` returns the first item [1].",
        "Example:\n```python\nprint(x[2])\n```\nThe lesson explains this [1].",
    ],
)
def test_code_brackets_are_not_inline_citations(generator: FakeGenerator, answer: str) -> None:
    generator.result = AnswerDraft(
        answer=answer,
        citation_ids=[1],
        insufficient_context=False,
    )

    assert generate_answer(generator, "question", _hits()) == (answer, [1], False)


@pytest.mark.parametrize(
    ("answer", "citation_ids", "hit_count"),
    [
        ("x [1]", [2], 5),
        ("x [6]", [6], 5),
        ("no citations", [], 5),
        ("[2] inside prose", [1], 5),
        ("`[1]`", [1], 5),
    ],
)
def test_invalid_inline_citations_raise(
    generator: FakeGenerator,
    answer: str,
    citation_ids: list[int],
    hit_count: int,
) -> None:
    generator.result = AnswerDraft(
        answer=answer,
        citation_ids=citation_ids,
        insufficient_context=False,
    )

    with pytest.raises(InvalidAnswer):
        generate_answer(generator, "question", _hits(hit_count))


def test_generator_context_is_json_with_one_based_ids_and_chunk_text(
    generator: FakeGenerator,
) -> None:
    generator.result = AnswerDraft(
        answer="x [1]",
        citation_ids=[1],
        insufficient_context=False,
    )

    generate_answer(generator, "question", _hits())

    question, context = generator.calls[0]
    excerpts = json.loads(context)
    assert question == "question"
    assert [excerpt["id"] for excerpt in excerpts] == [1, 2]
    assert [excerpt["text"] for excerpt in excerpts] == ["Chunk text 1", "Chunk text 2"]


def _add_chunk(
    session: Session, embedder: FakeEmbedder, concept_id: str, content: str
) -> LessonChunk:
    lesson = session.scalars(select(Lesson).where(Lesson.concept_id == concept_id)).one()
    chunk = LessonChunk(
        lesson=lesson,
        position=0,
        heading="A heading",
        content=content,
        embedded_text_sha256="unused",
        embedding_model=embedder.model_name,
        embedding=embedder.embed_query(content),
    )
    session.add(chunk)
    session.flush()
    return chunk


def test_database_session_is_closed_before_generation(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    generator: FakeGenerator,
    event_log: list[str],
) -> None:
    _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")
    original_generate = generator.generate

    def logged_generate(
        question: str, context: str, config: RunnableConfig | None = None
    ) -> AnswerDraft:
        event_log.append("generate")
        return original_generate(question, context, config=config)

    generator.generate = logged_generate  # type: ignore[method-assign]

    response = client.post("/answers", json={"question": "division"})

    assert response.status_code == 200
    checked_out = 0
    generation_events = 0
    for event in event_log:
        if event == "open":
            checked_out += 1
        elif event == "close":
            checked_out -= 1
        elif event == "generate":
            generation_events += 1
            assert checked_out == 0, "a database session was open during generation"
    assert generation_events == 1


def test_answer_endpoint_resolves_citations_from_hits(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    generator: FakeGenerator,
    reranker: FakeReranker,
) -> None:
    arithmetic = _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")
    variables = _add_chunk(session, embedder, "variables", "other lesson excerpt")
    generator.result = AnswerDraft(
        answer="Division uses these lesson excerpts [1] [2].",
        citation_ids=[2, 1],
        insufficient_context=False,
    )

    response = client.post("/answers", json={"question": "division"})

    assert response.status_code == 200
    result = response.json()
    assert result["answer"] == "Division uses these lesson excerpts [1] [2]."
    assert result["insufficient_context"] is False
    citations = result["citations"]
    assert [citation["id"] for citation in citations] == [1, 2]
    expected = {
        arithmetic.id: ("arithmetic", "division arithmetic excerpt", "/lessons/arithmetic"),
        variables.id: ("variables", "other lesson excerpt", "/lessons/variables"),
    }
    for citation in citations:
        concept_id, excerpt, lesson_path = expected[citation["chunk_id"]]
        assert citation["concept_id"] == concept_id
        assert citation["excerpt"] == excerpt
        assert citation["lesson_path"] == lesson_path
    assert reranker.calls == []


def test_disabled_tracing_has_no_callback_or_response_header(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("tutor.tracing.get_langfuse", lambda: None)

    assert tracing_callbacks() == []
    with trace_request("answer", user_id="learner-1", session_id=None, tags=["answer"]) as trace_id:
        assert trace_id is None

    response = client.post("/answers", json={"question": "unmatched question"})

    assert response.status_code == 200
    assert "X-Trace-Id" not in response.headers


def test_answer_tracing_passes_callbacks_and_returns_trace_id(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    generator: FakeGenerator,
    trace_client: FakeTraceClient,
    trace_callback: FakeTraceCallback,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")
    monkeypatch.setattr("tutor.tracing.get_langfuse", lambda: trace_client)
    monkeypatch.setattr("tutor.tracing.propagate_attributes", trace_client.propagate_attributes)
    monkeypatch.setattr("tutor.routers.answers.tracing_callbacks", lambda: [trace_callback])

    response = client.post("/answers", json={"question": "division"})

    assert response.status_code == 200
    assert response.headers["X-Trace-Id"] == "t-1"
    assert generator.configs == [{"callbacks": [trace_callback]}]
    assert trace_client.observations == [("span", "answer")]
    assert trace_client.propagated[0][2] == ["answer"]


def test_langfuse_initialization_failure_does_not_break_answer_request(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail() -> None:
        raise RuntimeError("private client detail")

    monkeypatch.setattr("tutor.tracing.get_langfuse", fail)

    response = client.post("/answers", json={"question": "unmatched question"})

    assert response.status_code == 200
    assert "X-Trace-Id" not in response.headers


@pytest.mark.parametrize(
    "error",
    [
        InvalidAnswer("private exception detail"),
        OutputParserException("private exception detail"),
    ],
)
def test_answer_endpoint_hides_generator_errors(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    generator: FakeGenerator,
    error: Exception,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "question answer excerpt")
    generator.result = error

    response = client.post("/answers", json={"question": "question"})

    assert response.status_code == 502
    assert "private exception detail" not in response.text


def test_fake_generator_failure_without_usage_keeps_reservation_unsettled(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    generator: FakeGenerator,
    learner: Learner,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "question answer excerpt")
    generator.result = InvalidAnswer("private exception detail")

    response = client.post("/answers", json={"question": "question"})

    assert response.status_code == 502
    usage = session.scalars(
        select(UsageRecord).where(
            UsageRecord.learner_id == learner.id,
            UsageRecord.kind == "answer",
        )
    ).one()
    assert usage.reserved_tokens == 6_000
    assert usage.input_tokens is None
    assert usage.output_tokens is None


def test_answer_without_search_hits_settles_zero_usage(
    client: TestClient,
    session: Session,
    learner: Learner,
    generator: FakeGenerator,
) -> None:
    response = client.post("/answers", json={"question": "No searchable lesson exists yet."})

    assert response.status_code == 200
    assert response.json() == {
        "answer": ABSTENTION,
        "citations": [],
        "insufficient_context": True,
    }
    assert generator.calls == []
    usage = session.scalars(
        select(UsageRecord).where(
            UsageRecord.learner_id == learner.id,
            UsageRecord.kind == "answer",
        )
    ).one()
    assert usage.reserved_tokens == 6_000
    assert (usage.input_tokens, usage.output_tokens) == (0, 0)


def test_answer_endpoint_without_meta_key_returns_service_unavailable(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app.dependency_overrides.pop(get_generator, None)
    monkeypatch.setattr("tutor.answers.get_settings", lambda: Settings(meta_api_key=None))
    get_generator.cache_clear()
    try:
        response = client.post("/answers", json={"question": "question"})
    finally:
        get_generator.cache_clear()

    assert response.status_code == 503


@pytest.mark.parametrize("question", ["", " "])
def test_answer_endpoint_rejects_empty_question(client: TestClient, question: str) -> None:
    assert client.post("/answers", json={"question": question}).status_code == 422


def test_answer_endpoint_rejects_question_over_500_characters(client: TestClient) -> None:
    assert client.post("/answers", json={"question": "x" * 501}).status_code == 422


def test_hybrid_search_endpoint_returns_results_and_rejects_blank_query(
    client: TestClient, reranker: FakeReranker
) -> None:
    response = client.get("/search/hybrid", params={"q": "query"})
    blank = client.get("/search/hybrid", params={"q": " "})

    assert response.status_code == 200
    assert response.json() == []
    assert blank.status_code == 422
    assert reranker.calls == []
