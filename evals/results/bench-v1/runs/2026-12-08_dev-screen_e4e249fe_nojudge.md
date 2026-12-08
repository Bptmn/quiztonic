# Benchmark bench-v1 1.2.1: tier dev, subset screen

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `e794a8b2eeb2` (uncommitted changes)
- Configuration `e4e249fe`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-08T13:30:16+00:00; spent 0.152 $ of a budget of 0.35 $
- Response cache: 0/167 model calls replayed (0%), product cost 0.154 $ for 0.152 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 68/68 (100.0%, Wilson 95% CI 94.7%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 68/68 (100%, CI 95%-100%) | 13% | 98% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 18/18 (100%, CI 82%-100%) | 6% | 95% |
| fr | 4 | 50/50 (100%, CI 93%-100%) | 16% | 100% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 26/26 (100%, CI 87%-100%) | 12% | 97% |
| C2 | 2 | 22/22 (100%, CI 85%-100%) | 9% | 100% |
| C3 | 1 | 20/20 (100%, CI 84%-100%) | 20% | 100% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 26/26 (100%, CI 87%-100%) | 12% | 97% |
| guide | 1 | 12/12 (100%, CI 76%-100%) | 8% | 100% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 20% | 100% |
| lecture_notes | 1 | 10/10 (100%, CI 72%-100%) | 10% | 100% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-08
- Configuration: `e4e249fe`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 68 / 68 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 98.3% |
| First-attempt rejection rate (mean) | 12.2% |
| Attempts / regenerations / replacements | 79 / 11 / 0 |
| Latency p50 / p95 | 47.8 s / 63.3 s |
| Cost per delivered question | 0.0023 $ |
| Cost generation / judge / total (as without cache) | 0.1537 $ / 0.0000 $ / 0.1537 $ |
| Actual spend of this run | 0.1522 $ |
| Model calls replayed from the cache | 0 / 167 (0.0%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 2 | 100.0% | 100.0% | 0.0228 $ | 49.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 100.0% | 0.0154 $ | 18.5 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0192 $ | 54.6 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 24 | 4 | 100.0% | 100.0% | 0.0499 $ | 66.2 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0% | 100.0% | 0.0234 $ | 45.6 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 1 | 100.0% | 100.0% | 0.0229 $ | 38.6 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| difficulty_matches | 5 | 2 | 0 | 1 | 1 | 1 | 0 |
| distractors_plausible | 2 | 1 | 0 | 0 | 1 | 0 | 0 |
| key_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 2 |
| blind_defensible | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| citation_not_found | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 20 | 1 | 5.0% |
| medium | 33 | 3 | 9.1% |
| hard | 15 | 5 | 33.3% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 0 | 1 | 0 | 1 |
| citation_not_found | 1 | 0 | 0 | 1 |
| difficulty_matches | 0 | 0 | 5 | 5 |
| distractors_plausible | 0 | 1 | 1 | 2 |
| key_invalid | 0 | 2 | 0 | 2 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 20 | 20 (100.0%) | 15 (75.0%) |
| medium | 33 | 17 (51.5%) | 3 (9.1%) |
| hard | 15 | 4 (26.7%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 20 | 18 (90.0%) | 2 (10.0%) | 5 (25.0%) |
| medium | 33 | 28 (84.8%) | 5 (15.2%) | 26 (78.8%) |
| hard | 15 | 0 (0.0%) | 15 (100.0%) | 10 (66.7%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 8 | 16.0% |
| B | 17 | 34.0% |
| C | 13 | 26.0% |
| D | 12 | 24.0% |

Correct answer is the longest: 19 / 50 (38.0%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0046 $ |
| embeddings | 0.0019 $ |
| generation | 0.1030 $ |
| verification | 0.0442 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 27858 | 10465 | 12 | 0.0046 $ |
| embeddings | 93802 | 0 | 150 | 0.0019 $ |
| generation | 524342 | 146954 | 79 | 0.1030 $ |
| verification | 200568 | 88611 | 76 | 0.0442 $ |
