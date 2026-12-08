# Answer check, suite `bench-v1`

- Date: 2026-12-08
- Model: `openai/gpt-oss-120b`
- Reasoning: model default
- Sources: `2026-12-08_dev-screen-hard-single_f529e94b_nojudge`
- Shuffle seed: 0
- Conditions: `options_only`, `single_passage`, `cited_passages`
- Calls: 284
- Errors: 0
- Total cost: 0.047148 $
- Cost per call: 0.000166 $
- Budget cap: 0.1000 $ (not reached)

## Options only

Caution: a score above chance mixes how guessable the questions are with the model's general knowledge.

Overall accuracy: 91.2% over 68 calls. Chance gives 25.0% for a single-answer question with four options.

### By type

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `single` | 68 | 62 | 91.2% |

### By difficulty

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `hard` | 68 | 62 | 91.2% |

### Single answer: is the correct answer the longest option?

Ties count as `longest`.

| Group | Calls | Correct | Accuracy |
|---|---|---|---|
| `longest` | 31 | 28 | 90.3% |
| `not_longest` | 37 | 34 | 91.9% |

## A single passage

- Hard questions citing at least two passages: 68
- Of which every call was judged: 68
- Solved with at least one passage alone: 68
- Accuracy per call: 96.6% (143 / 148)

## All cited passages together (necessity)

Hard questions citing at least two passages, with all their cited passages. A hard question combines facts from distinct passages: with only one of its passages, the model should fail more often than with all of them.

- Accuracy with all passages: 100.0% (68 / 68)
- Accuracy with a single passage, per call: 96.6% (143 / 148)
- Solved with all passages and judged with each alone: 68
- Of which no passage alone is enough (each needed): 0
