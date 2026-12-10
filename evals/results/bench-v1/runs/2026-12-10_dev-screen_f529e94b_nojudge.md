# Benchmark bench-v1 1.2.1: tier dev, subset screen

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `69e235260569`
- Configuration `f529e94b`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-10T11:49:27+00:00; spent 0.061 $ of a budget of 0.25 $
- Response cache: 110/163 model calls replayed (67%), product cost 0.157 $ for 0.061 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 68/68 (100.0%, Wilson 95% CI 94.7%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 68/68 (100%, CI 95%-100%) | 10% | 95% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 18/18 (100%, CI 82%-100%) | 6% | 89% |
| fr | 4 | 50/50 (100%, CI 93%-100%) | 12% | 98% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 26/26 (100%, CI 87%-100%) | 8% | 92% |
| C2 | 2 | 22/22 (100%, CI 85%-100%) | 5% | 100% |
| C3 | 1 | 20/20 (100%, CI 84%-100%) | 20% | 90% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 26/26 (100%, CI 87%-100%) | 8% | 92% |
| guide | 1 | 12/12 (100%, CI 76%-100%) | 8% | 100% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 20% | 90% |
| lecture_notes | 1 | 10/10 (100%, CI 72%-100%) | 0% | 100% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-10
- Configuration: `f529e94b`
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
| Coverage (mean) | 94.6% |
| First-attempt rejection rate (mean) | 8.5% |
| Attempts / regenerations / replacements | 77 / 9 / 0 |
| Latency p50 / p95 | 40.0 s / 55.8 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0023 $ |
| Cost generation / judge / total (as without cache) | 0.1571 $ / 0.0000 $ / 0.1571 $ |
| Actual spend of this run | 0.0609 $ |
| Model calls replayed from the cache | 110 / 163 (67.5%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 8 / 8 | 10 | 1 | 100.0% | 100.0% | 0.0155 $ | 27.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 87.5% | 0.0139 $ | 27.8 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0208 $ | 52.7 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 25 | 4 | 100.0% | 90.0% | 0.0581 $ | 56.8 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 10 | 0 | 100.0% | 100.0% | 0.0229 $ | 31.1 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 13 | 1 | 100.0% | 100.0% | 0.0257 $ | 49.0 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| difficulty_matches | 5 | 1 | 0 | 1 | 2 | 0 | 1 |
| distractors_plausible | 3 | 0 | 0 | 0 | 3 | 0 | 0 |
| self_contained | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 20 | 3 | 15.0% |
| medium | 33 | 1 | 3.0% |
| hard | 15 | 3 | 20.0% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| difficulty_matches | 1 | 1 | 3 | 5 |
| distractors_plausible | 2 | 1 | 0 | 3 |
| self_contained | 1 | 0 | 0 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 20 | 19 (95.0%) | 17 (85.0%) |
| medium | 33 | 16 (48.5%) | 3 (9.1%) |
| hard | 15 | 3 (20.0%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 20 | 20 (100.0%) | 0 (0.0%) | 10 (50.0%) |
| medium | 33 | 30 (90.9%) | 3 (9.1%) | 27 (81.8%) |
| hard | 15 | 0 (0.0%) | 15 (100.0%) | 7 (46.7%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 6 | 12.0% |
| B | 16 | 32.0% |
| C | 12 | 24.0% |
| D | 16 | 32.0% |

Correct answer is the longest: 18 / 50 (36.0%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0032 $ |
| embeddings | 0.0019 $ |
| generation | 0.1108 $ |
| verification | 0.0412 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 17655 | 5333 | 9 | 0.0032 $ |
| embeddings | 93384 | 0 | 151 | 0.0019 $ |
| generation | 472495 | 166945 | 77 | 0.1108 $ |
| verification | 203929 | 84415 | 77 | 0.0412 $ |
