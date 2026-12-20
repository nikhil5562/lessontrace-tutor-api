# Lesson 27 — FastAPI and Pydantic

## Why this exists

Writing a web server from scratch means parsing raw HTTP letters by hand —
weeks of plumbing before your first real feature. **FastAPI** is the framework
that does the plumbing: you write ordinary Python functions with type hints,
and it handles routing, parsing, validation, and documentation. **Pydantic** is
its validation engine: declare the shape once, and malformed data is rejected
automatically with a 422. Together they're the current industry standard for
Python APIs — and the spine of LessonTrace.

## The picture: the mailroom staff

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Question(BaseModel):
    text: str
    unit: str | None = None

@app.post("/ask")
def ask(q: Question):
    return {"echo": q.text}
```

```text
   the mailroom staff (FastAPI), for every letter:

   1. a POST to /ask arrives          → finds your function (the @ decorator!)
   2. reads the JSON body             → tries to stamp a Question object
      missing "text"? wrong type?     → 422 automatically — you never see it
      valid?                          → your function runs with q already
                                        a proper object
   3. your function returns a dict    → serialized to JSON, status 200

   you write the LOGIC; the staff does the letters.
   bonus: /docs is a self-updating interactive manual, generated
   from your type hints alone
```

The pieces:

1. `@app.post("/ask")` — the decorator (lesson 21) registers the route.
2. Path parameters: `@app.get("/lessons/{concept_id}")` with
   `def get(concept_id: str)` — the value is extracted and typed automatically.
3. `BaseModel` subclasses declare body shapes — validation rules included
   (`Field(min_length=1)` etc., as in lesson 19-20).
4. `HTTPException(status_code=404, detail=...)` — raising the alarm that
   becomes a proper HTTP error response (lesson 16 joins the web layer).
5. **Dependency injection**: `Depends(get_current_learner)` — FastAPI runs
   shared preparations (auth, database sessions) and hands results to your
   function. It looks like magic; it's the framework calling functions for you.

## Link to what you know

Every piece is a previous lesson: functions (12), type hints (20), classes and
Pydantic stamping (19), decorators (21), HTTP letters (26), exceptions as
alarms (16). FastAPI is where your whole foundation assembles into a real
server. Nothing here is new — it's the same ideas, wired together by the
framework.

## Simulate by hand

Given the code above, predict the outcome of each letter:

| Letter | Predicted response |
| --- | --- |
| `POST /ask` with `{"text": "hi"}` | ? |
| `POST /ask` with `{"unit": "loops"}` (no text) | ? |
| `GET /ask` with `{"text": "hi"}` | ? — careful! |
| `POST /ask` with `{"text": "hi", "unit": "x", "extra": 1}` | ? |

## Code last

Install fastapi and uvicorn (`pip install fastapi uvicorn`), save the example,
run `uvicorn main:app --reload` in `main.py`'s folder. Open
`http://127.0.0.1:8000/docs` — the interactive page. Send the POST letters
from the table through the browser and compare with your predictions. (/docs
only offers the routes you registered — `POST /ask` — so the `GET /ask` row
can't be sent from there; try it in the browser address bar or with curl and
watch the `405 Method Not Allowed`.) You are
now running a real API server.

## Break it on purpose

Remove the type hint: `def ask(q):` — the validation vanishes and `/docs` goes
vague. Then change `text: str` to `text: int` and POST `{"text": "hi"}` — 422,
because "hi" is not a number, rejected before your function even runs. The type
hints ARE the contract.

## In LessonTrace

You're reading the framework your project is built on:

- `tutor/main.py` — creates the app, includes routers. The whole API is the
  pattern above repeated with real logic.
- `tutor/schemas.py` — the Pydantic shapes: `AnswerRequest` with
  `Field(min_length=1, max_length=500)` — validation rules as declarative code.
- `tutor/routers/*.py` — endpoints as functions; `Depends` wiring auth and
  database sessions into every letter.
- Interview line: "FastAPI's dependency injection is how cross-cutting concerns
  — auth, sessions, rate limits — stay out of business logic. The endpoint reads
  as pure intent; the framework supplies the rest."

## Practice exercise

Build `todo_api`: `Task` model (title str, done bool = False), in-memory list,
endpoints `POST /tasks` (create), `GET /tasks` (list all), `GET /tasks/{index}`
(one, 404 if out of range — raise HTTPException yourself). Test everything in
/docs. This is mini-project C from your path — the last step before databases.

## Check questions

1. When validation fails, who sends the 422 — your code or the framework? Why
   is that separation valuable?
2. What two pieces of information does `@app.get("/lessons/{concept_id}")` +
   `def get(concept_id: str)` link together?
3. `/docs` needs no hand-writing — what information source does it derive
   everything from?
