# Lesson 8 — Dictionaries

## Why this exists

Lists find things **by position**. But most real data is found **by name**:
a learner's email, a lesson's id, a setting's key. A **dictionary** is a set
of labelled boxes: instead of locker numbers, each box has a tag — the **key** —
and you look things up by the tag. JSON, the language APIs speak, is exactly
this shape. When you understand dictionaries, you understand every API response
in the world.

## The picture: the labelled counter

```text
   learner = {"name": "Sam", "tokens_used": 4200, "active": True}

   learner → ┌──────────────┬─────────────┬──────────┐
   keys ───→ │ "name"       │"tokens_used"│ "active" │
             ├──────────────┼─────────────┼──────────┤
   values ─→ │ "Sam"        │ 4200        │ True     │
             └──────────────┴─────────────┴──────────┘

   learner["name"]         → "Sam"        look up by tag
   learner["tokens_used"]  → 4200
   learner["active"] = False              change what's in one box
   learner["city"] = "Kochi"              add a brand-new labelled box
   "name" in learner       → True         is there a box with this tag?
```

Three rules:

1. Keys are unique — a tag names exactly one box. Storing under the same key
   **replaces** what's in it.
2. Keys are usually strings; values can be anything — numbers, strings,
   True/False, lists, even other dictionaries.
3. Looking up a missing key is an error: `learner["age"]` → `KeyError`.
   The safe lookup is `learner.get("age")` → `None` instead of an error.

**This is JSON.** Compare:

```python
{"question": "What does // do?"}
```

That is simultaneously valid Python dictionary syntax AND the JSON body a
learner sends to `POST /answers`. JSON *is* dictionaries-and-lists written as
text. You already know how to read every API body in LessonTrace.

## Link to what you know

A list is a counter with numbered positions; a dict is a counter with named
tags. Same lookup brackets `[]`, but inside them a string key instead of a
position number. And like lists, dicts are mutable — the same shared-row trap
applies (two fingers, one counter).

## Simulate by hand

```python
usage = {"day": "monday", "tokens": 1000}
usage["tokens"] = usage["tokens"] + 500
usage["day"] = "tuesday"
print(usage["tokens"])
print(usage.get("email"))
print("tokens" in usage)
```

| Line | Result |
| --- | --- |
| `usage["tokens"]` | ? |
| `usage.get("email")` | ? |
| `"tokens" in usage` | ? |

## Code last

Type it, run it, compare. Then build the API shape yourself:

```python
body = {"content": "What does // do?"}
print(body)
```

In your source code, with double quotes, that is exactly the JSON body the
LessonTrace answer endpoint expects. (Python prints dicts back with single
quotes — same data, different spelling. JSON text always uses double quotes.)

## Break it on purpose

```python
print(usage["limt"])     # typo: meant "limit"
```

`KeyError: 'limt'` — and Python helpfully shows you the exact wrong key.
Most KeyErrors in real projects are typos like this. The fix is either the
correct spelling or `.get()` when missing is acceptable.

## In LessonTrace

- **Many API requests and responses** have a dict shape: `{"question": "..."}` goes
  in to `POST /answers`, and `{"answer": "...", "citations": [...]}` comes back.
  (The chat endpoint `/conversations/{id}/tutor` has its own pair: `{"content":
  "..."}` in, and a dict with a nested `"message"` dict inside it back out —
  yes, dictionaries inside dictionaries, which is exactly the next lesson.)
- **`tutor/config.py`**: settings are named values — the dict idea, because
  "which setting" is always a name question, never a position question.
- **The database rows** come back as objects with named fields — same mental
  model: `lesson.title`, `message.content` (you'll meet the object version in
  the classes lesson; the intuition is identical).
- Interview answer gold: "APIs exchange JSON, which maps directly onto dicts
  and lists in Python — FastAPI validates the dict shape automatically with
  Pydantic models."

## Practice exercise

Write `profile.py`: a dictionary about yourself with keys `name`, `city`,
`hours_per_week` and `started` (True/False). Print each value by key —
one print per line. Then update `hours_per_week` by adding 2, add a new key
`goal` with the job you're aiming for, and print the whole dictionary.

## Check questions

1. What's the difference between `usage["email"]` and `usage.get("email")` when
   there is no email key? When would you choose each?
2. Why do lists use positions but dictionaries use names? Give one example of
   data that fits each.
3. `d = {"a": 1}; d["a"] = 5` — is there now one box or two under `"a"`? What rule decides?
