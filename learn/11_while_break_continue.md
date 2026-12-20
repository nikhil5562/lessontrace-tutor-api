# Lesson 11 — while loops, break and continue

## Why this exists

`for` walks a known row. But sometimes you don't know how many rounds you need:
keep asking the AI until it answers well, keep retrying the database until it
connects, keep going *until a condition flips*. That's `while` — and its two
steering wheels, `break` and `continue`, are how real programs control repetition.

## The picture: the referee checking before every round

```python
while tokens_used < limit:
    tokens_used = tokens_used + answer_cost
```

```text
   before EACH round, the referee asks:  tokens_used < limit ?
        True  → run the body, then ask again
        False → stop; move below the loop

   DANGER: if nothing in the body ever makes the condition False,
   the loop runs FOREVER. The while loop's price of power.
```

The golden rule of `while`: **something in the body must move toward the end.**
Here `tokens_used` grows every round, so eventually `tokens_used < limit` is
False. Trace it and you'll see.

**`break` — the emergency exit.** Ends the loop immediately, mid-round:

```python
for hit in hits:       # hits sorted best-first, as search returns them
    if hit["score"] < 0.5:
        break          # stop: everything after is even weaker
    print(hit["lesson"])
```

(`break` as an early exit only makes sense because the row is ordered — search
results arrive sorted best-first, so one weak hit means the rest are weaker.)

**`continue` — skip to the next round.** Ends only THIS round:

```python
for hit in hits:
    if hit["score"] < 0.5:
        continue       # skip the weak one, keep going
    print(hit["lesson"])
```

```text
   break:    ─────●   EXIT the loop entirely
   continue: ──↻      jump back to the top for the NEXT item
```

## Link to what you know

You know the referee from comparisons (lesson 6) — `while` is just the referee
whistling before every round. You know `for` walks a row (lesson 10) — `break`
and `continue` work in `for` loops too, identically. The difference is only who
controls the rounds: a row of items (`for`) or a condition (`while`).

## Simulate by hand

```python
n = 1
while n < 20:
    n = n * 3
print(n)
```

| Round | Referee: `n < 20`? | `n` after body |
| --- | --- | --- |
| start | — | 1 |
| 1 | 1 < 20 → True | 3 |
| 2 | 3 < 20 → True | ? |
| 3 | ? → True | ? |
| 4 | ? → False | loop ends |
| — | `print(n)` shows | ? |

Careful with round 3: `n` is 9 there, and 9 < 20 is still True — the loop has
one more round in it. The referee only says False when `n` reaches 27.

And with steering:

```python
for x in [3, 8, 1, 9]:
    if x == 1:
        break
    print(x)
```

Predict the output — which numbers print, and why does 9 never appear?

## Code last

Type both, run, compare. Then the `continue` version of the second program —
same list, but `continue` instead of `break`. Predict the difference before
running: which numbers appear now?

## Break it on purpose

```python
n = 1
while n < 5:
    print(n)
    # forgot n = n + 1 !
```

This prints `1` forever — the condition never changes. Press **Ctrl+C** to kill
it. You have now met the infinite loop, the bug behind the LessonTrace sandbox's
5-second kill switch: learner code gets stuck exactly like this, and the sandbox
is what stops it from running forever on the server.

## In LessonTrace

- **The sandbox's kill switch exists because of this lesson.** Any learner can
  submit `while True: pass` — an infinite loop. `tutor/sandbox.py` kills the
  program after 5 seconds (and the WASI runtime also cuts it off when it burns
  through its instruction budget) — because there is no other way to stop it. Interview
  gold: "why does the sandbox need a wall-clock timeout?" — this is the answer.
- **The agent loop** (`tutor/agent.py`): the LangGraph agent loops — model
  decides, tool runs, model decides again — *while* it hasn't finished, up to a
  cap of rounds. Same pattern: a condition plus a safety limit.
- **Filtering with `continue`-logic**: retrieval skips chunks that don't match
  the requested unit — the skip-one-keep-going idea.

## Practice exercise

Write `countdown.py`: `n` starts at 10, a `while` loop prints it and subtracts 1
each round until it reaches 0, then prints `"liftoff"`. Trace first. Then a
`for` loop over `[5, 12, 7, 20, 3]` that prints each number but stops entirely
(`break`) at the first number over 10. Predict: which numbers print?

## Check questions

1. What is the golden rule that prevents infinite `while` loops, in one sentence?
2. `break` vs `continue`: in the list `[3, 8, 1, 9]` with the check `x == 1`,
   what prints with each of them?
3. Why can't Python itself detect an infinite loop and stop it — why does the
   sandbox need a timer instead? (Hint: `while tokens_used < limit` is a
   perfectly good loop — how would Python know yours is different?)
