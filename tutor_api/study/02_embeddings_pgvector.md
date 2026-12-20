# Step 2: Embeddings and pgvector

## What this step built

Search by meaning. Each lesson is cut into chunks, every chunk is turned into
a list of 384 numbers (an embedding), and the numbers are stored in
PostgreSQL. `GET /search?q=...` turns the question into numbers the same way
and returns the chunks whose numbers are closest.

It added one table (`lesson_chunks`), one migration, one endpoint, 80 chunks
and 29 tests. No API key is used: the embedding model runs on your CPU.
Meta's API has chat models but no embedding model, so your Meta key is first
used in step 3.

## Follow one search

`GET /search?q=how do I leave a loop early&limit=2`:

1. **Validation.** `tutor/routers/search.py` requires `q` (1 to 500
   characters) and `limit` (1 to 20). Anything else is a 422.
2. **Dependencies.** FastAPI supplies a database session and an embedder.
   `get_embedder` in `tutor/embeddings.py` loads the model once and reuses it.
3. **Embed the question.** `embed_query` returns 384 numbers for the question.
4. **Compare.** `search_chunks` in `tutor/search.py` asks PostgreSQL to order
   chunks by cosine distance to those numbers and keep the first two.
5. **Response.** Each hit has the lesson, the section heading, the chunk text
   and a score. For that question the top hit is the `break` lesson at 0.76.

And how the chunks got there, `uv run python -m tutor.ingest`:

1. `chunk_markdown` in `tutor/chunking.py` cuts each lesson into chunks.
2. `embedding_text` in `tutor/ingest.py` puts the lesson title and section in
   front of each chunk.
3. Chunks whose text and model are unchanged are skipped. The rest go to the
   model in one batch.
4. The vectors are saved in the `embedding` column.

## Concepts and where to see them

| Concept | Where | What to understand |
| --- | --- | --- |
| Embedding | `tutor/embeddings.py` | A model maps text to a fixed-length list of numbers. Texts with similar meaning get lists that point in similar directions |
| Dimensions | `EMBEDDING_DIMENSIONS` in `tutor/models.py` | This model always returns 384 numbers. The column is `vector(384)`, so another size needs a migration |
| Cosine similarity | `search_chunks` in `tutor/search.py` | Compares direction and ignores length. 1 is the same direction, 0 is unrelated |
| Distance operator | `cosine_distance` in `tutor/search.py` | It becomes `<=>` in SQL. Distance is 1 minus similarity, so `ORDER BY` distance puts the best first |
| Chunking | `tutor/chunking.py` | One vector for a whole lesson blurs its topics together. Smaller pieces match a specific question better |
| Chunk boundaries | `chunk_markdown` | Cut between blocks, never inside a code example, and start a new chunk at a heading |
| Context header | `embedding_text` in `tutor/ingest.py` | "Common mistakes: ..." means little alone. Adding the lesson title tells the model what it is about |
| Query prefix | `embedding_query_prefix` in `tutor/config.py` | This model was trained with an instruction in front of questions but not passages |
| Idempotent ingestion | `ingest_lessons` | A hash of the embedded text is stored. Unchanged chunks are not embedded again, which matters when embedding costs money |
| Model name per row | `LessonChunk.embedding_model` | Vectors from two models cannot be compared. Search only reads rows from the current model |
| Batching | `embed_documents` call in `ingest_lessons` | All chunks go in one call. I timed it: with this local model it is no faster than 80 calls. It matters with a hosted API, where each call is a network request |
| Protocol | `Embedder` in `tutor/embeddings.py` | The code depends on two methods, not on one library. Tests pass a fake; a paid API could be swapped in |
| Extension | `migrations/versions/0002_lesson_chunks.py` | `CREATE EXTENSION vector` adds the `vector` type and its operators to PostgreSQL |
| Retrieval metric | `tests/test_retrieval_quality.py` | Hit rate@3: the share of questions whose correct lesson is in the top three |

## Why these choices: the measurements

"It felt better" is not an answer in an interview. These numbers come from the
24 questions in `tests/test_retrieval_quality.py`, one per lesson, with the
`BAAI/bge-small-en-v1.5` model and chunks of at most 700 characters.

