# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev-screen_e4e249fe_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`
- Calls: 68
- Errors: 0
- Total cost: 0.009795 $
- Cost per call: 0.000144 $
- Budget cap: 0.0500 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 79.4% over 68 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 18 | 11 | 61.1% |
| `single` | 50 | 43 | 86.0% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 20 | 14 | 70.0% |
| `hard` | 15 | 12 | 80.0% |
| `medium` | 33 | 28 | 84.8% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 19 | 17 | 89.5% |
| `not_longest` | 31 | 26 | 83.9% |
