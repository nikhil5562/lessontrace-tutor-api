# Lesson 21 — Decorators

## Why this exists

Many functions need the same wrapping: check the login first, log how long it
took, catch errors uniformly. Copy-pasting that wrapping into hundreds of
functions is unmaintainable. A **decorator** is a machine that wraps a recipe
card in another layer — written once, applied with one mark: `@something`
above the function. It looks like decoration; it's actually transformation.

## The picture: the wrapping machine

```python
@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

```text
   def health(): ...        ← you write the bare recipe card
        │
   @router.get("/health")   ← the machine grabs your card and REGISTERS it:
        │                     "whenever a GET arrives for /health,
        │                      run THIS card" — recorded in the router's
        │                      catalog, and the same card is handed back
        ▼
   the name `health` still refers to YOUR original function —
   FastAPI's decorators register rather than wrap

   @dec
   def f(): ...        means almost exactly:   f = dec(f)
```

The shorthand is the entire secret: `@dec` above `def f()` means defining `f`
and immediately re-binding the name to `dec(f)` — the decorator receives your
function and returns whatever it likes. Two species exist in the wild:
**wrappers** (like `@shout` below) return a replacement that adds behavior;
**registrars** (like FastAPI's `@router.get`) record your function in a
registry and hand back the original unchanged. Both are functions whose input
is a function.

You don't need to write decorators to read them — and reading is what matters
now. When you see `@` above a function, ask two questions: what does the
wrapper add, and what does the registration mean?

## Link to what you know

Lesson 12: functions are values — they can be passed into other functions.
Lesson 18: `import` brings names across rooms. A decorator combines both:
a function from a library receives your function and hands back an enhanced
one. You've also already met the effect: `@pytest.fixture`, `@router.get` —
they're all this one pattern.

## Simulate by hand

```python
def shout(func):
    def wrapper():
        result = func()
        return result.upper() + "!"
    return wrapper

@shout
def hello():
    return "hello"

print(hello())
```

| Step | What happens | Result |
| --- | --- | --- |
| `def hello` then `@shout` | hello = shout(hello) — wrapper replaces it | — |
| `hello()` — whose body runs first? | ? | — |
| final output | — | ? |

## Code last

Type it exactly, run it, compare. Then remove the `@shout` line — same output?
Then manually write `hello = shout(hello)` below the definition instead of the
`@` — same output again. That's the proof of the shorthand.

## Break it on purpose

```python
@shout
def greet(name):
    return f"hi {name}"

greet("Sam")
```

`TypeError: wrapper() takes 0 positional arguments but 1 was given` — the
wrapper was written for zero-argument functions only. Real decorators use
`*args, **kwargs` to forward any inputs. You don't need to master that yet —
just recognize it when you read library code.

## In LessonTrace

The project's API surface is decorators:

- `@router.get("/{concept_id}")` on `get_lesson` — registers: GET requests to
  `/lessons/<id>` run this card. The entire routing table is decorators.
- `@pytest.fixture` — registers the function as test setup machinery.
- `@app.exception_handler(BudgetExceeded)` — registers the fire station for
  one alarm type (connecting lesson 16 to the web layer).
- Interview line: "decorators are how Python frameworks separate *what* your
  code does from *when* it runs — I write the logic, the framework's decorators
  wire it to HTTP, tests, or scheduling."

## Practice exercise

Write `timer_dec.py`: a decorator that prints "starting" before the wrapped
function runs and "done" after. Apply it to a function that prints the squares
of 1–5. Then apply it to a second function too — feel the write-once-use-twice
payoff. Bonus reading: look up `@functools.wraps` and note in one sentence why
it exists (hint: what happens to the wrapped function's name?).

## Check questions

1. `@dec` over `def f()` is shorthand for what assignment — and what type of
   thing does `dec` receive and return?
2. In the shout example, when `hello()` is called, whose code runs first —
   yours or the wrapper's?
3. Why do frameworks love decorators — what would FastAPI's routing look like
   without them? (Imagine registering every endpoint by hand.)
