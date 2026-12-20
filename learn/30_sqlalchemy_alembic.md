# Lesson 30 — SQLAlchemy and Alembic

## Why this exists

Raw SQL in strings has no type checking, no editor help, and a catastrophic
injection risk if values are glued in carelessly. **SQLAlchemy** is Python's
database layer: tables become classes, rows become objects, queries become
typed Python — with values safely separated from SQL by construction.
**Alembic** is its migration tool: the schema's evolution written as versioned
Python files, so "what shape should the tables be" is code, reviewed and
deployed like everything else. This is the last foundational note — after it,
the study sheets are readable end to end.

## The picture: the bilingual translator and the blueprint history

```python
class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int]
    role: Mapped[str]
    content: Mapped[str]
```

```text
   SQLAlchemy = the translator:

   your Python                        the database
   session.add(Message(...))   ──▶    INSERT INTO messages ...
   session.scalars(select...)  ◀──    SELECT ... → row → OBJECTS
        │
        you never write SQL strings for everyday work;
        values never get glued into SQL text (injection-safe by design)

   Alembic = the blueprint history:

   0001_create_tables.py      "build the first shape"
   0002_lesson_chunks.py      "add the chunks table"
   0003_usage.py              "add token accounting"
        │
        alembic upgrade head  — the librarian applies every
        blueprint in order; the database's shape is never improvised
```

The everyday moves:

```python
with Session(engine) as session, session.begin():
    session.add(Message(conversation_id=3, role="learner", content="hi"))
    # begin()+block-end = the transaction: everything inside or nothing

with Session(engine) as session:
    rows = session.scalars(
        select(Message).where(Message.conversation_id == 3)
    ).all()                              # a list of Message OBJECTS
```

Reads use their own short session too — never reuse a closed one, so the
connection always returns to the pool (the lesson-22 guarantee).

1. **`select()` builds the query in Python** — `where`, ordering, limits as
   typed expressions with editor completion.
2. **The session is the unit of work** — collect changes, commit them as one
   transaction: all-or-nothing. Half-finished writes are impossible.
3. **`with` + `begin()`** — lesson 22's guarantee machine, applied to the
   most leak-prone resource in the stack.

## Link to what you know

Classes (19) — rows as objects. Type hints (20) — columns declared with types.
`with` (22) — sessions and transactions. SQL (28) — the same concepts wearing
Python clothes. A `with Session(...)` block lets you end database work
before waiting for a model response. Almost nothing new;
everything assembled.

## Simulate by hand

```python
with Session(engine) as session, session.begin():
    session.add(Message(conversation_id=3, role="learner", content="hi"))
    raise ValueError("boom")
```

| Question | Your answer |
| --- | --- |
| Does the insert reach the database? | ? |
| What state is the table in afterwards? | ? |
| What lesson-22 guarantee is at work? | ? |

## Code last

Rework your sqlite todo storage (lesson 28) through SQLAlchemy: declare a
`Task` model class, insert three tasks as objects, query with `select` and
`where` as Python. Feel the difference: no SQL strings, results are objects
with attributes.

## Break it on purpose

The injection lesson — the reason SQLAlchemy matters most:

```python
# NEVER: name = input(); db.execute(f"SELECT * FROM students WHERE name = '{name}'")
# input: ' OR '1'='1   →  the query returns ALL students. worse inputs delete tables.
```

SQLAlchemy's parameter passing sends values separately from the query text —
the database can never mistake a value for instructions. This is THE classic
web security hole (SQL injection), and the ORM closes it by design.

## In LessonTrace

Everything database-shaped in the project is this lesson:

- `tutor/models.py` — the table classes; `tutor/db.py` — engine, session
  factory, and the `with`-per-operation discipline.
- `migrations/versions/` — Alembic blueprints 0001-0003+: the schema's entire
  evolution as reviewed code. `alembic upgrade head` runs at deploy time.
- The pgvector column type inside a migration — even the vector-search
  machinery rides on this same layer.
- Interview line: "migrations are schema-as-code: the database shape is
  reproducible from zero in any environment, reviewed in PRs, and applied
  identically in dev, CI and production."

## Practice exercise

The capstone before the study sheets: extend your todo_api (lesson 27) to
store tasks in a real database through SQLAlchemy — the in-memory list
disappears, endpoints open short sessions per operation (the lesson 22
pattern!). Verify restart-survival: stop the server, restart, tasks still
there. You have now built the miniature shape of LessonTrace itself.

## Check questions

1. How does an ORM close the SQL-injection hole — what changes about how
   values travel to the database?
2. What does the transaction guarantee (begin/commit) protect against —
   describe a concrete half-finished-write disaster it prevents.
3. Why version the schema in migration files instead of creating tables by
   hand once — what happens when a new teammate or a new environment appears?
