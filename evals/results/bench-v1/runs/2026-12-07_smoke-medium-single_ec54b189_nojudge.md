# Benchmark bench-v1 1.2.0: tier smoke, profile medium-single

## Pins

- Request profile: `medium-single` (every question medium, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `2a87e1062642` (uncommitted changes)
- Configuration `ec54b189`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation a1f4af7cce0f, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric c8f9a44eb61d
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T12:39:33+00:00; spent 0.105 $ of a budget of 0.15 $
- Response cache: 0/114 model calls replayed (0%), product cost 0.105 $ for 0.105 $ spent
- Ingestion: read text `9666e3fa54d5dab4` (3 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 23/28 (82.1%, Wilson 95% CI 64.4%-92.1%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 3 | 23/28 (82%, CI 64%-92%) | 57% | 79% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 1 | 5/8 (62%, CI 31%-86%) | 75% | 80% |
| fr | 2 | 18/20 (90%, CI 70%-97%) | 50% | 78% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 3 | 23/28 (82%, CI 64%-92%) | 57% | 79% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 3 | 23/28 (82%, CI 64%-92%) | 57% | 79% |

# QuizTonic evaluation, suite `bench-v1:smoke`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `ec54b189`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `c8f9a44eb61d`, generation = `a1f4af7cce0f`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 23 / 28 |
| Delivery rate (overall) | 82.1% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 78.5% |
| First-attempt rejection rate (mean) | 58.3% |
| Attempts / regenerations / replacements | 56 / 24 / 4 |
| Latency p50 / p95 | 112.9 s / 119.3 s |
| Cost per delivered question | 0.0046 $ |
| Cost generation / judge / total (as without cache) | 0.1050 $ / 0.0000 $ / 0.1050 $ |
| Actual spend of this run | 0.1048 $ |
| Model calls replayed from the cache | 0 / 114 (0.0%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 9 / 10 | 20 | 3 | 100.0% | 77.8% | 0.0423 $ | 120.0 s | deadline_exceeded | - |
| mini-en-vaccines | en | 5 / 8 | 16 | 6 | 100.0% | 80.0% | 0.0275 $ | 40.2 s | budget_exhausted | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 20 | 7 | 100.0% | 77.8% | 0.0352 $ | 112.9 s | deadline_exceeded | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-vaccines | fiction-fr-archipel-kerstal |
|---|---|---|---|---|
| difficulty_matches | 25 | 6 | 11 | 8 |
| distractors_plausible | 3 | 3 | 0 | 0 |
| key_exact | 2 | 1 | 0 | 1 |
| timeout | 2 | 1 | 0 | 1 |
| citation_not_found | 1 | 0 | 0 | 1 |
| duplicate | 1 | 1 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| medium | 28 | 16 | 57.1% |

## Rejections by reason and difficulty

| Reason | medium | Total |
|---|---|---|
| citation_not_found | 1 | 1 |
| difficulty_matches | 25 | 25 |
| distractors_plausible | 3 | 3 |
| duplicate | 1 | 1 |
| key_exact | 2 | 2 |
| timeout | 2 | 2 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| medium | 23 | 7 (30.4%) | 0 (0.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| medium | 23 | 22 (95.7%) | 1 (4.3%) | 15 (65.2%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 4 | 17.4% |
| B | 7 | 30.4% |
| C | 6 | 26.1% |
| D | 6 | 26.1% |

Correct answer is the longest: 9 / 23 (39.1%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0009 $ |
| embeddings | 0.0004 $ |
| generation | 0.0678 $ |
| verification | 0.0359 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 4382 | 1673 | 3 | 0.0009 $ |
| embeddings | 20503 | 0 | 82 | 0.0004 $ |
| generation | 245772 | 106849 | 56 | 0.0678 $ |
| verification | 116512 | 65745 | 55 | 0.0359 $ |
