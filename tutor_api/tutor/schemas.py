import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LessonSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    anchor_id: str
    title: str
    url: str
    heading: str | None
    quote: str


class LessonSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    concept_id: str
    title: str
    unit_id: str
    unit_title: str
    position: int
    prerequisites: list[str]


class LessonDetail(LessonSummary):
    body_markdown: str
    course_version: str
    sources: list[LessonSourceOut]


class SearchHitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    concept_id: str
    lesson_title: str
    unit_id: str
    heading: str | None
    content: str
    score: float


class HybridHitOut(SearchHitOut):
    chunk_id: int


class AnswerRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=500)
    unit: str | None = Field(default=None, min_length=1, max_length=100)


class CitationOut(BaseModel):
    id: int
    chunk_id: int
    concept_id: str
    lesson_title: str
    heading: str | None
    excerpt: str
    lesson_path: str


class AnswerOut(BaseModel):
    answer: str
    citations: list[CitationOut]
    insufficient_context: bool


class RunRequest(BaseModel):
    code: str = Field(min_length=1, max_length=4000)


class ConversationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    concept_id: str | None = Field(default=None, max_length=100)


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["learner", "tutor"]
    content: str
    details: dict[str, object] | None = None
    created_at: datetime


class TutorRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=2000)


class TutorUsageOut(BaseModel):
    input_tokens: int
    output_tokens: int


class ToolCallSummary(BaseModel):
    name: str
    summary: str


class TutorOut(BaseModel):
    message: MessageOut
    citations: list[CitationOut]
    tool_calls: list[ToolCallSummary]
    usage: TutorUsageOut


class ConversationOut(BaseModel):
    id: uuid.UUID
    title: str
    concept_id: str | None
    created_at: datetime
    messages: list[MessageOut]
