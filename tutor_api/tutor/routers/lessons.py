from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from tutor.db import SessionDep
from tutor.models import Lesson
from tutor.schemas import LessonDetail, LessonSummary

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("")
def list_lessons(
    session: SessionDep, unit: Annotated[str | None, Query(max_length=100)] = None
) -> list[LessonSummary]:
    query = select(Lesson).order_by(Lesson.position)
    if unit is not None:
        query = query.where(Lesson.unit_id == unit)
    return [LessonSummary.model_validate(lesson) for lesson in session.scalars(query)]


@router.get("/{concept_id}")
def get_lesson(concept_id: str, session: SessionDep) -> LessonDetail:
    query = (
        select(Lesson).where(Lesson.concept_id == concept_id).options(selectinload(Lesson.sources))
    )
    lesson = session.scalars(query).one_or_none()
    if lesson is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No lesson has that concept_id.")
    return LessonDetail.model_validate(lesson)
