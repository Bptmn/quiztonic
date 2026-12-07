# Benchmark bench-v1 1.2.0: tier smoke, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `12e936a8400e` (uncommitted changes)
- Configuration `a1e3387f`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T17:19:47+00:00; spent 0.122 $ of a budget of 0.20 $
- Response cache: 0/69 model calls replayed (0%), product cost 0.122 $ for 0.122 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 28/28 (100.0%, Wilson 95% CI 87.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, CI 88%-100%) | 21% | 79% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |
| fr | 2 | 20/20 (100%, CI 84%-100%) | 25% | 75% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, CI 88%-100%) | 21% | 79% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, CI 88%-100%) | 21% | 79% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `a1e3387f`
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
| Coverage (mean) | 79.2% |
| First-attempt rejection rate (mean) | 20.8% |
| Attempts / regenerations / replacements | 35 / 7 / 0 |
| Latency p50 / p95 | 62.9 s / 94.9 s |
| Cost per delivered question | 0.0044 $ |
| Cost generation / judge / total (as without cache) | 0.1220 $ / 0.0000 $ / 0.1220 $ |
| Actual spend of this run | 0.1218 $ |
| Model calls replayed from the cache | 0 / 69 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0% | 90.0% | 0.0474 $ | 62.9 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0275 $ | 32.5 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 3 | 100.0% | 60.0% | 0.0471 $ | 98.5 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| hard_grid | 5 | 1 | 1 | 3 |
| citation_not_found | 1 | 1 | 0 | 0 |
| distractors_plausible | 1 | 0 | 0 | 1 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 28 | 6 | 21.4% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| distractors_plausible | 1 | 1 |
| hard_grid | 5 | 5 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 28 | 12 (42.9%) | 1 (3.6%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 28 | 0 (0.0%) | 28 (100.0%) | 18 (64.3%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 3 | 10.7% |
| B | 11 | 39.3% |
| C | 8 | 28.6% |
| D | 6 | 21.4% |

Correct answer is the longest: 9 / 28 (32.1%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0017 $ |
| embeddings | 0.0003 $ |
| generation | 0.1032 $ |
| verification | 0.0168 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 8340 | 3698 | 5 | 0.0017 $ |
| embeddings | 15028 | 0 | 60 | 0.0003 $ |
| generation | 236573 | 169498 | 35 | 0.1032 $ |
| verification | 67413 | 38065 | 29 | 0.0168 $ |
