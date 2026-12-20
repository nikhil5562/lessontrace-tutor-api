# Step 1: FastAPI on PostgreSQL

## What this step built

A web API that stores the 24 course lessons and learner conversations in
PostgreSQL. This sheet focuses on the original data layer. The code you
download already includes all six steps. To try a conversation route, create
a learner and use the bearer token as described in the [API guide](../README.md).
You do not need a Meta key to save a learner message.

## Follow one request

`POST /conversations/{id}/messages` with the body `{"content": "Why?"}`:

1. **Routing.** `tutor/main.py` registers the conversations router. FastAPI
   matches the path to `add_learner_message` in `tutor/routers/conversations.py`.
2. **Validation.** FastAPI parses `{id}` as a UUID and the body as
   `MessageCreate` from `tutor/schemas.py`. An empty `content`, or an id that
   is not a UUID, returns 422 before the function runs.
3. **Dependency.** The `session: SessionDep` parameter makes FastAPI call
   `get_session` in `tutor/db.py`. It opens a database session and starts a
   transaction.
4. **Query.** `_get_or_404` checks both the conversation ID and the
   authenticated learner ID. Missing and unowned conversations both give 404.
5. **Insert.** A `Message` object is added. `session.flush()` sends the
   `INSERT`, and `session.refresh()` reads back the `id` and `created_at`
   that PostgreSQL generated.
6. **Response.** `MessageOut.model_validate(message)` copies the row into a
   Pydantic object. FastAPI turns it into JSON with status 201.
7. **Commit.** When the function returns, `get_session` commits. If the
   function raised, it rolls back and nothing is saved.

## Concepts and where to see them

| Concept | Where | What to understand |
| --- | --- | --- |
| Path, query and body parameters | `tutor/routers/lessons.py` | `{concept_id}` is in the path, `unit` is in the query string, JSON is the body |
| Status codes | `tutor/routers/conversations.py` | 200 read, 201 created, 204 deleted with no body, 404 missing, 422 invalid input, 503 dependency down |
| Pydantic models | `tutor/schemas.py` | `Field(min_length=1)` rejects bad input; `from_attributes=True` lets a model be filled from a database row |
| Dependency injection | `tutor/db.py` | The endpoint asks for a session; FastAPI supplies it; tests swap it |
| Transaction | `get_session` in `tutor/db.py` | All changes in a request are saved together or not at all |
| Connection lifetime | `get_session_factory` in `tutor/db.py` | Endpoints that wait on a slow LLM open a short session per operation instead, so no pooled connection is held across the wait |
| Primary key, foreign key | `tutor/models.py` | `messages.conversation_id` must point at a real conversation |
| `ON DELETE CASCADE` and `SET NULL` | `tutor/models.py` | Deleting a conversation deletes its messages; deleting a lesson keeps the conversation and clears its link |
| Unique constraint | `Lesson.concept_id` | The database refuses two lessons with the same concept |
| Check constraint | `Message.role` | The database refuses a role other than `learner` or `tutor` |
| Index | `messages_conversation_id_idx` | Finds one conversation's messages without reading the whole table |
| Migration | `migrations/versions/0001_lessons_and_conversations.py` | Schema changes are code, in order, in git |
| Upsert | `upsert_lessons` in `tutor/course_loader.py` | Insert, or update if the row exists, so loading twice is safe |
| Eager loading | `selectinload` in `tutor/routers/lessons.py` | Fetches a lesson's sources in one extra query |
| Test isolation | `tests/conftest.py` | Each test runs in a transaction that is rolled back |

## The SQL underneath

SQLAlchemy writes SQL for you. You should be able to write the same thing by
hand. Open a SQL prompt with:

```bash
docker compose exec db psql -U tutor -d tutor
```

Then try these:

