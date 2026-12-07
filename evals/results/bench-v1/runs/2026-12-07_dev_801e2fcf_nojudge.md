# Benchmark bench-v1 1.2.0: tier dev

## Pins

- Request profile: `mixed` (manifest options as they are (mixed difficulties and types)); `compare` and replays refuse to mix two profiles
- Manifest: `c9233c107604dd49`, core `f650c78e05de4895`, SHA256SUMS `450f055f4a31a899`
- Commit: `61e476f61074` (uncommitted changes)
- Configuration `801e2fcf`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`, judge `google/gemini-4-hydrogen`, blind `deepseek/deepseek-v4-flash-0731`, ocr `google/gemini-3.1-flash-lite`
- Prompts: generation 7ab801fb1229, verification d24dc2fa7f02, judge 03b91c2fe417, difficulty_rubric 64212bacd2cd
- Plan seed: 12; judge: no (off by default, `--judge` turns it on)
- Started: 2026-12-07T17:48:05+00:00; spent 0.399 $ of a budget of 0.65 $
- Response cache: not used (`--no-cache`), every call was paid
- Ingestion: read text `2eb088c123fa3f4a` (16 documents); `compare` refuses two runs whose read text differs

## Results by stratum

Overall delivery: 181/182 (99.5%, Wilson 95% CI 97.0%-99.9%). The per-stratum intervals ignore the correlation between questions of the same document: they are optimistic (docs/research/BENCHMARK_STRATEGY.md §4).

| Split | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| dev | 16 | 181/182 (99%, CI 97%-100%) | 17% | 92% |

| Language | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| en | 5 | 56/56 (100%, CI 94%-100%) | 20% | 89% |
| fr | 11 | 125/126 (99%, CI 96%-100%) | 16% | 93% |

| Contamination | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| C0 | 6 | 56/56 (100%, CI 94%-100%) | 21% | 85% |
| C1 | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |
| C2 | 5 | 50/50 (100%, CI 93%-100%) | 14% | 98% |
| C3 | 4 | 67/68 (99%, CI 92%-100%) | 16% | 96% |

| Genre | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| course | 6 | 56/56 (100%, CI 94%-100%) | 21% | 85% |
| essay | 1 | 20/20 (100%, CI 84%-100%) | 10% | 100% |
| guide | 3 | 32/32 (100%, CI 89%-100%) | 16% | 100% |
| history_book | 1 | 20/20 (100%, CI 84%-100%) | 20% | 95% |
| lecture_notes | 2 | 18/18 (100%, CI 82%-100%) | 11% | 94% |
| popular_science | 1 | 20/20 (100%, CI 84%-100%) | 15% | 90% |
| slides | 1 | 8/8 (100%, CI 68%-100%) | 12% | 88% |
| web_page | 1 | 7/8 (88%, CI 53%-98%) | 25% | 100% |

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
| Delivered / requested questions | 181 / 182 |
| Delivery rate (overall) | 99.5% |
| Valid citations (mean) | 100.0% |
| Coverage (mean) | 91.7% |
| First-attempt rejection rate (mean) | 18.2% |
| Attempts / regenerations / replacements | 223 / 38 / 3 |
| Latency p50 / p95 | 45.4 s / 95.4 s |
| Cost per delivered question | 0.0022 $ |
| Cost generation / judge / total | 0.3995 $ / 0.0000 $ / 0.3995 $ |
| Response cache | not used: every call was paid |

## By document

| Document | Language | Delivered | Attempts | First-attempt rejections | Valid citations | Coverage | Cost | Latency | Partial | Error |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-fr-revolution-francaise | fr | 10 / 10 | 12 | 2 | 100.0% | 80.0% | 0.0232 $ | 49.0 s | - | - |
| mini-en-plate-tectonics | en | 10 / 10 | 12 | 2 | 100.0% | 90.0% | 0.0208 $ | 42.1 s | - | - |
| mini-fr-photosynthese | fr | 8 / 8 | 11 | 3 | 100.0% | 100.0% | 0.0150 $ | 37.6 s | - | - |
| mini-en-vaccines | en | 8 / 8 | 10 | 2 | 100.0% | 87.5% | 0.0131 $ | 27.9 s | - | - |
| fiction-fr-archipel-kerstal | fr | 10 / 10 | 14 | 2 | 100.0% | 70.0% | 0.0199 $ | 53.9 s | - | - |
| fiction-en-halvren-tide-clock | en | 10 / 10 | 11 | 1 | 100.0% | 80.0% | 0.0183 $ | 39.3 s | - | - |
| long-fr-maspero-egyptologie | fr | 20 / 20 | 22 | 2 | 100.0% | 100.0% | 0.0435 $ | 43.5 s | - | - |
| long-fr-thiers-revolution | fr | 20 / 20 | 26 | 4 | 100.0% | 95.0% | 0.0525 $ | 90.2 s | - | - |
| long-en-ball-great-astronomers | en | 20 / 20 | 24 | 3 | 100.0% | 90.0% | 0.0455 $ | 55.8 s | - | - |
| hal-fr-magnetostatique | fr | 10 / 10 | 12 | 1 | 100.0% | 100.0% | 0.0284 $ | 73.5 s | - | - |
| hal-fr-pensee-economique | fr | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0159 $ | 39.2 s | - | - |
| mdn-fr-redirections | fr | 7 / 8 | 14 | 2 | 100.0% | 100.0% | 0.0278 $ | 111.2 s | deadline_exceeded | - |
| zenodo-en-metadata-guide | en | 8 / 8 | 11 | 3 | 100.0% | 100.0% | 0.0156 $ | 33.9 s | - | - |
| halshs-fr-sociologie-recherche | fr | 8 / 8 | 9 | 1 | 100.0% | 87.5% | 0.0139 $ | 51.2 s | - | - |
| anssi-fr-cybersecurite-startups | fr | 12 / 12 | 12 | 0 | 100.0% | 100.0% | 0.0220 $ | 30.9 s | - | - |
| dinum-fr-guide-ia-agents | fr | 12 / 12 | 14 | 2 | 100.0% | 100.0% | 0.0239 $ | 47.3 s | - | - |

## Rejections by reason

| Reason | Total | mini-fr-revolution-francaise | mini-en-plate-tectonics | mini-fr-photosynthese | mini-en-vaccines | fiction-fr-archipel-kerstal | fiction-en-halvren-tide-clock | long-fr-maspero-egyptologie | long-fr-thiers-revolution | long-en-ball-great-astronomers | hal-fr-magnetostatique | hal-fr-pensee-economique | mdn-fr-redirections | zenodo-en-metadata-guide | halshs-fr-sociologie-recherche | anssi-fr-cybersecurite-startups | dinum-fr-guide-ia-agents |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| difficulty_matches | 14 | 1 | 1 | 1 | 0 | 1 | 1 | 2 | 1 | 1 | 1 | 1 | 2 | 1 | 0 | 0 | 0 |
| distractors_plausible | 12 | 1 | 1 | 2 | 1 | 0 | 0 | 0 | 2 | 3 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| key_exact | 9 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| hard_one_passage | 8 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 3 | 1 | 1 | 0 | 1 |
| options_invalid | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| citation_not_found | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| key_invalid | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |

## First-attempt rejection by difficulty

| Difficulty | Initial slots | Rejected | Rate |
|---|---|---|---|
| easy | 52 | 5 | 9.6% |
| medium | 89 | 13 | 14.6% |
| hard | 41 | 13 | 31.7% |

## Rejections by reason and difficulty

| Reason | easy | medium | hard | Total |
|---|---|---|---|---|
| citation_not_found | 0 | 1 | 1 | 2 |
| difficulty_matches | 2 | 5 | 7 | 14 |
| distractors_plausible | 2 | 9 | 1 | 12 |
| hard_one_passage | 0 | 0 | 8 | 8 |
| key_exact | 3 | 4 | 2 | 9 |
| key_invalid | 1 | 0 | 0 | 1 |
| options_invalid | 0 | 3 | 0 | 3 |

## Anchoring of correct answers by difficulty

A question is anchored when at least half of the content words of its correct answer appear in one of its citations; fully anchored when all of them do. An easy question should be: it reuses a quoted sentence. A medium question paraphrases, and is less so (QUALITY_PHASE §2.3).

| Difficulty | Questions | Anchored | Fully anchored |
|---|---|---|---|
| easy | 52 | 49 (94.2%) | 37 (71.2%) |
| medium | 89 | 42 (47.2%) | 5 (5.6%) |
| hard | 40 | 7 (17.5%) | 2 (5.0%) |

## Level indicators (free)

A medium question is settled by one passage (its overlapping neighbour counts with it); a hard one combines at least two distinct ones. "Paraphrased": the stem and the correct answer copy at most 4 consecutive words from the citations, names and numbers aside (one of the four routes to a medium question). Passages are counted only for runs that record them (docs/research/DIFFICULTY_LEVELS.md).

| Difficulty | Questions | One passage | Two or more distinct passages | Paraphrased |
|---|---|---|---|---|
| easy | 52 | 48 (92.3%) | 4 (7.7%) | 13 (25.0%) |
| medium | 89 | 81 (91.0%) | 8 (9.0%) | 71 (79.8%) |
| hard | 40 | 0 (0.0%) | 40 (100.0%) | 26 (65.0%) |

## Position of the correct answer (single answer)

| Position | Questions | Share |
|---|---|---|
| A | 24 | 18.3% |
| B | 52 | 39.7% |
| C | 33 | 25.2% |
| D | 22 | 16.8% |

Correct answer is the longest: 52 / 131 (39.7%), ties included.

## Judge (calibrated: exact key, faithfulness)

Judge not run: off by default (DESIGN C-30), `--judge` turns it on.

## Cost by task (generation)

| Task | Cost |
|---|---|
| blind | 0.0147 $ |
| embeddings | 0.0045 $ |
| generation | 0.2710 $ |
| ocr | 0.0006 $ |
| verification | 0.1086 $ |

## Tokens by task

| Task | Input | Output | Calls | Cost |
|---|---|---|---|---|
| blind | 65480 | 28350 | 37 | 0.0147 $ |
| embeddings | 227059 | 0 | 407 | 0.0045 $ |
| generation | 1232761 | 418401 | 223 | 0.2710 $ |
| ocr | 1863 | 97 | 1 | 0.0006 $ |
| verification | 558525 | 233300 | 210 | 0.1086 $ |
