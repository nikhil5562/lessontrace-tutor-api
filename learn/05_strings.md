# Lesson 5 — Strings

## Why this exists

Programs talk in text: names, messages, questions, answers — and in an AI project,
**the prompts sent to the AI are strings built by the program**. Half of LessonTrace
is careful string assembly: the tutor's instructions, the lesson excerpts, and the
learner's question are joined into one big text before being sent to the model.

## The picture: beads on a string

```text
   word = "python"

   ┌───┬───┬───┬───┬───┬───┐
   │ p │ y │ t │ h │ o │ n │    one bead per character
   └───┴───┴───┴───┴───┴───┘
     0   1   2   3   4   5       positions count from ZERO

   len(word)      → 6        how many beads
   word[0]        → "p"      bead at position 0 (square brackets = "bead at")
   word + "!"     → "python!"    joining strings end to end
```

**Counting from zero** is the first big surprise: the first bead is position 0,
not 1. Think of it as "how many beads do I skip to reach it" — the first bead is
zero skips away.

**f-strings: string with holes.** When a message needs values inside it:

```python
name = "Sam"
day = 3
print(f"Hello {name}, day {day} of learning")
```

The `f` before the quote means "fill in the holes" — each `{name}` is replaced
by following that finger and copying what's in the box. Without the `f`,
`{name}` would print literally.

## Link to what you know

You know `print` (lesson 1), fingers and boxes (lesson 3). A string is just
another kind of value that can live in a box — next to the numbers from lesson 4.
`+` even works on strings, but it means *join*, not *add*: `"2" + "3"` is `"23"`.

## Simulate by hand

```python
first = "Learn"
second = "Trace"
project = first + second
print(project)
print(len(project))
print(f"I study {first}{second}")
print("{first} is text")
```

| Line | Output |
| --- | --- |
| `print(project)` | ? |
| `print(len(project))` | ? |
| `print(f"...")` | ? |
| `print("{first} is text")` | ? |

## Code last

Type it, run it, compare. Then:

```python
print("2" + "3")      # predict!
print(2 + 3)          # and this
print("ab" * 3)       # multiplication on strings — guess, then run
```

## Break it on purpose

```python
word = "hi"
print(word[10])
```

`IndexError: string index out of range` — you asked for a bead past the end.
The string has beads 0 and 1 only. Positions end at `len - 1`.

## In LessonTrace

Open `tutor_api/tutor/answers.py`: everything sent to the AI is assembled as
strings. The instructions live in one string (the "system" message), and the
learner's question plus the retrieved lesson excerpts are formatted into another
(the "human" message) — two separate string messages, both built with the tools
of this lesson. When you read it, look for exactly these pieces: string values
stored in variables, holes filled with f-string-style formatting, and `.strip()`
(a string tool that removes whitespace from the ends — used everywhere input is
cleaned). The "RAG" pattern the industry talks about is, at its mechanical
heart, string assembly plus an API call.

## Practice exercise

Write `intro.py`: variables `name`, `city`, `hours` (a number). Print one sentence
with an f-string: `I am NAME from CITY and I study HOURS hours a day.` —
with your values filled in. Then print the length of that sentence.

## Check questions

1. Why is `"2" + "3"` equal to `"23"` but `2 + 3` equal to `5`?
2. What does the `f` in `f"Hello {name}"` change, compared to the same text without it?
3. `"python"` has length 6, but `word[6]` is an error. Why is 6 both the length AND an invalid position?
