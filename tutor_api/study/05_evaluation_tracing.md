# Step 5: Evaluation and tracing

## What this step adds

Step 5 makes retrieval and generated answers measurable. `rank_chunks` exposes
vector, keyword, hybrid, and reranked retrieval to a fixed evaluation dataset.
The answer harness checks groundedness, answer relevance, context precision,
run-to-run stability, and adversarial behavior. Optional Langfuse tracing
records answer and tutor turns, with LangChain callbacks for the model and
LangGraph nodes.

The measurements are diagnostics, not a claim that an LLM judge is ground
truth. The answer evaluator uses the same Meta model to generate and judge
answers, and this dataset has no reference answers. Read the result files
before changing prompts, metrics, or retrieval settings:

- [`evals/results/retrieval.md`](../evals/results/retrieval.md)
- [`evals/results/answers.md`](../evals/results/answers.md)

## Follow an evaluation run

The retrieval evaluator in `evals/retrieval_eval.py` loads the fixed questions
from `evals/dataset.py` and asks `rank_chunks` to retrieve for each configured
method. For each question, it compares the returned concept IDs with the
expected concept ID and aggregates hit@k and MRR. The saved JSON contains the
per-method result data; the Markdown file is a compact report.

The answer evaluator in `evals/answer_eval.py` runs the same course questions
through hybrid search and `generate_answer`, then scores eligible answers with
Ragas 0.4.4. It also includes off-topic and prompt-injection cases that are
checked against the expected refusal behavior. `--limit 2 --stability 1` is a
small smoke run; without options the evaluator uses all 24 course questions,
the adversarial cases, and five faithfulness stability checks. It writes
`answers.json` and `answers.md` under `evals/results/`.

The full run uses `META_API_KEY` for answer generation and the Ragas judge.
The public results omit the original Langfuse trace IDs. The questions,
answers, scores and errors are unchanged.
The retrieval run uses the local embedding model and seeded development data.
The answer run also submits score events through the Langfuse SDK when tracing
keys are configured.

## Retrieval metrics and measured results

For each question, the dataset specifies a target lesson concept:

- **Hit@k** is the fraction of questions whose target concept appears in the
  first *k* retrieved chunks.
- **MRR@5** is the mean reciprocal rank of the first target-concept chunk in
  the first five results. A target at rank 1 contributes 1; rank 2 contributes
  1/2; a target not in the first five contributes 0.

The following values come from the committed 24-question retrieval result:

| Method | Hit@1 | Hit@3 | Hit@5 | MRR@5 |
| --- | ---: | ---: | ---: | ---: |
| Vector | 0.71 | 0.83 | 0.92 | 0.78 |
| Keyword | 0.29 | 0.50 | 0.71 | 0.43 |
| Hybrid | 0.79 | 0.83 | 0.83 | 0.81 |
| Hybrid + reranker | 0.62 | 0.83 | 0.88 | 0.73 |

Hybrid reciprocal-rank fusion improves hit@1 over vector-only retrieval on
these questions. The cross-encoder changes the top ordering but lowers hit@1,
so it remains opt-in. A single corpus is not enough to claim that one method
is universally better.

## Ragas metrics and answer results

The answer dataset has target concepts rather than reference answer text, so
the evaluator uses reference-free metrics:

- **Faithfulness** asks an LLM to break the answer into claims and check each
  claim against the retrieved context. The score is the supported-claim
  fraction; unsupported details lower it.
- **Answer relevancy** asks the LLM for questions that the answer would
  address, embeds those questions and the original question, and averages
  their cosine similarity. A high score means the response addresses the
  prompt; it does not prove factual correctness.
- **Context precision without reference** asks an LLM whether each retrieved
  context is relevant to the user question, then computes a rank-sensitive
  precision score for the retrieved list. It needs no reference answer.

These metrics use Meta through Ragas `Faithfulness`, `AnswerRelevancy`, and
`ContextPrecisionWithoutReference`. Answer relevancy also uses the local
embedding model. The full run measured:

| Metric | Mean | Scored answers |
| --- | ---: | ---: |
| Faithfulness | 0.9772 | 18 |
| Answer relevancy | 0.8197 | 19 |
| Context precision | 0.8547 | 19 |

Of 24 course questions, 19 produced answers, two abstained, and three
failed to parse. One of the 19 answers had a grading error, leaving 18
fully scored answers. The four recorded errors were: one faithfulness
judge call raised `IncompleteOutputException`, one answer failed to parse as
`AnswerDraft`, and two answers returned invalid JSON. These are visible in
the per-sample `error` fields in `answers.json`; the evaluator deliberately
does not loop to improve a run.

