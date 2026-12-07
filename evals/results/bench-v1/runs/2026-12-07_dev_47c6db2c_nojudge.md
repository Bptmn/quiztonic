# Benchmark bench-v1 1.2.0: tier dev

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `098ed7bc6973` (uncommitted changes)
- Configuration `47c6db2c`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation da6d4e1a612c, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T13:30:38+00:00; spent 0.297 $ of a budget of 0.70 $
- Response cache: 112/457 model calls replayed (25%), product cost 0.423 $ for 0.297 $ spent
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 182/182 (100.0%, Wilson 95% CI 97.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, CI 98%-100%) | 17% | 93% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 27% | 91% |
| fr | 11 | 126/126 (100%, CI 97%-100%) | 13% | 94% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 12% | 95% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 18% | 92% |
| C3 | 4 | 68/68 (100%, CI 95%-100%) | 21% | 93% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 12% | 95% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 16% | 86% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 10% | 100% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 22% | 100% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 35% | 90% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |
| web_page | 1 | 8/8 (100%, CI 68%-100%) | 38% | 88% |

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
| Delivered / requested questions | 182 / 182 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 93.0% |
| First-attempt rejection rate (mean) | 17.6% |
| Attempts / regenerations / replacements | 221 / 38 / 1 |
| Latency p50 / p95 | 44.4 s / 96.5 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0023 $ |
| Cost generation / judge / total (as without cache) | 0.4231 $ / 0.0000 $ / 0.4231 $ |
| Actual spend of this run | 0.2967 $ |
| Model calls replayed from the cache | 112 / 457 (24.5%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0205 $ | 44.3 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 12 | 1 | 100.0% | 90.0% | 0.0242 $ | 58.5 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0156 $ | 44.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0132 $ | 41.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0% | 90.0% | 0.0176 $ | 32.0 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 13 | 3 | 100.0% | 100.0% | 0.0231 $ | 48.1 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0% | 95.0% | 0.0433 $ | 58.8 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 22 | 2 | 100.0% | 100.0% | 0.0467 $ | 48.4 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 29 | 7 | 100.0% | 90.0% | 0.0595 $ | 97.5 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0% | 100.0% | 0.0254 $ | 51.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 11 | 3 | 100.0% | 100.0% | 0.0219 $ | 42.2 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 15 | 3 | 100.0% | 87.5% | 0.0295 $ | 96.2 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0% | 75.0% | 0.0152 $ | 28.6 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0162 $ | 20.4 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 1 | 100.0% | 100.0% | 0.0257 $ | 33.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0% | 83.3% | 0.0255 $ | 28.1 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 17 | 0 | 2 | 0 | 0 | 0 | 2 | 1 | 1 | 2 | 1 | 1 | 5 | 0 | 1 | 0 | 1 |
| distractors_plausible | 9 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| key_exact | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| citation_not_found | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| hard_one_passage | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 |
| blind_defensible | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| options_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 52 | 9 | 17.3% |
| medium | 89 | 6 | 6.7% |
| hard | 41 | 16 | 39.0% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 1 | 1 | 0 | 2 |
| citation_not_found | 0 | 2 | 1 | 3 |
| difficulty_matches | 3 | 2 | 12 | 17 |
| distractors_plausible | 3 | 1 | 5 | 9 |
| hard_one_passage | 0 | 0 | 3 | 3 |
| key_exact | 1 | 1 | 2 | 4 |
| key_invalid | 1 | 1 | 0 | 2 |
| options_invalid | 0 | 1 | 1 | 2 |
| timeout | 1 | 0 | 0 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 52 | 47 (90.4%) | 38 (73.1%) |
| medium | 89 | 36 (40.4%) | 6 (6.7%) |
| hard | 41 | 10 (24.4%) | 1 (2.4%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 52 | 48 (92.3%) | 4 (7.7%) | 15 (28.8%) |
| medium | 89 | 83 (93.3%) | 6 (6.7%) | 67 (75.3%) |
| hard | 41 | 0 (0.0%) | 41 (100.0%) | 29 (70.7%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 17 | 12.9% |
| B | 55 | 41.7% |
| C | 40 | 30.3% |
| D | 20 | 15.2% |

Correct answer is the longest: 51 / 132 (38.6%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0096 $ |
| embeddings | 0.0045 $ |
| generation | 0.2827 $ |
| ocr | 0.0006 $ |
| verification | 0.1257 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 43383 | 18321 | 24 | 0.0096 $ |
| embeddings | 227335 | 0 | 410 | 0.0045 $ |
| generation | 1216154 | 443175 | 221 | 0.2827 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 528002 | 248354 | 211 | 0.1257 $ |
