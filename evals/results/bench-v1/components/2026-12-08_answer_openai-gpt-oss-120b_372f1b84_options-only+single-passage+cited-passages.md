# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev-screen-hard-single_e2b09609_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`, `cited_passages`
- Calls: 183
- Errors: 0
- Total cost: 0.029344 $
- Cost per call: 0.000160 $
- Budget cap: 0.1000 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 88.4% over 43 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `single` | 43 | 38 | 88.4% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `hard` | 43 | 38 | 88.4% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 16 | 13 | 81.2% |
| `not_longest` | 27 | 25 | 92.6% |

## A single passage

- Hard questions citing at least two passages: 43
- Of which every call was judged: 43
- Solved with at least one passage alone: 42
- Accuracy per call: 92.8% (90 / 97)

## All cited passages together (necessity)

Hard questions citing at least two passages, with all their cited passages. A hard question combines facts from distinct passages: with only one of its passages, the model should fail more often than with all of them.

- Accuracy with all passages: 100.0% (43 / 43)
- Accuracy with a single passage, per call: 92.8% (90 / 97)
- Solved with all passages and judged with each alone: 43
- Of which no passage alone is enough (each needed): 1