| Context header | Query prefix | Hit rate@1 | Hit rate@3 |
| --- | --- | --- | --- |
| No | No | 0.50 | 0.83 |
| No | Yes | 0.62 | 0.88 |
| Yes | No | 0.62 | 0.79 |
| **Yes** | **Yes** | **0.71** | **0.83** |

The project uses the last row because the first result is right most often.
The header costs a little at rank three and gains more at rank one. With only
24 questions, one question is 4 points, so small differences are noise.

Four questions still miss the top three. For example, "My loop never ends.
What did I forget?" finds `continue` and `for_loop`, not `while_loop`. Vector
search matches general meaning and has no sense of exact words. Step 3 adds
keyword search and reranking to fix cases like this, and step 5 measures the
change properly.

## Why there is no vector index

pgvector has an approximate index called HNSW. This project does not use it,
and you should be able to say why:

- With 80 rows, PostgreSQL compares the question with every chunk in well
  under a millisecond. That is exact search: it cannot miss a row.
- HNSW trades accuracy for speed, which pays off from roughly hundreds of
  thousands of rows.
- HNSW can return too few rows when the query also filters. I tried it on
  this data: with the index forced, a search for 20 chunks in the `functions`
  unit returned 7 of the 11 that exist. The index finds the nearest chunks
  first and the filter then throws most of them away.

Exercise 5 below lets you reproduce that.

## The SQL underneath

```bash
docker compose exec db psql -U tutor -d tutor
```

```sql
-- What is stored (the vector is long, so show only its size)
SELECT l.concept_id, c.position, c.heading, vector_dims(c.embedding) AS dims
FROM lesson_chunks AS c JOIN lessons AS l ON l.id = c.lesson_id
ORDER BY l.position, c.position LIMIT 8;

-- Chunks per lesson
SELECT l.concept_id, count(*) FROM lesson_chunks AS c
JOIN lessons AS l ON l.id = c.lesson_id GROUP BY l.concept_id, l.position ORDER BY l.position;

-- "More like this": the chunks closest to the first chunk of the break lesson.
-- <=> is cosine distance, so 1 - distance is the similarity score.
SELECT l.concept_id, c.heading, round((1 - (c.embedding <=> q.embedding))::numeric, 3) AS score
FROM lesson_chunks AS c
JOIN lessons AS l ON l.id = c.lesson_id
CROSS JOIN (
    SELECT embedding FROM lesson_chunks
    WHERE position = 0 AND lesson_id = (SELECT id FROM lessons WHERE concept_id = 'break')
) AS q
ORDER BY c.embedding <=> q.embedding LIMIT 5;

-- How PostgreSQL runs a search: a sequential scan, then a sort
EXPLAIN ANALYZE
SELECT id FROM lesson_chunks
ORDER BY embedding <=> (SELECT embedding FROM lesson_chunks LIMIT 1) LIMIT 5;
```

The three distance operators are `<=>` (cosine), `<->` (straight-line) and
`<#>` (negative inner product). This model returns vectors of length 1, and
for those all three give the same order.

## Break it on purpose

1. In `tutor/search.py`, change `.order_by(distance, LessonChunk.id)` to
   `.order_by(distance.desc(), LessonChunk.id)`. Run `uv run pytest`. Which
   tests fail, and what would a learner see?
2. In `tutor/ingest.py`, make `embedding_text` return only `chunk.content`.
   Run `uv run pytest -s tests/test_retrieval_quality.py` and compare the
   printed hit rates with the table above.
3. In `tutor/chunking.py`, change `DEFAULT_MAX_CHARS` to 200. Run the tests,
   then run `uv run python -m tutor.ingest`. How many chunks were embedded,
   and why were nearly all of them embedded again? Change it back and
   re-run.
4. Run `uv run python -m tutor.ingest` twice. Then set
   `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2` in `.env` and run
   it again. Why does it embed all 80 chunks? Remove the line and re-run.
