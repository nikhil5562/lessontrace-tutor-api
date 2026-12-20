from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.conftest import FakeEmbedder
from tutor.course_loader import LessonRecord
from tutor.models import EMBEDDING_DIMENSIONS, Lesson, LessonChunk
from tutor.search import search_chunks


def _axis(*weights: float) -> list[float]:
    """A vector that points along the first few axes, so its closeness is easy to reason about."""
    return [*weights, *[0.0] * (EMBEDDING_DIMENSIONS - len(weights))]


class FixedQueryEmbedder(FakeEmbedder):
    """Every query becomes the same vector, so a test decides which chunk is closest."""

    def __init__(self, query_vector: Sequence[float], model_name: str = "fake-model") -> None:
        super().__init__(model_name)
        self.query_vector = list(query_vector)

    def embed_query(self, text: str) -> list[float]:
        return self.query_vector


def _add_chunk(
    session: Session,
    concept_id: str,
    content: str,
    vector: list[float],
    *,
    position: int = 0,
    model: str = "fake-model",
) -> None:
    lesson = session.scalars(select(Lesson).where(Lesson.concept_id == concept_id)).one()
    session.add(
        LessonChunk(
            lesson=lesson,
            position=position,
            heading="A heading",
            content=content,
            embedded_text_sha256="not-used",
            embedding_model=model,
            embedding=vector,
        )
    )
    session.flush()


@pytest.fixture
def three_chunks(session: Session, course: list[LessonRecord]) -> None:
    _add_chunk(session, "while_loop", "about while", _axis(1, 0, 0))
    _add_chunk(session, "break", "about break", _axis(0, 1, 0))
    _add_chunk(session, "dictionaries", "about dictionaries", _axis(0, 0, 1))


def test_the_closest_chunk_comes_first_with_its_similarity(
    session: Session, three_chunks: None
) -> None:
    embedder = FixedQueryEmbedder(_axis(0.6, 0.8, 0))

    hits = search_chunks(session, embedder, "anything", limit=3)

    assert [hit.concept_id for hit in hits] == ["break", "while_loop", "dictionaries"]
    assert [hit.score for hit in hits] == pytest.approx([0.8, 0.6, 0.0])
    assert hits[0].lesson_title == "Stopping the nearest loop"
    assert hits[0].unit_id == "loops"
    assert hits[0].heading == "A heading"
    assert hits[0].content == "about break"


def test_cosine_similarity_ignores_the_length_of_the_vector(
    session: Session, three_chunks: None
) -> None:
    hits = search_chunks(session, FixedQueryEmbedder(_axis(0, 50, 0)), "anything", limit=1)

    assert hits[0].concept_id == "break"
    assert hits[0].score == pytest.approx(1.0)


def test_limit_caps_the_number_of_hits(session: Session, three_chunks: None) -> None:
    hits = search_chunks(session, FixedQueryEmbedder(_axis(1, 0, 0)), "anything", limit=2)

    assert len(hits) == 2


def test_unit_keeps_only_chunks_from_that_unit(session: Session, three_chunks: None) -> None:
    embedder = FixedQueryEmbedder(_axis(0, 0, 1))

    hits = search_chunks(session, embedder, "anything", limit=5, unit="loops")

    assert sorted(hit.concept_id for hit in hits) == ["break", "while_loop"]


def test_chunks_embedded_by_another_model_are_never_returned(
    session: Session, three_chunks: None
) -> None:
    _add_chunk(session, "scope", "old model", _axis(1, 0, 0), model="older-model")

    hits = search_chunks(session, FixedQueryEmbedder(_axis(1, 0, 0)), "anything", limit=10)

    assert "scope" not in [hit.concept_id for hit in hits]
    assert len(hits) == 3


def test_search_endpoint_returns_hits_as_json(
    client: TestClient, session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    _add_chunk(session, "break", "about break", embedder.embed_query("stop a loop"))
    _add_chunk(session, "scope", "about scope", embedder.embed_query("something else"))

    response = client.get("/search", params={"q": "stop a loop", "limit": 1})

    assert response.status_code == 200
    assert response.json() == [
        {
            "concept_id": "break",
            "lesson_title": "Stopping the nearest loop",
            "unit_id": "loops",
            "heading": "A heading",
            "content": "about break",
            "score": pytest.approx(1.0),
        }
    ]


def test_search_endpoint_is_empty_before_anything_is_ingested(
    client: TestClient, course: list[LessonRecord]
) -> None:
    response = client.get("/search", params={"q": "loops"})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [{}, {"q": ""}, {"q": "x" * 501}, {"q": "loops", "limit": 0}, {"q": "loops", "limit": 21}],
)
def test_search_endpoint_rejects_bad_input(client: TestClient, params: dict[str, str]) -> None:
    response = client.get("/search", params=params)

    assert response.status_code == 422
