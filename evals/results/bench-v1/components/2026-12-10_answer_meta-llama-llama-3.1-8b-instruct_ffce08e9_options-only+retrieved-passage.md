# Answer check, suite `bench-v1`

- Date: 2026-12-10
- Model: `meta-llama/llama-3.1-8b-instruct`
- Reasoning: model default
- Sources: `2026-12-10_dev-screen_f529e94b_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`, `retrieved_passage`
- Calls: 136
- Errors: 5
- Total cost: 0.016342 $
- Cost per call: 0.000105 $
- Budget cap: 0.0500 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 60.3% over 68 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `multiple` | 18 | 5 | 27.8% |
| `single` | 50 | 36 | 72.0% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 20 | 15 | 75.0% |
| `hard` | 15 | 9 | 60.0% |
| `medium` | 33 | 17 | 51.5% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 18 | 14 | 77.8% |
| `not_longest` | 32 | 22 | 68.8% |

## Hurried reader: the passage closest to the stem

The model gets the stem, the options and the single document passage closest to the stem (embeddings). It should succeed less often from one level to the next: easy, medium, hard.

Overall accuracy: 71.4% over 63 calls.

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `easy` | 17 | 17 | 100.0% |
| `hard` | 14 | 10 | 71.4% |
| `medium` | 32 | 18 | 56.2% |
