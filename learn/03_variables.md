# Lesson 3 — Variables: boxes and fingers

## Why this exists

Programs must **remember** things. A calculation's answer, a user's name, a count
of how many tokens someone used today. Without memory, every line would start
from nothing — like a cook who forgets each step the moment it's done.
A **variable** is the computer's memory slot with a name on it.

## The picture: the box and the finger

```text
   name = "Sam"

        "Sam"                ← the VALUE lives in a box in memory
         ▲
         │
       name                  ← the NAME is a finger pointing at the box
```

Read `name = "Sam"` as: **put "Sam" in a box, and point the finger `name` at it.**

`=` never means "equals". It means **store**. Read it aloud as "gets":
`name` gets `"Sam"`.

**Reassignment** moves the finger / replaces what the box holds:

```text
   score = 10         score → ┌────┐
                              │ 10 │
   score = 25                 └────┘
                              the finger moves to a NEW box: score → ┌────┐
                                                                      │ 25 │
                              the old box disappears only when NO finger
                              points at it any more
```

**`print(name)` vs `print("name")`** — the most important beginner distinction:

```text
   print(name)     → follow the finger, say what's in the box:   Sam
   print("name")   → it's text in quotes, say it exactly:         name
```

Quotes mean "these exact letters". No quotes mean "the finger — follow it".

## Link to what you know

Lesson 1's cook moves down the lines. Now the cook also carries a **keyring of
fingers**: each variable is one labelled finger pointing at one box. When the
recipe says a name, the cook follows that finger.

## Simulate by hand

Fill in the trace table — one row per line, in order:

```python
price = 100
price = price + 20
label = "total"
print(price)
print("price")
print(label)
```

| Line | What happens to boxes/fingers | Output |
| --- | --- | --- |
| `price = 100` | box with 100, finger `price` points at it | — |
| `price = price + 20` | ? | — |
| `label = "total"` | ? | — |
| `print(price)` | — | ? |
| `print("price")` | — | ? |
| `print(label)` | — | ? |

Key detail for line 2: the **right side is calculated first** with the OLD value
(100 + 20 = 120), and only then does the finger get moved to the new box.
`price = price + 20` reads as: "price gets whatever price-was, plus 20."

## Code last

Type the program into `boxes.py`, run `python boxes.py`, compare with your table.

Then try the finger-moving version — predict it on paper first:

```python
a = 5
b = a        # b's finger points at the same box as a
a = 99       # a moves to a new box — does b move too?
print(b)
```

## Break it on purpose

```python
print(colour)
colour = "blue"
```

Run it: `NameError: name 'colour' is not defined`. The cook goes top to bottom —
at the print line, no finger named `colour` exists yet. Order matters;
the finger must exist before you follow it.

## In LessonTrace

Open `tutor_api/tutor/config.py`: the whole file is boxes and fingers —

```python
database_url: str = "postgresql+psycopg://..."
sandbox_timeout_s: float = 5.0
```

`database_url` is a finger pointing at the box holding the database's address.
When any part of the project needs the database, it follows that same finger.
And in `tutor/routers/lessons.py` the line `def get_lesson(concept_id: str, ...)`
uses the finger `concept_id` that points at whichever lesson id the learner asked for.

## Practice exercise

Write `shop.py`: a variable `items` starts at 3, then two customers buy one each
(reassign with subtraction, one line per purchase), then print how many are left.
Predict the output on paper before running.

## Check questions

1. In `x = x + 1`, how can `x` appear on both sides? Explain using the box-and-finger picture.
2. `print(name)` shows `Sam`. What does `print("name")` show, and why?
3. In the `a = 5 / b = a / a = 99` example: does `print(b)` show 5 or 99? Why? (Fingers point at boxes, not at other fingers.)
