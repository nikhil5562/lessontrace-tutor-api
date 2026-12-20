# Lesson 23 — Async basics: async / await

## Why this exists

A web server spends most of its life **waiting**: waiting for the database,
waiting for the AI model (seconds per answer!), waiting for the network. A
ordinary program waits like a cook staring at the oven — one dish at a time.
With 100 learners asking questions, the server would process them one at a
time, 99 learners frozen. **`async`/`await`** lets one program juggle many
waiting tasks: while one waits, another runs. This is why FastAPI exists and
why Python backends can serve thousands of users on one machine.

## The picture: the cook with many ovens

```text
   normal (sync) cook:
       put dish in oven → STARE at oven 20 min → serve → next order
       3 dishes = 60 minutes

   async cook:
       put dish 1 in oven → write down "dish 1 waiting"
       start dish 2 → write down
       start dish 3 → oven BEEPS for dish 1 → serve it →
       continue whichever dish is ready next
       3 dishes ≈ 20-something minutes — same one cook!
```

```python
async def get_answer(question):
    hits = await search(question)      # "await" = this oven takes time;
    answer = await ask_model(hits)     #  let others cook meanwhile
    return answer
```

The grammar:

1. `async def` declares a function that *can* pause. Calling it doesn't run it —
   it creates a **coroutine** (a not-yet-cooked dish); the event loop schedules
   it as a task when you await it or hand it to `asyncio.gather`.
2. `await` means: this step waits on something slow — pause this task here and
   let the kitchen run other tasks; resume when the wait ends.
3. The **event loop** is the cook's brain: the scheduler deciding which
   ready task runs next. You don't write it — the framework runs it.
4. The rule that bites everyone: **sync and async don't mix freely.** A sync
   function can't `await`; calling a slow blocking call (like `time.sleep` or
   a synchronous database driver) inside async code freezes the WHOLE kitchen —
   all tasks, not just yours.

## Link to what you know

You know programs as cooks following cards (lesson 1) — async is the same cook
learning to switch between cards at marked pausing points. `await` marks the
pauses. You also know why it matters here: the token-budget and connection
lessons — a server holding a database connection while *waiting* for the AI is
wasting a connection. Async scheduling alone does not release it. The Tutor
API closes the search session before calling the model, even in synchronous code.

## Simulate by hand

```python
import asyncio

async def task(name, seconds):
    print(name, "start")
    await asyncio.sleep(seconds)
    print(name, "end")

async def main():
    await asyncio.gather(task("A", 2), task("B", 1))
```

Predict the print order and rough total time:

| Prediction | Your answer |
| --- | --- |
| first line printed | ? |
| order of "end" lines | ? |
| total time ≈ 3s or ≈ 2s? | ? |

## Code last

Type it, run it with `asyncio.run(main())`. Then replace the gather with two
plain awaits in sequence (`await task("A", 2)` then `await task("B", 1)`) —
predict and measure the difference. Sequential awaits = staring at each oven.

## Break it on purpose

```python
async def bad():
    time.sleep(2)       # blocking call inside async!
```

Run it inside a gather with another task — BOTH freeze for 2 seconds. One
blocking call poisons the whole kitchen. This is why LessonTrace's database
library, HTTP client and model client are all async — and why "is this library
async?" is a real engineering question.

## In LessonTrace

- **FastAPI is async-native**, but honest detail: LessonTrace's endpoints are
  actually ordinary `def` (sync) — FastAPI runs those in a pool of worker
  threads, so concurrency comes from threads rather than the event loop.
  That is a legitimate design for a small service; the async/await machinery
  in this lesson is what you'd reach for at higher concurrency, and what much
  of the ecosystem (and interviews!) assume you understand.
- **The Meta model call** takes seconds either way — the important part is that
  SOME concurrency mechanism (threads or async) must exist, or one slow answer
  would freeze every other learner.
- **The pool lesson again**: async doesn't create infinite capacity — the
  database pool is still finite. Async multiplies concurrency, which makes
  resource hygiene (lesson 22) MORE important, not less.
- Interview line: "async is cooperative multitasking for I/O-bound work — the
  LLM wait is the perfect use case. It's not parallelism: CPU-heavy work would
  still need processes."

## Practice exercise

Write `kitchen.py`: three async tasks "boiling pasta" (3s), "toasting bread"
(1s), "brewing chai" (2s), run with gather. Print timestamps (or just
start/end lines) proving they overlapped. Then a bonus: make one of them
block with `time.sleep` and observe the poisoning. Remove it after — feel
the difference.

## Check questions

1. What does `await` actually pause — the whole program, or one task? What runs
   during the pause?
2. Why does one `time.sleep` inside async code freeze everything — what
   property of the event loop explains it?
3. Async doesn't help CPU-heavy work (like resizing images). Why not? What is
   it optimizing instead?
