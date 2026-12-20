# Lesson 18 — Modules, imports and packages

## Why this exists

No real program fits in one file. LessonTrace has ~50 source files — routers,
search, the sandbox, the agent — because separating concerns is how complexity
stays survivable. A **module** is just a `.py` file whose names other files can
use. **`import`** is the door between them. And **packages** (folders of
modules) are how a project stays a library instead of a junk drawer.

## The picture: the workshop with labeled rooms

```text
   your program = a workshop of rooms

   tutor/                    ← the package (the building)
       main.py               ← the front door: creates the app
       routers/
           answers.py        ← one room: the /answers endpoint
       hybrid.py             ← another room: search machinery
       budget.py             ← another: token accounting

   in answers.py:

   from tutor.hybrid import hybrid_search
        │           │
        │           └── which room
        └────────────── which building

   = "go to the hybrid room, borrow the hybrid_search tool"
```

The rules:

1. `import module` brings the whole room: you use `module.thing`.
2. `from module import thing` brings one tool into your room: you use `thing` directly.
3. Everything importable is an ordinary name — functions, classes, constants.
   `from tutor.config import get_settings` is exactly borrowing a recipe card.
4. Circular imports (A imports B, B imports A) deadlock the rooms — real
   projects structure dependencies in one direction, like plumbing.

**Libraries are just other people's packages.** `fastapi`, `sqlalchemy`,
`langgraph` — installed with `uv` (the modern installer) into your project's
environment, then imported exactly like your own modules. `pip`/`uv` download
them from PyPI, the public library shelf. A **virtual environment** is your
project's private toolbox — so project A's library versions never collide with
project B's.

## Link to what you know

You've imported since lesson 17 (`import json`). Functions are recipe cards
(lesson 12) — modules are boxes of cards, packages shelves of boxes. The
box-and-finger model still holds: `import` just brings fingers from another
room into yours.

## Simulate by hand

Given two files in one folder:

```python
# pantry.py
ingredient = "flour"

def measure(amount):
    return f"{amount}g of {ingredient}"
```

```python
# kitchen.py
import pantry
from pantry import measure

print(pantry.ingredient)
print(measure(200))
```

| Line | Output |
| --- | --- |
| `print(pantry.ingredient)` | ? |
| `print(measure(200))` | ? |

## Code last

Create both files, run `python kitchen.py`, compare. Then break one import on
purpose (`import pantrry`) and read `ModuleNotFoundError` — the most common
import error, usually a typo or wrong folder.

## Break it on purpose

```python
# at the top of pantry.py, add:
import kitchen
```

Run `python kitchen.py` again and watch the circular-import explosion. This is
why project architectures are layered: routers import services, services import
the database — never backwards.

## In LessonTrace

The whole project is this lesson at scale:

- `tutor/main.py` wires the rooms together: imports the routers, creates the
  FastAPI app. Reading it is reading the building's floor plan.
- `tutor/routers/answers.py` borrows `hybrid_search` from `tutor/hybrid.py` and
  `generate_answer` from `tutor/answers.py` — exactly the borrow-a-tool pattern.
- External libraries: `from fastapi import FastAPI`, `from langgraph.graph
  import ...` — industry tools entering through the same door as your own.
- Interview line: "imports are the project's dependency graph — I can draw
  LessonTrace's from memory: routers depend on services, services on the db
  layer, nothing circular."

## Practice exercise

Create a mini package: folder `shop/` with `stock.py` (a dict of items→counts
and a function `sell(item)` that decrements and returns success) and `main.py`
(imports stock, sells a few items, prints remaining). Then move `stock.py` into
a subfolder `shop/core/` and fix the import — feel what "package structure"
means in your fingers.

## Check questions

1. `import json` vs `from json import load` — how does the usage line differ
   afterwards, and when do you prefer each?
2. Why are circular imports fatal, and what's the layering rule that prevents them?
3. What is a virtual environment protecting you from — what breaks without one
   when you work on two projects?
