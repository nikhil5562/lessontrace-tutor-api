# Lesson 19 — Classes and objects

## Why this exists

Dictionaries hold data but can't enforce anything — a `"tokens"` field could be
a string, a negative number, or missing entirely, and nothing complains until
the crash. Real systems need data that **carries its own rules**: a Learner
that always has a token, a Message whose role is only ever "learner" or
"tutor". A **class** is a factory blueprint for objects — bundles of named data
plus the functions that belong with them, built to spec every time.

## The picture: the cookie cutter

```python
class Learner:
    def __init__(self, name, tokens):
        self.name = name
        self.tokens = tokens

    def spend(self, amount):
        self.tokens = self.tokens - amount
```

```text
   the CLASS is the cutter          the OBJECTS are the cookies

   Learner ──stamps──▶  learner1:  name="Sam",  tokens=1000
                ──stamps──▶  learner2:  name="Asha", tokens=500

   each cookie carries its OWN filling (self = "this specific one")
   and the cutter's shapes (methods) work on whichever cookie you call them on

   learner1.spend(200)   →   learner1.tokens is now 800
                             learner2 is untouched
```

The grammar:

1. `class Learner:` — the blueprint. `__init__` runs at stamping time and fills
   in the starting values. **`self` is the object being built** — the mechanism
   by which "this specific cookie" is meant.
2. Attributes are reached with a dot: `learner1.name` — reads like a dict key
   but backed by the blueprint.
3. **Methods** are functions glued to the object: `learner1.spend(200)` —
   Python secretly passes `learner1` as `self`, so the method knows which
   cookie it's working on.
4. `Learner("Sam", 1000)` — calling the class name stamps a new object.

## Link to what you know

A class instance is a dict that knows things: `obj.field` instead of
`dict["key"]`, plus methods instead of loose functions. The finger model is
unchanged — `self.name` is a finger stored *inside the object*, which is why
two objects don't collide. And you know `str` methods already: `"x".strip()`
was a method call all along — strings are objects, and now you can read their
shape.

## Simulate by hand

```python
class Counter:
    def __init__(self):
        self.total = 0

    def add(self, n):
        self.total = self.total + n

a = Counter()
b = Counter()
a.add(5)
a.add(3)
b.add(100)
print(a.total)
print(b.total)
```

| Line | `a.total` | `b.total` |
| --- | --- | --- |
| after `a.add(5)` | ? | ? |
| after `a.add(3)` | ? | ? |
| after `b.add(100)` | ? | ? |
| prints | ? | ? |

## Code last

Type it, run it, compare. The punchline — `b` is unaffected — is the whole
point of objects: independent bundles sharing one blueprint.

## Break it on purpose

```python
a.add()          # missing the amount
```

`TypeError: Counter.add() missing 1 required positional argument: 'n'` — note it
names the method as `Counter.add()`, and `self` never appears in errors because
Python fills it invisibly. Also try `print(a.count)` — `AttributeError`, the object
version of KeyError: this cookie has no such field.

## In LessonTrace

The project's skeleton is classes:

- **SQLAlchemy models** (`tutor/models.py`): `class Lesson`, `class Message`,
  `class Conversation` — each is a blueprint matching one database table; a row
  comes back as an object whose attributes are the columns.
- **Pydantic schemas** (`tutor/schemas.py`): `class AnswerRequest(BaseModel)` —
  the blueprint *validates at stamping time*: missing question, wrong type,
  string too long — the object refuses to exist, which is how the API returns
  422 instead of crashing deep inside.
- Interview line: "Pydantic models are validation at the boundary — bad data
  dies at the API edge and never reaches the logic. That's the single most
  important habit in backend design."

## Practice exercise

Write `bank.py`: a class `Account` with `__init__(self, owner, balance)`, a
method `deposit(amount)`, a method `withdraw(amount)` that refuses (prints
"insufficient") when amount exceeds balance instead of going negative. Create
two accounts, move money around, print final balances. Trace first — which
`self` is which at every call?

## Check questions

1. In `learner1.spend(200)`, what exactly is `self` inside the method — and
   why don't you pass it yourself?
2. What happens at "stamping time" (`Learner("Sam", 1000)`) — which function
   runs and what does it fill in?
3. Why is a Pydantic refusal better than a crash deep in the code — for the
   user, and for the developer debugging it?
