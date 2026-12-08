# Benchmark bench-v1 1.2.1: tier dev, subset screen, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Document subset: `screen` (6 stratified dev documents, 68 questions: stage-1 screening only); `compare` needs `--subset` to pair it with full runs
- Manifest: `d88630add3b405b5`, core `f650c78e05de4895`, SHA256SUMS `325803d0cf39b44e`
- Commit: `e794a8b2eeb2` (uncommitted changes)
- Configuration `f529e94b`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-08T14:01:45+00:00; spent -0.000 $ of a budget of 0.45 $
- Response cache: 198/199 model calls replayed (99%), product cost 0.253 $ for -0.000 $ spent
- Ingestion: read text `af14a8f3fef2ec5d` (6 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 68/68 (100.0%, Wilson 95% CI 94.7%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/benchmark-strategy.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 6 | 68/68 (100%, CI 95%-100%) | 26% | 95% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 2 | 18/18 (100%, CI 82%-100%) | 17% | 90% |
| fr | 4 | 50/50 (100%, CI 93%-100%) | 30% | 97% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 26/26 (100%, CI 87%-100%) | 19% | 89% |
| C2 | 2 | 22/22 (100%, CI 85%-100%) | 32% | 100% |
| C3 | 1 | 20/20 (100%, CI 84%-100%) | 30% | 100% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 26/26 (100%, CI 87%-100%) | 19% | 89% |
| guide | 1 | 12/12 (100%, CI 76%-100%) | 25% | 100% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 30% | 100% |
| lecture_notes | 1 | 10/10 (100%, CI 72%-100%) | 40% | 100% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-08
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
| First-attempt rejection rate (mean) | 25.4% |
| Attempts / regenerations / replacements | 91 / 22 / 1 |
| Latency p50 / p95 | 57.8 s / 106.8 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0037 $ |
| Cost generation / judge / total (as without cache) | 0.2531 $ / 0.0000 $ / 0.2531 $ |
| Actual spend of this run | -0.0000 $ |
| Model calls replayed from the cache | 198 / 199 (99.5%) |

Response cache (C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 2 | 100.0% | 87.5% | 0.0276 $ | 55.7 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0212 $ | 38.0 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 12 | 2 | 100.0% | 80.0% | 0.0261 $ | 49.0 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 27 | 6 | 100.0% | 100.0% | 0.0786 $ | 79.2 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 15 | 4 | 100.0% | 100.0% | 0.0475 $ | 59.8 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 17 | 3 | 100.0% | 100.0% | 0.0522 $ | 116.0 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-photosynthese | mini-en-vaccines | fiction-en-halvren-tide-clock | long-fr-thiers-revolution | hal-fr-magnetostatique | anssi-fr-cybersecurite-startups |
|---|---|---|---|---|---|---|---|
| difficulty_matches | 18 | 1 | 0 | 2 | 7 | 5 | 3 |
| citation_not_found | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| distractors_plausible | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| hard_one_passage | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| key_exact | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 68 | 18 | 26.5% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| blind_defensible | 1 | 1 |
| citation_not_found | 2 | 2 |
| difficulty_matches | 18 | 18 |
| distractors_plausible | 1 | 1 |
| hard_one_passage | 1 | 1 |
| key_exact | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (docs/research/quality-phase.md §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 68 | 20 (29.4%) | 2 (2.9%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/difficulty-levels.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 68 | 0 (0.0%) | 68 (100.0%) | 44 (64.7%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 11 | 16.2% |
| B | 29 | 42.6% |
| C | 12 | 17.6% |
| D | 16 | 23.5% |

Correct answer is the longest: 31 / 68 (45.6%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0098 $ |
| embeddings | 0.0020 $ |
| generation | 0.1937 $ |
| verification | 0.0475 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 37615 | 22802 | 19 | 0.0098 $ |
| embeddings | 102204 | 0 | 162 | 0.0020 $ |
| generation | 669511 | 303288 | 91 | 0.1937 $ |
| verification | 258298 | 108929 | 89 | 0.0475 $ |
