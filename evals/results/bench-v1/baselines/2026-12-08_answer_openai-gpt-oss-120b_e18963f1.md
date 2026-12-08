# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev_anthropic-claude-opus-5.5_f84e0b8e`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 261
- Errors: 0
- Total cost: 0.043438 $
- Cost per call: 0.000166 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 74.7% over 162 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 44 | 27 | 61.4% |
| `single` | 118 | 94 | 79.7% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 46 | 34 | 73.9% |
| `hard` | 37 | 26 | 70.3% |
| `medium` | 79 | 61 | 77.2% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 48 | 36 | 75.0% |
| `not_longest` | 70 | 58 | 82.9% |

## A single passage

- Hard questions citing at least two passages: 37
- Of which every call was judged: 37
- Solved with at least one passage alone: 33
- Accuracy per call: 71.7% (71 / 99)
