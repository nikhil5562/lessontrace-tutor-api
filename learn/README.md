# Learn: beginner notes for understanding LessonTrace

**Start at [01 — your first program](01_first_program.md), then follow the
numbers on this page.** If you've already compared `print("10 - 4")` with
`print(10 - 4)` and fixed a `NameError`, continue at [02 — the terminal](02_terminal.md).
No API key, Docker installation or cloud account is needed to start.

These 30 notes teach the programming behind the Tutor API. The
[practice plan](path.md) groups related topics and mini-projects by week.
The separate `course_content/` folder is **data for the tutor**, not a
second course you must finish. Code paths starting with `tutor/`, `tests/`
or `migrations/` are inside `tutor_api/`.

**How every note works** (one rung at a time):

1. **Why** — the problem the idea solves, before any code.
2. **Picture** — boxes and fingers for variables, flow arrows for execution
   order, trace tables for loops.
3. **Link** — how it connects to what you already know.
4. **Simulate by hand** — predict on paper first.
5. **Code last** — type it yourself, run it, compare with your prediction.
6. **Break it** — one deliberate mistake, so errors stop being scary.
7. **In LessonTrace** — the same idea inside the real project code.
8. **Check questions** — answer them (on paper or to Devin) before moving on.

**Rules**

- Type every example by hand. Copy-paste teaches nothing.
- A little every day beats a lot once a week.
- When something breaks, read the error message first. Errors are clues.

## Stage 1 — your computer

| # | Note | You learn |
| --- | --- | --- |
| 1 | [What a program is](01_first_program.md) | Instructions run top to bottom; `print`; text vs calculation; reading errors |
| 2 | [The terminal](02_terminal.md) | Folders, `cd`, `ls`, running programs without clicking |

## Stage 2 — Python basics

| # | Note | You learn |
| --- | --- | --- |
| 3 | [Variables: boxes and fingers](03_variables.md) | `name = value`, reassignment, `print(name)` vs `print("name")` |
| 4 | [Arithmetic](04_arithmetic.md) | `+ - * / // % **` and the running-total pattern |
| 5 | [Strings](05_strings.md) | Text, joining, f-strings |
| 6 | [Comparisons](06_comparisons.md) | `== != < >`, `True`/`False`, `=` vs `==` |
| 7 | [Lists](07_lists.md) | `[70, 85, 90]`, positions, slices, append, the shared-row trap |
| 8 | [Dictionaries](08_dictionaries.md) | `{"name": "Sam"}` — labelled boxes; JSON itself |
| 9 | [Nested data](09_nested_data.md) | Lists of dicts — the shape of search results and chat messages |
| 10 | [Loops: for and range](10_loops.md) | Repeating per item; the trace table; running totals |
| 11 | [while, break, continue](11_while_break_continue.md) | Condition-controlled repetition; infinite loops and the sandbox kill switch |
| 12 | [Functions](12_functions.md) | `def`, parameters, `return`, scope — the recipe box |
| 13 | [if / else](13_if_else.md) | Decisions; elif chains; safeguards as branches |
| 14 | [Boolean logic](14_boolean_logic.md) | `and` `or` `not`; short-circuiting |
| 15 | [Nested loops](15_nested_loops.md) | Loops per data layer; cost multiplication; which loop `break` exits |
| 16 | [Errors and exceptions](16_errors.md) | try/except/raise; alarms and fire stations |
| 17 | [Files and JSON](17_files_json.md) | Persistence; json.dump/load; the course files themselves |
| 18 | [Modules and imports](18_modules_imports.md) | Packages, libraries, virtual environments, circular imports |

## Stage 3 — Python for real projects

| # | Note | You learn |
| --- | --- | --- |
| 19 | [Classes and objects](19_classes.md) | Blueprints and stamping; `self`; SQLAlchemy and Pydantic models |
| 20 | [Type hints](20_type_hints.md) | `str`, `int`, `list[str]`, `str \| None`; mypy; FastAPI validation |
| 21 | [Decorators](21_decorators.md) | `@` as transformation shorthand; how frameworks register your functions |
| 22 | [with, generators, yield](22_with_generators.md) | Guaranteed cleanup; one-at-a-time sequences; the session discipline |
| 23 | [Async basics](23_async.md) | async/await, the event loop, why blocking poisons everything |
| 24 | [Testing with pytest](24_testing_pytest.md) | Executable proof; boundaries; fixtures; vacuous tests |

## Stage 4 — developer tools

| # | Note | You learn |
| --- | --- | --- |
| 25 | [Git and GitHub](25_git_github.md) | Snapshots, branches, PRs, CI — the professional loop |

## Stage 5 — how the web works

| # | Note | You learn |
| --- | --- | --- |
| 26 | [HTTP, APIs and JSON](26_http_apis.md) | Methods, paths, status codes — the postal system |
| 27 | [FastAPI and Pydantic](27_fastapi_pydantic.md) | Endpoints as functions; validation as declared shapes |

## Stage 6 — databases

| # | Note | You learn |
| --- | --- | --- |
| 28 | [Databases and SQL](28_databases_sql.md) | Tables, rows, WHERE — the librarian model |
| 29 | [Docker and Compose](29_docker.md) | Shipping containers for software; dev/CI/production parity |
| 30 | [SQLAlchemy and Alembic](30_sqlalchemy_alembic.md) | Rows as objects; transactions; schema-as-code |

After note 30, open the [six study sheets](../tutor_api/study/README.md),
then the [mock interview](../tutor_api/study/interview.md).
