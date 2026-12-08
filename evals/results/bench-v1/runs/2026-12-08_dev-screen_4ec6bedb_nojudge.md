# Benchmark bench-v1 1.2.1: tier dev, subset screen

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `e794a8b2eeb2` (uncommitted changes)
- Configuration `4ec6bedb`: generation `mistralai/mistral-large-4-0`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-08T13:35:06+00:00; spent 0.216 $ of a budget of 1.00 $
- Response cache: 0/126 model calls replayed (0%), product cost 0.218 $ for 0.216 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 14/68 (20.6%, Wilson 95% CI 12.7%-31.6%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 14/68 (21%, CI 13%-32%) | 81% | 86% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 4/18 (22%, CI 9%-45%) | 83% | 100% |
| fr | 4 | 10/50 (20%, CI 11%-33%) | 80% | 79% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 7/26 (27%, CI 14%-46%) | 81% | 89% |
| C2 | 2 | 6/22 (27%, CI 13%-48%) | 77% | 75% |
| C3 | 1 | 1/20 (5%, CI 1%-24%) | 91% | 100% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 7/26 (27%, CI 14%-46%) | 81% | 89% |
| guide | 1 | 2/12 (17%, CI 5%-45%) | 92% | 100% |
| history_book | 1 | 1/20 (5%, CI 1%-24%) | 91% | 100% |
| lecture_notes | 1 | 4/10 (40%, CI 17%-69%) | 60% | 50% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-08
- Configuration: `4ec6bedb`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `mistralai/mistral-large-4-0`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 14 / 68 |
| Delivery rate (overall) | 20.6% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 86.1% |
| First-attempt rejection rate (mean) | 73.6% |
| Attempts / regenerations / replacements | 107 / 48 / 0 |
| Latency p50 / p95 | 120.0 s / 120.0 s |
| Cost per delivered question | 0.0155 $ |
| Cost generation / judge / total (as without cache) | 0.2177 $ / 0.0000 $ / 0.2177 $ |
| Actual spend of this run | 0.2162 $ |
| Model calls replayed from the cache | 0 / 126 (0.0%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 3 / 8 | 14 | 6 | 100.0% | 66.7% | 0.0460 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 2 / 8 | 14 | 6 | 100.0% | 100.0% | 0.0213 $ | 120.0 s | deadline_exceeded | - |
| fiction-en-halvren-tide-clock | en | 2 / 10 | 19 | 9 | 100.0% | 100.0% | 0.0205 $ | 120.0 s | deadline_exceeded | - |
| long-fr-thiers-revolution | fr | 1 / 20 | 23 | 10 | 100.0% | 100.0% | 0.0217 $ | 120.0 s | deadline_exceeded | - |
| hal-fr-magnetostatique | fr | 4 / 10 | 16 | 6 | 100.0% | 50.0% | 0.0747 $ | 120.0 s | deadline_exceeded | - |
| anssi-fr-cybersecurite-startups | fr | 2 / 12 | 21 | 11 | 100.0% | 100.0% | 0.0334 $ | 120.0 s | deadline_exceeded | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| timeout | 91 | 11 | 12 | 17 | 20 | 12 | 19 |
| generator_output_invalid | 2 | 0 | 0 | 0 | 2 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 20 | 10 | 50.0% |
| medium | 33 | 24 | 72.7% |
| hard | 15 | 14 | 93.3% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| generator_output_invalid | 0 | 1 | 1 | 2 |
| timeout | 18 | 45 | 28 | 91 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 9 | 9 (100.0%) | 7 (77.8%) |
| medium | 5 | 1 (20.0%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 9 | 8 (88.9%) | 1 (11.1%) | 1 (11.1%) |
| medium | 5 | 5 (100.0%) | 0 (0.0%) | 5 (100.0%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 2 | 15.4% |
| B | 7 | 53.8% |
| C | 4 | 30.8% |
| D | 0 | 0.0% |

Correct answer is the longest: 5 / 13 (38.5%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0000 $ |
| embeddings | 0.0015 $ |
| generation | 0.2075 $ |
| verification | 0.0087 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 0 | 0 | 1 | 0.0000 $ |
| embeddings | 76788 | 0 | 37 | 0.0015 $ |
| generation | 74370 | 79535 | 107 | 0.2075 $ |
| verification | 35676 | 15378 | 18 | 0.0087 $ |
