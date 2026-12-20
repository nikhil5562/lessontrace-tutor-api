"""Combine BM25 and vector search with reciprocal rank fusion and optional reranking."""

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Annotated, Literal, Protocol

from fastapi import Depends
from fastembed.rerank.cross_encoder import TextCrossEncoder
from rank_bm25 import BM25Okapi  # type: ignore[import-untyped]
from sqlalchemy import select
from sqlalchemy.orm import Session

from tutor.config import get_settings
from tutor.embeddings import Embedder
from tutor.models import Lesson, LessonChunk

CANDIDATE_LIMIT = 20
RRF_K = 60
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
RetrievalMethod = Literal["vector", "keyword", "hybrid", "hybrid_rerank"]


@dataclass(frozen=True)
class HybridHit:
    chunk_id: int
    concept_id: str
    lesson_title: str
    unit_id: str
    heading: str | None
    content: str
    score: float


class Reranker(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


class LocalReranker:
    def __init__(self, cache_dir: Path | None = None) -> None:
        if cache_dir is None:
            cache_dir = get_settings().model_cache_dir
        self.cache_dir = str(cache_dir) if cache_dir is not None else None

    @cached_property
    def model(self) -> TextCrossEncoder:
        return TextCrossEncoder(RERANK_MODEL, cache_dir=self.cache_dir)

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        return [float(value) for value in self.model.rerank(query, passages)]


@lru_cache
def get_reranker() -> Reranker:
    return LocalReranker(get_settings().model_cache_dir)


RerankerDep = Annotated[Reranker, Depends(get_reranker)]


def tokenize(text: str) -> list[str]:
    """Keep Python identifiers and operators as well as ordinary words."""
    return re.findall(r"\w+|==|!=|<=|>=|//|\*\*|[+\-*/%<>]", text.lower())


def fuse_ranks(rankings: Sequence[Sequence[int]]) -> list[tuple[int, float]]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(dict.fromkeys(ranking), start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (RRF_K + rank)
    chunk_ids = sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
    return [(chunk_id, scores[chunk_id]) for chunk_id in chunk_ids]


def rank_chunks(
    session: Session,
    embedder: Embedder,
    query: str,
    method: RetrievalMethod,
    limit: int = 5,
    unit: str | None = None,
    reranker: Reranker | None = None,
) -> list[HybridHit]:
    if method == "hybrid_rerank" and reranker is None:
        raise ValueError("A reranker is required for hybrid_rerank.")

    statement = (
        select(LessonChunk, Lesson)
        .join(Lesson)
        .where(LessonChunk.embedding_model == embedder.model_name)
        .order_by(LessonChunk.id)
    )
    if unit is not None:
        statement = statement.where(Lesson.unit_id == unit)
    rows = session.execute(statement).all()
    if not rows:
        return []

    # Rebuilt from the small current corpus, avoiding a stale in-memory keyword index.
    passages = {
        chunk.id: f"{lesson.title}\n{chunk.heading or ''}\n{chunk.content[:4000]}"
        for chunk, lesson in rows
    }
    tokens = [tokenize(passages[chunk.id]) or [""] for chunk, _ in rows]
    bm25 = BM25Okapi(tokens)
    keyword_scores = bm25.get_scores(tokenize(query))
    keyword_ranked = [
        (rows[index][0].id, float(keyword_scores[index]))
        for index in sorted(range(len(rows)), key=lambda i: (-keyword_scores[i], rows[i][0].id))
        if keyword_scores[index] > 0
    ][:CANDIDATE_LIMIT]
    distance = LessonChunk.embedding.cosine_distance(embedder.embed_query(query))
    vector_rows = session.execute(
        statement.with_only_columns(LessonChunk.id, distance)
        .order_by(None)
        .order_by(distance, LessonChunk.id)
        .limit(CANDIDATE_LIMIT)
    ).all()
    vector_ranked = [
        (chunk_id, 1.0 - float(score)) for chunk_id, score in vector_rows if score is not None
    ]

    if method == "keyword":
        ranked = keyword_ranked
    elif method == "vector":
        ranked = vector_ranked
    else:
        ranked = fuse_ranks(
            [
                [chunk_id for chunk_id, _ in keyword_ranked],
                [chunk_id for chunk_id, _ in vector_ranked],
            ]
        )[:CANDIDATE_LIMIT]
    if method == "hybrid_rerank":
        assert reranker is not None
        # Off by default: MS MARCO lowered hit@1 from 0.79 to 0.62; see study/03.
        scores = reranker.score(query, [passages[chunk_id] for chunk_id, _ in ranked])
        if len(scores) != len(ranked) or not all(math.isfinite(score) for score in scores):
            raise ValueError("Reranker returned invalid scores.")
        ranked = sorted(
            ((chunk_id, score) for (chunk_id, _), score in zip(ranked, scores, strict=True)),
            key=lambda item: (-item[1], item[0]),
        )
    lookup = {chunk.id: (chunk, lesson) for chunk, lesson in rows}
    hits = []
    for chunk_id, score in ranked[:limit]:
        chunk, lesson = lookup[chunk_id]
        hits.append(
            HybridHit(
                chunk_id,
                lesson.concept_id,
                lesson.title,
                lesson.unit_id,
                chunk.heading,
                chunk.content[:4000],
                score,
            )
        )
    return hits


def hybrid_search(
    session: Session,
    embedder: Embedder,
    query: str,
    limit: int = 5,
    unit: str | None = None,
    reranker: Reranker | None = None,
) -> list[HybridHit]:
    method: RetrievalMethod = "hybrid_rerank" if reranker is not None else "hybrid"
    return rank_chunks(session, embedder, query, method, limit, unit, reranker)
