"""Chunk every lesson, embed the chunks and store them for vector search.

Run with: uv run python -m tutor.ingest
"""

import hashlib
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from tutor.chunking import Chunk, chunk_markdown
from tutor.db import get_engine
from tutor.embeddings import Embedder, get_embedder
from tutor.models import EMBEDDING_DIMENSIONS, Lesson, LessonChunk


class EmbeddingSizeError(ValueError):
    pass


@dataclass(frozen=True)
class IngestReport:
    embedded: int
    unchanged: int
    removed: int


@dataclass(frozen=True)
class _Pending:
    lesson: Lesson
    chunk: Chunk
    text: str
    digest: str
    row: LessonChunk | None


def embedding_text(lesson_title: str, chunk: Chunk) -> str:
    """The text that is embedded: the chunk plus the lesson and section it came from.

    A chunk such as "Common mistakes: ..." says little on its own. Adding where it
    came from puts it near questions about that lesson.
    """
    lines = [f"Lesson: {lesson_title}"]
    if chunk.heading:
        lines.append(f"Section: {chunk.heading}")
    return "\n".join(lines) + "\n\n" + chunk.content


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ingest_lessons(session: Session, embedder: Embedder) -> IngestReport:
    """Bring lesson_chunks in line with the lessons, embedding only new or changed chunks."""
    lessons = session.scalars(
        select(Lesson).order_by(Lesson.position).options(selectinload(Lesson.chunks))
    ).all()

    to_embed: list[_Pending] = []
    unchanged = 0
    removed = 0
    for lesson in lessons:
        chunks = chunk_markdown(lesson.body_markdown)
        stored = {row.position: row for row in lesson.chunks}
        for chunk in chunks:
            text = embedding_text(lesson.title, chunk)
            digest = _sha256(text)
            row = stored.get(chunk.position)
            if (
                row is not None
                and row.embedded_text_sha256 == digest
                and row.embedding_model == embedder.model_name
            ):
                unchanged += 1
            else:
                to_embed.append(_Pending(lesson, chunk, text, digest, row))
        for position, row in stored.items():
            if position >= len(chunks):
                lesson.chunks.remove(row)
                removed += 1

    # One call for every chunk. A hosted embedding API would otherwise need a request per chunk.
    vectors = embedder.embed_documents([pending.text for pending in to_embed])
    for pending, vector in zip(to_embed, vectors, strict=True):
        if len(vector) != EMBEDDING_DIMENSIONS:
            raise EmbeddingSizeError(
                f"{embedder.model_name} returned {len(vector)} numbers per text, "
                f"but the embedding column holds {EMBEDDING_DIMENSIONS}."
            )
        row = pending.row
        if row is None:
            row = LessonChunk(position=pending.chunk.position)
            pending.lesson.chunks.append(row)
        row.heading = pending.chunk.heading
        row.content = pending.chunk.content
        row.embedded_text_sha256 = pending.digest
        row.embedding_model = embedder.model_name
        row.embedding = vector
    session.flush()
    return IngestReport(embedded=len(to_embed), unchanged=unchanged, removed=removed)


def main() -> None:
    with Session(get_engine()) as session, session.begin():
        report = ingest_lessons(session, get_embedder())
    print(
        f"Embedded {report.embedded} chunks, left {report.unchanged} unchanged, "
        f"removed {report.removed}."
    )


if __name__ == "__main__":
    main()
