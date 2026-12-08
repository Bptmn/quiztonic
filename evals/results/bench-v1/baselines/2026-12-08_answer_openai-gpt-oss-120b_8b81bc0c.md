# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-07_dev_f529e94b_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 275
- Errors: 0
- Total cost: 0.051572 $
- Cost per call: 0.000188 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 84.1% over 182 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 50 | 33 | 66.0% |
| `single` | 132 | 120 | 90.9% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 52 | 40 | 76.9% |
| `hard` | 41 | 32 | 78.0% |
| `medium` | 89 | 81 | 91.0% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 44 | 39 | 88.6% |
| `not_longest` | 88 | 81 | 92.0% |

## A single passage

- Hard questions citing at least two passages: 41
- Of which every call was judged: 41
- Solved with at least one passage alone: 38
- Accuracy per call: 79.6% (74 / 93)
