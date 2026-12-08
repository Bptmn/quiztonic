# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev-screen_e2b09609_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`
- Calls: 56
- Errors: 0
- Total cost: 0.007204 $
- Cost per call: 0.000129 $
- Budget cap: 0.0500 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 78.6% over 56 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 11 | 6 | 54.5% |
| `single` | 45 | 38 | 84.4% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 16 | 12 | 75.0% |
| `hard` | 9 | 9 | 100.0% |
| `medium` | 31 | 23 | 74.2% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 12 | 11 | 91.7% |
| `not_longest` | 33 | 27 | 81.8% |
