# Lesson 16 — Errors and exceptions

## Why this exists

Programs live in a hostile world: files go missing, networks drop, users type
nonsense, the AI returns garbage. Code that assumes perfection crashes on first
contact with reality. **Exceptions** are Python's alarm system: when something
impossible happens mid-recipe, an alarm fires and travels up — and `try/except`
is how a program installs an alarm handler and continues instead of dying.

## The picture: the alarm and the fire station

```python
try:
    number = int(user_input)
except ValueError:
    print("that's not a number")
```

```text
   the try block is a watched kitchen
        │
        alarm fires (int() can't read "abc")
        │
        ValueError travels up looking for a station
        │
        except ValueError:  ← the matching fire station catches it,
        │                     runs its own small recipe, and the program
        ▼                     CONTINUES below — no crash
   program carries on

   no station anywhere → the program dies, printing the traceback
   you've been reading since lesson 1
```

Rules:

1. `try` wraps the risky lines. If nothing goes wrong, `except` never runs —
   it's invisible.
2. Catch the **specific** error you expect (`ValueError`, `FileNotFoundError`) —
   a bare `except:` silences everything including bugs you never imagined.
3. You can **raise** alarms yourself: `raise ValueError("limit must be positive")`.
   Your code declares "this input is impossible" instead of producing nonsense.
4. An uncaught exception kills the program at that point — everything below is
   skipped. That's why unhandled errors in a server must be caught per-request:
   one bad request must never kill the others.

## Link to what you know

You've *read* tracebacks since lesson 1 — now you learn where they come from:
an alarm nobody caught. You know forks (lesson 13) — `try/except` is a fork
chosen not by a comparison but by failure itself. And the error families you met
(`NameError`, `TypeError`, `KeyError`, `IndexError`, `ValueError`) are the alarm
types.

## Simulate by hand

```python
items = ["10", "abc", "5"]
total = 0
for text in items:
    try:
        total = total + int(text)
    except ValueError:
        print("skipped:", text)
print("total:", total)
```

| Round | `text` | Alarm? | What prints |
| --- | --- | --- | --- |
| 1 | "10" | no | — |
| 2 | "abc" | ? | ? |
| 3 | "5" | ? | — |
| — | — | — | final line: ? |

## Code last

Type it, run it, compare. Then delete the `try/except` and run again — watch
the program die on round 2 with the traceback, never reaching round 3. That
difference — skip-and-continue vs die-on-the-spot — is the whole lesson.

## Break it on purpose

```python
try:
    x = 1 / 0
except ValueError:
    print("caught")
```

Nothing prints — the alarm is `ZeroDivisionError`, and your station only listens
for `ValueError`! The wrong station is as good as no station. The program dies
with the traceback. Lesson: catch what you actually expect — check the error
name in the traceback you're defending against.

## In LessonTrace

- **`HTTPException`** is FastAPI's alarm type: `raise HTTPException(404, ...)`
  is how an endpoint says "impossible request" — and FastAPI's global fire
  station converts it into a proper HTTP error response instead of crashing
  the server. You saw this in `tutor/routers/lessons.py`.
- **`SandboxUnavailable`**: the sandbox raising its own alarm, caught at the
  `/run` endpoint and converted to a 503 — one broken subsystem doesn't kill
  the API.
- **The agent's tool calls** are partially wrapped: invalid tool arguments become
  feedback to the model instead of a dead conversation. (Unexpected failures
  inside the tools still escape — error design is a spectrum, and noticing
  which layer catches what is exactly the skill of this lesson.)
- Interview line: "exceptions are the control flow of failure — I design what
  each layer raises and who catches it, so failures degrade instead of cascade."

## Practice exercise

Write `safe_average.py`: a list of strings like `["5", "x", "15", "", "10"]`.
Loop, convert each with `int()`, skip bad ones with a count of how many were
skipped, and print the average of the valid ones. Raise your own
`raise ValueError("no valid numbers")` if the count of valid entries is zero —
and test that path too.

## Check questions

1. Why catch `ValueError` specifically instead of everything — what goes wrong
   with a bare `except:` in a big system?
2. In the trace exercise, after the alarm in round 2, why does round 3 still
   run — where exactly does the program resume?
3. What's the difference between *raising* and *catching* — and why would a
   library like the sandbox raise its own error type instead of returning None?
