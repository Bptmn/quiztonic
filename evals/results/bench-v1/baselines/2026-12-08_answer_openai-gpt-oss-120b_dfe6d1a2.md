# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev_google-gemini-3.8-flash_9f65d3d5`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 255
- Errors: 0
- Total cost: 0.040247 $
- Cost per call: 0.000158 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 76.4% over 182 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 47 | 28 | 59.6% |
| `single` | 135 | 111 | 82.2% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 54 | 39 | 72.2% |
| `hard` | 38 | 28 | 73.7% |
| `medium` | 90 | 72 | 80.0% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 55 | 45 | 81.8% |
| `not_longest` | 80 | 66 | 82.5% |

## A single passage

- Hard questions citing at least two passages: 33
- Of which every call was judged: 33
- Solved with at least one passage alone: 30
- Accuracy per call: 83.6% (61 / 73)
