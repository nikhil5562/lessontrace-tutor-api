# Lesson 20 — Type hints

## Why this exists

Python never stops you from passing a string where a number belongs — the crash
arrives later, far from the mistake, in production, at 3am. **Type hints** are
labels on slots and values declaring what kind of thing belongs there. Python
itself ignores them at runtime — but tools read them: editors underline
mistakes as you type, `mypy` catches them before you ever run the code, and
FastAPI turns them into automatic validation and documentation. They're the
difference between "hope" and "checked".

## The picture: labels on the ingredient slots

```python
def total_tokens(messages: list[dict], limit: int) -> int:
    ...
```

```text
   messages: list[dict]     ← this slot expects a list of dictionaries
   limit: int               ← this slot expects a whole number
   -> int                   ← the card hands back a whole number

   common labels:
       str, int, float, bool
       list[str]            a list of strings
       dict[str, int]       keys strings, values ints
       str | None           a string or nothing ("optional")
       list[dict[str, str]] nested shapes nest too
```

Rules that matter:

1. **Hints don't enforce themselves.** `def f(x: int)` still accepts a string
   if you pass one — the label is information, not a wall. The wall is mypy
   (a checker you run) or Pydantic (validation at runtime).
2. `str | None` means the VALUE may be None — not that you can omit the
   argument! Omitting still needs a default: `def f(x: str | None = None)`.
   None-values are the source of the classic crash (`None.strip()`) when ignored.
3. Reading hints is a superpower even before writing them: a function's
   signature becomes its own documentation.

**mypy — the proofreader.** Run `mypy` on your code and it traces every value's
type through every line, reporting mismatches without executing anything.
LessonTrace runs it in CI on changes affecting the API. It catches many
mistakes before the program runs, but it does not replace tests.

## Link to what you know

You know kinds of values since lesson 4 (int vs float vs string) — hints are
just writing the kind down where the next reader (human or machine) can see it.
You know Pydantic from lesson 19 — its validation is powered by exactly these
hints: `question: str = Field(min_length=1)` is a label plus a rule.

## Simulate by hand

Which of these calls violate the labels? (No computer — just reading.)

```python
def fee(price: float, members: int) -> float:
    return price / members
```

| Call | Violates? | Why |
| --- | --- | --- |
| `fee(100.0, 4)` | ? | — |
| `fee("100", 4)` | ? | ? |
| `fee(100.0, 2.5)` | ? | ? |
| `fee(100.0)` | ? | ? |

## Code last

Write the function with hints in `fees.py`, then install and run mypy on it
(`pip install mypy` then `python -m mypy fees.py`). Add a violating call,
run mypy again — watch it catch the mistake *without running the program*.
Then actually run the program with the violation and compare what Python
itself says.

## Break it on purpose

```python
def first(items: list[str]) -> str:
    return items[0]

print(first("abc"))
```

mypy complains — a string is not a `list[str]`. But the program *runs* and
prints `a`, because strings are also position-indexable! The hints catch what
the runtime forgives. That's the lesson: type safety is about *intent*, not
just crashes — `first("abc")` "working" by accident is worse than failing,
because someday someone passes `" "` and gets a space they never expected.

## In LessonTrace

- **Every function in the project is annotated** — scroll any file in `tutor/`
  and the signatures read as documentation.
- **FastAPI eats hints**: `def get_lesson(concept_id: str, ...)` — the path
  parameter's type comes from the hint; `-> LessonDetail` defines the response
  shape in the auto-generated `/docs` page. The API's documentation and
  validation are *derived from the type hints* — write them once, get both free.
- **CI enforcement**: the project's pipeline runs mypy on every PR that touches
  the Tutor API code. Read the check results before merging.
- Interview line: "type hints plus mypy in CI is the cheapest bug-prevention
  investment in Python — it converts runtime surprises into compile-time
  feedback."

## Practice exercise

Annotate your `budget.py` from lesson 12 with full hints: parameters and
return types. Then write a small module with a deliberate type error, run mypy,
read its report carefully, fix, re-run until clean. Notice how mypy reports
file, line, and what it expected vs what it found.

## Check questions

1. Python ignores hints at runtime — so what exactly enforces them, and at
   which two moments in a project's life?
2. What does `str | None` tell a reader — and what crash does ignoring it cause?
3. Why can a program pass mypy but still be wrong? What do types NOT check?
   (Think: `fee(100.0, 0)` — perfectly typed. What happens?)
