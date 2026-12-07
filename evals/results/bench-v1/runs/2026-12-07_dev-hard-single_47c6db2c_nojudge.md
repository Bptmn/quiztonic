# Benchmark bench-v1 1.2.0: tier dev, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `098ed7bc6973`
- Configuration `47c6db2c`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation da6d4e1a612c, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T13:07:49+00:00; spent 0.652 $ of a budget of 0.75 $
- Response cache: 1/538 model calls replayed (0%), product cost 0.656 $ for 0.652 $ spent
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 179/182 (98.4%, Wilson 95% CI 95.3%-99.4%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 179/182 (98%, CI 95%-99%) | 32% | 90% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 29% | 88% |
| fr | 11 | 123/126 (98%, CI 93%-99%) | 34% | 91% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 36% | 83% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 0% | 100% |
| C2 | 5 | 49/50 (98%, CI 90%-100%) | 26% | 98% |
| C3 | 4 | 66/68 (97%, CI 90%-99%) | 38% | 88% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 36% | 83% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 40% | 100% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 19% | 100% |
| history_book | 1 | 19/20 (95%, CI 76%-99%) | 40% | 95% |
| lecture_notes | 2 | 17/18 (94%, CI 74%-99%) | 39% | 94% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 25% | 100% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 0% | 100% |
| web_page | 1 | 7/8 (88%, CI 53%-98%) | 62% | 57% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `47c6db2c`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `da6d4e1a612c`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 179 / 182 |
| Delivery rate (overall) | 98.4% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 89.9% |
| First-attempt rejection rate (mean) | 32.1% |
| Attempts / regenerations / replacements | 260 / 76 / 2 |
| Latency p50 / p95 | 65.3 s / 101.9 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0037 $ |
| Cost generation / judge / total (as without cache) | 0.6560 $ / 0.0000 $ / 0.6560 $ |
| Actual spend of this run | 0.6520 $ |
| Model calls replayed from the cache | 1 / 538 (0.2%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 15 | 4 | 100.0% | 100.0% | 0.0407 $ | 67.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0% | 90.0% | 0.0340 $ | 58.4 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 3 | 100.0% | 100.0% | 0.0244 $ | 97.8 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0% | 87.5% | 0.0209 $ | 41.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 16 | 4 | 100.0% | 60.0% | 0.0403 $ | 63.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 16 | 4 | 100.0% | 60.0% | 0.0318 $ | 88.9 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 29 | 8 | 100.0% | 100.0% | 0.0824 $ | 100.3 s | - | - |
| long-fr-thiers-revolution | fr | 19 / 20 | 30 | 8 | 100.0% | 94.7% | 0.0878 $ | 107.0 s | deadline_exceeded | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 26 | 5 | 100.0% | 100.0% | 0.0680 $ | 92.8 s | - | - |
| hal-fr-magnetostatique | fr | 9 / 10 | 20 | 5 | 100.0% | 88.9% | 0.0542 $ | 74.6 s | budget_exhausted | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0262 $ | 42.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 16 | 5 | 100.0% | 57.1% | 0.0326 $ | 52.0 s | budget_exhausted | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0199 $ | 32.1 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 8 | 0 | 100.0% | 100.0% | 0.0174 $ | 22.4 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0% | 100.0% | 0.0374 $ | 60.3 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 15 | 2 | 100.0% | 100.0% | 0.0380 $ | 94.6 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 43 | 3 | 4 | 1 | 1 | 1 | 4 | 5 | 6 | 4 | 8 | 1 | 4 | 0 | 0 | 0 | 1 |
| hard_one_passage | 14 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 1 | 0 | 2 | 1 | 3 | 2 | 0 | 0 | 1 |
| distractors_plausible | 13 | 2 | 1 | 1 | 1 | 2 | 0 | 1 | 3 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| key_exact | 11 | 2 | 1 | 0 | 0 | 1 | 1 | 2 | 1 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 3 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| timeout | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| duplicate | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 182 | 59 | 32.4% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| citation_not_found | 3 | 3 |
| difficulty_matches | 43 | 43 |
| distractors_plausible | 13 | 13 |
| duplicate | 1 | 1 |
| hard_one_passage | 14 | 14 |
| key_exact | 11 | 11 |
| options_invalid | 3 | 3 |
| timeout | 2 | 2 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 179 | 71 (39.7%) | 14 (7.8%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 179 | 0 (0.0%) | 179 (100.0%) | 130 (72.6%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 30 | 16.8% |
| B | 60 | 33.5% |
| C | 51 | 28.5% |
| D | 38 | 21.2% |

Correct answer is the longest: 88 / 179 (49.2%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0188 $ |
| embeddings | 0.0050 $ |
| generation | 0.4778 $ |
| ocr | 0.0006 $ |
| verification | 0.1538 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 70271 | 40640 | 37 | 0.0188 $ |
| embeddings | 249685 | 0 | 437 | 0.0050 $ |
| generation | 1689993 | 761811 | 260 | 0.4778 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 629725 | 310321 | 240 | 0.1538 $ |
