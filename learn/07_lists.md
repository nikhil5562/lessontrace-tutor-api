# Lesson 7 — Lists, indexing, and changing them

## Why this exists

One box holds one value — but programs work with *collections*: 24 lessons,
a learner's messages, the search results for a question. A **list** is one
finger pointing at a whole row of boxes, in order. Almost everything in
LessonTrace that "finds things" returns a list.

## The picture: the row of lockers

```text
   scores = [70, 85, 90]

   scores → ┌────┬────┬────┐
            │ 70 │ 85 │ 90 │
            └────┴────┴────┘
              0    1    2      positions count from ZERO, like strings

   scores[0]   → 70     first locker
   scores[-1]  → 90     LAST locker (negative counts from the end)
   len(scores) → 3      how many lockers
   scores[1:3] → [85, 90]    a SLICE: positions 1 and 2 (3 not included!)
```

Two rules that never change:

1. The first position is **0**.
2. A slice `a[start:stop]` includes `start` but **excludes** `stop` — think of
   positions as fence posts *between* the lockers: `[1:3]` cuts after 0...1
   and after 2...3.

**Changing the row.** Lists are mutable — you can change the lockers
without moving the finger:

```python
scores.append(95)    # one more locker at the end: [70, 85, 90, 95]
scores.remove(70)    # removes the first locker holding 70: [85, 90, 95]
```

**The shared-row trap** — the single most important list fact. Names point at
the *same row*:

```python
a = [1, 2]
b = a          # b points at the SAME row, not a copy!
a.append(3)
print(b)       # [1, 2, 3] — b "changed" even though you never touched it
```

Two fingers, one row of lockers. Changing the row through either finger is
visible through both. (Compare lesson 3: with numbers, `a = 99` moved the
finger — nothing shared. Here `append` doesn't move any finger; it changes
the row itself.)

## Link to what you know

Strings (lesson 5) are beads on a string — lists are the same idea for any
values: positions from zero, `len`, slicing, `[-1]` all work identically.
The big difference: you can't change a string's beads (strings are immutable),
but you can change a list's lockers.

## Simulate by hand

```python
lessons = ["vars", "loops", "strings"]
lessons.append("dicts")
first_two = lessons[0:2]
print(len(lessons))
print(lessons[-1])
print(first_two)
copy = lessons
copy.remove("vars")
print(len(lessons))
```

| Line | Result |
| --- | --- |
| `len(lessons)` after append | ? |
| `lessons[-1]` | ? |
| `first_two` | ? |
| `len(lessons)` after copy.remove | ? — careful! |

## Code last

Type it, run it, compare. The last line is the shared-row trap in action.

## Break it on purpose

```python
scores = [70, 85]
print(scores[5])
```

`IndexError: list index out of range` — same idea as strings. There is no
locker 5. Also try `scores.append[90]` — `TypeError`, because `append` is an
action you *call* with round brackets `()`, not a locker you look up with `[]`.

## In LessonTrace

Lists are everywhere in the project:

- **Search results:** `hybrid_search` in `tutor/hybrid.py` returns a list of
  hits — the first one `hits[0]` is the best match (position 0!).
- **Messages:** a conversation's history is a list of messages, in order.
- **Ingestion:** each of the 24 lessons is cut into a list of chunks, and the
  chunks are stored row by row in the database.
- The interview question "how do you pick the top-k results?" is literally
  slicing: `hits[:4]` — positions 0, 1, 2, 3.

## Practice exercise

Write `week.py`: a list of the 7 days you plan to study this week. Print:
the first day, the last day (using negative indexing), how many days,
and just the weekend (a slice of the last two). Then append `"review day"`,
print the new length — and predict everything on paper first.

## Check questions

1. Why does `hits[:4]` give positions 0–3 and not 0–4? Explain with fence posts.
2. `a = [1, 2]; b = a; a.append(3)` — what does `print(b)` show and why?
3. What's the difference between `scores[0]` and `scores[0:1]`? (Try both —
   look carefully at what comes back.)
