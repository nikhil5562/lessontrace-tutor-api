# Lesson 4 — Arithmetic

## Why this exists

Computers exist to calculate. In LessonTrace, arithmetic is everywhere: counting
the tokens a learner has left today, computing how long a program ran, splitting
lessons into chunks. The operators look like school maths but have two traps —
division and remainders — that even experienced programmers think about carefully.

## The picture: the calculator with exact habits

```text
   +  -  *          work as you expect

   /   division, always gives a decimal answer:  10 / 4  →  2.5
   //  "how many whole times does it fit":     10 // 4 →  2
   %   "what's left over":                     10 % 4  →  2
   **  power:                                   2 ** 3 →  8
```

**`//` and `%` are two questions about the same division:**

```text
   17 chocolates, 5 children

   17 // 5 = 3     ← each child gets 3 whole chocolates
   17 %  5 = 2     ← 2 chocolates are left in the bowl

   check: 3 × 5 + 2 = 17  ✓   for whole numbers, always: (a // b) × b + (a % b) = a
```

**One kind of number or two:** Python distinguishes whole numbers (`int`) from
decimal numbers (`float`). `/` always gives a `float` — even `10 / 2` is `5.0`.
That `.0` matters later: you can slice a list with `//` results but not `float`s.

## Link to what you know

You already know `=` stores (lesson 3). Arithmetic on the right side happens
**before** the storing — the right side is always fully calculated first,
then the finger moves. `total = price + tax` = "work out price + tax, then store".

## Simulate by hand

The running-total pattern — the single most common loop-shape in real programs.
Trace it:

```python
total = 0
total = total + 7
total = total + 4
print(total)
print(7 % 4)
print(7 // 4)
print(7 / 4)
```

| Line | `total` box now holds | Output |
| --- | --- | --- |
| `total = 0` | 0 | — |
| `total = total + 7` | ? | — |
| `total = total + 4` | ? | — |
| `print(total)` | — | ? |
| `print(7 % 4)` | — | ? |
| `print(7 // 4)` | — | ? |
| `print(7 / 4)` | — | ? |

## Code last

Type it into `calc.py`, run, compare. Then try grouping:

```python
print(2 + 3 * 4)      # predict first!
print((2 + 3) * 4)    # and this one
```

Multiplication happens before addition (school rules) — parentheses change the
order, exactly like in maths.

## Break it on purpose

```python
print(10 / 0)
```

`ZeroDivisionError: division by zero`. Read it slowly: it names the error family
(division), the line, and the reason. You will meet this exact error inside the
LessonTrace sandbox lessons later — now you've already seen it in your own code.

## In LessonTrace

This is not abstract — the project's most-asked beginner question IS arithmetic:
"what does `//` do?" The tutor agent can **actually run** `7 // 2` in the sandbox
with its code-running tool and show `3`, instead of guessing. And in
`tutor/budget.py` the daily token limit is running-total arithmetic: when a
request starts, the project reserves tokens for it, adds the real cost when the
answer finishes, and checks usage against the day's limit.
The box-and-finger trace you just did IS how the budget works.

## Practice exercise

A learner gets 60,000 tokens per day. Each answer costs about 4,000 tokens.
Write `tokens.py` that calculates and prints:

1. how many full answers fit in one day (`//`),
2. how many tokens are left over (`%`),
3. the same as an exact decimal (`/`).

Predict all three on paper first.

## Check questions

1. What are `15 // 4`, `15 % 4` and `15 / 4`? Verify: does `(15 // 4) × 4 + (15 % 4)` give back 15?
2. Why does `total = total + 7` not mean "total is the same as total plus 7 forever"?
3. `print(2 + 3 * 4)` prints 14, not 20. What rule decides this, and how do you force the other order?
