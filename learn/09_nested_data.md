# Lesson 9 — Nested data: lists of dictionaries

## Why this exists

Real data is never flat. One lesson has many chunks; one conversation has many
messages; search returns many hits — and each chunk, message and hit is itself
a dictionary of labelled values. The shape of almost all real-world data is
**a list of dictionaries**. This is the last data-structure rung: after it,
you can read any API response, any database result, any JSON file on earth.

## The picture: the filing tray of forms

```text
   hits = [
       {"lesson": "arithmetic", "score": 0.91},
       {"lesson": "variables",  "score": 0.74},
   ]

   hits → a ROW of forms
          ┌─────────────────────────┐ ┌─────────────────────────┐
   [0] →  │ lesson: "arithmetic"    │ │ lesson: "variables"     │
          │ score:  0.91            │ │ score:  0.74            │
          └─────────────────────────┘ └─────────────────────────┘
                                        [1] →

   Reading is TWO steps, outside in:

   hits[0]              → the whole first form (a dict)
   hits[0]["lesson"]    → "arithmetic"     first pick the form, then the field
   hits[1]["score"]     → 0.74
```

The rule for any nesting: **read the brackets left to right, one step at a
time.** `hits[1]["score"]` = "take row position 1" then "on that form, read
the score field". Never try to read it in one jump — your finger walks
step by step, exactly like the cook.

## Link to what you know

You know list positions (lesson 7) and dict keys (lesson 8). Nesting is not a
new idea at all — it's the two you know, chained: `outer[inner-key]` where
each `[...]` is one step. And you already saw this shape: the quiz JSON inside
LessonTrace's own course files is nested exactly like this.

## Simulate by hand

```python
conversation = {
    "learner": "Sam",
    "messages": [
        {"role": "learner", "content": "What is //?"},
        {"role": "tutor", "content": "It divides and rounds down."},
    ],
}
print(conversation["learner"])
print(conversation["messages"][0]["content"])
print(len(conversation["messages"]))
print(conversation["messages"][-1]["role"])
```

| Line | Result |
| --- | --- |
| `conversation["learner"]` | ? |
| `conversation["messages"][0]["content"]` | ? |
| `len(conversation["messages"])` | ? |
| `conversation["messages"][-1]["role"]` | ? |

Watch your finger walk: `conversation` → key `"messages"` → position `[0]` →
key `"content"`. Three steps, three brackets.

## Code last

Type it, run it, compare. That shape is a simplified version of a real
LessonTrace conversation — the API's actual response drops the `learner` key
and adds ids and timestamps, but the heart is exactly this: a list of
messages, each message a dict with `role` and `content`.

## Break it on purpose

```python
print(conversation["messages"]["content"])
```

`TypeError: list indices must be integers` — you skipped a step! After
`["messages"]` your finger is on a **list**, and lists need positions `[0]`,
not field names. This error message is your best friend for nested data:
it always means you confused which step you're on.

## In LessonTrace

This exact shape is the project's bloodstream:

- **OpenAI-style chat messages:** every request to the Meta model is a list of
  `{"role": ..., "content": ...}` dicts — the system message and the human
  message from your strings lesson.
- **API responses:** search results come back as a list of hit dicts, each
  with the lesson id, the excerpt text and the score.
- **The database:** a conversation row has messages; each message row has
  role, content, timestamp. The API assembles them into exactly the nested
  shape you traced above.
- When an interviewer asks "how does data flow through your RAG system?",
  this IS the answer's skeleton: question dict in → retrieval list-of-dicts →
  prompt messages list-of-dicts → answer dict out.

## Practice exercise

Write `results.py` with this data:

```python
results = [
    {"query": "what is //", "hits": 4, "top_score": 0.91},
    {"query": "variables", "hits": 2, "top_score": 0.66},
]
```

Print: the first query text, the second query's hit count, and the top score
of the last result (use `-1`). Then add `"reviewed": True` to the first
result dictionary and print the whole structure. Predict each output on
paper first.

## Check questions

1. In `conversation["messages"][0]["content"]`, how many steps does the finger
   take, and what kind of thing is it pointing at after each step?
2. `TypeError: list indices must be integers` — what mistake does this error
   almost always mean, in finger-walking terms?
3. Why is "a list of dictionaries" such a natural shape for search results —
   what does the list capture, and what does each dictionary capture?
