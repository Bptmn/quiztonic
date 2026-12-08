# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev-screen_4ec6bedb_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`
- Calls: 14
- Errors: 0
- Total cost: 0.001377 $
- Cost per call: 0.000098 $
- Budget cap: 0.0500 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 78.6% over 14 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 1 | 1 | 100.0% |
| `single` | 13 | 10 | 76.9% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 9 | 6 | 66.7% |
| `medium` | 5 | 5 | 100.0% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 5 | 4 | 80.0% |
| `not_longest` | 8 | 6 | 75.0% |
