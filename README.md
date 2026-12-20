# LessonTrace Tutor API

A standalone Python tutor backend. It searches 24 lessons, answers questions
with numbered sources, and can run short Python examples in a restricted
WebAssembly environment. You do not need a frontend or another repository.

**[Start learning](learn/README.md)** · [Run the API](tutor_api/README.md) ·
[Study the six layers](tutor_api/study/README.md) ·
[Practice an interview](tutor_api/study/interview.md)

## Follow one question

Suppose a learner asks **“Why is `7 // 2` equal to 3?”** There are two ways
to answer it. A one-shot answer always starts with a search. A conversation
lets the model choose tools, for example to check the expression in Python.

```mermaid
flowchart TD
    Q[Learner question] --> F[FastAPI: validate input, identity and usage]
    F --> A[POST /answers]
    F --> T[Conversation tutor]
    A --> R[Hybrid lesson search]
    R --> G[LangChain: question + excerpts to Meta]
    G --> C[Check citation IDs against retrieved excerpts]
    T --> L[LangGraph: choose next action]
    L -->|Search tool| S[Hybrid lesson search]
    L -->|Code tool| W[WASI Python runner]
    S --> L
    W --> L
    L -->|Finish| C
    C --> O[Response with sources when cited]
```

The source material is already here: [catalog](course_content/catalog.json)
and [lesson files](course_content/python-fundamentals-v2/). The loader checks
the lesson hashes, then ingestion splits the text and stores FastEmbed vectors
in PostgreSQL with pgvector. Search combines exact terms (BM25) and meaning
(vector similarity) by rank. Sending retrieved text to a language model is
called **retrieval-augmented generation (RAG)**. This is not model training.

The agent can use up to three tool rounds. The server checks that citation
numbers exist, not that every sentence is true. Learner-owned conversations,
rate limits and token reservations are stored in PostgreSQL. Langfuse tracing
is optional.

## Try it with Docker — no paid model key needed

Install Docker with Compose v2 or newer. From this repository's root:

```bash
cd tutor_api
docker compose --profile app up -d --wait --build
```

The first build downloads the runtime and models. The release container
migrates the database and indexes the lessons. Open [interactive API docs](http://127.0.0.1:8000/docs)
or try [a hybrid search](http://127.0.0.1:8000/search/hybrid?q=integer%20division&limit=3).
Look for `concept_id`, `heading` and `content` in the results. These are
retrieved passages, **not** a generated answer.

Stop with `docker compose --profile app down` in the same folder. This keeps
your database volume. See the [setup guide](tutor_api/README.md) for local
Python development, tests, learner tokens, alternative ports and optional
Meta credentials. Only `/answers` and conversational tutor replies require
the model key during normal use. Do not commit keys or learner tokens.

## Evidence and limits

| Question | Result on the [24-question benchmark](tutor_api/evals/results/retrieval.md) |
| --- | --- |
| Which put the intended lesson first? | Hybrid 19/24, vector 17/24, hybrid with reranking 15/24. Reranking is opt-in. |
| Which found it anywhere in five passages? | Vector 22/24 vs hybrid 20/24. A better first result did not guarantee better coverage. |

The [saved answer evaluation](tutor_api/evals/results/answers.md) measured
**0.98 mean faithfulness across 18 scored answers**, not 98% accuracy.
Two questions had insufficient evidence according to the model, three
responses could not be parsed and one grading call failed. The same model
generated and judged the answers. [Study the follow-up experiment](tutor_api/study/05_evaluation_tracing.md#what-the-evaluation-caught)
before interpreting this historical baseline. It tested the answer pipeline,
not the agent's ability to choose tools.

## Where to go next

| Folder | What lives here |
| --- | --- |
| [learn](learn/) | 30 beginner lessons for **you**, from Python to SQL, plus a [practice plan](learn/path.md) |
| [course_content](course_content/) | The 24 Python lessons the **tutor searches**; not your study sequence |
| [tutor_api/study](tutor_api/study/) | Six guided code walkthroughs, rebuild tasks and interview practice |
| [tutor_api/tutor](tutor_api/tutor/) | FastAPI routes, database, retrieval, model calls, agent and sandbox |
| [tutor_api/tests](tutor_api/tests/) and [evals](tutor_api/evals/) | Automated tests, questions and measured results |
| [GitHub Actions](.github/workflows/) and [Azure setup](tutor_api/infra/README.md) | CI and a manual deployment workflow; no live deployment is implied |
