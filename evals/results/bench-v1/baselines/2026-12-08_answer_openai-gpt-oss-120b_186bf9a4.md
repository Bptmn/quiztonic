# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev_anthropic-claude-opus-5.5_f89f29fa`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`
- Calls: 288
- Errors: 0
- Total cost: 0.055198 $
- Cost per call: 0.000192 $
- Budget cap: 0.0800 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 78.0% over 182 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 50 | 31 | 62.0% |
| `single` | 132 | 111 | 84.1% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 52 | 39 | 75.0% |
| `hard` | 41 | 32 | 78.0% |
| `medium` | 89 | 71 | 79.8% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 65 | 55 | 84.6% |
| `not_longest` | 67 | 56 | 83.6% |

## A single passage

- Hard questions citing at least two passages: 40
- Of which every call was judged: 40
- Solved with at least one passage alone: 35
- Accuracy per call: 77.4% (82 / 106)
