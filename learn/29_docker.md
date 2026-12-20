# Lesson 29 — Docker and Compose

## Why this exists

"Works on my machine" is the oldest failure in software: your laptop has Python
3.12, the server has 3.10, the database isn't installed, the config paths
differ. **Docker** is the shipping container of software: pack the program
together with its exact environment — OS libraries, Python version, everything —
into one sealed **image** that runs identically everywhere. **Docker Compose**
orchestrates several containers that belong together: the API plus its
database, wired with one file and one command.

## The picture: the shipping container

```text
   before containers:               with Docker:
   "install postgres, then          the sealed box:
   python 3.12, then the libs,      ┌────────────────────────┐
   set these env vars, hope         │ python 3.12 exactly    │
   nothing conflicts…"              │ + all libraries pinned │
        │                           │ + the app code         │
        ▼                           │ + startup command      │
   works here, breaks there         └────────────────────────┘
                                          │  runs the same on
                                          ▼  laptop, CI, Azure
                                    docker run → a CONTAINER:
                                    the box, opened and running

   Compose = the cargo manifest for several boxes at once:

   services:
     db:   postgres + pgvector      ← one sealed database box
     api:  the tutor server         ← one sealed app box
           └─ connected by name: the api reaches the db at "db:5432"

   docker compose up -d    ← one command, whole system running
```

Key vocabulary in one breath: a **Dockerfile** is the build recipe, an **image**
is the sealed box it produces, a **container** is a running instance of the box,
a **volume** is a folder that survives the container's death, and **Compose**
is the manifest wiring several containers together.

## Link to what you know

The terminal (lesson 2) is where containers are commanded. Modules (18) package
code — Docker packages the whole machine. The postgres server from lesson 28
is exactly what the `db` service provides without you installing anything.
And CI (25) is a container running your tests on GitHub's machines — the same
sealed-box guarantee.

## Simulate by hand

```yaml
services:
  db:
    image: postgres:16
  api:
    build: .
    ports:
      - "8000:8000"
```

| Question | Your answer |
| --- | --- |
| Which service is built from the project's own Dockerfile? | ? |
| Which is pulled ready-made? | ? |
| What does `8000:8000` connect to what? | ? |

## Code last

With Docker installed: in the LessonTrace repo, `cd tutor_api` and
`docker compose up -d` — watch a real database materialize. (Note: this starts
the database, which is what the tests and exercises need; the full API stack
uses `docker compose --profile app up`.) `docker compose ps`
shows the running boxes. `docker compose logs db` shows its diary.
`docker compose down` — everything stops. You just operated production-shaped
infrastructure on your own machine.

## Break it on purpose

Run `docker compose up` twice — the second time it says already running /
reuses containers: containers are cheap and repeatable. Then `docker compose
down -v` — the `-v` destroys the volumes too: all database data GONE. Do this
experiment BEFORE you've stored anything you care about — this command deletes
the real development database, which is exactly the point of the demonstration:
containers are cattle, not pets, and anything not in a volume or outside the
container vanishes.

## In LessonTrace

- `tutor_api/Dockerfile` — the recipe: python base, dependencies pinned,
  wasmtime sandbox runtime fetched, non-root user (security!), startup command.
  Sheet 06 walks it line by line.
- `docker compose` in development — the same postgres+pgvector the tests use.
- **CI builds the image and boots it** — the container check in the pipeline
  proves the box actually starts before merge.
- **Azure Container Apps** is the target of the optional deployment workflow.
- Interview line: "Building from the same Dockerfile reduces differences
  between machines. I still have to configure ports, secrets and the database."

## Practice exercise

Write a tiny Dockerfile for your todo_api (FROM python:3.12-slim, copy the code,
pip install fastapi uvicorn, and the startup command
`CMD ["uvicorn", "main:app", "--host", "0.0.0.0"]` — the host matters: inside
a container, the default loopback is unreachable from outside). Build it
(`docker build -t todo .`),
run it (`docker run -p 127.0.0.1:8000:8000 todo`), hit /docs from your browser.
Then break
it: change the port mapping and observe connection refused — understand what
`-p` actually forwards.

(Security habit worth forming now: `-p 8000:8000` publishes on ALL network
interfaces — anyone who can reach your machine could use your unauthenticated
practice API. `127.0.0.1:` binds only your own computer. Authentication is a
separate control: answers, code execution, conversations and optional reranking
require a learner token. Lessons, default search and health probes are public.)

## Check questions

1. Image vs container — which is the recipe/sealed box, which is the running
   instance? How many containers can one image produce?
2. Why does `down -v` destroy data but plain `down` doesn't — where does the
   database actually keep its files?
3. "Containers are cattle, not pets" — what design habit does this force about
   where important data lives?
