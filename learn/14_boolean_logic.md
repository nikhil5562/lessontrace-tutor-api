# Lesson 14 — Boolean logic: and, or, not

## Why this exists

Real decisions are rarely one question. "Is the learner logged in **and** within
budget?" "Is the citation missing **or** mismatched?" One comparison can't
express that — you need to combine referees. `and`, `or` and `not` are the
wiring that connects simple checks into real-world rules.

## The picture: the two-referee circuit

```text
   AND — both referees must whistle True:
        logged_in AND within_budget → serve
        like two switches in series: electricity flows only if BOTH are on

   OR — at least one must whistle True:
        citation_missing OR mismatched → reject
        like two doors: either one opening lets you through

   NOT — flips the answer:
        not logged_in  ==  "it is False that they're logged in"
```

The truth tables, in the only form worth learning:

```text
   and:  True only when BOTH sides True
   or:   False only when BOTH sides False
   not:  True ↔ False swapped
```

**Short-circuiting** — the detail that becomes important later: Python is lazy.
For `A and B`, if A is False it never even evaluates B (the result is already
decided). For `A or B`, if A is True it never evaluates B. This is why you can
write `if hits and hits[0]["score"] > 0.8:` — the second half only runs when
`hits` is non-empty, so the indexing can't crash. One line, two referees, the
order protecting you.

## Link to what you know

You know single referees (lesson 6) and single forks (lesson 13). Boolean logic
is the wiring *between* referees before the fork: combined whistles feeding one
decision. You already use this in speech: "I'll go if it's not raining and I
have time" — two conditions, both required.

## Simulate by hand

```python
logged_in = True
within_budget = False
print(logged_in and within_budget)
print(logged_in or within_budget)
print(not within_budget)
print(not logged_in and within_budget)
```

| Line | Result |
| --- | --- |
| `logged_in and within_budget` | ? |
| `logged_in or within_budget` | ? |
| `not within_budget` | ? |
| `not logged_in and within_budget` | ? — careful! |

The last line has a precedence rule: `not` binds tightest, then `and`, then `or`.
So it reads `(not logged_in) and within_budget` — not `not (logged_in and ...)`.
When in doubt, use parentheses: they're free and they never lie.

## Code last

Type it, run it, compare. Then flip `within_budget` to True and re-predict every
line before re-running.

## Break it on purpose

```python
age = 20
print(18 <= age < 65)
```

This is NOT broken — it prints True! Python allows chained comparisons, which
reads exactly like maths. The trap: `age < 65 and 18 <= age` means the same but
is wordier. Now the real breakage: try `print(True and "yes")` — Python returns
`"yes"`, not True! `and`/`or` actually return one of their *operands*, not a
strict boolean — fine in `if` conditions, surprising in prints. Worth seeing
once so it never confuses you in the wild.

## In LessonTrace

- **Auth + rate limiting**: a request is served when `authenticated and
  within_rate_limit and within_budget` — three referees in series.
- **Abstention**: `if not hits` — one flip deciding honesty over invention.
- **Retrieval filtering**: when the learner picks a unit, chunks are filtered to
  it — and ranking combines keyword and semantic scores, so the strongest
  evidence rises (filtering is the AND, ranking is the ordering).
- The short-circuit pattern `hits and hits[0]...` appears in real codebases
  constantly; recognizing it is a small superpower in code reviews.

## Practice exercise

Write `access.py`: variables `has_token`, `token_valid`, `tokens_left`. The
request may be served only when all three are favorable (`has_token` and
`token_valid` True, `tokens_left` above 0). Print "served" or "refused" using
one combined condition — then print *why* it was refused, using separate checks:
no token, invalid token, or empty budget. Trace with every combination of the
three inputs on paper (8 combinations — draw the table!).

## Check questions

1. In `A and B`, when is B never evaluated — and why does that make
   `if hits and hits[0]["score"] > 0.8` safe?
2. What does `not` bind tighter than — and how do parentheses remove all doubt?
3. True or False: `True or anything` is always True. What does that make `or`
   useful for in practice (think: defaults)?
