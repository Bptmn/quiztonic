# Answer check, suite `bench-v1`

- Date: 2026-12-10
- Model: `meta-llama/llama-3.1-8b-instruct`
- Reasoning: model default
- Sources: `2026-12-07_dev_f529e94b_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`, `retrieved_passage`
- Calls: 364
- Errors: 3
- Total cost: 0.044067 $
- Cost per call: 0.000110 $
- Budget cap: 0.0500 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 58.2% over 182 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 50 | 18 | 36.0% |
| `single` | 132 | 88 | 66.7% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 52 | 33 | 63.5% |
| `hard` | 41 | 22 | 53.7% |
| `medium` | 89 | 51 | 57.3% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 44 | 29 | 65.9% |
| `not_longest` | 88 | 59 | 67.0% |

## Hurried reader: the passage closest to the stem

The model gets the stem, the options and the single document passage closest to the stem (embeddings). It should succeed less often from one level to the next: easy, medium, hard.

Overall accuracy: 70.4% over 179 calls.

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 50 | 41 | 82.0% |
| `hard` | 40 | 24 | 60.0% |
| `medium` | 89 | 61 | 68.5% |
