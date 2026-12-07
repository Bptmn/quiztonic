# Benchmark bench-v1 1.2.0: tier smoke, profile medium-single

## Pins

- Request profile: `medium-single` (every question medium, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `fd66ca00ebce` (uncommitted changes)
- Configuration `fb1649a4`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T20:26:37+00:00; spent 0.063 $ of a budget of 0.15 $
- Response cache: 0/71 model calls replayed (0%), product cost 0.063 $ for 0.063 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 28/28 (100.0%, Wilson 95% CI 87.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, CI 88%-100%) | 14% | 76% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 0% | 88% |
| fr | 2 | 20/20 (100%, CI 84%-100%) | 20% | 70% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, CI 88%-100%) | 14% | 76% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, CI 88%-100%) | 14% | 76% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `fb1649a4`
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
| Coverage (mean) | 75.8% |
| First-attempt rejection rate (mean) | 13.3% |
| Attempts / regenerations / replacements | 37 / 7 / 2 |
| Latency p50 / p95 | 38.6 s / 70.3 s |
| Cost per delivered question | 0.0022 $ |
| Cost generation / judge / total (as without cache) | 0.0629 $ / 0.0000 $ / 0.0629 $ |
| Actual spend of this run | 0.0628 $ |
| Model calls replayed from the cache | 0 / 71 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0232 $ | 38.6 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 87.5% | 0.0135 $ | 13.8 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 18 | 3 | 100.0% | 50.0% | 0.0262 $ | 73.8 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| options_invalid | 4 | 0 | 0 | 4 |
| self_contained | 3 | 0 | 0 | 3 |
| difficulty_matches | 2 | 0 | 0 | 2 |
| key_exact | 2 | 1 | 0 | 1 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| medium | 28 | 4 | 14.3% |

## Rejections by reason and difficulty

| Reason | medium | Total |
|---|---|---|
| difficulty_matches | 2 | 2 |
| key_exact | 2 | 2 |
| options_invalid | 4 | 4 |
| self_contained | 3 | 3 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| medium | 28 | 18 (64.3%) | 3 (10.7%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| medium | 28 | 28 (100.0%) | 0 (0.0%) | 19 (67.9%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 4 | 14.3% |
| B | 10 | 35.7% |
| C | 6 | 21.4% |
| D | 8 | 28.6% |

Correct answer is the longest: 11 / 28 (39.3%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0002 $ |
| embeddings | 0.0003 $ |
| generation | 0.0465 $ |
| verification | 0.0159 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 1361 | 469 | 1 | 0.0002 $ |
| embeddings | 15177 | 0 | 64 | 0.0003 $ |
| generation | 171236 | 69539 | 37 | 0.0465 $ |
| verification | 76813 | 36601 | 33 | 0.0159 $ |
