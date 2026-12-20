import math
from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.conftest import FakeEmbedder, FakeReranker
from tutor.course_loader import LessonRecord
from tutor.hybrid import LocalReranker, fuse_ranks, hybrid_search, rank_chunks, tokenize
from tutor.ingest import ingest_lessons
from tutor.models import Lesson, LessonChunk


def _add_chunk(
    session: Session,
    embedder: FakeEmbedder,
    concept_id: str,
    content: str,
    *,
    model: str | None = None,
) -> LessonChunk:
    lesson = session.scalars(select(Lesson).where(Lesson.concept_id == concept_id)).one()
    chunk = LessonChunk(
        lesson=lesson,
        position=0,
        heading="A heading",
        content=content,
        embedded_text_sha256="unused",
        embedding_model=model or embedder.model_name,
        embedding=embedder.embed_query(content),
    )
    session.add(chunk)
    session.flush()
    return chunk


def test_tokenize_keeps_identifiers_and_python_operators() -> None:
    assert tokenize("my_list // 2 == 1 ** 3") == ["my_list", "//", "2", "==", "1", "**", "3"]


def test_fuse_ranks_uses_reciprocal_rank_fusion() -> None:
    fused = fuse_ranks([[1, 2, 3], [3, 1]])

    assert [chunk_id for chunk_id, _ in fused] == [1, 3, 2]
    assert dict(fused)[1] == pytest.approx(1 / 61 + 1 / 62)


def test_duplicates_in_a_ranking_count_only_once() -> None:
    fused = fuse_ranks([[8, 8, 2]])

    assert [chunk_id for chunk_id, _ in fused] == [8, 2]
    assert dict(fused)[8] == pytest.approx(1 / 61)


