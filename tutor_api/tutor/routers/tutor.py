import uuid

from fastapi import APIRouter, HTTPException, Response, status
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.errors import GraphRecursionError
from openai import APIError
from sqlalchemy import select
from sqlalchemy.orm import Session

from tutor.agent import (
    ChatModelDep,
    build_tutor_graph,
    summarize_tool_calls,
)
from tutor.answers import InvalidAnswer, inline_citations
from tutor.auth import CurrentLearner
from tutor.budget import reserve, settle_from_callback
from tutor.config import get_settings
from tutor.db import SessionFactoryDep, get_engine
from tutor.embeddings import EmbedderDep
from tutor.hybrid import HybridHit
from tutor.models import Conversation, Learner, Message
from tutor.sandbox import SandboxDep
from tutor.schemas import (
    CitationOut,
    MessageOut,
    ToolCallSummary,
    TutorOut,
    TutorRequest,
    TutorUsageOut,
)
from tutor.tracing import trace_request, tracing_callbacks

router = APIRouter(prefix="/conversations", tags=["conversations"])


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


def _message_history(
    session: Session, conversation_id: uuid.UUID, new_content: str
) -> list[AnyMessage]:
    previous = list(
        session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(10)
        ).all()
    )
    previous.reverse()
    messages: list[AnyMessage] = [
        HumanMessage(content=message.content[:2000])
        if message.role == "learner"
        else AIMessage(content=message.content[:2000])
        for message in previous
    ]
    messages.append(HumanMessage(content=new_content))
    return messages


def _resolve_citations(answer: str, sources: list[HybridHit]) -> list[CitationOut]:
    citation_ids = sorted(inline_citations(answer))
    if any(citation_id < 1 or citation_id > len(sources) for citation_id in citation_ids):
        raise InvalidAnswer("The tutor returned a citation outside the search results.")
    return [
        CitationOut(
            id=citation_id,
            chunk_id=sources[citation_id - 1].chunk_id,
            concept_id=sources[citation_id - 1].concept_id,
            lesson_title=sources[citation_id - 1].lesson_title,
            heading=sources[citation_id - 1].heading,
            excerpt=sources[citation_id - 1].content,
            lesson_path=f"/lessons/{sources[citation_id - 1].concept_id}",
        )
        for citation_id in citation_ids
    ]


@router.post("/{conversation_id}/tutor")
def tutor(
    conversation_id: uuid.UUID,
    body: TutorRequest,
    session_factory: SessionFactoryDep,
    learner: CurrentLearner,
    model: ChatModelDep,
    embedder: EmbedderDep,
    sandbox: SandboxDep,
    response: Response,
) -> TutorOut:
    # Every database operation gets its own short-lived session. A tutor turn
    # spends most of its time waiting for the provider, and no connection may
    # stay checked out of the pool during that time.
    with session_factory() as read_session:
        conversation = _get_or_404(read_session, conversation_id, learner)
        messages = _message_history(read_session, conversation.id, body.content)
    usage_id = reserve(
        get_engine(),
        learner.id,
        "tutor",
        get_settings().tutor_token_reservation,
    )
    # Writes are committed straight away in their own engine session, so the
    # learner message survives a failed turn. They are fast operations; the
    # point of the factory is only that nothing stays open across model calls.
    with Session(get_engine()) as write_session, write_session.begin():
        write_session.add(
            Message(
                conversation_id=conversation_id,
                role="learner",
                content=body.content,
            )
        )

    graph = build_tutor_graph(model, session_factory, embedder, sandbox)
    initial_message_count = len(messages)
    succeeded = False
    with (
        trace_request(
            "tutor-turn",
            user_id=f"learner-{learner.id}",
            session_id=str(conversation.id),
            tags=["tutor"],
        ) as trace_id,
        get_usage_metadata_callback() as usage,
    ):
        try:
            state = graph.invoke(
                {"messages": messages, "sources": [], "tool_rounds": 0},
                config={"recursion_limit": 12, "callbacks": tracing_callbacks()},
            )
            final_message = state["messages"][-1]
            if not isinstance(final_message, AIMessage) or not isinstance(
                final_message.content, str
            ):
                raise InvalidAnswer("The tutor returned an invalid message.")
            answer = final_message.content
            if not answer.strip():
                raise InvalidAnswer("The tutor returned an empty message.")
            citations = _resolve_citations(answer, state["sources"])
            succeeded = True
        except (APIError, OutputParserException, GraphRecursionError, InvalidAnswer) as error:
            raise HTTPException(502, "The tutor provider failed. Please try again.") from error
        finally:
            input_tokens, output_tokens = settle_from_callback(
                usage_id,
                usage,
                succeeded=succeeded,
            )

    generated_messages = state["messages"][initial_message_count:]
    tool_calls: list[ToolCallSummary] = summarize_tool_calls(generated_messages)
    details = {
        "citations": [citation.model_dump(mode="json") for citation in citations],
        "tool_calls": [call.model_dump(mode="json") for call in tool_calls],
    }
    with Session(get_engine()) as write_session, write_session.begin():
        tutor_message = Message(
            conversation_id=conversation_id,
            role="tutor",
            content=answer,
            details=details,
        )
        write_session.add(tutor_message)
        write_session.flush()
        write_session.refresh(tutor_message)
        message_out = MessageOut.model_validate(tutor_message)

    if trace_id is not None:
        response.headers["X-Trace-Id"] = trace_id
    return TutorOut(
        message=message_out,
        citations=citations,
        tool_calls=tool_calls,
        usage=TutorUsageOut(input_tokens=input_tokens, output_tokens=output_tokens),
    )
