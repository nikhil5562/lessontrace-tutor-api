# Retrieval evaluation

24 learner questions, one expected lesson each. A hit means a chunk from that lesson is in the top k of 5 results. No model calls.

| Method | hit@1 | hit@3 | hit@5 | MRR@5 |
| --- | --- | --- | --- | --- |
| vector | 0.71 | 0.83 | 0.92 | 0.78 |
| keyword | 0.29 | 0.50 | 0.71 | 0.43 |
| hybrid | 0.79 | 0.83 | 0.83 | 0.81 |
| hybrid_rerank | 0.62 | 0.83 | 0.88 | 0.73 |

## Misses in the top 5

- **vector:** "How do I go through every pair of values from two lists?" expected `nested_loops`, got `lists`, `lists`, `for_loop`, `lists`, `for_loop`
- **vector:** "Why can't I use a variable created inside a function after it finishes?" expected `scope`, got `functions`, `loop_lists`, `while_loop`, `inner_break`, `range`
- **keyword:** "How do I read a value from a list of records?" expected `nested_data`, got `range`, `range`, `indexing`, `indexing`, `strings`
- **keyword:** "How do I run different code depending on a condition?" expected `if_else`, got `range`, `range`, `while_loop`, `continue`, `comparisons`
- **keyword:** "How do I count only the items that pass a test while going through a list?" expected `loop_if_else`, got `range`, `while_loop`, `indexing`, `indexing`, `continue`
- **keyword:** "How do I skip one item but carry on with the rest?" expected `continue`, got `range`, `while_loop`, `inner_break`, `range`, `indexing`
- **keyword:** "How do I go through every pair of values from two lists?" expected `nested_loops`, got `range`, `list_mutation`, `nested_data`, `range`, `while_loop`
- **keyword:** "Does stopping the inside loop also stop the outside one?" expected `inner_break`, got `break`, `break`, `break`, `loop_lists`, `continue`
- **keyword:** "Why can't I use a variable created inside a function after it finishes?" expected `scope`, got `functions`, `nested_loops`, `while_loop`, `loop_if_else`, `range`
- **hybrid:** "How do I read a value from a list of records?" expected `nested_data`, got `indexing`, `for_loop`, `lists`, `indexing`, `lists`
- **hybrid:** "How do I run different code depending on a condition?" expected `if_else`, got `while_loop`, `continue`, `while_loop`, `loop_if_else`, `for_loop`
- **hybrid:** "How do I go through every pair of values from two lists?" expected `nested_loops`, got `lists`, `nested_data`, `lists`, `range`, `lists`
- **hybrid:** "Why can't I use a variable created inside a function after it finishes?" expected `scope`, got `functions`, `loop_if_else`, `range`, `nested_loops`, `while_loop`
- **hybrid_rerank:** "How do I run different code depending on a condition?" expected `if_else`, got `boolean_logic`, `boolean_logic`, `boolean_logic`, `while_loop`, `continue`
- **hybrid_rerank:** "How do I count only the items that pass a test while going through a list?" expected `loop_if_else`, got `break`, `indexing`, `loop_lists`, `for_loop`, `indexing`
- **hybrid_rerank:** "How do I go through every pair of values from two lists?" expected `nested_loops`, got `lists`, `lists`, `list_mutation`, `lists`, `nested_data`
