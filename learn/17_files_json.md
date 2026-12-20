# Lesson 17 — Files and JSON

## Why this exists

Programs forget everything when they stop — variables die with the process.
**Files** are how data outlives the program: the 24 lessons, the logs, the
configuration. And because data must travel between programs (and languages),
it travels in a shared text format: **JSON**. You already know JSON's shape —
it's dictionaries and lists written as text (lesson 8). This lesson is the
plumbing: getting it in and out of files.

## The picture: the freezer and the recipe card

```text
   memory (variables)  = ingredients on the counter — gone at closing time
   a file              = the freezer — survives the night

   JSON text           = the universal shipping box every language can pack
                         and unpack

   Python dict ──json.dumps()──▶ '{"name": "Sam"}'  (text, can go in a file)
   text        ──json.loads()──▶ {"name": "Sam"}    (back to a living dict)
```

The core moves:

```python
import json

# writing
with open("data.json", "w") as f:
    json.dump({"name": "Sam", "tokens": 4200}, f)

# reading
with open("data.json") as f:
    data = json.load(f)
print(data["tokens"])      # 4200 — a real dict again
```

1. `open(path)` opens the file; `"w"` means write (overwrite!), nothing means read.
2. `with` guarantees the file is closed even if errors happen — files are
   physical resources, and leaking them is a real bug class (more on `with`
   in a later lesson; for now treat it as the correct ritual).
3. `json.dump`/`json.load` translate between living Python objects and JSON
   text — you never write the braces and quotes by hand.

## Link to what you know

Lesson 8 ended with "JSON is dictionaries written as text" — this lesson makes
it literal. Lesson 16's errors apply directly: missing files raise
`FileNotFoundError`, malformed JSON raises `json.JSONDecodeError` — both
catchable. The nested-data shapes from lesson 9 are exactly what goes into
these files.

## Simulate by hand

```python
import json

data = {"scores": [70, 85], "owner": {"name": "Sam"}}
text = json.dumps(data)
print(type(text))
print(text[0])
back = json.loads(text)
print(back["owner"]["name"])
```

| Line | Result |
| --- | --- |
| `type(text)` | ? |
| `text[0]` | ? |
| `back["owner"]["name"]` | ? |

## Code last

Type it, run it, compare. Then the file round-trip: write the dict to
`notes.json`, end the program, write a *second* tiny program that only reads
the file and prints one field. Two separate programs sharing data through a
file — that's persistence, and you've just done it.

## Break it on purpose

```python
with open("missing.json") as f:
    data = json.load(f)
```

`FileNotFoundError` — catchable, as you know. Then corrupt the JSON by hand
(edit the file, delete a brace) and read it: `json.JSONDecodeError` with the
exact position of the damage. Real systems see both constantly — truncated
uploads, half-written files.

## In LessonTrace

- **The 24 lessons ARE JSON files** in `course_content/python-fundamentals-v2/`.
  Open the [catalog](../course_content/catalog.json): `topics` is a list of
  dictionaries in teaching order. The [loader](../tutor_api/tutor/course_loader.py)
  checks the list against `manifest.json`, verifies the files and turns
  lesson text and source references into database rows.
- **API bodies**: when a learner POSTs `{"question": "..."}`, FastAPI does the
  `json.loads` for you and hands you validated data — the same translation,
  over the network instead of a file.
- Interview line: "JSON is the lingua franca between my system's parts — files,
  APIs, LLM responses — and Python's dict model makes the translation trivial."

## Practice exercise

Write `journal.py`: each run loads `journal.json` if it exists (a list of dicts
`{"day": ..., "hours": ...}`), appends today's entry, and writes it back.
Run it three times with different values — then open the file in your editor
and look at the actual JSON text. Handle the first-run case (no file yet)
with `try/except FileNotFoundError`.

## Check questions

1. What's the difference between `json.dumps` and `json.dump` — and what does
   the `s` stand for? (Check the docs or experiment.)
2. Why `json.load` instead of reading the file as text and using it directly —
   what type do you get back from each?
3. Your file contains `[1, 2, 3` (broken). Which error fires, and how would a
   resilient program respond differently to that vs a missing file?
