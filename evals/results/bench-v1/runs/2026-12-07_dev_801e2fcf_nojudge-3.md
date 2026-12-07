# Benchmark bench-v1 1.2.0: tier dev

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `fd66ca00ebce` (uncommitted changes)
- Configuration `801e2fcf`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T18:44:43+00:00; spent 0.361 $ of a budget of 0.50 $
- Response cache: not used (`--no-cache`), every call was paid
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 182/182 (100.0%, Wilson 95% CI 97.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, CI 98%-100%) | 15% | 94% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 18% | 97% |
| fr | 11 | 126/126 (100%, CI 97%-100%) | 13% | 92% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 11% | 93% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 0% | 62% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 18% | 100% |
| C3 | 4 | 68/68 (100%, CI 95%-100%) | 18% | 94% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 11% | 93% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 30% | 95% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 16% | 100% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 10% | 100% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 22% | 100% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 15% | 95% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 0% | 62% |
| web_page | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |

# QuizTonic evaluation, suite `bench-v1:dev`

> **Judge not run: it is off by default (DESIGN C-30) and `--judge` turns it on. This report measures neither exact key nor citation faithfulness according to the judge.**

- Date: 2026-12-07
- Configuration: `801e2fcf`
- Models: blind = `deepseek/deepseek-v4-flash-0731`, embeddings = `openai/text-embedding-3-small`, generation = `anthropic/claude-haiku-5.5`, judge = `google/gemini-4-hydrogen`, ocr = `google/gemini-3.1-flash-lite`, verification = `openai/gpt-oss-120b`
- Reasoning: generation = model default, verification = model default, judge = model default, blind = low, ocr = model default
- Prompts: difficulty_rubric = `64212bacd2cd`, generation = `7ab801fb1229`, judge = `03b91c2fe417`, verification = `d24dc2fa7f02`
- Judge: not run (off by default, `--judge` turns it on)

## Summary

| Indicator | Value |
|---|---|
| Delivered / requested questions | 182 / 182 |
| Delivery rate (overall) | 100.0% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 93.6% |
| First-attempt rejection rate (mean) | 14.1% |
| Attempts / regenerations / replacements | 210 / 28 / 0 |
| Latency p50 / p95 | 41.8 s / 69.1 s |
| Cost per delivered question | 0.0020 $ |
| Cost generation / judge / total | 0.3613 $ / 0.0000 $ / 0.3613 $ |
| Response cache | not used: every call was paid |

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0171 $ | 41.9 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0% | 100.0% | 0.0166 $ | 41.2 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 8 | 0 | 100.0% | 87.5% | 0.0120 $ | 25.4 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0107 $ | 46.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 10 | 0 | 100.0% | 90.0% | 0.0151 $ | 28.7 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0168 $ | 43.4 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 27 | 6 | 100.0% | 95.0% | 0.0558 $ | 87.2 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 22 | 2 | 100.0% | 100.0% | 0.0425 $ | 59.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 23 | 3 | 100.0% | 95.0% | 0.0389 $ | 41.7 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 12 | 2 | 100.0% | 100.0% | 0.0251 $ | 49.9 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0185 $ | 63.1 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0136 $ | 31.5 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 10 | 2 | 100.0% | 100.0% | 0.0164 $ | 39.9 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 8 | 0 | 100.0% | 62.5% | 0.0128 $ | 22.1 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0% | 100.0% | 0.0283 $ | 44.2 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0% | 100.0% | 0.0210 $ | 27.3 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 12 | 0 | 2 | 0 | 1 | 0 | 1 | 3 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 1 | 0 |
| citation_not_found | 6 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| hard_one_passage | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 0 |
| key_exact | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| distractors_plausible | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| blind_defensible | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| options_invalid | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 52 | 8 | 15.4% |
| medium | 89 | 7 | 7.9% |
| hard | 41 | 12 | 29.3% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| blind_defensible | 0 | 1 | 0 | 1 |
| citation_not_found | 2 | 2 | 2 | 6 |
| difficulty_matches | 1 | 4 | 7 | 12 |
| distractors_plausible | 1 | 0 | 1 | 2 |
| hard_one_passage | 0 | 0 | 3 | 3 |
| key_exact | 2 | 1 | 0 | 3 |
| key_invalid | 1 | 0 | 0 | 1 |
| options_invalid | 1 | 0 | 0 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 52 | 51 (98.1%) | 39 (75.0%) |
| medium | 89 | 40 (44.9%) | 7 (7.9%) |
| hard | 41 | 10 (24.4%) | 2 (4.9%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 52 | 48 (92.3%) | 4 (7.7%) | 15 (28.8%) |
| medium | 89 | 85 (95.5%) | 4 (4.5%) | 74 (83.1%) |
| hard | 41 | 0 (0.0%) | 41 (100.0%) | 30 (73.2%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 21 | 15.9% |
| B | 54 | 40.9% |
| C | 35 | 26.5% |
| D | 22 | 16.7% |

Correct answer is the longest: 49 / 132 (37.1%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0132 $ |
| embeddings | 0.0045 $ |
| generation | 0.2436 $ |
| ocr | 0.0006 $ |
| verification | 0.0994 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 64312 | 26323 | 35 | 0.0132 $ |
| embeddings | 224112 | 0 | 398 | 0.0045 $ |
| generation | 1162575 | 385421 | 210 | 0.2436 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 521793 | 225356 | 202 | 0.0994 $ |
