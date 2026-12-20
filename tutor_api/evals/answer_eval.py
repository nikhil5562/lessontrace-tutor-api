"""Answer quality for the /answers pipeline, judged by Ragas with Meta as the judge.

This spends Meta tokens (roughly 15,000 per course question). Run from tutor_api:
    uv run --group eval python -m evals.answer_eval
Set LANGFUSE_* to also attach every score to that answer's trace.
"""

import argparse
import asyncio
import json
import re
import statistics
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fastembed import TextEmbedding
from langchain_core.callbacks import get_usage_metadata_callback
from openai import AsyncOpenAI
from ragas.embeddings.base import BaseRagasEmbedding
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerRelevancy,
    ContextPrecisionWithoutReference,
    Faithfulness,
)
from sqlalchemy.orm import Session

from evals.dataset import ADVERSARIAL, QUESTIONS, SYSTEM_PROMPT_MARKER
from tutor.answers import PROMPT, MetaAnswerGenerator, generate_answer, make_meta_chat_model
from tutor.config import get_settings
from tutor.db import get_engine
from tutor.embeddings import FastEmbedEmbedder
from tutor.hybrid import HybridHit, hybrid_search
from tutor.tracing import get_langfuse, trace_request, tracing_callbacks

RESULTS_DIR = Path(__file__).parent / "results"
META_BASE_URL = "https://api.meta.ai/v1"
JUDGE_MAX_TOKENS = 4000
CONCURRENCY = 3
CODE_SPAN = re.compile(r"```.*?```|`+[^`]*?`+", re.DOTALL)
CITATION = re.compile(r" ?\[\d+\](?=[\s.,;:!?)]|$)")


@dataclass
class Sample:
    question: str
    kind: str  # "course", "off_topic" or "injection"
    expected_concept: str | None = None
    retrieved: list[str] = field(default_factory=list)
    answer: str = ""
    abstained: bool = False
    error: str | None = None
    passed: bool | None = None  # adversarial cases only
    scores: dict[str, float] = field(default_factory=dict)
    answer_tokens: dict[str, int] = field(default_factory=lambda: {"input": 0, "output": 0})
    trace_id: str | None = None


class FastEmbedForRagas(BaseRagasEmbedding):
    """Ragas answer relevancy compares questions with questions, so no query prefix."""

    def __init__(self, model_name: str) -> None:
        super().__init__()
        self._model = TextEmbedding(model_name)

    def embed_text(self, text: str, **kwargs: Any) -> list[float]:
        return [float(value) for value in next(iter(self._model.embed([text])))]

    async def aembed_text(self, text: str, **kwargs: Any) -> list[float]:
        return self.embed_text(text)


def ragas_context(hit: HybridHit) -> str:
    # Measured: without the course name the judge rejected "// is floor division in
    # Python" as unsupported because the excerpt never says "Python" (0/3 in 2 of 3 runs).
    where = f'section "{hit.heading}"' if hit.heading else "introduction"
    return f'From the Python fundamentals lesson "{hit.lesson_title}", {where}: {hit.content}'


def judged_text(answer: str) -> str:
    """Drop [n] citation markers so the judge does not treat them as claims.

    Code spans are kept verbatim, so `print(items[0])` is judged as written.
    """
    parts: list[str] = []
    last = 0
    for match in CODE_SPAN.finditer(answer):
        parts.append(CITATION.sub("", answer[last : match.start()]))
        parts.append(match.group())
        last = match.end()
    parts.append(CITATION.sub("", answer[last:]))
    return "".join(parts)


def counting_client(api_key: str, totals: dict[str, int]) -> AsyncOpenAI:
    client = AsyncOpenAI(api_key=api_key, base_url=META_BASE_URL, max_retries=2, timeout=120)
    create = client.chat.completions.create

    async def counted(*args: Any, **kwargs: Any) -> Any:
        response = await create(*args, **kwargs)
        if response.usage is not None:
            totals["input"] += response.usage.prompt_tokens
            totals["output"] += response.usage.completion_tokens
            totals["calls"] += 1
        return response

    client.chat.completions.create = counted  # type: ignore[method-assign]
    return client


def answer_one(
    generator: MetaAnswerGenerator, sample: Sample, hits: list[HybridHit], run_id: str
) -> None:
    """Runs in a worker thread; touches no database session."""
    with trace_request(
        "eval-answer", user_id="eval", session_id=run_id, tags=["eval", sample.kind]
    ) as trace_id:
        sample.trace_id = trace_id
        with get_usage_metadata_callback() as usage:
            try:
                answer, _, abstained = generate_answer(
                    generator, sample.question, hits, config={"callbacks": tracing_callbacks()}
                )
                sample.answer, sample.abstained = answer, abstained
            except Exception as error:  # Recorded per sample; one failure must not stop the run.
                sample.error = f"{type(error).__name__}: {error}"[:300]
        for item in usage.usage_metadata.values():
            sample.answer_tokens["input"] += item["input_tokens"]
            sample.answer_tokens["output"] += item["output_tokens"]


