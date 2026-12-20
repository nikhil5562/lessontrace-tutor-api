# Lesson 24 — Testing with pytest

## Why this exists

"This code works" means nothing without proof — and memory of what you tested
by hand fades in a week. **Tests** are executable proof: small programs that
run your code with known inputs and verify the outputs, re-runnable forever.
Their real power appears when you CHANGE code: you can rerun the same checks
and see which expectations no longer hold. A passing test only proves what
it actually checks.

## The picture: the exam papers

```python
# budget.py — the code
def fits_budget(used, planned, limit):
    return used + planned <= limit

# test_budget.py — the exam
def test_within_budget():
    assert fits_budget(1000, 500, 60000) is True

def test_over_budget():
    assert fits_budget(59999, 500, 60000) is False

def test_exact_boundary():
    assert fits_budget(59500, 500, 60000) is True
```

```text
   assert x       = "the examiner checks: x must be True,
                     otherwise this exam FAILS, loudly, naming itself"

   pytest runs every test_ function in every test_ file:
       pass pass pass FAIL pass — and shows you exactly what
       the failing one expected vs what it got
```

Rules of good exams:

1. **Test behavior, not implementation** — the exam checks answers, not which
   pen was used. Then you can rewrite the inside freely.
2. **Boundaries are where bugs live** — exactly at the limit, empty inputs,
   zero, one. The `test_exact_boundary` above catches off-by-one errors that
   "normal" tests miss.
3. **One failure = one idea** — small tests that each check one thing, named
   after what they prove. `test_invalid_citation_keeps_learner_message` is a
   sentence you can read in the CI output.
4. **Fixtures** are shared exam setup: `@pytest.fixture` builds the database
   connection or sample data once, and tests declare they need it as a
   parameter — pytest injects it.

## Link to what you know

You've been doing manual testing since lesson 1 — run, look, compare. Pytest is
that loop written down so it never depends on your memory or attention. The
"break it on purpose" sections were informal tests; `assert` formalizes exactly
that expectation. `try/except` (lesson 16) reappears inverted: `pytest.raises`
checks that the alarm DOES fire when it should.

## Simulate by hand

```python
def clamp(x, low, high):
    if x < low:
        return low
    if x > high:
        return high
    return x
```

Before coding anything: write down the exam questions. What inputs are worth
checking? (Hint: inside range, below low, above high, exactly AT low and high —
five exams. What should each return?)

## Code last

Write `clamp.py` and `test_clamp.py` with your five tests. Run `python -m pytest
test_clamp.py -v`. Read the output format: dots, file names, percentages. Then
deliberately break `clamp` (change the first `<` to `>`), re-run, and read how
pytest shows the failure — expected vs actual, exact line. (Interesting edge:
changing `<` to `<=` would NOT be caught — at the boundary both return the
same value. Choosing mutations that actually change behavior is a real testing
skill.)

## Break it on purpose

```python
def test_nothing():
    pass
```

Passes! A test that asserts nothing proves nothing — the silent danger of test
suites is vacuous tests. LessonTrace's answer evaluation now rejects a pass
when no passages were retrieved: otherwise the check could pass without
ever exercising the model. Always ask: could this test ever fail?

## In LessonTrace

- **Automated tests** in `tutor_api/tests/` — endpoint tests (does /answers
  reject empty questions with 422?), access checks (who owns a conversation?),
  regression tests (the sandbox corrupted-runtime bug has its own test now).
- **The fixture system**: `client`, `learner`, `course` in conftest.py —
  shared setup injected into tests, exactly the `@pytest.fixture` pattern.
- **CI runs them on relevant changes** to the API, lessons or build files.
  The paid answer evaluation is separate.
- Interview exercise: show a failing test, explain why it fails, then fix
  the code and run the test again without weakening the assertion.

## Practice exercise

Take your `bank.py` Account class from lesson 19 and write `test_bank.py`:
deposit increases balance, withdrawal decreases it, overdraw refusal leaves
balance unchanged, exact-balance withdrawal succeeds (boundary!). Run pytest.
Then introduce a deliberate bug in `withdraw` and watch one specific test name
the failure.

## Check questions

1. Why are boundary values (exactly at the limit) more valuable tests than
   typical values — what bug family do they catch?
2. What makes a test "vacuous" — and why is a passing vacuous test worse than
   no test at all?
3. How do fixtures change test-writing — what do they save, and what do they
   guarantee about each test's starting state?