def test_keyword_only_match_finds_operator_and_respects_unit_filter(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    ingest_lessons(session, embedder)

    hits = hybrid_search(session, embedder, "//", limit=10)
    arithmetic = session.scalars(select(Lesson).where(Lesson.concept_id == "arithmetic")).one()
    filtered = hybrid_search(session, embedder, "//", limit=20, unit=arithmetic.unit_id)

    assert any(hit.concept_id == "arithmetic" for hit in hits)
    assert filtered
    assert {hit.unit_id for hit in filtered} == {arithmetic.unit_id}


def test_empty_table_returns_no_hits(session: Session, embedder: FakeEmbedder) -> None:
    assert hybrid_search(session, embedder, "query") == []


def test_chunks_from_another_embedding_model_are_excluded(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "old model keyword", model="old-model")

    assert hybrid_search(session, embedder, "keyword") == []


def test_keyword_method_returns_only_chunks_with_keyword_overlap(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    matching = _add_chunk(session, embedder, "arithmetic", "division uses a divisor")
    _add_chunk(session, embedder, "variables", "a named value in a program")
    _add_chunk(session, embedder, "if_else", "a condition selects a branch")

    hits = rank_chunks(session, embedder, "division", "keyword", limit=10)

    assert [hit.chunk_id for hit in hits] == [matching.id]
    assert hits[0].score > 0


def test_vector_method_orders_by_cosine_similarity(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "first vector passage")
    _add_chunk(session, embedder, "variables", "second vector passage")
    _add_chunk(session, embedder, "strings", "third vector passage")
    distance = LessonChunk.embedding.cosine_distance(embedder.embed_query("vector query"))
    expected = list(
        session.scalars(
            select(LessonChunk.id)
            .where(LessonChunk.embedding_model == embedder.model_name)
            .order_by(distance, LessonChunk.id)
        )
    )

    hits = rank_chunks(session, embedder, "vector query", "vector", limit=20)

    assert [hit.chunk_id for hit in hits] == expected


def test_hybrid_method_matches_hybrid_search(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "division and remainder")
    _add_chunk(session, embedder, "variables", "names store values")

    assert rank_chunks(session, embedder, "division", "hybrid") == hybrid_search(
        session, embedder, "division"
    )


def test_hybrid_rerank_requires_a_reranker(session: Session, embedder: FakeEmbedder) -> None:
    with pytest.raises(ValueError, match="reranker is required"):
        rank_chunks(session, embedder, "query", "hybrid_rerank")


def test_default_search_orders_by_rrf_and_returns_rrf_scores(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "first passage")
    _add_chunk(session, embedder, "variables", "second passage")

    hits = hybrid_search(session, embedder, "unmatchedquery", limit=2)

    assert [hit.score for hit in hits] == pytest.approx([1 / 61, 1 / 62])


def test_reranker_receives_at_most_twenty_candidates(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    reranker: FakeReranker,
) -> None:
    ingest_lessons(session, embedder)

    hybrid_search(session, embedder, "python", limit=20, reranker=reranker)

    assert len(reranker.calls) == 1
    assert len(reranker.calls[0][1]) <= 20


def test_reranker_order_decides_the_final_order(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
) -> None:
    preferred = _add_chunk(session, embedder, "arithmetic", "preferred passage")
    _add_chunk(session, embedder, "variables", "other passage")

    class PreferSpecificPassage:
        def score(self, query: str, passages: Sequence[str]) -> list[float]:
            return [1.0 if "preferred passage" in passage else 0.0 for passage in passages]

    hits = hybrid_search(
        session,
        embedder,
        "anything",
        limit=2,
        reranker=PreferSpecificPassage(),
    )

    assert hits[0].chunk_id == preferred.id
    assert [hit.score for hit in hits] == [1.0, 0.0]


@pytest.mark.parametrize("scores", [[], [math.nan]])
def test_invalid_reranker_scores_raise_value_error(
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    scores: list[float],
) -> None:
    _add_chunk(session, embedder, "arithmetic", "one passage")

    class InvalidScoreReranker:
        def score(self, query: str, passages: Sequence[str]) -> list[float]:
            return scores

    with pytest.raises(ValueError, match="invalid scores"):
        hybrid_search(
            session,
            embedder,
            "anything",
            reranker=InvalidScoreReranker(),
        )


def test_hybrid_endpoint_does_not_call_reranker_by_default(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    reranker: FakeReranker,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")

    response = client.get("/search/hybrid", params={"q": "division"})

    assert response.status_code == 200
    assert reranker.calls == []


def test_hybrid_endpoint_rerank_is_opt_in_and_uses_reranker_order(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    reranker: FakeReranker,
) -> None:
    arithmetic = _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")
    _add_chunk(session, embedder, "variables", "other lesson excerpt")

    response = client.get("/search/hybrid", params={"q": "division", "limit": 2, "rerank": "true"})

    assert response.status_code == 200
    assert response.json()[0]["chunk_id"] == arithmetic.id
    assert len(reranker.calls) == 1


def test_hybrid_endpoint_translates_reranker_value_error_to_502(
    client: TestClient,
    session: Session,
    course: list[LessonRecord],
    embedder: FakeEmbedder,
    reranker: FakeReranker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _add_chunk(session, embedder, "arithmetic", "division arithmetic excerpt")

    def fail(query: str, passages: Sequence[str]) -> list[float]:
        raise ValueError("internal reranker detail")

    monkeypatch.setattr(reranker, "score", fail)
    response = client.get("/search/hybrid", params={"q": "division", "rerank": "true"})

    assert response.status_code == 502
    assert response.json() == {"detail": "The reranker failed."}


def test_local_reranker_loads_model_only_on_first_score(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loaded: list[str] = []

    class FakeCrossEncoder:
        def __init__(self, model_name: str, **_: object) -> None:
            loaded.append(model_name)

        def rerank(self, query: str, passages: Sequence[str]) -> list[float]:
            return [1.0 for _ in passages]

    monkeypatch.setattr("tutor.hybrid.TextCrossEncoder", FakeCrossEncoder)
    reranker = LocalReranker()

    assert loaded == []
    assert reranker.score("question", ["passage"]) == [1.0]
    assert reranker.score("question", ["another passage"]) == [1.0]
    assert loaded == ["Xenova/ms-marco-MiniLM-L-6-v2"]