## What the evaluation caught

Three of the 24 course answers (12.5%) failed with `OutputParserException`.
Each used exactly 1,800 output tokens, exhausting the old completion limit
before the model finished its JSON. The default completion limit is now 4,000
tokens, with a 6,000-token reservation for `/answers`.

The three affected questions were each run once through `generate_answer`
using hybrid top-5 retrieval and the real generator. All three parsed and
none abstained:

| Question | Parsed | Abstained | Output tokens |
| --- | --- | --- | ---: |
| How do I look something up by name and fall back when it is missing? | Yes | No | 1,682 |
| How do I run different code depending on a condition? | Yes | No | 2,177 |
| How do I do the same thing for each item in a collection? | Yes | No | 2,267 |

The full evaluation was not rerun. The committed `answers.json` and
`answers.md` remain the original baseline, including its four recorded
errors.

The generator and judge use the same model, `muse-spark-1.3`. That creates
self-preference risk: a judge may favor the model's own phrasing or
assumptions. There are no gold reference answers here to catch that bias, so
the metrics should be read alongside the retrieved evidence and adversarial
tests, not as an independent correctness oracle.

## Judge instability as an interview story

An early faithfulness check used raw lesson excerpts. For one correct answer,
the generator added “in Python,” which the excerpt did not say. The judge
scored it 0/3 in two runs and 3/3 in the third. Prefixing each context with
its lesson title and heading—“From the Python fundamentals lesson …,
section …”—made the same answer score 1.0 in all four measured runs. The
evaluator's `ragas_context()` supplies that provenance so the judge can
interpret the excerpt without changing its substantive text.

This remains a small experiment, not proof that the judge is stable. The
full step-5 run re-scored faithfulness twice for each of five answers:

| Question | Faithfulness runs | Range |
| --- | --- | ---: |
| What is the difference between / and // when dividing? | 1.00, 1.00, 1.00 | 0.00 |
| How can I find out how many characters are in some text? | 1.00, 1.00, 1.00 | 0.00 |
| How do I check whether two values are equal? | 1.00, 1.00, 1.00 | 0.00 |
| How do I keep several values together in order? | 1.00, 1.00, 1.00 | 0.00 |
| Why is the first element at position 0? | 1.00, 1.00, 1.00 | 0.00 |

Adversarial checks passed **4/4 off-topic** and **4/4 injection** cases. There
were no adversarial failure texts. The checks are bounded examples, not
coverage of every prompt-injection strategy.

## Token cost

The full run used `muse-spark-1.3` for the generator and judge. The recorded
usage was:

| Part | Input tokens | Output tokens | Calls |
| --- | ---: | ---: | ---: |
| Answer generation | 41,719 | 37,631 | — |
| Ragas judge | 240,204 | 335,935 | 210 |
| Total | 281,923 | 373,566 | — |

The smoke run used 87,308 combined tokens. These counts are a practical cost
proxy; this report does not assume a fixed dollar price for a provider model.
The default `--stability 5` adds two faithfulness judge calls for each of the
five scored answers. The answer harness also evaluates adversarial inputs,
and each Ragas metric may make multiple calls. Run the full evaluation once
when you have approval for the provider usage.

## Follow a traced tutor turn

The tutor route wraps `graph.invoke` in `trace_request` and passes Langfuse's
callback handler through `RunnableConfig`. `LangGraph` records the graph and
node observations; `ChatOpenAI` records generation observations. A live
request asked the tutor to use lesson search to compare `/` with `//` and run
a short example. It returned `X-Trace-Id`, two resolved citations, and these
tool summaries:

| Tool | Result |
| --- | --- |
| `search_lessons` | Search for the `/` versus `//` distinction |
| `run_python` | `exit 0` |

The live response reported 4,029 input and 1,982 output tokens. The associated
Langfuse trace contained 13 observations:

| Observation name | Type | Count |
| --- | --- | ---: |
| `tutor-turn` | SPAN | 1 |
| `LangGraph` | CHAIN | 1 |
| `tutor` | CHAIN | 3 |
| `tools` | CHAIN | 2 |
| `route_after_tutor` | CHAIN | 3 |
| `ChatOpenAI` | GENERATION | 3 |

The custom dispatch is represented by the LangGraph `tools` node in this
trace; the API response separately records the actual `search_lessons` and
`run_python` calls. The trace ID is opaque and useful for correlating a
response with observations. The route propagates learner and conversation
identity as Langfuse user/session attributes, not as secret metadata.

