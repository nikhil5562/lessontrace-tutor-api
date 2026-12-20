# Lesson 15 — Nested loops and loop control

## Why this exists

Real data is layered: lessons contain units, units contain chunks. A learner
asks many questions; each question retrieves many hits. Walking layered data
needs a loop per layer — a loop inside a loop. This is the last loop rung, and
the one where hand-tracing pays for itself most.

## The picture: the clock face

```python
for lesson in lessons:
    for chunk in lesson["chunks"]:
        print(chunk["id"])
```

```text
   the OUTER loop is the hour hand — it moves once per lesson
   the INNER loop is the minute hand — it spins a full circle
        for EVERY step of the hour hand

   lessons: A(2 chunks), B(3 chunks)  →  body runs 2 + 3 = 5 times
   with 3 lessons of 3 chunks each:  3 × 3 = 9
   costs multiply per level, they don't add
```

The multiplication is the key fact: nested loops over sizes n and m run the body
n × m times. That's why careless nested loops are the classic slow program —
and why retrieval systems like LessonTrace use indexes instead of scanning
everything against everything.

**`break` in nested loops — which loop dies?** Only the innermost one:

```python
for lesson in lessons:
    for chunk in lesson["chunks"]:
        if chunk["id"] == target:
            break            # exits the CHUNK loop only —
                             # the lesson loop keeps going!
```

The finger jumps out one level. To stop everything, you set a flag or (in real
code) return from a function — this is one of the reasons real code wraps
searches in small functions, where `return` ends everything cleanly.

## Link to what you know

You know single loops and trace tables (lesson 10), break/continue (lesson 11),
and nested data (lesson 9). Nested loops are exactly nested data in motion:
each loop level walks one level of the structure. The trace table now needs one
column per loop variable.

## Simulate by hand

```python
groups = [["a", "b"], ["c"]]
count = 0
for group in groups:
    for item in group:
        count = count + 1
        print(item)
print(count)
```

| Outer round | `group` | Inner round | `item` | `count` | Output |
| --- | --- | --- | --- | --- | --- |
| 1 | `["a","b"]` | 1 | "a" | 1 | a |
| 1 | same | 2 | ? | ? | ? |
| 2 | ? | 1 | ? | ? | ? |
| — | — | — | — | final | ? |

Fill it in — notice how the outer variable *stays fixed* while the inner spins.

## Code last

Type it, run it, compare. Then predict before running:

```python
for i in range(2):
    for j in range(3):
        print(f"{i}{j}")
```

Six lines — which ones, in which order? (00 01 02 10 11 12 — the minute-hand
order. Verify by hand first.)

## Break it on purpose

```python
for lesson in lessons:
    for chunk in lesson["chunks"]:
        if chunk["id"] == "x":
    break                      # wrong indentation!
```

`IndentationError` — with two levels of nesting, indentation is doing double
duty. Every level is 4 more spaces. Misaligned indentation in nested loops is
the most common beginner bug — when in doubt, count the levels on your fingers.

## In LessonTrace

- **Ingestion** is literally this lesson: `for lesson in course:` and inside it
  a loop over the chunks split from the lesson's markdown — lessons → chunks,
  each embedded and stored. You can now read `tutor/ingest.py`.
- **Why vector indexes exist**: finding the best chunks by scanning every chunk
  against every query is the n × m multiplication. At LessonTrace's scale (24
  lessons) an exact scan is fine — and indeed the project currently scans
  exactly. At millions of chunks, databases add approximate vector indexes to
  avoid the scan entirely — the industry's answer at scale, in sheet 02.
- Interview line: "nested loops multiply cost — recognizing when an n×m scan can
  be replaced by an index is half of backend performance work."

## Practice exercise

Write `timetable.py`: a dict of days, each mapping to a list of study topics:

```python
plan = {"mon": ["loops", "lists"], "tue": ["dicts"], "wed": ["loops", "functions", "git"]}
```

Loop the days (outer), loop each day's topics (inner), print lines like
`mon: loops`. Count total study sessions with a running total and print it.
Trace the whole thing on paper first — one column per variable.

## Check questions

1. Two nested loops over 10 items each run the body how many times — and why
   does that matter for a search system with 10,000 chunks?
2. `break` inside a doubly-nested loop exits which loop — and what's the clean
   way to exit everything (hint: lesson 12)?
3. In the trace, why does the outer variable stay fixed during inner rounds —
   whose finger moves when, in clock terms?
