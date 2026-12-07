# Benchmark bench-v1 1.2.0: tier dev

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `fd66ca00ebce`
- Configuration `801e2fcf`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T18:32:31+00:00; spent 0.366 $ of a budget of 0.50 $
- Response cache: not used (`--no-cache`), every call was paid
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 182/182 (100.0%, Wilson 95% CI 97.9%-100.0%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 182/182 (100%, CI 98%-100%) | 16% | 89% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 18% | 86% |
| fr | 11 | 126/126 (100%, CI 97%-100%) | 16% | 91% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 20% | 88% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 25% | 75% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 14% | 91% |
| C3 | 4 | 68/68 (100%, CI 95%-100%) | 15% | 93% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 20% | 88% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 10% | 95% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 19% | 89% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 15% | 100% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 6% | 95% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 15% | 90% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 25% | 75% |
| web_page | 1 | 8/8 (100%, CI 68%-100%) | 25% | 88% |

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
| Coverage (mean) | 89.5% |
| First-attempt rejection rate (mean) | 17.3% |
| Attempts / regenerations / replacements | 218 / 35 / 1 |
| Latency p50 / p95 | 41.4 s / 79.2 s |
| Cost per delivered question | 0.0020 $ |
| Cost generation / judge / total | 0.3663 $ / 0.0000 $ / 0.3663 $ |
| Response cache | not used: every call was paid |

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 16 | 3 | 100.0% | 80.0% | 0.0272 $ | 80.9 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 13 | 3 | 100.0% | 90.0% | 0.0232 $ | 48.3 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 9 | 1 | 100.0% | 100.0% | 0.0126 $ | 28.7 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0107 $ | 22.3 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 3 | 100.0% | 80.0% | 0.0177 $ | 78.6 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 10 | 0 | 100.0% | 90.0% | 0.0142 $ | 43.5 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 23 | 2 | 100.0% | 95.0% | 0.0450 $ | 64.3 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 23 | 3 | 100.0% | 100.0% | 0.0446 $ | 50.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 23 | 3 | 100.0% | 90.0% | 0.0423 $ | 51.7 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 11 | 1 | 100.0% | 90.0% | 0.0200 $ | 30.8 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 8 | 0 | 100.0% | 100.0% | 0.0142 $ | 22.7 s | - | - |
| mdn-fr-redirections | fr | 8 / 8 | 11 | 2 | 100.0% | 87.5% | 0.0189 $ | 60.6 s | - | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0% | 75.0% | 0.0168 $ | 31.1 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 10 | 2 | 100.0% | 75.0% | 0.0155 $ | 39.3 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 14 | 2 | 100.0% | 100.0% | 0.0236 $ | 22.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 13 | 1 | 100.0% | 91.7% | 0.0197 $ | 29.1 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 16 | 2 | 2 | 1 | 0 | 1 | 0 | 2 | 2 | 2 | 1 | 0 | 2 | 0 | 1 | 0 | 0 |
| distractors_plausible | 5 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| key_exact | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| hard_one_passage | 4 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | 0 | 0 |
| citation_not_found | 3 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| key_invalid | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| options_invalid | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| self_contained | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| timeout | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 52 | 7 | 13.5% |
| medium | 89 | 13 | 14.6% |
| hard | 41 | 10 | 24.4% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 1 | 2 | 0 | 3 |
| difficulty_matches | 2 | 6 | 8 | 16 |
| distractors_plausible | 2 | 3 | 0 | 5 |
| hard_one_passage | 0 | 0 | 4 | 4 |
| key_exact | 2 | 3 | 0 | 5 |
| key_invalid | 0 | 2 | 0 | 2 |
| options_invalid | 0 | 1 | 0 | 1 |
| self_contained | 0 | 1 | 0 | 1 |
| timeout | 1 | 0 | 0 | 1 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 52 | 45 (86.5%) | 30 (57.7%) |
| medium | 89 | 37 (41.6%) | 7 (7.9%) |
| hard | 41 | 11 (26.8%) | 1 (2.4%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 52 | 46 (88.5%) | 6 (11.5%) | 20 (38.5%) |
| medium | 89 | 80 (89.9%) | 9 (10.1%) | 65 (73.0%) |
| hard | 41 | 0 (0.0%) | 41 (100.0%) | 27 (65.9%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 23 | 17.4% |
| B | 48 | 36.4% |
| C | 35 | 26.5% |
| D | 26 | 19.7% |

Correct answer is the longest: 57 / 132 (43.2%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0133 $ |
| embeddings | 0.0045 $ |
| generation | 0.2544 $ |
| ocr | 0.0006 $ |
| verification | 0.0935 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 62768 | 22425 | 33 | 0.0133 $ |
| embeddings | 226555 | 0 | 407 | 0.0045 $ |
| generation | 1192036 | 390984 | 218 | 0.2544 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 537815 | 233622 | 219 | 0.0935 $ |
