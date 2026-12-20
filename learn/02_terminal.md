# Lesson 2 — The terminal

## Why this exists

You can run a small Python example from a notebook. But how do you tell
another developer which file to run and in which folder? A **terminal**
lets you give instructions by typing commands. You can repeat them or let
a machine run them automatically. LessonTrace uses this to run its tests.

If you used Jupyter for Lesson 1, keep it for Python experiments. For this
lesson open **Terminal → New Terminal** in VS Code. The commands below are
for the terminal, not a Python cell or the `>>>` Python prompt.

## The picture: the filing cabinet and the assistant

```text
  your computer = a cabinet of nested folders

  C:\  (or / on Mac/Linux)
  └── Users
      └── nikhil
          ├── Documents
          ├── Downloads
          └── learn-python        ◄── you are here
              ├── predict.py
              └── about_me.py
```

The terminal is an assistant standing inside **one folder at a time**.
That folder is your "current location". Three commands control everything:

| Command | Meaning | Analogy |
| --- | --- | --- |
| `ls` (Mac/Linux) / `dir` (Windows) | list what is here | "assistant, what's in this drawer?" |
| `cd foldername` | move into a folder | walk into the next drawer |
| `cd ..` | move back up one level | step back out of the drawer |
| `python file.py` | run a program | "cook, follow this recipe card" |

The prompt line itself shows where the assistant stands, e.g.
`~/learn-python $` — read it as "you are inside learn-python".

## Link to what you know

You already know folders from clicking through Explorer/Finder. The terminal is
the same cabinet — you just walk through it by typing instead of double-clicking.
`cd` is double-clicking a folder; `ls` is opening it to look inside.

## Simulate by hand

Given this cabinet, write the commands that answer each:

```text
learn-python
├── week1
│   └── hello.py
└── week2
    └── variables.py
```

1. You stand in `learn-python`. How do you look inside `week1` without moving?
2. How do you walk into `week1` and run `hello.py`?
3. You are inside `week1`. How do you get back to `learn-python`?

(Answers at the bottom — try first, upside down on purpose.)

## Code last

Do it for real in the VS Code terminal (Terminal → New Terminal):

```bash
mkdir week1            # make a new folder (one command, same everywhere)
cd week1               # walk into it
```

Create `hello.py` inside with VS Code, type `print("from inside week1")`, then:

```bash
python hello.py        # run it
ls                     # or: dir   — look inside
cd ..                  # step back out
```

## Break it on purpose

Type `cd week9` (doesn't exist). Read the error: `No such file or directory`.
The assistant is not broken — you sent it into a drawer that isn't there.
Check the current folder and spelling first. `ls` first, then `cd`.

## In LessonTrace

Don't run these yet — this is a preview. After setup, inside the repository's
`tutor_api/` folder, you will type:

- `docker compose up -d` — start the database
- `uv run pytest` — run the test suite
- `uv run uvicorn tutor.main:app` — start the tutor server

These examples assume you are inside `tutor_api/`, where the configuration
files live. The same idea applies to your practice program: when you say
`python hello.py`, Python looks for that file in your current folder.

## Practice exercise

Create this structure with terminal commands only (no clicking):

```text
learn-python
└── practice
    ├── notes
    └── programs
```

Then walk into `programs`, create a file `test.py` that prints your name, and run it —
all without leaving the terminal except typing the file content.

## Check questions

1. You are inside `learn-python/week1` and `python hello.py` says
   `can't open file 'hello.py': No such file or directory` — but the file exists.
   What is the most likely reason?
2. What is the difference between `ls` and `cd`?
3. Why do programmers prefer typing commands over clicking, when clicking feels easier?

---

*Answers to the hand simulation: 1. `ls week1` · 2. `cd week1` then `python hello.py` · 3. `cd ..`*
