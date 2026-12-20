# Lesson 1 — What a program is

## Why this exists

A computer is fast but has no common sense. It cannot guess what you mean.
So we hand it a **recipe**: exact steps, in order. That recipe is a program,
and Python is a language for writing it in words close to English.

Every program you will ever write — including the whole LessonTrace Tutor API —
is just this: instructions the computer follows one at a time, exactly as written.
When the result is wrong, the instructions were wrong (or misunderstood). That is
why reading errors is a skill, not a failure.

## The picture: the cook and the recipe card

```text
  recipe card (hello.py)          the cook (Python)
  ┌───────────────────────┐
  │ 1  print("Hi")        │  ◄── finger starts here, does it
  │ 2  print(2 + 3)       │  ◄── moves down one line, does it
  │ 3  print("Bye")       │  ◄── moves down, does it
  └───────────────────────┘      then stops: no more lines

         flow arrow: always top → bottom, one line at a time
```

- The cook (Python) keeps a **finger** on one line at a time.
- `print(...)` means: say out loud whatever is inside the brackets.
- `"Hi"` in quotes is **text**: say it exactly as written.
- `2 + 3` without quotes is **work to do first**: work it out, then say the answer.

## Link to what you know

It is exactly like following directions: "turn left, then go straight, then stop."
The order matters, and skipping a step gets you lost.

## Simulate by hand (paper first!)

Before touching the computer, put your finger on each line of this program and
write what the cook says:

```python
print("Start")
print("10 - 4")
print(10 - 4)
print("End")
```

| Line | Finger is on | Cook says |
| --- | --- | --- |
| 1 | `print("Start")` | ? |
| 2 | `print("10 - 4")` | ? |
| 3 | `print(10 - 4)` | ? |
| 4 | `print("End")` | ? |

## Setup (once, about 20 minutes)

1. Install **Python** from [python.org/downloads](https://python.org/downloads).
   On the first installer screen **tick "Add python.exe to PATH"**, then Install Now.
2. Install **VS Code** from [code.visualstudio.com](https://code.visualstudio.com).
3. In VS Code: Extensions icon (four squares) → search **Python** → install the one by Microsoft.
4. Check: Terminal → New Terminal → type `python --version` → Enter.
   You should see something like `Python 3.12.x`. (On Mac type `python3` everywhere instead of `python`.)

## Code last

1. Create a folder `learn-python` and open it in VS Code (File → Open Folder).
2. New file `predict.py`, **type** the 4 lines from the table above. Do not paste.
3. Save, then in the terminal: `python predict.py`
4. Compare the output with your table. Any mismatch is your clue — look at that line again.

## Break it on purpose

1. Remove the closing `"` on line 1 and run it. Python answers `SyntaxError` —
   "I cannot even read this" — and names the line. Nothing runs at all.
2. Fix it. Change `print` to `Print` and run. Now `NameError` —
   Python is case-sensitive; `Print` is a name it has never heard of.
3. Fix it again. You have now met the two most common beginner errors on purpose,
   in a safe place. They will never scare you again.

## In LessonTrace

Think of the tutor API as a stack of recipe cards. The card for a one-off
answer has a sequence: check the learner's login → search the lessons →
ask the AI if there are passages → check the citation numbers → reply.
Later you'll learn how Python chooses a card and when it can skip a step.

## Practice exercise

Write `about_me.py` that prints three lines: your name, your city, and your weekly
study hours multiplied by 4 — calculated by Python, not by you.

## Check questions

1. What is the difference between `print("2 + 3")` and `print(2 + 3)`? What does each show?
2. You ran a program and got `NameError: name 'pront' is not defined`. What is wrong, and how do you fix it?
3. Your program has 3 lines and line 2 has a `SyntaxError`. Does line 1 run? Try it — what did you see?
