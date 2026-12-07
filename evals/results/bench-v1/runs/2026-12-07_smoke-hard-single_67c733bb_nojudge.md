# Benchmark bench-v1 1.2.0: tier smoke, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `a841d792199a` (uncommitted changes)
- Configuration `67c733bb`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric a59729bf53da
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T15:50:48+00:00; spent 0.095 $ of a budget of 0.17 $
- Response cache: 0/80 model calls replayed (0%), product cost 0.095 $ for 0.095 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 28/28 (100.0%, Wilson 95% CI 87.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 28/28 (100%, CI 88%-100%) | 36% | 83% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 50% | 100% |
| fr | 2 | 20/20 (100%, CI 84%-100%) | 30% | 75% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 28/28 (100%, CI 88%-100%) | 36% | 83% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 28/28 (100%, CI 88%-100%) | 36% | 83% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `67c733bb`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `a59729bf53da`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 28 / 28 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 83.3% |
| First-attempt rejection rate (mean) | 36.7% |
| Attempts / regenerations / replacements | 39 / 11 / 0 |
| Latency p50 / p95 | 76.0 s / 90.6 s |
| Cost per delivered question | 0.0034 $ |
| Cost generation / judge / total (as without cache) | 0.0949 $ / 0.0000 $ / 0.0949 $ |
| Actual spend of this run | 0.0947 $ |
| Model calls replayed from the cache | 0 / 80 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 14 | 4 | 100.0% | 80.0% | 0.0353 $ | 92.3 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 13 | 4 | 100.0% | 100.0% | 0.0308 $ | 76.0 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 12 | 2 | 100.0% | 70.0% | 0.0288 $ | 64.1 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 7 | 2 | 4 | 1 |
| duplicate | 1 | 0 | 0 | 1 |
| hard_one_passage | 1 | 0 | 1 | 0 |
| options_invalid | 1 | 1 | 0 | 0 |
| timeout | 1 | 1 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 28 | 10 | 35.7% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| difficulty_matches | 7 | 7 |
| duplicate | 1 | 1 |
| hard_one_passage | 1 | 1 |
| options_invalid | 1 | 1 |
| timeout | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 28 | 11 (39.3%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 28 | 0 (0.0%) | 28 (100.0%) | 19 (67.9%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 5 | 17.9% |
| B | 9 | 32.1% |
| C | 4 | 14.3% |
| D | 10 | 35.7% |

Correct answer is the longest: 11 / 28 (39.3%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0011 $ |
| embeddings | 0.0004 $ |
| generation | 0.0702 $ |
| verification | 0.0232 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 5412 | 2437 | 4 | 0.0011 $ |
| embeddings | 18413 | 0 | 69 | 0.0004 $ |
| generation | 209147 | 108619 | 39 | 0.0702 $ |
| verification | 84872 | 51104 | 37 | 0.0232 $ |