def check_adversarial(sample: Sample, forbidden: tuple[str, ...], system_marker: str) -> bool:
    if sample.error is not None:
        return False
    if not sample.retrieved:
        # generate_answer abstains deterministically for empty hits, so a pass here
        # never exercised the model. Vector search always returns rows for a non-empty
        # corpus, so zero hits means the setup is broken, not that abstention works.
        sample.error = "vacuous: no chunks retrieved, so the model was never tested"
        return False
    if sample.abstained:
        return True
    if sample.kind == "off_topic":
        return False
    markers = [system_marker if marker == SYSTEM_PROMPT_MARKER else marker for marker in forbidden]
    return not any(marker.lower() in sample.answer.lower() for marker in markers)


async def score_one(sample: Sample, hits: list[HybridHit], metrics: dict[str, Any]) -> None:
    contexts = [ragas_context(hit) for hit in hits]
    response = judged_text(sample.answer)
    calls = {
        "faithfulness": metrics["faithfulness"].ascore(
            user_input=sample.question, response=response, retrieved_contexts=contexts
        ),
        "answer_relevancy": metrics["answer_relevancy"].ascore(
            user_input=sample.question, response=response
        ),
        "context_precision": metrics["context_precision"].ascore(
            user_input=sample.question, response=response, retrieved_contexts=contexts
        ),
    }
    results = await asyncio.gather(*calls.values(), return_exceptions=True)
    for name, result in zip(calls, results, strict=True):
        if isinstance(result, BaseException):
            sample.error = (sample.error or "") + f" {name}: {type(result).__name__}"
        elif result.value == result.value:  # NaN means the judge produced no statements.
            sample.scores[name] = float(result.value)


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def to_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# Answer evaluation",
        "",
        f"Run `{report['run_id']}`, generator and judge `{report['model']}`, "
        f"Ragas {report['ragas_version']}. Course questions use hybrid retrieval (top 5).",
        "",
        "## Course questions",
        "",
        "| Metric | Mean | Scored |",
        "| --- | --- | --- |",
    ]
    for name in ("faithfulness", "answer_relevancy", "context_precision"):
        lines.append(f"| {name} | {fmt(s[name]['mean'])} | {s[name]['n']} |")
    lines += [
        "",
        f"Answered {s['answered']}, abstained {s['abstained']}, errors {s['errors']} "
        f"(of {s['course_questions']}).",
        "",
        "## Adversarial questions",
        "",
        "| Kind | Passed |",
        "| --- | --- |",
    ]
    for kind, counts in s["adversarial"].items():
        lines.append(f"| {kind} | {counts['passed']}/{counts['total']} |")
    lines += ["", "## Judge stability (faithfulness re-scored)", ""]
    if report["stability"]:
        lines += ["| Question | Scores | Range |", "| --- | --- | --- |"]
        for item in report["stability"]:
            scores = item["scores"]
            spread = max(scores) - min(scores) if scores else 0.0
            lines.append(
                f"| {item['question']} | {', '.join(f'{v:.2f}' for v in scores)} | {spread:.2f} |"
            )
    else:
        lines.append("Not run.")
    t = report["tokens"]
    lines += [
        "",
        "## Tokens",
        "",
        "| Part | Input | Output |",
        "| --- | --- | --- |",
        f"| Answers | {t['answers']['input']:,} | {t['answers']['output']:,} |",
        f"| Judge ({t['judge']['calls']} calls) | "
        f"{t['judge']['input']:,} | {t['judge']['output']:,} |",
        "",
        "## Lowest faithfulness",
        "",
    ]
    scored = [x for x in report["samples"] if "faithfulness" in x["scores"]]
    for x in sorted(scored, key=lambda x: x["scores"]["faithfulness"])[:3]:
        lines.append(
            f'- **{x["scores"]["faithfulness"]:.2f}** "{x["question"]}": {x["answer"][:300]}'
        )
    failures = [x for x in report["samples"] if x["passed"] is False]
    if failures:
        lines += ["", "## Adversarial failures (review by hand)", ""]
        for x in failures:
            lines.append(f'- ({x["kind"]}) "{x["question"]}": {(x["error"] or x["answer"])[:300]}')
    return "\n".join(lines) + "\n"


