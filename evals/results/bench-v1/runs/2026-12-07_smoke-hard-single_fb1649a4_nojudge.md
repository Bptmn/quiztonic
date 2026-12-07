# Benchmark bench-v1 1.2.0: tier smoke, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `fd66ca00ebce` (uncommitted changes)
- Configuration `fb1649a4`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T18:34:42+00:00; spent 0.091 $ of a budget of 0.15 $
- Response cache: 0/80 model calls replayed (0%), product cost 0.091 $ for 0.091 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 25/28 (89.3%, Wilson 95% CI 72.8%-96.3%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 25/28 (89%, CI 73%-96%) | 25% | 85% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 8/8 (100%, CI 68%-100%) | 25% | 100% |
| fr | 2 | 17/20 (85%, CI 64%-95%) | 25% | 77% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 25/28 (89%, CI 73%-96%) | 25% | 85% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 25/28 (89%, CI 73%-96%) | 25% | 85% |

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
| Delivered / requested questions | 25 / 28 |
| Delivery rate (overall) | 89.3% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 84.7% |
| First-attempt rejection rate (mean) | 25.0% |
| Attempts / regenerations / replacements | 38 / 10 / 0 |
| Latency p50 / p95 | 120.0 s / 120.0 s |
| Cost per delivered question | 0.0037 $ |
| Cost generation / judge / total (as without cache) | 0.0913 $ / 0.0000 $ / 0.0913 $ |
| Actual spend of this run | 0.0911 $ |
| Model calls replayed from the cache | 0 / 80 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 8 / 10 | 14 | 3 | 100.0% | 87.5% | 0.0365 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0225 $ | 86.6 s | - | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 14 | 2 | 100.0% | 66.7% | 0.0323 $ | 120.0 s | deadline_exceeded | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| timeout | 5 | 3 | 1 | 1 |
| citation_not_found | 3 | 1 | 0 | 2 |
| difficulty_matches | 2 | 2 | 0 | 0 |
| distractors_plausible | 2 | 0 | 1 | 1 |
| duplicate | 1 | 0 | 0 | 1 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 28 | 7 | 25.0% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| citation_not_found | 3 | 3 |
| difficulty_matches | 2 | 2 |
| distractors_plausible | 2 | 2 |
| duplicate | 1 | 1 |
| timeout | 5 | 5 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 25 | 9 (36.0%) | 1 (4.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 25 | 0 (0.0%) | 25 (100.0%) | 15 (60.0%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 2 | 8.0% |
| B | 14 | 56.0% |
| C | 3 | 12.0% |
| D | 6 | 24.0% |

Correct answer is the longest: 8 / 25 (32.0%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0019 $ |
| embeddings | 0.0004 $ |
| generation | 0.0733 $ |
| verification | 0.0157 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 8077 | 3830 | 7 | 0.0019 $ |
| embeddings | 17683 | 0 | 64 | 0.0004 $ |
| generation | 217544 | 113723 | 38 | 0.0733 $ |
| verification | 75289 | 38639 | 35 | 0.0157 $ |
