# Benchmark bench-v1 1.2.1: tier dev, subset screen, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `e794a8b2eeb2` (uncommitted changes)
- Configuration `e2b09609`: generation `deepseek/deepseek-v4-pro`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `google/gemini-3.1-flash-lite`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-08T14:08:45+00:00; spent 0.581 $ of a budget of 1.20 $
- Response cache: 36/237 model calls replayed (15%), product cost 0.702 $ for 0.581 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 43/68 (63.2%, Wilson 95% CI 51.4%-73.7%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 43/68 (63%, CI 51%-74%) | 69% | 96% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 7/18 (39%, CI 20%-61%) | 89% | 100% |
| fr | 4 | 36/50 (72%, CI 58%-83%) | 62% | 94% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 14/26 (54%, CI 35%-71%) | 85% | 95% |
| C2 | 2 | 15/22 (68%, CI 47%-84%) | 55% | 96% |
| C3 | 1 | 14/20 (70%, CI 48%-85%) | 65% | 100% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 14/26 (54%, CI 35%-71%) | 85% | 95% |
| guide | 1 | 12/12 (100%, CI 76%-100%) | 33% | 92% |
| history_book | 1 | 14/20 (70%, CI 48%-85%) | 65% | 100% |
| lecture_notes | 1 | 3/10 (30%, CI 11%-60%) | 80% | 100% |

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
| Delivered / requested questions | 43 / 68 |
| Delivery rate (overall) | 63.2% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 96.2% |
| First-attempt rejection rate (mean) | 71.8% |
| Attempts / regenerations / replacements | 134 / 65 / 1 |
| Latency p50 / p95 | 54.5 s / 100.9 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0163 $ |
| Cost generation / judge / total (as without cache) | 0.7023 $ / 0.0000 $ / 0.7023 $ |
| Actual spend of this run | 0.5814 $ |
| Model calls replayed from the cache | 36 / 237 (15.2%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 7 / 8 | 16 | 6 | 100.0% | 85.7% | 0.0823 $ | 50.3 s | budget_exhausted | - |
| mini-en-vaccines | en | 5 / 8 | 16 | 7 | 100.0% | 100.0% | 0.0733 $ | 58.7 s | budget_exhausted | - |
| fiction-en-halvren-tide-clock | en | 2 / 10 | 20 | 9 | 100.0% | 100.0% | 0.0604 $ | 35.1 s | budget_exhausted | - |
| long-fr-thiers-revolution | fr | 14 / 20 | 40 | 13 | 100.0% | 100.0% | 0.2367 $ | 82.6 s | budget_exhausted | - |
| hal-fr-magnetostatique | fr | 3 / 10 | 20 | 8 | 100.0% | 100.0% | 0.1218 $ | 39.0 s | budget_exhausted | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 22 | 4 | 100.0% | 91.7% | 0.1277 $ | 107.0 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| hard_one_passage | 33 | 5 | 4 | 10 | 7 | 5 | 2 |
| citation_not_found | 24 | 0 | 3 | 1 | 9 | 9 | 2 |
| difficulty_matches | 22 | 2 | 2 | 6 | 8 | 2 | 2 |
| key_exact | 11 | 2 | 1 | 1 | 4 | 0 | 3 |
| distractors_plausible | 5 | 1 | 1 | 1 | 1 | 0 | 1 |
| blind_defensible | 3 | 1 | 0 | 0 | 0 | 1 | 1 |
| duplicate | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| faithfulness | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 68 | 47 | 69.1% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| blind_defensible | 3 | 3 |
| citation_not_found | 24 | 24 |
| difficulty_matches | 22 | 22 |
| distractors_plausible | 5 | 5 |
| duplicate | 1 | 1 |
| faithfulness | 1 | 1 |
| hard_one_passage | 33 | 33 |
| key_exact | 11 | 11 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 43 | 17 (39.5%) | 2 (4.7%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 43 | 0 (0.0%) | 43 (100.0%) | 33 (76.7%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 5 | 11.6% |
| B | 14 | 32.6% |
| C | 16 | 37.2% |
| D | 8 | 18.6% |

Correct answer is the longest: 16 / 43 (37.2%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0300 $ |
| embeddings | 0.0020 $ |
| generation | 0.6152 $ |
| verification | 0.0551 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 50792 | 11562 | 26 | 0.0300 $ |
| embeddings | 98550 | 0 | 127 | 0.0020 $ |
| generation | 646837 | 76075 | 134 | 0.6152 $ |
| verification | 222376 | 108795 | 77 | 0.0551 $ |
