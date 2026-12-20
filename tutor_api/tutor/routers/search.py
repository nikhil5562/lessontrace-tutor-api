from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from tutor.db import SessionDep
from tutor.embeddings import EmbedderDep
from tutor.hybrid import RerankerDep, hybrid_search
from tutor.schemas import HybridHitOut, SearchHitOut
from tutor.search import search_chunks

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/hybrid")
def hybrid(
    session: SessionDep,
    embedder: EmbedderDep,
    reranker: RerankerDep,
    q: Annotated[str, Query(min_length=1, max_length=500, pattern=r"\S")],
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    unit: Annotated[str | None, Query(max_length=100)] = None,
    rerank: bool = False,
) -> list[HybridHitOut]:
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
