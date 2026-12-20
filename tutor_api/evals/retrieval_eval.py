"""Retrieval metrics on the 24 learner questions. Makes no model calls and costs nothing.

Run from tutor_api after ingesting the lessons:
    uv run python -m evals.retrieval_eval
"""

import json
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from evals.dataset import QUESTIONS
from tutor.config import get_settings
from tutor.db import get_engine
from tutor.embeddings import FastEmbedEmbedder
from tutor.hybrid import LocalReranker, RetrievalMethod, rank_chunks
from tutor.models import LessonChunk

K = 5
METHODS: tuple[RetrievalMethod, ...] = ("vector", "keyword", "hybrid", "hybrid_rerank")
RESULTS_DIR = Path(__file__).parent / "results"


def first_relevant_rank(concepts: list[str], expected: str) -> int | None:
    """1-based rank of the first chunk from the expected lesson, or None if absent."""
    for rank, concept in enumerate(concepts, start=1):
        if concept == expected:
            return rank
    return None


def summarize(ranks: list[int | None]) -> dict[str, float]:
    n = len(ranks)
    return {
        "hit@1": sum(rank == 1 for rank in ranks) / n,
        "hit@3": sum(rank is not None and rank <= 3 for rank in ranks) / n,
        "hit@5": sum(rank is not None for rank in ranks) / n,
        "mrr@5": sum(1 / rank for rank in ranks if rank is not None) / n,
    }


def to_markdown(report: dict[str, dict[str, Any]]) -> str:
    lines = [
        "# Retrieval evaluation",
        "",
        f"{len(QUESTIONS)} learner questions, one expected lesson each. A hit means a chunk "
        f"from that lesson is in the top k of {K} results. No model calls.",
        "",
        "| Method | hit@1 | hit@3 | hit@5 | MRR@5 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for method, result in report.items():
        m = result["metrics"]
        lines.append(
            f"| {method} | {m['hit@1']:.2f} | {m['hit@3']:.2f} | {m['hit@5']:.2f} "
            f"| {m['mrr@5']:.2f} |"
        )
    lines += ["", "## Misses in the top 5", ""]
    for method, result in report.items():
        for miss in result["misses"]:
            lines.append(
                f'- **{method}:** "{miss["question"]}" expected `{miss["expected"]}`, '
                f"got {', '.join(f'`{c}`' for c in miss['found']) or 'nothing'}"
            )
    return "\n".join(lines) + "\n"


def main() -> None:
    settings = get_settings()
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.embedding_query_prefix)
    report: dict[str, dict[str, Any]] = {}
    with Session(get_engine()) as session:
        chunks = session.scalar(
            select(func.count())
            .select_from(LessonChunk)
            .where(LessonChunk.embedding_model == embedder.model_name)
        )
        if not chunks:
            raise SystemExit("No embedded chunks. Run `uv run python -m tutor.ingest` first.")
        for method in METHODS:
            reranker = LocalReranker() if method == "hybrid_rerank" else None
            ranks: list[int | None] = []
            misses = []
            for question, expected in QUESTIONS:
                hits = rank_chunks(session, embedder, question, method, limit=K, reranker=reranker)
                found = [hit.concept_id for hit in hits]
                rank = first_relevant_rank(found, expected)
                ranks.append(rank)
                if rank is None:
                    misses.append({"question": question, "expected": expected, "found": found})
            report[method] = {"metrics": summarize(ranks), "ranks": ranks, "misses": misses}
            print(method, {k: round(v, 2) for k, v in report[method]["metrics"].items()})
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "retrieval.json").write_text(json.dumps(report, indent=2) + "\n")
    (RESULTS_DIR / "retrieval.md").write_text(to_markdown(report))


if __name__ == "__main__":
    main()
