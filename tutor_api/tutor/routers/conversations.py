import uuid

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from tutor.auth import CurrentLearner
from tutor.db import SessionDep
from tutor.models import Conversation, Learner, Lesson, Message
from tutor.schemas import ConversationCreate, ConversationOut, MessageCreate, MessageOut

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _to_out(conversation: Conversation) -> ConversationOut:
    return ConversationOut(
        id=conversation.id,
        title=conversation.title,
        concept_id=conversation.lesson.concept_id if conversation.lesson else None,
        created_at=conversation.created_at,
        messages=[MessageOut.model_validate(message) for message in conversation.messages],
    )


def _get_or_404(session: Session, conversation_id: uuid.UUID, learner: Learner) -> Conversation:
    conversation = session.scalars(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.learner_id == learner.id,
        )
    ).one_or_none()
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No conversation has that id.")
    return conversation


@router.post("", status_code=status.HTTP_201_CREATED)
def create_conversation(
    body: ConversationCreate, session: SessionDep, learner: CurrentLearner
) -> ConversationOut:
    lesson = None
    if body.concept_id is not None:
        lesson = session.scalars(
            select(Lesson).where(Lesson.concept_id == body.concept_id)
        ).one_or_none()
        if lesson is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No lesson has that concept_id.")
    conversation = Conversation(title=body.title, lesson=lesson, learner_id=learner.id)
    session.add(conversation)
    session.flush()
    session.refresh(conversation)
    return _to_out(conversation)


@router.get("/{conversation_id}")
def get_conversation(
    conversation_id: uuid.UUID, session: SessionDep, learner: CurrentLearner
) -> ConversationOut:
    return _to_out(_get_or_404(session, conversation_id, learner))


@router.post("/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
def add_learner_message(
    conversation_id: uuid.UUID,
    body: MessageCreate,
    session: SessionDep,
    learner: CurrentLearner,
) -> MessageOut:
    conversation = _get_or_404(session, conversation_id, learner)
    message = Message(conversation=conversation, role="learner", content=body.content)
    session.add(message)
    session.flush()
    session.refresh(message)
    return MessageOut.model_validate(message)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: uuid.UUID, session: SessionDep, learner: CurrentLearner
) -> Response:
    session.delete(_get_or_404(session, conversation_id, learner))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
