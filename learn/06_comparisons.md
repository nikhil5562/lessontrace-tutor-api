# Lesson 6 — Comparisons and True/False

## Why this exists

Programs constantly **check** things: is this learner logged in? Is this citation
real? Has today's token budget run out? Every check is a **comparison**, and its
answer is one of two special values: `True` or `False`. These two values are the
atoms of every decision any program ever makes — including the AI agent's.

## The picture: the referee

```text
   7 // 2 == 3        ← the referee inspects both sides and whistles:
                        True  or  False   (only those two answers, ever)

   ==   same as            !=   different from
   <    smaller than       >    bigger than
   <=   smaller or equal   >=   bigger or equal
```

**The most important line in this lesson:**

```text
   =   STORE     (one finger moves; from lesson 3)
   ==  COMPARE   (the referee asks: same value?)
```

`x = 5` puts 5 in the box. `x == 5` asks whether the box already holds 5.
Beginners mix these up for months — burn the difference in now.

`True` and `False` are values, like numbers and strings — they can live in boxes:

```python
is_logged_in = True
budget_left = 5000 > 0     # the referee answers True, the finger stores it
print(budget_left)         # True
```

## Link to what you know

You know `//` and `%` (lesson 4) — now you can check their answers.
You know strings (lesson 5) — comparisons work on them too: `"abc" == "abc"` is
`True`, and string comparison is case-sensitive: `"Sam" == "sam"` is `False`.

## Simulate by hand

```python
x = 10
half = x // 3
print(half == 3)
print(x > 7)
print(x != 10)
print("fine" == "fine")
print(x == "10")
```

| Line | Output |
| --- | --- |
| `print(half == 3)` | ? |
| `print(x > 7)` | ? |
| `print(x != 10)` | ? |
| `print("fine" == "fine")` | ? |
| `print(x == "10")` | ? — careful! |

## Code last

Type it, run it, compare with your table. Then the real trap — the one that
actually bites beginners — is not an error at all:

```python
x = 10
x = 3        # typo: meant x == 3 (compare), wrote x = 3 (store)
print(x)
```

Python happily obeys the wrong instruction and shows `3`. No error, no warning —
the finger simply moved. This silent mistake is why the store-vs-compare
difference matters so much: the bug never announces itself.

## Break it on purpose

```python
print(5 == "5")
```

No error — but `False`! The number 5 and the string `"5"` are different kinds of
things, like 5 chocolates versus the letters "5 chocolates" written on paper.
This exact trap appears in real APIs constantly, because everything arriving from
the network starts as text.

## In LessonTrace

This lesson is the project's immune system. In `tutor/answers.py` (the `generate_answer`
function) the retrieved lesson excerpts are numbered, and the AI must cite those numbers in its
answer — the server then compares the cited numbers against the excerpts it really
sent (set membership checks built from `==` comparisons). A citation outside that
set is the AI making things up, and the comparison is what catches it. Same in `tutor/auth.py`: the token the learner sends is compared
(`==`) with the tokens in the database — equality IS the login. And the budget
check in `tutor/budget.py` is `usage > limit` — one comparison deciding whether
the learner may ask another question today.

## Practice exercise

Write `checks.py`:

1. store `limit = 60000` and `used = 45000`,
2. print whether the budget is exceeded (`used` bigger than `limit`),
3. print whether the two strings `"meta"` and `"Meta"` are equal,
4. store the result of `17 % 5 == 2` in a variable `remainder_correct` and print it.

Predict all outputs on paper first.

## Check questions

1. Explain `=` versus `==` in one sentence each, using the finger and referee pictures.
2. Why is `5 == "5"` False rather than an error or True?
3. `budget_left = 5000 > 0` — what exactly is stored in the `budget_left` box: the number, the comparison, or something else?
