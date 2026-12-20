"""Read the frozen course files and upsert them into PostgreSQL.

Run with: uv run python -m tutor.course_loader
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from tutor.config import get_settings
from tutor.db import get_engine
from tutor.models import Lesson, LessonSource


class CourseContentError(ValueError):
    pass


@dataclass(frozen=True)
class SourceRecord:
    anchor_id: str
    title: str
    url: str
    heading: str | None
    quote: str


@dataclass(frozen=True)
class LessonRecord:
    concept_id: str
    title: str
    unit_id: str
    unit_title: str
    position: int
    prerequisites: list[str]
    body_markdown: str
    course_version: str
    content_sha256: str
    sources: list[SourceRecord]


def _read_sources(lesson: dict[str, Any]) -> list[SourceRecord]:
    anchors = {chunk["id"]: chunk for chunk in lesson["caption_chunks"]}
    sources = []
    for anchor_id in lesson["curriculum"]["sources"]:
        if anchor_id not in anchors:
            raise CourseContentError(
                f"Lesson {lesson['concept_id']} cites unknown source {anchor_id}."
            )
        anchor = anchors[anchor_id]
        sources.append(
            SourceRecord(
                anchor_id=anchor_id,
                title=anchor["source_title"],
                url=anchor["url"],
                heading=anchor.get("heading"),
                quote=anchor["text"],
            )
        )
    return sources


def read_course(content_dir: Path, catalog_file: Path) -> list[LessonRecord]:
    """Return every lesson in course order, checking each file against the manifest hash."""
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    manifest = json.loads((content_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["version"] != catalog["version"]:
        raise CourseContentError("The course manifest and the catalog are different versions.")

    topics = catalog["topics"]
    concept_ids = {topic["id"] for topic in topics}
    if not topics or len(concept_ids) != len(topics) or concept_ids != manifest["lessons"].keys():
        raise CourseContentError("The catalog must list every manifest lesson exactly once.")

    lessons = []
    for position, topic in enumerate(topics):
        concept_id = topic["id"]
        entry = manifest["lessons"][concept_id]
        raw = (content_dir / entry["file"]).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != entry["sha256"]:
            raise CourseContentError(f"{entry['file']} does not match its manifest hash.")
        lesson = json.loads(raw)
        lessons.append(
            LessonRecord(
                concept_id=concept_id,
                title=lesson["title"],
                unit_id=topic["unit_id"],
                unit_title=topic["unit_title"],
                position=position,
                prerequisites=list(topic["needs"]),
                body_markdown=lesson["curriculum"]["answer"],
                course_version=manifest["version"],
                content_sha256=digest,
                sources=_read_sources(lesson),
            )
        )
    return lessons


def upsert_lessons(session: Session, lessons: list[LessonRecord]) -> None:
    """Insert new lessons and update changed ones, so running it twice is safe."""
    for record in lessons:
        columns = {
            "concept_id": record.concept_id,
            "title": record.title,
            "unit_id": record.unit_id,
            "unit_title": record.unit_title,
            "position": record.position,
            "prerequisites": record.prerequisites,
            "body_markdown": record.body_markdown,
            "course_version": record.course_version,
            "content_sha256": record.content_sha256,
        }
        new_row = insert(Lesson).values(columns)
        statement = new_row.on_conflict_do_update(
            index_elements=[Lesson.concept_id],
            set_={name: new_row.excluded[name] for name in columns if name != "concept_id"},
        ).returning(Lesson.id)
        lesson_id = session.execute(statement).scalar_one()

        session.execute(delete(LessonSource).where(LessonSource.lesson_id == lesson_id))
        session.add_all(
            LessonSource(
                lesson_id=lesson_id,
                anchor_id=source.anchor_id,
                title=source.title,
                url=source.url,
                heading=source.heading,
                quote=source.quote,
            )
            for source in record.sources
        )

    current = {record.concept_id for record in lessons}
    stale = select(Lesson).where(Lesson.concept_id.not_in(current))
    for lesson in session.scalars(stale):
        session.delete(lesson)


def main() -> None:
    settings = get_settings()
    lessons = read_course(settings.course_content_dir, settings.course_catalog_file)
    with Session(get_engine()) as session, session.begin():
        upsert_lessons(session, lessons)
    print(f"Loaded {len(lessons)} lessons.")


if __name__ == "__main__":
    main()
