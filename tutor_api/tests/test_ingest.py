from collections.abc import Sequence

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.conftest import FakeEmbedder
from tutor.course_loader import LessonRecord
from tutor.ingest import EmbeddingSizeError, IngestReport, ingest_lessons
from tutor.models import Lesson, LessonChunk


def _chunk_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(LessonChunk)) or 0


def _lesson(session: Session, concept_id: str) -> Lesson:
    return session.scalars(select(Lesson).where(Lesson.concept_id == concept_id)).one()


def test_ingest_stores_chunks_for_every_lesson(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    report = ingest_lessons(session, embedder)

    assert report == IngestReport(embedded=80, unchanged=0, removed=0)
    assert _chunk_count(session) == 80
    lessons_with_chunks = session.scalar(select(func.count(LessonChunk.lesson_id.distinct())))
    assert lessons_with_chunks == 24


def test_the_embedded_text_names_the_lesson_and_section(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)

    chunk = _lesson(session, "while_loop").chunks[1]
    assert chunk.heading == "Example 1: count down"
    assert chunk.embedding_model == "fake-model"
    assert chunk.content.startswith("### Example 1: count down")
    expected_text = (
        "Lesson: While loops and changing state\nSection: Example 1: count down\n\n" + chunk.content
    )
    assert expected_text in embedder.embedded


def test_ingest_twice_embeds_nothing_the_second_time(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)
    embedder.embedded.clear()

    report = ingest_lessons(session, embedder)

    assert report == IngestReport(embedded=0, unchanged=80, removed=0)
    assert embedder.embedded == []
    assert _chunk_count(session) == 80


def test_only_the_changed_chunk_is_embedded_again(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)
    embedder.embedded.clear()
    lesson = _lesson(session, "break")
    lesson.body_markdown += "\n\nOne more sentence."

    report = ingest_lessons(session, embedder)

    assert report == IngestReport(embedded=1, unchanged=79, removed=0)
    assert len(embedder.embedded) == 1
    assert embedder.embedded[0].endswith("One more sentence.")
    assert lesson.chunks[-1].content.endswith("One more sentence.")


def test_chunks_that_no_longer_exist_are_removed(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)
    lesson = _lesson(session, "break")
    before = len(lesson.chunks)
    lesson.body_markdown = "## Stopping a scan with `break`\n\nShort now."

    report = ingest_lessons(session, embedder)

    assert report == IngestReport(embedded=1, unchanged=80 - before, removed=before - 1)
    session.expire_all()
    assert [chunk.content for chunk in _lesson(session, "break").chunks] == [
        "## Stopping a scan with `break`\n\nShort now."
    ]
    assert _chunk_count(session) == 80 - before + 1


def test_changing_the_model_embeds_everything_again(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)

    report = ingest_lessons(session, FakeEmbedder(model_name="another-model"))

    assert report == IngestReport(embedded=80, unchanged=0, removed=0)
    models = session.scalars(select(LessonChunk.embedding_model).distinct()).all()
    assert models == ["another-model"]


def test_a_model_with_the_wrong_vector_size_is_refused(
    session: Session, course: list[LessonRecord]
) -> None:
    class ShortEmbedder(FakeEmbedder):
        def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
            return [[0.5, 0.5] for _ in texts]

    with pytest.raises(EmbeddingSizeError, match="returned 2 numbers per text"):
        ingest_lessons(session, ShortEmbedder())


def test_deleting_a_lesson_deletes_its_chunks(
    session: Session, course: list[LessonRecord], embedder: FakeEmbedder
) -> None:
    ingest_lessons(session, embedder)
    lesson = _lesson(session, "break")
    kept = _chunk_count(session) - len(lesson.chunks)

    session.delete(lesson)
    session.flush()

    assert _chunk_count(session) == kept
