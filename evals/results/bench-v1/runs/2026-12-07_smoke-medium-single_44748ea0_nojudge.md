# Benchmark bench-v1 1.2.0: tier smoke, profile medium-single

## Pins

- Request profile: `medium-single` (every question medium, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `e23357f5bde2`
- Configuration `44748ea0`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation e0316dd957a7, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T12:08:01+00:00; spent 0.054 $ of a budget of 0.15 $
- Response cache: 0/67 model calls replayed (0%), product cost 0.054 $ for 0.054 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 28/28 (100.0%, Wilson 95% CI 87.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, CI 88%-100%) | 11% | 75% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 0% | 75% |
| fr | 2 | 20/20 (100%, CI 84%-100%) | 15% | 75% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, CI 88%-100%) | 11% | 75% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, CI 88%-100%) | 11% | 75% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `44748ea0`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `e0316dd957a7`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 28 / 28 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 75.0% |
| First-attempt rejection rate (mean) | 10.0% |
| Attempts / regenerations / replacements | 31 / 3 / 0 |
| Latency p50 / p95 | 33.8 s / 79.2 s |
| Cost per delivered question | 0.0019 $ |
| Cost generation / judge / total (as without cache) | 0.0536 $ / 0.0000 $ / 0.0536 $ |
| Actual spend of this run | 0.0535 $ |
| Model calls replayed from the cache | 0 / 67 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0229 $ | 33.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 75.0% | 0.0136 $ | 15.7 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0% | 60.0% | 0.0171 $ | 84.2 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 1 | 0 | 0 | 1 |
| distractors_plausible | 1 | 1 | 0 | 0 |
| timeout | 1 | 0 | 0 | 1 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| medium | 28 | 3 | 10.7% |

## Rejections by reason and difficulty

| Reason | medium | Total |
|---|---|---|
| difficulty_matches | 1 | 1 |
| distractors_plausible | 1 | 1 |
| timeout | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| medium | 28 | 18 (64.3%) | 3 (10.7%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| medium | 28 | 28 (100.0%) | 0 (0.0%) | 23 (82.1%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 3 | 10.7% |
| B | 12 | 42.9% |
| C | 6 | 21.4% |
| D | 7 | 25.0% |

Correct answer is the longest: 14 / 28 (50.0%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0013 $ |
| embeddings | 0.0003 $ |
| generation | 0.0347 $ |
| verification | 0.0174 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 6937 | 2374 | 5 | 0.0013 $ |
| embeddings | 13725 | 0 | 62 | 0.0003 $ |
| generation | 121608 | 49694 | 31 | 0.0347 $ |
| verification | 63757 | 35349 | 31 | 0.0174 $ |
