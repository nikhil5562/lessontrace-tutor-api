# Lesson 26 — HTTP, APIs and JSON

## Why this exists

Programs on different machines need to talk: your browser to GitHub, the
LessonTrace server to the Meta AI, the learner's browser to the tutor API.
**HTTP** is the postal system of the internet — every interaction is one
**request** letter sent and one **response** letter received. **APIs** are just
programs whose customers are other programs, and **JSON** (lesson 8, 17) is the
paper they write on. This lesson is the moment everything so far connects to
the real internet.

## The picture: the postal system

```text
   REQUEST letter                     RESPONSE letter
   ┌──────────────────────┐           ┌──────────────────────┐
   │ POST /answers        │  method   │ 200 OK               │  status
   │ Host: api.example    │  + path   │                      │
   │ Authorization: …     │  headers  │ {"answer": "…",      │  body
   │                      │           │  "citations": […]}   │
   │ {"question": "…"}    │  body     │                      │
   └──────────────────────┘           └──────────────────────┘
```

The pieces you'll read in every API forever:

| Piece | Meaning | Examples |
| --- | --- | --- |
| Method | what you want to do | `GET` read · `POST` create/act · `DELETE` remove |
| Path | which thing | `/lessons/arithmetic` · `/conversations/7/tutor` |
| Query string | optional filters after `?` | `/lessons?unit=loops` |
| Headers | meta-information | `Authorization: Bearer <token>` |
| Body | the data (usually JSON) | `{"question": "What does // do?"}` |
| Status | how it went | `200` ok · `201` created · `401` not logged in · `404` not found · `422` invalid input · `429` too many requests · `5xx` server trouble |

**REST** is the convention of noun-shaped paths plus methods-as-verbs — no
formal magic, just the shared style everyone uses.

## Link to what you know

Dicts ARE JSON bodies (lesson 8) — you wrote `{"question": "..."}` by hand in
lesson 8. Status codes are the fork outcomes (lesson 13) made visible: 404 is
the `if lesson is None: raise` branch arriving by post. Exceptions (16) are
what 4xx/5xx encode across the network. You already understand every piece —
this lesson assembles them.

## Simulate by hand

```bash
curl -i https://api.github.com/users/nikhil5562
```

Predict before running: the method (curl's default?), the path, the status
code, and two fields you'll find in the JSON body. `-i` shows the response
headers — read them like a letter's envelope.

## Code last

Run these three and inspect each response:

```bash
curl -i https://api.github.com/users/nikhil5562
curl -i https://api.github.com/users/definitely-not-a-real-user-xyz
curl -i "https://api.github.com/search/repositories?q=fastapi&per_page=1"
```

For each: write down method, path, query string if any, status, and one body
field. Notice 200 vs 404 — same postal system, different answer letters.

## Break it on purpose

```bash
curl -i -X POST https://api.github.com/users/nikhil5562
```

`404` or similar — POSTing to a read-only address. The server understood your
letter perfectly; it just has no such mailbox for that method. Status codes
are precise: read them before reading bodies.

## In LessonTrace

This lesson IS the project's front door:

- `GET /health` → `{"status": "ok"}` — Azure's heartbeat check, 200 means alive.
- `POST /answers` with `{"question": "..."}` → 200 with the cited answer, or
  422 if the question is empty, or 401 without a token, or 429 past the rate
  limit — every status from the table, in one endpoint.
- `POST /conversations/{id}/tutor` — the agent's door.
- The Meta AI integration is the SAME lesson outbound: LessonTrace is itself a
  customer of Meta's API, POSTing JSON and reading JSON. Servers are clients too.
- Interview line: "I can trace one HTTP request through my entire system:
  nginx-style routing, auth dependency, validation, service layer, database,
  and the response mapping — including which failure becomes which status."

## Practice exercise

Use curl against a free test API (`https://jsonplaceholder.typicode.com`):
GET a post, GET a nonexistent one (watch the 404), POST a new one with
`-X POST -H "Content-Type: application/json" -d '{"title":"hi","body":"test","userId":1}'`.
Write down the full request letter and response letter for each, in the table
format above.

## Check questions

1. A learner sends `POST /conversations` and it succeeds — why is 201 better
   than 200 here?
2. What's the difference between 401 and 422 — which one means "we don't know
   who you are" and which means "we know you but your letter is malformed"?
3. `GET /lessons?unit=loops` vs `GET /lessons/loops` — same information, two
   shapes. What does each shape imply about what "loops" is?
