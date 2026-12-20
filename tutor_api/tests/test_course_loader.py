import dataclasses
import json
import shutil
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tutor.config import get_settings
from tutor.course_loader import CourseContentError, LessonRecord, read_course, upsert_lessons
from tutor.models import Lesson, LessonSource


def test_read_course_returns_all_lessons_in_course_order(
    course_records: list[LessonRecord],
) -> None:
    assert len(course_records) == 24
    assert [record.position for record in course_records] == list(range(24))
    assert course_records[0].concept_id == "variables"
    assert course_records[0].prerequisites == []

    for_loop = next(record for record in course_records if record.concept_id == "for_loop")
    assert for_loop.title == "One item at a time: for loops"
    assert for_loop.unit_id == "loops"
    assert for_loop.unit_title == "Exploring iterations of loops in Python"
    assert for_loop.prerequisites == [
        "variables",
        "arithmetic",
        "strings",
        "lists",
        "list_mutation",
    ]
    assert for_loop.course_version == "python-fundamentals-v2"
    assert for_loop.body_markdown.startswith("## One item at a time: `for` loops")
    assert [source.url for source in for_loop.sources] == [
        "https://docs.python.org/3/tutorial/controlflow.html#for-statements"
    ]
    assert for_loop.sources[0].quote.startswith("Python’s for statement iterates")


def test_read_course_rejects_a_lesson_that_does_not_match_its_manifest_hash(
    tmp_path: Path,
) -> None:
    settings = get_settings()
    content_dir = tmp_path / "course"
    shutil.copytree(settings.course_content_dir, content_dir)
    with (content_dir / "for_loop.json").open("ab") as lesson_file:
        lesson_file.write(b" ")

    with pytest.raises(CourseContentError, match="for_loop.json does not match"):
        read_course(content_dir, settings.course_catalog_file)


@pytest.mark.parametrize("change", ["missing", "duplicate"])
def test_catalog_must_match_manifest_before_sync(tmp_path: Path, change: str) -> None:
    settings = get_settings()
    catalog = json.loads(settings.course_catalog_file.read_text(encoding="utf-8"))
    if change == "missing":
        catalog["topics"].pop()
    else:
        catalog["topics"].append(catalog["topics"][0])
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps(catalog), encoding="utf-8")
    with pytest.raises(CourseContentError, match="every manifest lesson exactly once"):
        read_course(settings.course_content_dir, path)


def test_upsert_twice_updates_in_place_without_duplicates(
    session: Session, course_records: list[LessonRecord]
) -> None:
    upsert_lessons(session, course_records)
    first_id = session.scalars(select(Lesson.id).where(Lesson.concept_id == "variables")).one()
    source_count = session.scalar(select(func.count()).select_from(LessonSource))

    renamed = [dataclasses.replace(course_records[0], title="A new title"), *course_records[1:]]
    upsert_lessons(session, renamed)
    session.expire_all()

    assert session.scalar(select(func.count()).select_from(Lesson)) == 24
    assert session.scalar(select(func.count()).select_from(LessonSource)) == source_count
    variables = session.scalars(select(Lesson).where(Lesson.concept_id == "variables")).one()
    assert variables.id == first_id
    assert variables.title == "A new title"


def test_upsert_removes_lessons_that_left_the_course(
    session: Session, course_records: list[LessonRecord]
) -> None:
    upsert_lessons(session, course_records)

    upsert_lessons(session, course_records[:3])
    session.expire_all()

    remaining = list(session.scalars(select(Lesson.concept_id).order_by(Lesson.position)))
    assert remaining == ["variables", "arithmetic", "strings"]
    remaining_sources = sum(len(record.sources) for record in course_records[:3])
    assert session.scalar(select(func.count()).select_from(LessonSource)) == remaining_sources
