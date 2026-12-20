"""Checks the real embedding model against questions a learner might type.

The other tests use a fake embedder, so they cannot tell whether search finds
the right lesson. This one can. It loads the real model (a one-time download
of about 65 MB). Skip it with: uv run pytest -m "not model"
"""

import pytest
from sqlalchemy.orm import Session

from evals.dataset import QUESTIONS
from tutor.config import get_settings
from tutor.course_loader import LessonRecord
from tutor.embeddings import FastEmbedEmbedder
from tutor.hybrid import LocalReranker, hybrid_search
from tutor.ingest import ingest_lessons
from tutor.search import search_chunks


@pytest.mark.model
def test_the_real_model_finds_the_right_lesson_for_learner_questions(
    session: Session, course: list[LessonRecord]
) -> None:
    settings = get_settings()
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.embedding_query_prefix)
    ingest_lessons(session, embedder)

    missed_top_3 = []
    first_place = 0
    for question, expected in QUESTIONS:
        found = [hit.concept_id for hit in search_chunks(session, embedder, question, limit=3)]
        first_place += found[0] == expected
        if expected not in found:
            missed_top_3.append((question, expected, found))

    hit_rate_at_3 = 1 - len(missed_top_3) / len(QUESTIONS)
    hit_rate_at_1 = first_place / len(QUESTIONS)
    print(f"\nhit rate@3 = {hit_rate_at_3:.2f}, hit rate@1 = {hit_rate_at_1:.2f}")
    for miss in missed_top_3:
        print("missed:", miss)
    # Measured 0.83 and 0.71 when this was written. The limits sit a little below
    # so that a real drop fails the test and a one-question wobble does not.
    assert hit_rate_at_3 >= 0.75
    assert hit_rate_at_1 >= 0.6


@pytest.mark.model
def test_real_hybrid_without_reranking_finds_the_right_lesson(
    session: Session, course: list[LessonRecord]
) -> None:
    settings = get_settings()
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.embedding_query_prefix)
    ingest_lessons(session, embedder)

    missed_top_3 = []
    first_place = 0
    for question, expected in QUESTIONS:
        found = [hit.concept_id for hit in hybrid_search(session, embedder, question, limit=3)]
        first_place += bool(found and found[0] == expected)
        if expected not in found:
            missed_top_3.append((question, expected, found))

    hit_rate_at_3 = 1 - len(missed_top_3) / len(QUESTIONS)
    hit_rate_at_1 = first_place / len(QUESTIONS)
    print(f"\nRRF hit rate@1 = {hit_rate_at_1:.2f}, hit rate@3 = {hit_rate_at_3:.2f}")
    for miss in missed_top_3:
        print("RRF missed:", miss)
    assert hit_rate_at_1 >= 0.75
    assert hit_rate_at_3 >= 0.8


@pytest.mark.model
def test_real_hybrid_with_reranking_documents_the_default_decision(
    session: Session, course: list[LessonRecord]
) -> None:
    """Track reranked quality while keeping it opt-in after lower measured hit@1."""
    settings = get_settings()
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.embedding_query_prefix)
    reranker = LocalReranker()
    ingest_lessons(session, embedder)

    missed_top_3 = []
    first_place = 0
    for question, expected in QUESTIONS:
        found = [
            hit.concept_id
            for hit in hybrid_search(session, embedder, question, limit=3, reranker=reranker)
        ]
        first_place += bool(found and found[0] == expected)
        if expected not in found:
            missed_top_3.append((question, expected, found))

    hit_rate_at_3 = 1 - len(missed_top_3) / len(QUESTIONS)
    hit_rate_at_1 = first_place / len(QUESTIONS)
    print(f"\nreranked hit rate@1 = {hit_rate_at_1:.2f}, hit rate@3 = {hit_rate_at_3:.2f}")
    for miss in missed_top_3:
        print("reranked missed:", miss)
    assert hit_rate_at_3 >= 0.75
