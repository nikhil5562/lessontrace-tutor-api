# Lesson 22 — `with`, generators and `yield`

## Why this exists

Two problems, one keyword each. First: resources — files, database connections —
must be released even when errors strike mid-use, or they leak until the system
chokes. `with` is the guarantee machine: cleanup happens no matter what.
Second: sequences too big or endless to hold in memory — reading a million rows,
producing values on demand. **Generators** produce one item at a time instead of
building the whole list. `yield` is how a function becomes one.

## The picture: the borrowing slip, and the pea-shooter

```text
   WITH — the borrowing slip:

   with open("data.json") as f:
       use(f)
   ── block ends ──▶ file closed. ALWAYS.
                     even if use() exploded mid-way.
                     the slip is torn up no matter how you leave the room

   GENERATOR — the pea-shooter vs the truck:

   a list:       the truck delivers ALL boxes at once — memory fills up
   a generator:  the pea-shooter — one pea per pull of the trigger
                 nothing exists until you ask; each ask produces one

   def countdown(n):
       while n > 0:
           yield n          ← hand out one value, FREEZE mid-function
           n = n - 1        ← resume right here on the next pull

   for x in countdown(3):   ← each round pulls one pea: 3, 2, 1
```

Key facts:

1. A function containing `yield` doesn't run its body when called — it returns
   a **generator object**. The body advances one `yield` per pull (a `for` loop
   pulls automatically).
2. `yield` freezes the function mid-state — all fingers stay exactly where they
   were, waiting for the next pull. It's `return` that doesn't finish.
3. `with x as y:` means: x knows how to open and close itself (a **context
   manager**); `y` is the opened thing; closing is guaranteed on exit — clean
   or crashed. Files, database sessions, locks — all used this way.

## Link to what you know

You met `with` as "the correct ritual" in lesson 17 — now you know what it
guarantees and why (connecting to lesson 16's alarms: cleanup survives even
exceptions). Generators are loops (lesson 10) turned inside out: instead of you
iterating a finished collection, the producer generates as you consume. The
database session from `with` is the exact leak-prevention pattern behind
LessonTrace's connection handling.

## Simulate by hand

```python
def shout_words(words):
    for w in words:
        yield w.upper()

gen = shout_words(["a", "b"])
print(type(gen))
for x in gen:
    print(x)
print(list(gen))
```

| Line | Result |
| --- | --- |
| `type(gen)` — a list? | ? |
| first loop round | ? |
| `list(gen)` AFTER the loop | ? — careful! |

## Code last

Type it, run it. The last line prints `[]` — generators are **exhausted** after
one pass: the peas are gone. This bites everyone once. Re-create the generator
to iterate again.

## Break it on purpose

```python
try:
    with open("x.txt", "w") as f:
        f.write("hi")
        raise ValueError("boom")
except ValueError:
    pass   # catch the alarm so the script continues

# file is STILL closed — prove it:
print(f.closed)
```

Even with the alarm firing mid-block, the guarantee holds: `True`. (Without the
try/except the script dies at the raise — the file still closes correctly, but
you'd never see the proof printed.) Now imagine
the same with a database connection instead of a file, in a server handling
thousands of requests — that's why `with` is non-negotiable in backend code.

## In LessonTrace

This lesson is literally the project's most important reliability mechanism:

- `tutor/db.py`'s session factory returns sessions used in `with` blocks.
  The search block ends **before** the model call, returning the connection
  to the pool rather than keeping it while waiting for a reply.
- `get_session` uses `yield` inside a dependency — FastAPI pulls it open before
  the endpoint and closes it after. The freeze-and-resume you traced IS the
  framework's per-request resource management.
- Interview line: "`with` and `yield` are how Python guarantees resource
  cleanup — connection pools depend on it. I can explain exactly when the
  session opens and closes in every endpoint of my project."

## Practice exercise

Write `reader.py`: a generator function `numbered_lines(path)` that yields
`(line_number, line)` pairs one at a time from a text file opened with `with`.
Loop it and print the first 5 lines of any file. Then deliberately pass a
missing filename and add try/except — confirm the file handle never leaks.

## Check questions

1. What exactly does `with` guarantee that a plain `open` + manual `close`
   does not — and which lesson-16 mechanism does it survive?
2. Why does a generator function's body not run when you call it — when does it
   run instead?
3. After `for x in gen:` finishes, why is `list(gen)` empty — and what does that
   teach about generators vs lists for big data?
