# Benchmark bench-v1 1.2.0: tier smoke

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `f70bfaf470c8`
- Configuration `3349b5aa`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T17:25:23+00:00; spent 0.055 $ of a budget of 0.15 $
- Response cache: 0/73 model calls replayed (0%), product cost 0.055 $ for 0.055 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 28/28 (100.0%, Wilson 95% CI 87.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, CI 88%-100%) | 14% | 87% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 0% | 100% |
| fr | 2 | 20/20 (100%, CI 84%-100%) | 20% | 80% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, CI 88%-100%) | 14% | 87% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, CI 88%-100%) | 14% | 87% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `3349b5aa`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 28 / 28 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 86.7% |
| First-attempt rejection rate (mean) | 13.3% |
| Attempts / regenerations / replacements | 35 / 6 / 1 |
| Latency p50 / p95 | 30.9 s / 53.8 s |
| Cost per delivered question | 0.0020 $ |
| Cost generation / judge / total (as without cache) | 0.0553 $ / 0.0000 $ / 0.0553 $ |
| Actual spend of this run | 0.0551 $ |
| Model calls replayed from the cache | 0 / 73 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 13 | 3 | 100.0% | 80.0% | 0.0224 $ | 30.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 100.0% | 0.0141 $ | 19.4 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 1 | 100.0% | 80.0% | 0.0188 $ | 56.3 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| options_invalid | 3 | 0 | 0 | 3 |
| difficulty_matches | 2 | 2 | 0 | 0 |
| distractors_plausible | 1 | 1 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 1 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 8 | 1 | 12.5% |
| medium | 13 | 3 | 23.1% |
| hard | 7 | 0 | 0.0% |

## Rejections by reason and difficulty

| Reason | easy | medium | Total |
|---|---|---|---|
| difficulty_matches | 0 | 2 | 2 |
| distractors_plausible | 1 | 0 | 1 |
| options_invalid | 0 | 3 | 3 |
| self_contained | 0 | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 8 | 8 (100.0%) | 6 (75.0%) |
| medium | 13 | 7 (53.8%) | 2 (15.4%) |
| hard | 7 | 1 (14.3%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 8 | 8 (100.0%) | 0 (0.0%) | 0 (0.0%) |
| medium | 13 | 13 (100.0%) | 0 (0.0%) | 13 (100.0%) |
| hard | 7 | 0 (0.0%) | 7 (100.0%) | 5 (71.4%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 4 | 20.0% |
| B | 4 | 20.0% |
| C | 7 | 35.0% |
| D | 5 | 25.0% |

Correct answer is the longest: 8 / 20 (40.0%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0020 $ |
| embeddings | 0.0003 $ |
| generation | 0.0362 $ |
| verification | 0.0168 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 8958 | 3445 | 6 | 0.0020 $ |
| embeddings | 14621 | 0 | 63 | 0.0003 $ |
| generation | 152587 | 49408 | 35 | 0.0362 $ |
| verification | 71683 | 37320 | 32 | 0.0168 $ |
