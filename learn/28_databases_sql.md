# Lesson 28 — Databases and SQL

## Why this exists

Files (lesson 17) don't scale: they corrupt under simultaneous writers, they
can't answer "give me all messages from learner 7" without reading everything,
and they vanish when a server restarts on another machine. A **database** is a
program whose entire job is correct, concurrent, queryable storage.
**PostgreSQL** is the industry's default, and **SQL** is the question language
every database speaks. You don't read data out — you *declare what you want*
and the database finds it.

## The picture: the library with a librarian

```text
   a TABLE = one kind of index-card box, every card same shape

   learners                       messages
   ┌────┬───────┬────────┐        ┌────┬────────┬──────────┬───────┐
   │ id │ name  │ token  │        │ id │ conv_id│ role     │content│
   ├────┼───────┼────────┤        ├────┼────────┼──────────┼───────┤
   │ 1  │ Sam   │ abc…   │        │ 1  │ 3      │ learner  │what…  │
   │ 2  │ Asha  │ def…   │        │ 2  │ 3      │ tutor    │// is… │
   └────┴───────┴────────┘        └────┴────────┴──────────┴───────┘

   columns = the fields     rows = the cards     id = each card's number

   SQL = instructions to the librarian:

   SELECT content FROM messages WHERE conv_id = 3 AND role = 'learner';
       "librarian, bring me the content of every card in messages
        where conv_id is 3 and the role is learner"
```

The five everyday instructions:

```sql
SELECT name FROM learners WHERE id = 1;          -- read, filtered
INSERT INTO learners (name, token) VALUES ('Bo', 'xyz');   -- add a card
UPDATE learners SET name = 'Bobby' WHERE id = 3;           -- change cards
DELETE FROM learners WHERE id = 3;                         -- remove cards
SELECT * FROM messages WHERE conv_id = 3 ORDER BY id;      -- ordered read
```

Rules:

1. **WHERE is the filter** — rows that match come back, others don't. It reads
   like the `if` conditions you know.
2. **id columns + foreign keys** link tables: `messages.conv_id` points at a
   conversation's id — nested data (lesson 9) flattened into tables.
3. The database enforces shapes: a column declared integer refuses text —
   in PostgreSQL, strictly. (Honest exception: sqlite, the practice tool below,
   is lenient by default and may accept text in numeric columns. Production
   databases enforce; don't learn the habit from sqlite's leniency.)
4. Concurrent access is the database's problem, not yours — hundreds of
   learners at once, no corruption. This alone justifies its existence.

## Link to what you know

A table row is a dict (lesson 8) with enforced keys. A table is a list of such
dicts. SQL's WHERE is lesson 13's filtering applied to storage. The "shared
state" problem async raised (lesson 23) is exactly what the database solves:
many tasks, one correct librarian.

## Simulate by hand

Given the tables above:

| Query | Result rows |
| --- | --- |
| `SELECT role FROM messages WHERE conv_id = 3` | ? |
| `SELECT * FROM learners WHERE token = 'abc…'` | ? |
| `DELETE FROM messages WHERE id = 1` — then repeat the first query | ? |

## Code last

PostgreSQL in practice runs in Docker (next lesson) — for today, Python has a
built-in database, sqlite3, speaking the same SQL:

```python
import sqlite3
db = sqlite3.connect("school.db")
db.execute("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT)")
db.execute("INSERT INTO students (name) VALUES ('Sam')")
for row in db.execute("SELECT * FROM students"):
    print(row)
db.commit()
```

Run it twice — the second run shows duplicates (two Sam rows!). Then add a
WHERE to the insert logic or DELETE first — feel the need for constraints.

## Break it on purpose

```sql
SELECT * FROM students WHERE nam = 'Sam';
```

`OperationalError: no such column: nam` — the librarian checks spelling too.
Unlike dicts' KeyError at lookup, SQL checks the whole instruction before
running.

## In LessonTrace

- **PostgreSQL + pgvector** stores everything: learners, conversations,
  messages, lesson chunks — and the vector embeddings that power meaning-based
  search (sheet 02 explains the vector part).
- **Alembic migrations**: the tables' shapes are versioned in code
  (`migrations/versions/`) — the database schema evolves through the same
  PR-and-CI discipline as the rest.
- **The pool**: a small set of shared connections the server reuses — because
  opening connections is expensive. Hold them only for the database work,
  not while waiting for an AI response.
- Interview line: "the database owns correctness under concurrency — my code
  holds no state between requests, which is what makes the API horizontally
  scalable."

## Practice exercise

Design on paper the tables for your todo_api (lesson 27): what columns does
`tasks` need? What type is each? If users existed, how would tasks link to
them? Then implement it in sqlite3: create, insert three tasks, SELECT with
WHERE done = 0, UPDATE one to done, DELETE one. Print after each step.

## Check questions

1. Why is a database better than a JSON file for a server with many users —
   name two distinct problems it solves.
2. `messages.conv_id` pointing at conversations — what nested-data shape from
   lesson 9 does this flatten, and why flatten it at all?
3. What does WHERE have in common with if-statements — and what crucial
   difference (who does the work)?
