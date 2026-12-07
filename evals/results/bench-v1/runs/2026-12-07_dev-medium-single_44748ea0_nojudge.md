# Benchmark bench-v1 1.2.0: tier dev, profile medium-single

## Pins

- Request profile: `medium-single` (every question medium, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `e23357f5bde2` (uncommitted changes)
- Configuration `44748ea0`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation e0316dd957a7, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T12:10:40+00:00; spent 0.320 $ of a budget of 0.70 $
- Response cache: 65/498 model calls replayed (13%), product cost 0.377 $ for 0.320 $ spent
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 182/182 (100.0%, Wilson 95% CI 97.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, CI 98%-100%) | 18% | 89% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 20% | 80% |
| fr | 11 | 126/126 (100%, CI 97%-100%) | 17% | 93% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 12% | 79% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 25% | 100% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 22% | 96% |
| C3 | 4 | 68/68 (100%, CI 95%-100%) | 19% | 94% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 12% | 79% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 16% | 93% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 15% | 90% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 33% | 100% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 30% | 90% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 25% | 100% |
| web_page | 1 | 8/8 (100%, CI 68%-100%) | 25% | 100% |

# QuizTonic evaluation, suite `bench-v1:dev`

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
| Delivered / requested questions | 182 / 182 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 89.3% |
| First-attempt rejection rate (mean) | 18.6% |
| Attempts / regenerations / replacements | 222 / 40 / 0 |
| Latency p50 / p95 | 39.1 s / 91.0 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0021 $ |
| Cost generation / judge / total (as without cache) | 0.3765 $ / 0.0000 $ / 0.3765 $ |
| Actual spend of this run | 0.3200 $ |
| Model calls replayed from the cache | 65 / 498 (13.1%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0229 $ | 33.7 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 14 | 3 | 100.0% | 90.0% | 0.0172 $ | 49.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0141 $ | 34.3 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 8 | 0 | 100.0% | 75.0% | 0.0136 $ | 15.7 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 11 | 1 | 100.0% | 60.0% | 0.0166 $ | 31.8 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 10 | 0 | 100.0% | 60.0% | 0.0135 $ | 19.6 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0% | 95.0% | 0.0432 $ | 67.9 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 24 | 3 | 100.0% | 90.0% | 0.0502 $ | 87.6 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 28 | 6 | 100.0% | 90.0% | 0.0523 $ | 101.4 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 13 | 3 | 100.0% | 100.0% | 0.0226 $ | 56.0 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 13 | 3 | 100.0% | 100.0% | 0.0214 $ | 55.5 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0146 $ | 41.6 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0% | 87.5% | 0.0125 $ | 36.5 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0172 $ | 30.7 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 1 | 100.0% | 91.7% | 0.0233 $ | 50.5 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0% | 100.0% | 0.0215 $ | 30.6 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 17 | 0 | 1 | 2 | 0 | 1 | 0 | 1 | 0 | 2 | 2 | 2 | 1 | 1 | 2 | 1 | 1 |
| distractors_plausible | 14 | 1 | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 3 | 0 | 1 | 0 | 2 | 0 | 1 | 0 |
| key_exact | 6 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| citation_not_found | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| blind_defensible | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| faithfulness | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| options_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| medium | 182 | 33 | 18.1% |

## Rejections by reason and difficulty

| Reason | medium | Total |
|---|---|---|
| blind_defensible | 2 | 2 |
| citation_not_found | 4 | 4 |
| difficulty_matches | 17 | 17 |
| distractors_plausible | 14 | 14 |
| faithfulness | 1 | 1 |
| key_exact | 6 | 6 |
| options_invalid | 1 | 1 |
| self_contained | 2 | 2 |
| timeout | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| medium | 182 | 97 (53.3%) | 15 (8.2%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| medium | 182 | 176 (96.7%) | 6 (3.3%) | 142 (78.0%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 24 | 13.2% |
| B | 66 | 36.3% |
| C | 51 | 28.0% |
| D | 41 | 22.5% |

Correct answer is the longest: 93 / 182 (51.1%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0239 $ |
| embeddings | 0.0045 $ |
| generation | 0.2165 $ |
| ocr | 0.0006 $ |
| verification | 0.1309 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 105731 | 46499 | 58 | 0.0239 $ |
| embeddings | 226706 | 0 | 416 | 0.0045 $ |
| generation | 1123145 | 323925 | 222 | 0.2165 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 535540 | 259674 | 217 | 0.1309 $ |