```sql
-- Lessons in one unit, in course order (GET /lessons?unit=loops)
SELECT concept_id, title FROM lessons WHERE unit_id = 'loops' ORDER BY position;

-- A lesson with its sources (GET /lessons/break)
SELECT l.title, s.title AS source, s.url
FROM lessons AS l
JOIN lesson_sources AS s ON s.lesson_id = l.id
WHERE l.concept_id = 'break';

-- How many lessons each unit has
SELECT unit_id, count(*) FROM lessons GROUP BY unit_id ORDER BY min(position);

-- Lessons that need for_loop first (prerequisites is an array column)
SELECT concept_id FROM lessons WHERE 'for_loop' = ANY (prerequisites);

-- The upsert the loader runs for each lesson (shortened)
INSERT INTO lessons (concept_id, title, position)
VALUES ('variables', 'Values, names and output', 0)
ON CONFLICT (concept_id) DO UPDATE SET title = EXCLUDED.title, position = EXCLUDED.position
RETURNING id;
```

The last statement fails if you run it as written, because the real table
has more required columns. Read the error, then look at `\d lessons`.

## Break it on purpose

Do these one at a time. Predict what will happen, run it, then undo it.

1. In `tutor/schemas.py`, change `max_length=4000` to `max_length=5`. Run
   `uv run pytest`. Which tests fail, and with which status code?
2. In `tutor/routers/lessons.py`, delete the `order_by(Lesson.position)` call.
   Run the tests. One fails, but the test for the full list still passes.
   Why can you not rely on row order without `ORDER BY`?
3. In `tutor/models.py`, remove `unique=True` from `concept_id`. Run the
   tests. One test fails. What is it protecting you from?
4. On your own local test stack only, stop the database with `docker compose stop db`.
   Compare `GET /health` with `GET /ready`. Start it again with `docker compose start db`.
5. In the SQL prompt, run
   `INSERT INTO messages (conversation_id, role, content) VALUES (gen_random_uuid(), 'learner', 'hi');`
   Which constraint rejects it?

## Rebuild from a blank file

Pick one and write it again without looking:

- `tutor/routers/lessons.py` (two endpoints). The tests in
  `tests/test_lessons.py` tell you when you are done.
- A new endpoint, `GET /lessons/{concept_id}/prerequisites`, that returns the
  summaries of the lessons a learner needs first. Write the test first.

## Interview questions

**What happens when a request body is invalid?**
FastAPI validates it against the Pydantic model before calling the endpoint
and returns 422 with the field and the reason.

**What is the difference between 404 and 422 here?**
422 means the input has the wrong shape, such as an id that is not a UUID.
404 means the input is well formed but nothing with that id exists.

**What is dependency injection, and why use it for the session?**
The endpoint declares what it needs and FastAPI supplies it. Routes using
`SessionDep` share the same commit and rollback behaviour, and tests can
replace the session with one that rolls back.

**What is a transaction?**
A group of statements that either all take effect or none do. The message
insert above is one transaction. A full tutor turn uses several, so it
doesn't keep a database connection open while waiting for the model.

**Why use migrations instead of creating tables from the models at startup?**
A migration records each schema change as a reviewed file that runs once, in
order, on every database. Creating tables from the models cannot change a
table that already exists.

**What does `ON CONFLICT ... DO UPDATE` do, and why does the loader use it?**
It inserts a row, or updates the existing row when the unique key is already
there. That makes the loader idempotent: running it twice gives the same
result as running it once.

**Why is the message role checked in the database when the API already sets it?**
The API is not the only way to write to a database. A constraint holds for
every writer, including scripts and later code.

**What is the N+1 query problem?**
Loading a list of N rows and then running one more query per row for related
data. `selectinload` avoids it by fetching the related rows for all parents
in one query.

**What is an index, and what does it cost?**
A sorted structure that lets the database find rows without scanning the
table. It makes reads faster and writes slightly slower, and it uses disk.

**How are the tests kept independent?**
The suite recreates a dedicated test database. The `session` fixture rolls
back its transaction. Tests of independent commits use their own sessions
and distinct learner records instead.

**The endpoints are `def`, not `async def`. Is that a problem?**
No. FastAPI runs `def` endpoints in a thread pool, which suits a blocking
database driver. Async becomes worth it when one request waits on several
slow network calls, such as model APIs.

**What do the later steps add?**
Learner ownership, rate limits, tracing, a container image and CI.
See [step 6](06_docker_ci_azure.md#what-is-not-production-grade-yet) for
remaining production limitations.
