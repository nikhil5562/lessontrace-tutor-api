# From one question to an interview demo

Start with a pencil, not a list of technologies. Imagine a student asking
**“What does `7 // 2` do?”** A tutor has a bookshelf, a calculator and a
notebook. Which does the student need for an explanation? Which would prove
what actually runs? Which remembers their next question?

```text
Bookshelf  → search the 24 lessons for evidence
Calculator → run print(7 // 2) in a separate Python sandbox
Notebook   → store messages for this learner in PostgreSQL
```

These are capabilities, not three mandatory steps. Choose the route before
drawing the arrows.

| Learner wants | Route | What happens |
| --- | --- | --- |
| A passage to read | `GET /search/hybrid` | Returns ranked chunks. No chat model. |
| One explanation | `POST /answers` | Searches, then asks for a structured answer if there are hits. No history or code tool. |
| Actual output | `POST /run` | Executes the submitted snippet under resource limits. No chat model. |
| A follow-up question | `POST /conversations/{id}/tutor` | Reads recent messages, asks the model to choose tools, then saves a successful reply. |

Only the first route is public, and only without reranking. A learner token identifies
the caller; a server-side Meta key allows the two model-backed routes to
call the provider. Do not show either credential during a demo.

## 1. Draw the one-shot route

Draw six empty boxes. Put a finger on the first one. Before reading the
last column, predict what the next box needs.

| Box | Read this code | Hand the next box |
| --- | --- | --- |
| Receive | [AnswerRequest](../tutor/schemas.py) | A nonblank question, optionally a course unit |
| Identify and budget | [auth](../tutor/auth.py) and [budget](../tutor/budget.py) | Learner identity and a usage reservation |
| Retrieve | [hybrid search](../tutor/hybrid.py) | Up to five excerpts; the [router](../tutor/routers/answers.py) releases the database session before generation |
| Generate | [answer chain](../tutor/answers.py) | A draft answer, numbered citations and an insufficient-context flag |
| Check | [generate_answer](../tutor/answers.py) | Either an abstention or a draft whose citation numbers match the supplied passages |
| Respond | [answer route](../tutor/routers/answers.py) | Answer plus server-resolved sources; record token usage when available |

**Predict a failure.** The model writes `[6]` but only five passages were
supplied. Which box should stop it? What if it cites `[1]` and that passage
exists but does not support the claim?

<details>
<summary>Check after predicting</summary>

The citation check rejects `[6]`; the endpoint returns 502, not a fabricated
link. A valid `[1]` can still be irrelevant. A citation ID check is not
fact checking. Inspect the passage and evaluate the answer separately.

</details>

## 2. Draw the agent instead

```text
owned conversation → recent messages → model
                                        ├── final text → resolve cited sources → save
                                        └── tool call → validate → search or run → model
```

In [the graph](../tutor/agent.py), find `MAX_TOOL_ROUNDS` and
`MAX_TOOL_CALLS_PER_ROUND`. In [the route](../tutor/routers/tutor.py),
find the first `write_session` block. Predict what a learner sees in their
history if the model fails after that block commits.

<details>
<summary>Check after predicting</summary>

The learner's question survives. A failed turn does not create a successful
tutor reply. The graph permits up to three rounds of up to three tool calls
each, then asks for a final response without offering tools. The limits
bound loops; they do not guarantee good tool choices.

</details>

## 3. Give a 90-second demo without a paid key

Use the [Docker quickstart](../../README.md#try-it-with-docker--no-paid-model-key-needed).
Open `/docs` on the local API.

1. **First 20 seconds:** Explain the learner's problem. Call `GET /lessons/arithmetic`
   and point out the lesson text and its sources.
2. **Next 30 seconds:** Call `GET /search/hybrid` with `q=integer division`
   and `limit=3`. Read the heading and excerpt, not just the score. Explain
   why matching `//` and matching “division” are different tasks.
3. **Next 20 seconds:** Show the [saved answer samples](../evals/results/answers.json).
   Label these as recorded results, not a live response. Show one failure too.
4. **Last 20 seconds:** Explain a measured trade-off below. State which
   parts you personally implemented, tested or changed and where you used AI.

To demonstrate the graph without a paid key, use the [development setup](../README.md#run-it)
and run `uv run pytest -q tests/test_agent.py` from `tutor_api/`. Show the
[scripted model](../tests/conftest.py) so it is clear what these tests prove.

## 4. Defend two engineering decisions

**Search.** In the [saved rankings](../evals/results/retrieval.json), hybrid
put the right lesson first 19 times and vector search 17 times. But vector
found the expected lesson in five results 22 times, against hybrid's 20.
If the model reads five excerpts, why not compare generated answers across
both methods? Propose a new set of unseen questions and a human grading
rubric before choosing a winner.

**Reliability.** In the [original answer run](../evals/results/answers.md),
24 questions produced 19 answers, two abstentions and three parse failures.
One grading call failed, leaving 18 faithfulness scores. In the
[follow-up](05_evaluation_tracing.md#what-the-evaluation-caught), increasing the
completion limit from 1,800 to 4,000 allowed the three failed examples to
parse. That is a targeted check, not a fresh 24-question benchmark. Explain
the potential cost of a higher limit.

## 5. Prove you can change it

After the [six study sheets](README.md), do this exercise on a practice
branch with the development database running. No paid key is needed.

1. Close [hybrid.py](../tutor/hybrid.py). On paper, rank two lists:
   `A, B, C` and `C, A`. An item gets `1 / (60 + position)` for each
   list that contains it, starting at position 1. Add the points by hand.
2. Rebuild `fuse_ranks` in a scratch file. Use numeric IDs `1, 2, 3` for
   `A, B, C`. Add a duplicate in one list: it should not earn extra points.
3. Compare with [the tests](../tests/test_hybrid.py). On your practice branch,
   try your implementation in the module. Run `uv run pytest -q tests/test_hybrid.py`.
   Check that the first example returns `A, C, B`. Explain how ties are broken.
4. Before calling yourself interview-ready, draw both request paths without
   notes, diagnose one failing test, and explain one limitation without
   overclaiming. If you get stuck, return to the corresponding sheet.
