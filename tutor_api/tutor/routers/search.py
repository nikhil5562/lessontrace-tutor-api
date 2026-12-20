from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from tutor.auth import BearerCredentials, get_current_learner
from tutor.budget import reserve
from tutor.db import SessionDep, SessionFactoryDep, get_engine
from tutor.embeddings import EmbedderDep
from tutor.hybrid import RerankerDep, hybrid_search
from tutor.schemas import HybridHitOut, SearchHitOut
from tutor.search import search_chunks

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/hybrid", openapi_extra={"security": [{}]})
def hybrid(
    session: SessionDep,
    session_factory: SessionFactoryDep,
    credentials: BearerCredentials,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    q: Annotated[str, Query(min_length=1, max_length=500, pattern=r"\S")],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    unit: Annotated[str | None, Query(max_length=100)] = None,
    rerank: Annotated[bool, Query(description="Requires a learner token when true.")] = False,
) -> list[HybridHitOut]:
    if rerank:
        learner = get_current_learner(session_factory, credentials)
        reserve(get_engine(), learner.id, "rerank", 0)
    try:
        hits = hybrid_search(
            session,
            embedder,
            q,
            limit,
            unit,
            reranker=reranker if rerank else None,
        )
    except ValueError as error:
        raise HTTPException(502, "The reranker failed.") from error
    return [HybridHitOut.model_validate(hit) for hit in hits]


@router.get("")
def search(
    session: SessionDep,
    embedder: EmbedderDep,
    q: Annotated[str, Query(min_length=1, max_length=500)],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    unit: Annotated[str | None, Query(max_length=100)] = None,
) -> list[SearchHitOut]:
    hits = search_chunks(session, embedder, q, limit, unit)
    return [SearchHitOut.model_validate(hit) for hit in hits]
