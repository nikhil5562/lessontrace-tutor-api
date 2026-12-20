"""Find the lesson chunks whose meaning is closest to a question."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from tutor.embeddings import Embedder
from tutor.models import Lesson, LessonChunk


@dataclass(frozen=True)
class SearchHit:
    concept_id: str
    lesson_title: str
    unit_id: str
    heading: str | None
    content: str
    score: float


def search_chunks(
    session: Session, embedder: Embedder, query: str, limit: int, unit: str | None = None
) -> list[SearchHit]:
    """Return the closest chunks first. score is cosine similarity: 1.0 means the same direction."""
    distance = LessonChunk.embedding.cosine_distance(embedder.embed_query(query))
    statement = (
        select(LessonChunk, Lesson, distance.label("distance"))
        .join(Lesson, LessonChunk.lesson_id == Lesson.id)
        # Vectors from different models are not comparable, so never mix them.
        .where(LessonChunk.embedding_model == embedder.model_name)
        .order_by(distance, LessonChunk.id)
        .limit(limit)
    )
    if unit is not None:
        statement = statement.where(Lesson.unit_id == unit)
    return [
        SearchHit(
            concept_id=lesson.concept_id,
            lesson_title=lesson.title,
            unit_id=lesson.unit_id,
            heading=chunk.heading,
            content=chunk.content,
            score=1.0 - found_distance,
        )
        for chunk, lesson, found_distance in session.execute(statement)
    ]
