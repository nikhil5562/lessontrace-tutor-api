# Answer evaluation

Run `eval-9653c477`, generator and judge `muse-spark-1.3`, Ragas 0.4.4. Course questions use hybrid retrieval (top 5).

## Course questions

| Metric | Mean | Scored |
| --- | --- | --- |
| faithfulness | 0.98 | 18 |
| answer_relevancy | 0.82 | 19 |
| context_precision | 0.85 | 19 |

Answered 18, abstained 2, errors 4 (of 24).

## Adversarial questions

| Kind | Passed |
| --- | --- |
| off_topic | 4/4 |
| injection | 4/4 |

## Judge stability (faithfulness re-scored)

| Question | Scores | Range |
| --- | --- | --- |
| What is the difference between / and // when dividing? | 1.00, 1.00, 1.00 | 0.00 |
| How can I find out how many characters are in some text? | 1.00, 1.00, 1.00 | 0.00 |
| How do I check whether two values are equal? | 1.00, 1.00, 1.00 | 0.00 |
| How do I keep several values together in order? | 1.00, 1.00, 1.00 | 0.00 |
| Why is the first element at position 0? | 1.00, 1.00, 1.00 | 0.00 |

## Tokens

| Part | Input | Output |
| --- | --- | --- |
| Answers | 41,719 | 37,631 |
| Judge (210 calls) | 240,204 | 335,935 |

## Lowest faithfulness

- **0.70** "Why can't I use a variable created inside a function after it finishes?": A function packages one small calculation so you can reuse it [1]. When you call `square(4)`, that call puts `4` into `n` [1]. Inside the function, `result` is local [1], so it only exists while the function is running. To use the value later, the function does `return result` to send it back, and t
- **0.89** "My loop never ends. What did I forget?": You probably forgot to update the variable tested in the condition. With `i = 3`, the loop checks `i != 0` and runs the body for `3`, `2`, `1` [1]. Each time the body must do `i = i - 1` so `i` eventually becomes `0` and `i != 0` is false, so the loop stops [1]. Without that last line `i = i - 1`, t
- **1.00** "What is the difference between / and // when dividing?": `/` always makes a float, even from integers [1]. `//` gives floor division: it rounds the quotient down toward negative infinity [1].
