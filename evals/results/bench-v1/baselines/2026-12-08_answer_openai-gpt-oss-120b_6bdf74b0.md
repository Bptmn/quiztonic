# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev_anthropic-claude-haiku-5.5_10e70b36`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 181
- Errors: 0
- Total cost: 0.026501 $
- Cost per call: 0.000146 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 84.2% over 120 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 31 | 25 | 80.6% |
| `single` | 89 | 76 | 85.4% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 34 | 26 | 76.5% |
| `hard` | 29 | 24 | 82.8% |
| `medium` | 57 | 51 | 89.5% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 39 | 34 | 87.2% |
| `not_longest` | 50 | 42 | 84.0% |

## A single passage

- Hard questions citing at least two passages: 29
- Of which every call was judged: 29
- Solved with at least one passage alone: 26
- Accuracy per call: 83.6% (51 / 61)
