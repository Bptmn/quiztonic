# Benchmark bench-v1 1.2.0: tier dev, profile hard-single

## Pins

- Request profile: `hard-single` (every question hard, single answer); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `fd66ca00ebce` (uncommitted changes)
- Configuration `fb1649a4`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T18:49:39+00:00; spent 0.563 $ of a budget of 0.72 $
- Response cache: 72/531 model calls replayed (14%), product cost 0.655 $ for 0.563 $ spent
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 180/182 (98.9%, Wilson 95% CI 96.1%-99.7%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 180/182 (99%, CI 96%-100%) | 28% | 92% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 30% | 93% |
| fr | 11 | 124/126 (98%, CI 94%-100%) | 27% | 91% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 55/56 (98%, CI 91%-100%) | 21% | 84% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 25% | 88% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 30% | 97% |
| C3 | 4 | 67/68 (99%, CI 92%-100%) | 32% | 99% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 55/56 (98%, CI 91%-100%) | 21% | 84% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 25% | 100% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 25% | 94% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 30% | 100% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 39% | 100% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 35% | 95% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 25% | 88% |
| web_page | 1 | 7/8 (88%, CI 53%-98%) | 50% | 100% |

# QuizTonic evaluation, suite `bench-v1:dev`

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
| Delivered / requested questions | 180 / 182 |
| Delivery rate (overall) | 98.9% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 91.9% |
| First-attempt rejection rate (mean) | 28.3% |
| Attempts / regenerations / replacements | 251 / 67 / 2 |
| Latency p50 / p95 | 58.3 s / 116.9 s (replayed calls at their recorded duration) |
| Cost per delivered question | 0.0036 $ |
| Cost generation / judge / total (as without cache) | 0.6547 $ / 0.0000 $ / 0.6547 $ |
| Actual spend of this run | 0.5629 $ |
| Model calls replayed from the cache | 72 / 531 (13.6%) |

Response cache (DESIGN C-30): a replayed call reuses the cost, tokens and duration of the recorded call. The costs and latencies above are therefore those of the product without cache; only the actual spend drops.

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 13 | 2 | 100.0% | 80.0% | 0.0357 $ | 65.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0% | 90.0% | 0.0318 $ | 47.1 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 2 | 100.0% | 87.5% | 0.0276 $ | 55.5 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0212 $ | 38.0 s | - | - |
| fiction-fr-archipel-kerstal | fr | 9 / 10 | 14 | 2 | 100.0% | 66.7% | 0.0323 $ | 120.0 s | deadline_exceeded | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 12 | 2 | 100.0% | 80.0% | 0.0261 $ | 49.0 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 28 | 5 | 100.0% | 100.0% | 0.0825 $ | 111.2 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 27 | 6 | 100.0% | 100.0% | 0.0786 $ | 79.1 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 28 | 7 | 100.0% | 95.0% | 0.0724 $ | 83.0 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 15 | 4 | 100.0% | 100.0% | 0.0475 $ | 59.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 12 | 3 | 100.0% | 100.0% | 0.0291 $ | 55.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 16 | 4 | 100.0% | 100.0% | 0.0331 $ | 90.8 s | budget_exhausted | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 13 | 4 | 100.0% | 100.0% | 0.0301 $ | 56.8 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0% | 87.5% | 0.0232 $ | 40.3 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 17 | 3 | 100.0% | 100.0% | 0.0522 $ | 115.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0% | 83.3% | 0.0314 $ | 41.6 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 43 | 2 | 1 | 1 | 0 | 0 | 2 | 4 | 7 | 5 | 5 | 2 | 4 | 4 | 2 | 3 | 1 |
| key_exact | 8 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 2 | 1 | 0 | 0 | 0 |
| citation_not_found | 7 | 1 | 0 | 2 | 0 | 2 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| hard_one_passage | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 1 | 0 |
| distractors_plausible | 6 | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| duplicate | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| hard | 182 | 51 | 28.0% |

## Rejections by reason and difficulty

| Reason | hard | Total |
|---|---|---|
| blind_defensible | 1 | 1 |
| citation_not_found | 7 | 7 |
| difficulty_matches | 43 | 43 |
| distractors_plausible | 6 | 6 |
| duplicate | 1 | 1 |
| hard_one_passage | 7 | 7 |
| key_exact | 8 | 8 |
| timeout | 1 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| hard | 180 | 79 (43.9%) | 17 (9.4%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| hard | 180 | 0 (0.0%) | 180 (100.0%) | 112 (62.2%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 24 | 13.3% |
| B | 68 | 37.8% |
| C | 45 | 25.0% |
| D | 43 | 23.9% |

Correct answer is the longest: 86 / 180 (47.8%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0180 $ |
| embeddings | 0.0049 $ |
| generation | 0.5065 $ |
| ocr | 0.0006 $ |
| verification | 0.1246 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 75190 | 38146 | 42 | 0.0180 $ |
| embeddings | 246772 | 0 | 435 | 0.0049 $ |
| generation | 1758634 | 805704 | 251 | 0.5065 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 660759 | 294743 | 237 | 0.1246 $ |
