# Tutor API practice plan

**Use the [30 numbered notes](README.md) for daily study.** The numbers
below count practice topics, not files. Some notes cover more than one
topic. Use this plan for milestones, not as a second reading list.

| Weeks | Study material | What to make |
| --- | --- | --- |
| 1–6 | Notes 1–15 | A command-line quiz |
| 7–9 | Notes 16–24 | A notes program with tests |
| 10–14 | Notes 25–30 | A small FastAPI service with data that survives a restart |
| 15–22 | [Six walkthroughs](../tutor_api/study/README.md) | Rebuild one component per sheet |
| 23–24 | [Interview practice](../tutor_api/study/interview.md) | Demo, trade-off explanation and a tested code change |

**Goal:** go from zero programming to understanding, explaining and rebuilding the
LessonTrace Tutor API, then interview for junior Applied AI / Python backend roles.

**Honest timeline:** about 5–6 months at 2–3 hours a day. Programming takes
practice time; you can't skip it. Stages 1–3 are the foundation. Everything
after depends on them.

**How every lesson works** (one rung at a time)
1. **Why.** The problem this idea solves, before any code.
2. **Picture.** An everyday analogy and a drawing: boxes and fingers for variables, flow arrows for the order things run in, trace tables for loops.
3. **Link.** How it connects to what you already know.
4. **Simulate by hand.** Predict what happens on paper first.
5. **Code last.** Type it, run it, and compare with your prediction.
6. **Check.** 3 short questions. You send answers, I correct them, then the next rung.

**Rules that make this work**
- Type every example by hand.
- When something breaks, read the error before asking. Errors are clues.
- A little every day beats a lot once a week.

---

## Stage 1 – Your computer and your first program (week 1)

| # | Lesson | You will be able to |
| --- | --- | --- |
| 1 | What programming is; install Python and VS Code; run your first program | Write and run a `.py` file |
| 2 | The terminal: folders, `cd`, `ls`/`dir`, running `python file.py` | Move around and run programs without clicking |

## Stage 2 – Python basics (weeks 2–6)

Practice these topics in your own small Python programs. They correspond to
the 24 lessons that the tutor searches. No other application is required.

| # | Lesson | Key idea |
| --- | --- | --- |
| 3 | Values, names and output (`variables`) | `name = "Sam"`, `print(name)` |
| 4 | Arithmetic | `+ - * / // % **` |
| 5 | Strings | Text, joining, f-strings |
| 6 | Comparisons | `== != < >`, True/False |
| 7 | Lists | `[1, 2, 3]` |
| 8 | Indexing | `items[0]`, `items[-1]`, slices |
| 9 | Changing lists (`list_mutation`) | `append`, `remove`, shared lists |
| 10 | Dictionaries | `{"name": "Sam"}`, the shape of JSON |
| 11 | Nested data | Lists of dicts; this is what APIs return |
| 12 | if / else | Making decisions |
| 13 | Boolean logic | `and`, `or`, `not` |
| 14 | for loops | Repeating for each item |
| 15 | range | Counting loops |
| 16 | while loops | Repeating until a condition changes |
| 17 | Looping over lists | Totals, searching, building new lists |
| 18 | Loops with if / else | Filtering |
| 19 | break | Stopping a loop early |
| 20 | continue | Skipping one round |
| 21 | Nested loops | Loops inside loops |
| 22 | break in nested loops (`inner_break`) | Which loop stops |
| 23 | Functions | `def`, `return` |
| 24 | Parameters | Passing values in |
| 25 | Functions with data (`functions_data`) | Functions that take and return lists/dicts |
| 26 | Scope | Where a name exists |

**Mini-project A:** a command-line quiz game that stores questions in a list of dicts.

## Stage 3 – Python you need for real projects (weeks 7–9)

| # | Lesson | Why the Tutor API needs it |
| --- | --- | --- |
| 27 | Errors and exceptions: `try` / `except` / `raise` | The API raises `HTTPException` for 404s |
| 28 | Files and JSON: reading and writing | Lessons are loaded from JSON files |
| 29 | Modules, imports and packages | The code is split across `tutor/*.py` |
| 30 | Installing libraries: `pip`, virtual environments, `uv` | Reproduce the locked dependencies with `uv sync --frozen` |
| 31 | Classes and objects | `Lesson`, `Conversation`, Pydantic models are classes |
| 32 | Type hints: `str`, `int`, `list[str]`, `str \| None` | FastAPI reads them to validate input |
| 33 | Decorators: what `@something` means | `@router.get("/health")` |
| 34 | `with`, generators and `yield` | Database sessions open and close with `yield` |
| 35 | Async basics: `async` / `await` | Web servers handle many users at once |
| 36 | Testing with pytest | Run a regression test and explain what failure it catches |

**Mini-project B:** a "lesson notes" program that saves notes to a JSON file, with tests.

## Stage 4 – Developer tools (week 10)

| # | Lesson | Outcome |
| --- | --- | --- |
| 37 | Git: commit, branch, history | Your own repo with daily commits |
| 38 | GitHub: push, pull requests, reading CI results | Open a practice PR in your own repository |

## Stage 5 – How the web works (weeks 11–12)

| # | Lesson | Outcome |
| --- | --- | --- |
| 39 | HTTP, APIs and JSON: methods, paths, status codes | Read any API with `curl` |
| 40 | Your first FastAPI app (5 lines), `/docs` page | Run an API on your laptop |
| 41 | Pydantic: validating input | Return 422 for bad input |

**Mini-project C:** a to-do API with FastAPI that stores items in memory.

## Stage 6 – Databases (weeks 13–14)

| # | Lesson | Outcome |
| --- | --- | --- |
| 42 | What a database is; tables, rows, keys | Design 2 tables on paper |
| 43 | SQL: SELECT, WHERE, INSERT, UPDATE, DELETE, JOIN | Query PostgreSQL by hand |
| 44 | Docker basics; run PostgreSQL with Docker Compose | `docker compose up` works |
| 45 | SQLAlchemy and Alembic migrations | Your to-do API saves to PostgreSQL |

## Stage 7 – The Tutor API, step by step (weeks 15–22)

Now the study sheets in `tutor_api/study/` make sense. One sheet per ~1.5 weeks.

| # | Sheet | Main ideas |
| --- | --- | --- |
| 46 | 01 FastAPI on PostgreSQL | Follow one request through the code |
| 47 | 02 Embeddings and pgvector | Text → numbers → "search by meaning"; hit@k |
| 48 | 03 Hybrid search and cited answers | BM25, rank fusion, RAG, LangChain, prompt injection |
| 49 | 04 LangGraph agent and safeguards | Tool calling, sandbox, login, rate limits, budgets |
| 50 | 05 Evaluation and tracing | Ragas scores, Langfuse traces |
| 51 | 06 Docker, CI and Azure | Container image, GitHub Actions, deploy to Azure |

For each sheet: run it, read it with the code open, break it on purpose, rebuild one file from a blank page, and answer its interview questions out loud.

## Stage 8 – Get hired (weeks 23–24)

| # | Lesson | Output |
| --- | --- | --- |
| 52 | Run a local Docker demo, or optionally deploy to Azure after checking costs | Working demo |
| 53 | Explain the project in 2 minutes; draw the architecture | Recorded answer |
| 54 | CV, GitHub profile, LinkedIn post | Updated CV |
| 55 | Mock interviews | 30+ questions answered |
| 56 | Review gaps from mock interviews | One improvement backed by a new test |
