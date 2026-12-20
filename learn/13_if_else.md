# Lesson 13 — if / else: decisions

## Why this exists

Loops repeat; decisions choose. Every real program constantly picks a path:
answer or refuse, charge the budget or reject, cache hit or recompute. Without
decisions a program is a train on rails — with `if`, it can steer. The AI tutor
itself is a chain of decisions: is the learner logged in? are there search hits?
are the citations real?

## The picture: the fork in the road

```python
if tokens_used > limit:
    print("budget exceeded")
else:
    print("carry on")
```

```text
        referee: tokens_used > limit?
              │
        ┌─────┴─────┐
      True          False
        │             │
   print("budget   print("carry
   exceeded")      on")
        │             │
        └─────┬─────┘     ← either way, continue below after
              ▼
        rest of program
```

Rules:

1. The referee needs a yes/no answer. Usually that's a **comparison** (lesson 6),
   but any value works: Python treats empty things (empty list, empty string, 0,
   None) as False and non-empty ones as True — this is called **truthiness**,
   and it's why `if hits:` reads as "if there are any hits".
2. Only the indented block under the winning branch runs. The other is skipped entirely.
3. `else` is optional — sometimes there's nothing to do in the False case.
4. `elif` (else-if) chains more forks, checked top to bottom, first True wins:

```python
if score >= 0.8:
    grade = "strong"
elif score >= 0.5:
    grade = "okay"
else:
    grade = "weak"
```

## Link to what you know

You know the referee from comparisons, and indentation-as-structure from loops.
`if` is the same two ideas fused: the referee whistles once, and indentation
marks which lines belong to which branch.

## Simulate by hand

Trace with flow arrows — draw the fork, then follow one input at a time:

```python
hits = 0
if hits == 0:
    answer = "I don't know"
else:
    answer = "found it"
print(answer)
```

| Input state | Referee says | Output |
| --- | --- | --- |
| `hits = 0` | ? | ? |
| `hits = 3` (imagine it instead) | ? | ? |

That `hits == 0` shape is not random — it's the abstention check: when search
finds nothing, the honest answer is "I don't know" instead of an invention.

## Code last

Type both versions, run, compare. Then the elif chain — predict the grade for
scores 0.9, 0.5, 0.3 before running.

## Break it on purpose

```python
if hits = 0:        # one = !
```

`SyntaxError` — the referee only compares (`==`), never stores (`=`). This is
where the lesson-6 trap bites hardest, because `if` demands a True/False answer.
(And notice: this time it IS a SyntaxError — inside `if`, a bare `=` can't even
be read as a keyword argument the way it could inside a call.)

## In LessonTrace

- **Abstention**: `if not hits:` in the answers flow — no retrieval, no answer;
  the system says it doesn't know rather than hallucinating. This exact fork is
  what the adversarial evals test.
- **Citation verification**: `if not ids or ids != inline or ...` — the fork
  between accepting the AI's answer and rejecting it entirely (the API refuses
  rather than serving an answer with made-up citations).
- **Budget enforcement**: `if usage + reservation > limit: raise` — the fork
  between serving the learner and refusing.
- Interview line: "every safeguard in the system is, mechanically, an if-statement
  placed between the model and the user. Safety is not magic — it's branching."

## Practice exercise

Write `grader.py`: a variable `score` (pick a value). Print "distinction" for
80+, "pass" for 50–79, "fail" below 50 — using `if/elif/else`. Trace all three
paths on paper with flow arrows, then test each by editing the value. Bonus: add
a first check — if score is over 100 or under 0, print "invalid" and nothing else.

## Check questions

1. Why must the expression after `if` be a comparison (True/False) — what would
   the fork even mean otherwise?
2. In an `if/elif/elif/else` chain, how many blocks can run in one pass?
3. `if hits = 0` is a SyntaxError but `print(hits = 0)` is a TypeError — same
   typo, different error families. What difference in context explains it?
