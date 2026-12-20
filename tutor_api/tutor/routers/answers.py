from fastapi import APIRouter, HTTPException, Response
from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.exceptions import OutputParserException
from openai import APIError

from tutor.answers import GeneratorDep, InvalidAnswer, generate_answer
from tutor.auth import CurrentLearner
from tutor.budget import reserve, settle_from_callback
from tutor.config import get_settings
from tutor.db import SessionFactoryDep, get_engine
from tutor.embeddings import EmbedderDep
from tutor.hybrid import hybrid_search
from tutor.schemas import AnswerOut, AnswerRequest, CitationOut
from tutor.tracing import trace_request, tracing_callbacks

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("")
def answer(
    body: AnswerRequest,
    session_factory: SessionFactoryDep,
    learner: CurrentLearner,
    generator: GeneratorDep,
    embedder: EmbedderDep,
    response: Response,
) -> AnswerOut:
    usage_id = reserve(
        get_engine(),
        learner.id,
        "answer",
        get_settings().answer_token_reservation,
    )
    with trace_request(
        "answer",
        user_id=f"learner-{learner.id}",
        session_id=None,
        tags=["answer"],
    ) as trace_id:
        # Retrieval ends before generation starts, so the connection is back in
        # the pool while the server waits for the provider. HybridHit rows are
        # plain dataclasses, safe to use after the session closes.
        with session_factory() as retrieval_session:
            hits = hybrid_search(
                retrieval_session, embedder, body.question, limit=5, unit=body.unit
            )
        succeeded = False
        with get_usage_metadata_callback() as usage:
            try:
                content, ids, insufficient = generate_answer(
                    generator,
                    body.question,
                    hits,
                    config={"callbacks": tracing_callbacks()},
                )
                succeeded = True
            except (APIError, OutputParserException, InvalidAnswer) as error:
                # Provider errors may contain request bodies. Never reflect them to the learner.
                raise HTTPException(502, "The answer provider failed. Please try again.") from error
            finally:
                input_tokens, output_tokens = settle_from_callback(
                    usage_id,
                    usage,
                    succeeded=succeeded,
                )
    if trace_id is not None:
        response.headers["X-Trace-Id"] = trace_id
    citations = [
        CitationOut(
            id=index,
            chunk_id=hits[index - 1].chunk_id,
            concept_id=hits[index - 1].concept_id,
            lesson_title=hits[index - 1].lesson_title,
            heading=hits[index - 1].heading,
            excerpt=hits[index - 1].content,
            lesson_path=f"/lessons/{hits[index - 1].concept_id}",
        )
        for index in ids
    ]
    return AnswerOut(answer=content, citations=citations, insufficient_context=insufficient)
