# Lesson 12 — Functions

## Why this exists

So far the cook follows one recipe card top to bottom. Real programs are
**recipe boxes**: named small recipes that the big one uses again and again.
"Search the lessons", "verify the citations", "check the budget" — each is a
function. Functions are why a 5,000-line project like LessonTrace stays
readable: you can understand one small card at a time.

## The picture: the named recipe card

```python
def total_tokens(messages):
    total = 0
    for m in messages:
        total = total + m["tokens"]
    return total
```

```text
   def total_tokens(messages):     ← the card's NAME and its INPUT slots
       (indented body)             ← the recipe, not run yet — just stored!
       return total                ← the one value handed back to the caller

   using it:
   answer = total_tokens(day_messages)

   ┌─────────────────────────────────────────────┐
   │ calling = pausing the main recipe           │
   │   1. the slots' fingers point at the SAME   │
   │      boxes you passed (not copies!)         │
   │   2. follow the card top to bottom          │
   │   3. return hands one value back            │
   │   4. main recipe continues where it paused  │
   └─────────────────────────────────────────────┘
```

Four rules:

1. `def` **stores** the recipe — nothing inside runs until someone **calls** it.
   (This is the beginner trap #1: writing a function and expecting it to run.)
2. **Parameters** (`messages`) are input slots — inside the card they're
   ordinary fingers, filled fresh at every call.
3. `return` hands back one value **and ends the card**. Lines after it never run.
4. Names inside the card are private to it (**scope**) — a finger `total` inside
   the function is a different finger from any `total` outside, and one card can
   never see another card's fingers. (Module-level names are the exception a
   later lesson covers; for now, treat the slots as the ingredients.)
   And because slots point at the SAME boxes (rule 1 of calling): if you pass a
   list and the card appends to it, the caller's list changed too — the
   shared-row trap from lesson 7, now across the function boundary.

## Link to what you know

You've been calling functions since lesson 1: `print(...)`, `len(...)`,
`range(...)`. `print` is a card written by someone else — you put values in its
slot, it does its work. Now you're writing your own cards. And the body is just
what you already know: fingers, loops, comparisons.

## Simulate by hand

```python
def double(n):
    return n * 2

def add_tax(price):
    return price + price * 0.1

x = double(5)
print(x)
print(double(add_tax(100)))
```

| Line | What happens | Output |
| --- | --- | --- |
| `x = double(5)` | slot n gets 5, returns ?, x points at it | — |
| `print(x)` | — | ? |
| `print(double(add_tax(100)))` | inner first: add_tax(100) → ?, then double(?) → ? | ? |

Key idea in that last line: **the innermost call happens first** — work outward,
exactly like parentheses in arithmetic.

## Code last

Type it, run it, compare. Then a function that returns nothing:

```python
def greet(name):
    print(f"hello {name}")

result = greet("Sam")
print(result)      # predict!
```

`None` — no `return` means the card hands back Python's "nothing" value.

## Break it on purpose

```python
def area(width, height):
    return width * height

print(area(5))          # missing one input!
```

`TypeError: area() missing 1 required positional argument: 'height'` — read it
slowly: it names the function, what's missing, and why. Error messages like this
one tell you exactly what to fix — always read the last line first.

## In LessonTrace

The whole project is cards in a box:

- `hybrid_search(session, embedder, query, limit, unit)` — one card hiding the
  entire hybrid retrieval machinery. The endpoint calls it in one line.
- `generate_answer(...)` — the RAG card: prompt assembly, the model call, and
  citation verification (the endpoint retrieves the excerpts first and hands
  them in). Sheet 03 walks it line by line.
- **The endpoints themselves are functions**: `def get_lesson(concept_id...)` is
  a card that FastAPI calls when a request arrives. You now know exactly what
  "the framework calls your function" means: inputs copied into slots, your card
  runs, the returned value becomes the response.
- Interview line: "I structure code as small single-purpose functions so each
  one is testable — for example, I can test ranking without calling a language model."

## Practice exercise

Write `budget.py` with a function `fits_budget(used_today, planned, limit)` that
returns `True` if `used_today + planned` is within `limit`, else `False`. Call it
with `(45000, 10000, 60000)` and print the result, then with values that fail.
Trace both calls on paper first. Bonus: a second function `report(used, limit)`
that prints a sentence with an f-string and returns nothing.

## Check questions

1. What's the difference between `def greet(name):` (writing the card) and
   `greet("Sam")` (using it)? Why does writing a function alone produce no output?
2. In `double(add_tax(100))`, which function runs first and why?
3. Inside a function you create `total = 0`. Outside it there's another `total = 99`.
   After the function call, what's in the outside `total` — and what scope rule explains it?