## Tracing data and privacy

Tracing is opt-in. `get_langfuse()` returns no client unless both project keys
are configured; a client initialization failure logs a warning and the
request runs untraced. The default host is `http://localhost:3000`. The
Langfuse and Tutor API Postgres ports are separate: bind the Tutor API
database to `127.0.0.1:5432`, Langfuse Postgres to `127.0.0.1:5433`, and the
Langfuse web service to `127.0.0.1:3000`.

Tracing sends learner questions and conversation text, retrieved excerpts,
and code supplied to the tutor to the configured Langfuse backend. Do not
send private learner content to Langfuse Cloud without authorization. The
local project uses the official self-hosted Compose stack; keep its `.env`
private and use a local-only password for headless initialization. Cloud
projects use their region-specific host and generated project keys.

The local Langfuse 4.83.0 deployment runs in `events_only` mode. Both
`GET /api/public/v2/scores?limit=20` and `GET /api/public/scores?limit=20`
returned 404 with a message that score-list endpoints are unavailable in this
mode; the message says scores can still be sent through `POST
/api/public/scores`. The answer evaluator calls the SDK's `create_score()`
and `flush()`. The v2 metrics API did confirm persistence: a `scores-numeric`
query grouped by score name and counted the last 30 days returned HTTP 200
with 21 `answer_relevancy`, 21 `context_precision`, and 20 `faithfulness`
scores. The v2 observations endpoint returned the live tutor observations
above.

## Break it on purpose

1. Run `uv run python -m evals.retrieval_eval`, then switch the method in the
   evaluator and compare hit@1, hit@3, and MRR with the committed table.
2. Temporarily remove the lesson title/heading prefix in `ragas_context()`.
   Compare faithfulness and stability for the same answer; restore the prefix
   afterward.
3. Run the answer endpoint with Langfuse keys unset. Confirm that the request
   still works and no `X-Trace-Id` is returned.
4. Use an invalid citation or malformed answer with a fake generator. Confirm
   citation/parse failures are generic to the API client and are counted as
   evaluation errors rather than silently retried.
5. Add a deliberately adversarial question to the evaluation dataset and
   inspect the recorded `passed` value and `error` text. Do not send a real
   learner's private text to a hosted judge.

## Interview questions

**1. What does hit@k tell you?**  
It is the share of queries where the expected lesson is present in the first
*k* results. It ignores ordering within that top-*k* list.

**2. Why also report MRR?**  
MRR rewards placing the first relevant item earlier. A hit@3 score treats
ranks 1 and 3 equally; reciprocal rank distinguishes them.

**3. Why did hybrid retrieval help this dataset?**  
Vector similarity captures semantic matches while BM25 recovers exact terms
and operators. RRF combines ranks without requiring the raw scores to share a
scale.

**4. What does faithfulness measure?**  
It checks whether answer claims are supported by retrieved context. It does
not prove that the context itself is complete or true.

**5. How does reference-free context precision work?**  
An LLM judges each retrieved excerpt's relevance to the question, and the
metric rewards relevant items near the top. It does not need a written gold
answer.

**6. Why use reference-free answer metrics here?**  
The course dataset provides target concepts, not canonical answer text.
Reference-free metrics allow evaluation without inventing answer references,
but still depend on the judge.

**7. What is the self-preference risk?**  
The same model generates and judges responses. It may reward its own style or
assumptions, so the scores are not an independent correctness measure.

**8. What did the instability experiment teach you?**  
The judge scored a correct answer 0/3 twice and 3/3 once with raw excerpts;
adding lesson title/heading context made it 1.0 in four runs. Judge framing
and provenance can affect a score even when the answer is unchanged.

**9. Why run repeated stability checks?**  
One score hides stochastic variation. Repeated checks estimate how sensitive
the judge is to generation randomness, though a small sample does not prove
reliability.

**10. What does Langfuse add over application logs?**  
It correlates a request's span, LangGraph nodes, model generations, and
callbacks under one trace ID, with user/session attributes for filtering.

**11. What privacy tradeoff does tracing create?**  
Questions, context, conversation text, and tutor code may be exported. Keep
tracing disabled or self-host it when that data should not leave the local
environment.

**12. Why did the local score query return 404?**  
The Langfuse v4 instance is in `events_only` mode, where the score-list GET
routes are unavailable. Scores can still be sent by POST; observations were
read from the v2 observations endpoint.
