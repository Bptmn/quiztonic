# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev_openai-gpt-6-luna_49df5d96`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 255
- Errors: 0
- Total cost: 0.039016 $
- Cost per call: 0.000153 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 84.4% over 180 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 49 | 42 | 85.7% |
| `single` | 131 | 110 | 84.0% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 52 | 39 | 75.0% |
| `hard` | 39 | 35 | 89.7% |
| `medium` | 89 | 78 | 87.6% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 61 | 53 | 86.9% |
| `not_longest` | 70 | 57 | 81.4% |

## A single passage

- Hard questions citing at least two passages: 34
- Of which every call was judged: 34
- Solved with at least one passage alone: 33
- Accuracy per call: 90.7% (68 / 75)
