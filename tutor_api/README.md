# LessonTrace Tutor API

This is the setup and API reference. [Start with the overview](../README.md)
or the [beginner lessons](../learn/README.md) if you are here to study.
The service reads its own [catalog](../course_content/catalog.json) and
checks all 24 lesson files against their manifest before syncing PostgreSQL.

| Step | Adds | Status |
| --- | --- | --- |
| 1 | FastAPI service on PostgreSQL, migrations, tests, Docker Compose | Done |
| 2 | Lesson chunks with embeddings in pgvector, search by meaning | Done |
| 3 | Hybrid search and answers with citations (LangChain) | Done |
| 4 | Tutor agent with tools and safeguards (LangGraph) | Done |
| 5 | Evaluation report and tracing (Ragas, Langfuse) | Done |
| 6 | Container image, CI and Azure deployment workflow | Configured; deployment is manual |

Study notes for each step are in [`study/`](study/README.md).

## Run it

For the simplest demo, skip to [Run in Docker](#run-in-docker). For development,
use [Docker](https://docs.docker.com/get-started/) and
[uv](https://docs.astral.sh/uv/) in a Linux terminal (WSL2 on Windows).
The sandbox worker uses Unix resource limits. Run these from `tutor_api/`.
Use either the development server or the Docker API, not both on port 8000.

```bash
docker compose up -d --wait             # PostgreSQL on localhost:5432
uv sync --frozen                        # Python 3.12 and the locked dependencies
uv run python scripts/fetch_python_wasm.py # pinned CPython WASI runtime for /run
uv run alembic upgrade head             # create the tables
uv run python -m tutor.course_loader    # load the 24 lessons
uv run python -m tutor.ingest           # chunk and embed them (downloads a 65 MB model once)
uv run uvicorn tutor.main:app --reload  # http://127.0.0.1:8000/docs
```

The defaults match `docker-compose.yml`. To point at another database, copy
`.env.example` to `.env` and edit it. The runtime fetch script verifies the
pinned archive checksum and installs `python.wasm` into the ignored `.wasi/`
directory. `POST /answers` and the tutor endpoint need `META_API_KEY`; search,
`POST /run`, and the lesson endpoints do not need a model key. Set the key
before starting the server if you plan to use the paid endpoints.

In a second terminal in `tutor_api/`, create a learner once and keep the bearer token private. Only its
SHA-256 hash is stored in the database:

```bash
TOKEN="$(uv run python -m tutor.create_learner "Ada")"
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"What does // do in Python?"}' \
  http://127.0.0.1:8000/answers
```

Learner tokens are printed once by `tutor.create_learner`; save the token
securely before closing the shell. Authentication is required for answers,
code execution, reranking, and all conversation routes. Health, readiness,
lessons, and search without reranking remain public.

## Run in Docker

From `tutor_api/`, build the production image and start PostgreSQL, the
one-shot release step, and the API:

```bash
docker compose --profile app up -d --wait --build
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
curl 'http://127.0.0.1:8000/search?q=python+list&limit=2'
docker compose exec -T api id
```

If another stack already uses the default ports, set `TUTOR_DB_PORT=15432`
and `TUTOR_API_PORT=18000` in an ignored `.env` before starting Compose.
Then visit `http://127.0.0.1:18000/docs`. Containers still use their internal
ports. For host-side development with a custom database port, also update
`DATABASE_URL` in `.env` and export `TEST_DATABASE_URL` in the shell with the
matching port and a separate database name ending in `_test`.

The image uses Python 3.12, runs as UID 10001 with a writable home, and
includes the checksum-pinned WASI runtime and both FastEmbed models. Model
files use `MODEL_CACHE_DIR=/app/models` and are fetched during the build
rather than on the first API request. `GET /health` is liveness and does not
contact PostgreSQL; `GET /ready` is readiness and runs `SELECT 1`.

The `release` service applies migrations, loads course records, then embeds
changed chunks before the API starts. It is safe to re-run:

```bash
docker compose --profile app run --rm release
```

To create a learner inside the running API container, save the printed token
and use it for protected endpoints:

```bash
TOKEN="$(docker compose exec -T api python -m tutor.create_learner Ada)"
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"code":"print(1+1)"}' \
  http://127.0.0.1:8000/run
```

Compose passes optional `META_API_KEY` and `LANGFUSE_*` values from the host
environment. Tracing remains off when its keys are empty. When using a
Langfuse instance outside the Compose network, set `LANGFUSE_HOST` to an
address the API container can reach; `localhost` inside a container is the
container itself.

## Check it

```bash
uv run pytest         # needs the database container running; model tests download local models
uv run pytest -m "not model"   # the same, without tests that load local models
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

The suite uses its own `tutor_test` database, separate from the development
database and the lessons you loaded there.

## CI

`.github/workflows/tutor-api-ci.yml` runs on pull requests and pushes to
`main` when Tutor API, course data, the catalog, or container/workflow files
change. The test job uses PostgreSQL 17 with pgvector and runs migrations,
Ruff, mypy, and the full pytest suite. Tests use fakes for provider calls and
need no Meta or Langfuse credentials. The dependent image job builds the
container, starts the Compose app profile, and smoke-tests liveness, readiness,
and retrieval.

## Deploy to Azure

Deployment is manual through the `production` GitHub environment and uses
GitHub OIDC instead of a stored Azure client secret. The Bicep template
provisions the Container Apps environment, ACR, PostgreSQL Flexible Server,
managed identity, API, and release job. Follow
[`infra/README.md`](infra/README.md) for one-time identity setup, workflow
variables and secrets, the two-phase image bootstrap, estimated costs, and
teardown. The GitHub runner builds an image, pushes it to ACR, runs the release
job, updates the app, and smoke-tests the public HTTPS endpoints. Pull requests
never deploy.

## Endpoints

| Method and path | Purpose | Success | Errors |
| --- | --- | --- | --- |
| `GET /health` | Is the API process alive? | 200 | — |
| `GET /ready` | Can the API reach PostgreSQL? | 200 | 503 |
| `GET /lessons?unit=loops` | Lessons in course order, optionally one unit | 200 | 422 |
| `GET /lessons/{concept_id}` | One lesson with its text and sources | 200 | 404 |
| `GET /search?q=...&limit=5&unit=loops` | Lesson chunks closest in meaning to the question | 200 | 422 |
| `GET /search/hybrid?q=...&limit=5&unit=loops&rerank=false` | BM25 and vector results fused with RRF | 200 | 422 |
| `GET /search/hybrid?q=...&rerank=true` 🔒 | Rerank candidates with a local cross-encoder | 200 | 401, 422, 429, 502 |
| `POST /answers` 🔒 | Answer from up to five lesson excerpts with server-resolved citations | 200 | 401, 422, 429, 502, 503 |
| `POST /run` 🔒 | Execute a short Python snippet in the WASI sandbox | 200 | 401, 422, 429, 503 |
| `POST /conversations` 🔒 | Start a learner-owned conversation, optionally about a lesson | 201 | 401, 404, 422 |
| `GET /conversations/{id}` 🔒 | One learner's conversation and messages | 200 | 401, 404, 422 |
| `POST /conversations/{id}/messages` 🔒 | Store a learner message | 201 | 401, 404, 422 |
| `POST /conversations/{id}/tutor` 🔒 | Run the bounded LangGraph tutor for an owned conversation | 200 | 401, 404, 422, 429, 502, 503 |
| `DELETE /conversations/{id}` 🔒 | Delete an owned conversation and its messages | 204 | 401, 404, 422 |

The lock marks endpoints that require `Authorization: Bearer <token>`.
Requests to another learner's conversation return 404 so ownership is not
disclosed. The step-4 ownership migration deletes old step-3 development
conversations, which had no learner owner; back up any data you need before
applying it.

For example, `GET /search/hybrid?q=integer%20division&limit=5` uses BM25
keyword matches and vector matches, then combines their ranks with reciprocal
rank fusion. It does not load or call a reranker by default. Add
`&rerank=true` and a learner bearer token to run the local MS MARCO
cross-encoder. Its model (about 80 MB) downloads on first use if not cached.

`POST /answers` accepts a question and optional unit:

```json
{"question": "What does // do in Python?", "unit": "fundamentals"}
```

The response contains inline `[n]` citations and matching citation objects.
The server maps each citation ID to the retrieved chunk; the model never
chooses chunk IDs or lesson URLs:

```json
{
  "answer": "The // operator performs floor division [1].",
  "citations": [
    {
      "id": 1,
      "chunk_id": 12,
      "concept_id": "arithmetic",
      "lesson_title": "Numbers and arithmetic",
      "heading": "Division",
      "excerpt": "The // operator performs floor division...",
      "lesson_path": "/lessons/arithmetic"
    }
  ],
  "insufficient_context": false
}
```

Without `META_API_KEY`, `/answers` returns 503. Provider, parsing, or citation
validation failures return 502 with a generic message. Request-specific
content sent to Meta is only the question and up to five retrieved lesson
excerpts (alongside fixed tutor instructions); no conversation history is
sent. Include a learner token:

```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"What does // do in Python?"}' \
  http://127.0.0.1:8000/answers
```

## Evaluation and tracing

Retrieval evaluation uses the seeded development database and local embedding
models; it does not call Meta. The answer evaluation uses Meta both to generate
answers and as the Ragas judge. Set the Meta key only in your local shell:

```bash
export META_API_KEY="<your Meta API key>"
export LANGFUSE_PUBLIC_KEY="<project public key>"
export LANGFUSE_SECRET_KEY="<project secret key>"
export LANGFUSE_HOST="http://localhost:3000"
uv run python -m evals.retrieval_eval
uv run python -m evals.answer_eval --limit 2 --stability 1  # smoke run
uv run python -m evals.answer_eval                          # full run, once
```

The measured smoke run used about 87,000 combined input/output tokens. The
24-question full run used 655,489 tokens (281,923 input and 373,566 output
across answer generation and judging). These are observed token totals, not a
fixed dollar estimate; provider pricing and model output can change. Results
are written to `evals/results/retrieval.{json,md}` and
`evals/results/answers.{json,md}`.

Ragas 0.4.4 resolves with `instructor==1.17.0`. The requested lock upgrade
could not select a newer OpenAI package: Instructor requires `jiter<0.15`,
while OpenAI versions newer than 3.56 require `jiter>=0.16`. The lock therefore
retains `openai==3.3.0`.

Tracing is disabled unless both `LANGFUSE_PUBLIC_KEY` and
`LANGFUSE_SECRET_KEY` are set. The default host is `http://localhost:3000`;
the commented settings are in `.env.example`. For a local self-host, use the
[official Langfuse Compose setup](https://github.com/langfuse/langfuse). Bind
the web service to `127.0.0.1:3000` and change the Langfuse Postgres host port
to `127.0.0.1:5433` so it does not collide with the Tutor API database on
5432. Headless initialization uses these variables in the Compose `.env`:

```dotenv
LANGFUSE_INIT_ORG_ID=<organization id>
LANGFUSE_INIT_PROJECT_ID=<project id>
LANGFUSE_INIT_PROJECT_PUBLIC_KEY=<local project public key>
LANGFUSE_INIT_PROJECT_SECRET_KEY=<local project secret key>
LANGFUSE_INIT_USER_EMAIL=<local user email>
LANGFUSE_INIT_USER_NAME=<local user name>
LANGFUSE_INIT_USER_PASSWORD=<local development password>
```

Keep the Compose `.env` private. For Langfuse Cloud, use the project keys and
the host for your Cloud region instead of the local host. Langfuse receives
learner questions, conversation text, retrieved excerpts, and code sent to the
tutor; use a self-hosted instance for this local project unless you have
approval to send that data to a hosted service.

`POST /run` also requires a bearer token:

```bash
curl -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"code":"print(sum(range(10)))"}' \
  http://127.0.0.1:8000/run
```

The response has `exit_code`, `stdout`, `stderr`, `stopped`, and `truncated`
fields. The request is limited to 4,000 code characters. Each execution is a
single WASI child process with a 256 MiB memory limit, 30-billion fuel budget,
five-second wall-clock timeout, and 4,000-character output caps. A timeout
preserves output already flushed by the script (e.g. `print("step 1", flush=True)`).
The guest has
no network access. Its preopened directories are a read-only runtime library
and a read-only per-run working directory containing the program.
Run `scripts/fetch_python_wasm.py` before using this endpoint.

Start a conversation and ask the tutor with the same token:

```bash
curl -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Division"}' http://127.0.0.1:8000/conversations
CONVERSATION_ID="paste-id-from-first-response"
curl -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"content":"Can you explain floor division?"}' \
  "http://127.0.0.1:8000/conversations/$CONVERSATION_ID/tutor"
```

The tutor searches up to four excerpts per search tool call, can run code in
the same sandbox, and stores its cited sources and tool summaries with the
tutor message. Its response includes the saved `message`, resolved
`citations[]`, summarized `tool_calls[]`, and summed `usage` token counts.

Default budget settings are `RATE_LIMIT_PER_MINUTE=10`,
`DAILY_TOKEN_BUDGET=60000`, `ANSWER_TOKEN_RESERVATION=6000`, and
`TUTOR_TOKEN_RESERVATION=12000`. `/answers` and tutor turns reserve a fixed
amount per request and settle to the provider's reported usage after success.
`/run` and reranking count against the request-rate limit but reserve zero tokens. These
are per-request reservations, not a promise of per-token billing enforcement.
Request and token reservations are stored in PostgreSQL. A learner-row
`SELECT ... FOR UPDATE` serializes concurrent reservations, so the limits are
shared across API replicas rather than multiplied by local in-memory counters.
The answer model's completion ceiling is controlled by
`META_MAX_COMPLETION_TOKENS` (default 4000).

## Layout

| Path | Contents |
| --- | --- |
| `tutor/config.py` | Settings read from the environment or `.env` |
| `tutor/db.py` | Engine, request sessions and short-lived sessions for model-backed routes |
| `tutor/models.py` | The seven tables as SQLAlchemy classes |
| `tutor/schemas.py` | Request and response shapes as Pydantic classes |
| `tutor/routers/` | The endpoints, one file per resource |
| `tutor/course_loader.py` | Reads the frozen lessons and upserts them |
| `tutor/chunking.py` | Cuts a lesson into chunks at headings, paragraphs and code blocks |
| `tutor/embeddings.py` | Turns text into vectors with a local model |
| `tutor/ingest.py` | Chunks and embeds every lesson, skipping unchanged chunks |
| `tutor/search.py` | Orders chunks by cosine distance to a question |
| `tutor/agent.py` | Explicit LangGraph state machine and custom tool dispatch |
| `tutor/sandbox.py` | Child-process boundary for the WASI Python runtime |
| `tutor/budget.py` | Serialized rate reservations and daily token accounting |
| `migrations/` | Alembic migrations that create the schema |
| `tests/` | pytest tests against a real PostgreSQL |
| `infra/` | Resource-group Bicep template and deployment instructions |

## Known limits

- Bearer tokens are stored as SHA-256 hashes. The original token is shown
  once by `tutor.create_learner`; losing it requires creating a new learner.
- The migration that adds learner ownership deletes step-3 development
  conversations because they have no owner.
- On the 24 retrieval questions, vector-only search puts the right lesson
  first 0.71 of the time and in the top three 0.83 of the time. BM25+vector
  reciprocal rank fusion improves hit@1 to 0.79 with hit@3 at 0.83. An
  off-the-shelf cross-encoder reduced hit@1 to 0.62, so reranking is opt-in.
- Answer and tutor endpoints need a Meta API key. Embeddings, optional
  reranking, and Python execution use local runtimes.
- Sandbox execution isolates Python through WASI and a child-process wall
  timeout, but it is not an OS container. Fuel does not limit a blocking host
  call; the wall-clock timeout is required.
- The sandbox starts a separate WASI child for each run (roughly 0.3 seconds
  of process overhead), so it is intended for short snippets rather than
  long-running programs or persistent sessions.
- Rate and token limits reserve per request, not per generated token. Failed
  calls with reported usage settle that usage; failures without reported usage
  keep the reservation. PostgreSQL records and learner-row locks are shared by replicas.
- Only the lesson text and its source anchors are loaded. Quizzes, exercises
  and reference answers stay in the frozen files and are not exposed.
