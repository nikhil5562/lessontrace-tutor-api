# Lesson 10 — Loops: for and range

## Why this exists

Programs earn their keep by **repetition**: 24 lessons to chunk, thousands of
messages to store, every search hit to score. Nobody writes the same line 24
times — you write it once, inside a loop, and the loop repeats it for each item.
Loops are the moment programming stops being a calculator and starts being a
machine.

## The picture: the cook with a checklist

```python
for lesson in lessons:
    print(lesson)
```

```text
   lessons = ["vars", "loops", "dicts"]

   the cook's finger walks the checklist, one item per round:

   round 1:  lesson → "vars"    do the body (print it)
   round 2:  lesson → "loops"   do the body
   round 3:  lesson → "dicts"   do the body
   no items left → loop ends, move below it
```

Read `for lesson in lessons:` as: **"for each item in the row, point the finger
`lesson` at it, and do the indented body once."** Three rules:

1. The indented lines under `for` are the **body** — they run once per item.
2. The loop variable (`lesson`) is a normal finger — reassigned each round.
3. Indentation is Python's only way to know what's inside the loop. Usually 4 spaces.

**`range` — the counting machine.** Sometimes you don't have a row of items;
you want to count:

```python
for i in range(4):
    print(i)       # 0, 1, 2, 3  — starts at 0, stops BEFORE 4
```

`range(4)` produces positions exactly like a list of length 4 — which is why
`for i in range(len(hits))` walks every position of `hits`.

## Link to what you know

You know lists and positions (lesson 7). A loop is the cook *walking the row of
lockers automatically* — the finger moving from locker to locker is the same
finger from lesson 3, just moved by the loop instead of by you.

## The trace table — your most important skill

This is THE technique for loops, and for interviews. Columns: one per variable,
one per output. Rows: one per line execution, in order.

```python
total = 0
for n in [10, 20, 30]:
    total = total + n
print(total)
```

| Round | Line | `n` | `total` | Output |
| --- | --- | --- | --- | --- |
| — | `total = 0` | — | 0 | — |
| 1 | `for n in ...` | 10 | 0 | — |
| 1 | `total = total + n` | 10 | ? | — |
| 2 | `for` again | 20 | ? | — |
| 2 | body | 20 | ? | — |
| 3 | `for` again | 30 | ? | — |
| 3 | body | 30 | ? | — |
| — | `print(total)` | — | — | ? |

Fill it in **before** typing anything. The `for` line is where `n` gets its new
value each round; the body uses it and updates `total`. This pattern — a running
total accumulated in a loop — is in literally every data system ever built.

## Code last

Type it, run it, compare with your table. Any mismatch means: trace again more
carefully. Being able to hand-trace correctly IS the skill — the computer is
only there to check you.

## Break it on purpose

```python
for n in [1, 2]:
print(n)         # not indented!
```

`IndentationError: expected an indented block` — Python can't tell what's inside
the loop. Also try indenting the line after the loop by accident — it becomes
part of the body and runs 3 times instead of once. **Indentation is structure.**

## In LessonTrace

- **Ingestion** (`tutor/ingest.py`): loops over the 24 lesson files, loops over
  each lesson's chunks, embeds and stores each — loops within loops.
- **Hybrid search** (`tutor/hybrid.py`): loops over search hits to merge the
  keyword and meaning rankings into one list.
- **Evaluation** (`evals/`): loops over test questions, scoring the system on
  each — a running total of how many were answered faithfully. Your trace
  table above is the exact shape of that scoring loop.
- Interview line: "I don't guess what a loop does — I trace it. That habit is
  how I debugged the retrieval merge."

## Practice exercise

Write `study_hours.py`: a list of 7 numbers (hours per day). Loop with a running
total, then print the total and `total / 7` — your daily average. Trace table
first, on paper, all 7 rounds. Then a second loop with `range(len(days))` that
prints `"day 0: 2 hours"` style lines using indexing.

## Check questions

1. In `for x in items:`, what exactly happens to `x` on each round — and what
   kind of finger is it?
2. `range(4)` produces 0,1,2,3 — why is connecting it to list positions more
   useful than thinking of it as "numbers 1 to 4"?
3. Trace: `count = 0; for c in "banana": count = count + 1` — what's in `count`
   at the end, and how many rounds ran? (Strings are rows too!)