5. See the HNSW problem. In the SQL prompt:

   ```sql
   BEGIN;
   CREATE INDEX ON lesson_chunks USING hnsw (embedding vector_cosine_ops);
   SET LOCAL enable_seqscan = off;
   SET LOCAL enable_sort = off;
   SELECT count(*) FROM (
       SELECT c.id FROM lesson_chunks AS c JOIN lessons AS l ON l.id = c.lesson_id
       WHERE l.unit_id = 'functions'
       ORDER BY c.embedding <=> (SELECT embedding FROM lesson_chunks LIMIT 1) LIMIT 20
   ) AS found;
   SET LOCAL hnsw.iterative_scan = strict_order;
   -- run the same SELECT again
   ROLLBACK;
   ```

   The first count is lower than 11. With iterative scan it is 11.
   `ROLLBACK` removes the index again.

## When something goes wrong

| What you see | Cause | Fix |
| --- | --- | --- |
| `GET /search` returns `[]` | No chunks are stored yet | `uv run python -m tutor.ingest` |
| Ingest prints `Embedded 0 chunks, left 0 unchanged` | The lessons table is empty | `uv run python -m tutor.course_loader`, then ingest again |
| The first ingest or search is slow | The model (about 65 MB) is being downloaded | Wait once. It is cached in the system temp folder; set `FASTEMBED_CACHE_PATH` to keep it somewhere permanent |
| `EmbeddingSizeError` | `EMBEDDING_MODEL` names a model that does not return 384 numbers | Use a 384-dimension model, or write a migration that changes the column |
| `type "vector" does not exist` | The database is not the pgvector image, or the migration has not run | `docker compose up -d --wait`, then `uv run alembic upgrade head` |

## Rebuild from a blank file

- `tutor/search.py`. The tests in `tests/test_search.py` tell you when you
  are done. They use hand-made vectors, so you can work the expected scores
  out on paper: the similarity of `[0.6, 0.8, 0]` and `[0, 1, 0]` is 0.8.
- Add `min_score` to `GET /search`, so weak matches are left out. Write the
  test first.

## Interview questions

**What is an embedding?**
A list of numbers a model produces for a piece of text, placed so that texts
with similar meaning are close together. Search becomes "find the nearest
vectors".

**Why split documents into chunks?**
A single vector for a long document averages all its topics, so it matches
no specific question well. Chunks are also what gets passed to the chat
model later, and smaller, relevant pieces cost fewer tokens.

**How did you choose the chunk size and boundaries?**
I split on the document's structure: headings, paragraphs and code blocks,
never inside a code block, up to 700 characters. Then I measured hit rate on
a set of questions rather than guessing.

**Why no overlap between chunks?**
Overlap protects against a sentence being cut in half by a fixed-size
splitter. These chunks end at paragraph boundaries, and each one carries its
lesson title and section, so the context is already there.

**What is cosine similarity, and why use it?**
The cosine of the angle between two vectors. It compares direction, not
length, and it is what most text embedding models are trained for.

**What does pgvector add to PostgreSQL?**
A `vector` column type, distance operators such as `<=>`, and approximate
indexes (HNSW and IVFFlat). The vectors live beside the normal columns, so
one query can filter by unit, join to lessons and order by distance.

**When would you add an HNSW index, and what does it cost?**
When exact search becomes too slow, typically at hundreds of thousands of
rows. It costs memory and build time, results become approximate, and
filtered queries can return too few rows unless iterative scan is on.

**pgvector or a dedicated vector database?**
pgvector when the data already lives in PostgreSQL and is up to a few million
vectors: one system, transactions and joins. A dedicated store such as Qdrant
when vector search is the main workload at a much larger scale.

**What happens if you change the embedding model?**
Every chunk must be embedded again, because vectors from different models
are not comparable. Here each row records its model, search ignores rows
from other models, and ingestion re-embeds them. A model with a different
vector size also needs a migration.

**How do you avoid paying to embed the same text twice?**
Store a hash of the exact text that was embedded and skip chunks whose hash
and model are unchanged.

**How do you know the search is any good?**
A fixed set of questions with the lesson each should find, and hit rate@k
over them. It runs in the test suite with the real model, so a change that
makes retrieval worse fails the build.

**Where does vector search fail?**
On exact terms, names and error messages, and on questions phrased far from
the text. Keyword search finds those, which is why step 3 combines the two.

**Why do the tests use a fake embedder?**
They test my code, not the model. The fake is instant and offline, and it
records what it was asked to embed, so a test can prove that a second ingest
embeds nothing. One separate test uses the real model to check quality.