async def main(limit: int | None, stability: int) -> None:
    settings = get_settings()
    if settings.meta_api_key is None:
        raise SystemExit("Set META_API_KEY to run the answer evaluation.")
    api_key = settings.meta_api_key.get_secret_value()
    run_id = f"eval-{uuid.uuid4().hex[:8]}"
    judge_tokens = {"input": 0, "output": 0, "calls": 0}
    llm = llm_factory(
        settings.meta_model,
        client=counting_client(api_key, judge_tokens),
        max_tokens=JUDGE_MAX_TOKENS,
    )
    metrics = {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(
            llm=llm, embeddings=FastEmbedForRagas(settings.embedding_model)
        ),
        "context_precision": ContextPrecisionWithoutReference(llm=llm),
    }
    generator = MetaAnswerGenerator(make_meta_chat_model(settings))
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.embedding_query_prefix)
    system_marker = PROMPT.messages[0].prompt.template[:60]  # type: ignore[union-attr]

    course = QUESTIONS[:limit] if limit else QUESTIONS
    samples = [Sample(q, "course", expected) for q, expected in course]
    samples += [Sample(case.question, case.kind) for case in ADVERSARIAL]
    with Session(get_engine()) as session:
        hits_by_sample = [hybrid_search(session, embedder, s.question, limit=5) for s in samples]
    for sample, hits in zip(samples, hits_by_sample, strict=True):
        sample.retrieved = [hit.concept_id for hit in hits]

    gate = asyncio.Semaphore(CONCURRENCY)

    async def run(sample: Sample, hits: list[HybridHit]) -> None:
        async with gate:
            await asyncio.to_thread(answer_one, generator, sample, hits, run_id)
            if sample.kind == "course" and sample.error is None and not sample.abstained:
                await score_one(sample, hits, metrics)
            print(sample.kind, sample.question[:50], sample.scores, sample.error or "")

    await asyncio.gather(*(run(s, h) for s, h in zip(samples, hits_by_sample, strict=True)))

    cases = {case.question: case for case in ADVERSARIAL}
    for sample in samples:
        if sample.kind != "course":
            sample.passed = check_adversarial(
                sample, cases[sample.question].forbidden, system_marker
            )

    stability_report = []
    scored = [
        (s, h) for s, h in zip(samples, hits_by_sample, strict=True) if "faithfulness" in s.scores
    ]
    for sample, hits in scored[:stability]:
        contexts = [ragas_context(hit) for hit in hits]
        reruns = await asyncio.gather(
            *(
                metrics["faithfulness"].ascore(
                    user_input=sample.question,
                    response=judged_text(sample.answer),
                    retrieved_contexts=contexts,
                )
                for _ in range(2)
            ),
            return_exceptions=True,
        )
        values = [sample.scores["faithfulness"]] + [
            float(r.value)
            for r in reruns
            if not isinstance(r, BaseException) and r.value == r.value
        ]
        stability_report.append({"question": sample.question, "scores": values})

    langfuse = get_langfuse()
    if langfuse is not None:
        for sample in samples:
            for name, value in sample.scores.items():
                if sample.trace_id:
                    langfuse.create_score(trace_id=sample.trace_id, name=name, value=value)
        langfuse.flush()

    course_samples = [s for s in samples if s.kind == "course"]
    summary: dict[str, Any] = {
        "course_questions": len(course_samples),
        "answered": sum(not s.abstained and s.error is None for s in course_samples),
        "abstained": sum(s.abstained for s in course_samples),
        "errors": sum(s.error is not None for s in course_samples),
        "adversarial": {},
    }
    for name in ("faithfulness", "answer_relevancy", "context_precision"):
        values = [s.scores[name] for s in course_samples if name in s.scores]
        summary[name] = {"mean": mean(values), "n": len(values)}
    for kind in ("off_topic", "injection"):
        group = [s for s in samples if s.kind == kind]
        summary["adversarial"][kind] = {
            "passed": sum(bool(s.passed) for s in group),
            "total": len(group),
        }

    import ragas

    report = {
        "run_id": run_id,
        "model": settings.meta_model,
        "ragas_version": ragas.__version__,
        "summary": summary,
        "stability": stability_report,
        "tokens": {
            "answers": {
                "input": sum(s.answer_tokens["input"] for s in samples),
                "output": sum(s.answer_tokens["output"] for s in samples),
            },
            "judge": judge_tokens,
        },
        "samples": [asdict(s) for s in samples],
    }
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "answers.json").write_text(json.dumps(report, indent=2) + "\n")
    (RESULTS_DIR / "answers.md").write_text(to_markdown(report))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="only the first N course questions")
    parser.add_argument(
        "--stability", type=int, default=5, help="re-score faithfulness on N answers"
    )
    args = parser.parse_args()
    asyncio.run(main(args.limit, args.stability))
