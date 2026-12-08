# Benchmark bench-v1 1.2.1: tier dev, subset screen

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `e794a8b2eeb2` (uncommitted changes)
- Configuration `e2b09609`: generation `deepseek/deepseek-v4-pro`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `google/gemini-3.1-flash-lite`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-08T13:53:42+00:00; spent 0.561 $ of a budget of 0.90 $
- Response cache: 0/224 model calls replayed (0%), product cost 0.562 $ for 0.561 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 56/68 (82.4%, Wilson 95% CI 71.6%-89.6%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 56/68 (82%, CI 72%-90%) | 44% | 88% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 11/18 (61%, CI 39%-80%) | 50% | 92% |
| fr | 4 | 45/50 (90%, CI 79%-96%) | 42% | 86% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 19/26 (73%, CI 54%-86%) | 42% | 94% |
| C2 | 2 | 22/22 (100%, CI 85%-100%) | 32% | 82% |
| C3 | 1 | 15/20 (75%, CI 53%-89%) | 60% | 80% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 19/26 (73%, CI 54%-86%) | 42% | 94% |
| guide | 1 | 12/12 (100%, CI 76%-100%) | 25% | 75% |
| history_book | 1 | 15/20 (75%, CI 53%-89%) | 60% | 80% |
| lecture_notes | 1 | 10/10 (100%, CI 72%-100%) | 40% | 90% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-08
- Configuration: `e2b09609`
- Models: blind = `google/gemini-3.1-flash-lite`, embeddings = `openai/text-embedding-3-small`, generation = `deepseek/deepseek-v4-pro`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = none, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 56 / 68 |
| Delivery rate (overall) | 82.4% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 88.1% |
| First-attempt rejection rate (mean) | 42.1% |
| Attempts / regenerations / replacements | 130 / 54 / 8 |
| Latency p50 / p95 | 64.5 s / 98.1 s |
| Cost per delivered question | 0.0100 $ |
| Cost generation / judge / total (as without cache) | 0.5622 $ / 0.0000 $ / 0.5622 $ |
| Actual spend of this run | 0.5607 $ |
| Model calls replayed from the cache | 0 / 224 (0.0%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 2 | 100.0% | 100.0% | 0.0515 $ | 33.3 s | - | - |
| mini-en-vaccines | en | 5 / 8 | 16 | 5 | 100.0% | 100.0% | 0.0608 $ | 36.1 s | budget_exhausted | - |
| fiction-en-halvren-tide-clock | en | 6 / 10 | 20 | 4 | 100.0% | 83.3% | 0.0526 $ | 41.8 s | budget_exhausted | - |
| long-fr-thiers-revolution | fr | 15 / 20 | 40 | 12 | 100.0% | 80.0% | 0.1765 $ | 87.2 s | budget_exhausted | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 20 | 4 | 100.0% | 90.0% | 0.1080 $ | 96.4 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 23 | 3 | 100.0% | 75.0% | 0.1128 $ | 98.6 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| key_invalid | 22 | 0 | 5 | 6 | 5 | 1 | 5 |
| citation_not_found | 17 | 0 | 2 | 1 | 10 | 4 | 0 |
| hard_one_passage | 11 | 1 | 1 | 4 | 3 | 2 | 0 |
| key_exact | 9 | 0 | 1 | 3 | 3 | 0 | 2 |
| difficulty_matches | 7 | 0 | 0 | 1 | 3 | 3 | 0 |
| distractors_plausible | 4 | 1 | 2 | 0 | 1 | 0 | 0 |
| upstream_error | 3 | 0 | 0 | 0 | 0 | 0 | 3 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| self_contained | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 20 | 6 | 30.0% |
| medium | 33 | 14 | 42.4% |
| hard | 15 | 10 | 66.7% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 0 | 1 | 0 | 1 |
| citation_not_found | 5 | 6 | 6 | 17 |
| difficulty_matches | 0 | 3 | 4 | 7 |
| distractors_plausible | 1 | 2 | 1 | 4 |
| hard_one_passage | 0 | 0 | 11 | 11 |
| key_exact | 4 | 3 | 2 | 9 |
| key_invalid | 4 | 11 | 7 | 22 |
| self_contained | 0 | 1 | 0 | 1 |
| upstream_error | 0 | 3 | 0 | 3 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 16 | 15 (93.8%) | 14 (87.5%) |
| medium | 31 | 17 (54.8%) | 4 (12.9%) |
| hard | 9 | 1 (11.1%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 16 | 16 (100.0%) | 0 (0.0%) | 7 (43.8%) |
| medium | 31 | 29 (93.5%) | 2 (6.5%) | 22 (71.0%) |
| hard | 9 | 0 (0.0%) | 9 (100.0%) | 4 (44.4%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 7 | 15.6% |
| B | 14 | 31.1% |
| C | 11 | 24.4% |
| D | 13 | 28.9% |

Correct answer is the longest: 12 / 45 (26.7%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0187 $ |
| embeddings | 0.0019 $ |
| generation | 0.4926 $ |
| verification | 0.0490 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 32192 | 7126 | 17 | 0.0187 $ |
| embeddings | 92735 | 0 | 139 | 0.0019 $ |
| generation | 525038 | 54143 | 127 | 0.4926 $ |
| verification | 204736 | 95773 | 77 | 0.0490 $ |
