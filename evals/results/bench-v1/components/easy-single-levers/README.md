# First lever on the wrong answers of easy questions (2026-12-04)

> **Status as of 2026-12-04:** current. Measurement of the first lever of the "wrong answers" workstream ([quality-phase.md](../../../../../docs/research/quality-phase.md), §4.6 and §5 point 2). Verdict: **no gain**, both settings stay off. The explanation by an echo of meaning, put forward below, was measured afterwards and holds only for a few questions ([`easy-single-echo/`](../easy-single-echo/README.md)). Correctness reference made by models; no label was checked by a person.

**What was tried.** Two settings, off by default (C-43), switched on together:

- `QUIZTONIC_GENERATION__EASY_DISTRACTORS=true`: the generator's instruction receives the section [`easy_distractors.md`](../../../../../src/quiztonic/llm/prompts/easy_distractors.md). For an easy question, the three wrong answers are taken from the document: values, names or terms of the same type as the correct answer, which it attaches to something else.
- `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK=true`: a free check, before the verifier, rejects a single-answer question whose correct answer exceeds every wrong answer by at least 10 characters and 10 %, and asks the generator to rebalance.

**Runs** (configuration `e8401df7`, `easy-single` profile, judge off, no trace):

- quick test `2026-12-04_smoke-easy-single_e8401df7_nojudge`: 28 questions out of 28, $0.039;
- training run `2026-12-04_dev-easy-single_e8401df7_nojudge`: 180 questions out of 182, $0.217.

## What it says

Paired per-document comparison with the two baseline runs `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` and `_r2` ([`compare.md`](compare.md), same profile, same text read). No metric is "inconclusive": no second run.

| Measure | Baseline (r1, r2) | With the lever | Reading |
|---|---|---|---|
| Questions delivered | 182 and 182 | 180 | stable |
| Coverage | 89.6 and 91.2 % | 86.3 % | stable (−4.1 points, −10.3 to +2.1) |
| First-attempt rejection, per document | 10.8 and 16.2 % | 16.2 % | stable |
| Cost per delivered question | $0.0011 and $0.0010 | $0.0014 | non-blocking regression, below the $0.0021 threshold |
| Worst time (p95 per document) | 48 and 44 s | 120 s | 90 s threshold missed |
| Guessable, all documents | 82 % | 76 % (132 of 173) | −4.8 points paired (−11.8 to +2.3): noise |
| Guessable, invented facts | 10 of 20, twice | 12 of 19 | no gain |
| Correct answer = longest option, ties included | 39 % (chance 36 %) | 35 % (chance 38 %) | within the noise |
| Clearly longer option that is the correct answer | 30 of 53 | 0 of 16 | removed by construction |
| Defects on 8 documents (90 questions) | 1 (run 1) | 1 | identical |

- **Guessability does not fall.** The wrong answers do come from the document, but where the wrong answers come from changes nothing. At first an echo of meaning with the stem was suspected: a « blanche » ("white") material calls up « cendre de lune » ("moon ash"). The measurement that followed ([`easy-single-echo/`](../easy-single-echo/README.md)) shows the main cause is different: invented documents follow the real world, and the correct answer is often the only realistic one there.
- **It is slower and more expensive.** The generator writes on average 1,050 tokens per attempt, against 450. Generation cost goes from $0.09 to $0.17 per run, and 13 attempts exceed the deadline, against 1 per run. The 120 s deadline per document is hit, and 2 questions are missing.
- **Correctness does not move.** The only defect found comes from the lever itself: to « Que rejette une plante le jour ? » ("What does a plant release during the day?"), the wrong answer « De l'eau » ("Water") is taken from what the document attaches to respiration, but it also says that leaves let water vapour out.

The guessability figures come from the answer test [`2026-12-04_answer_openai-gpt-oss-120b_8adff551`](../2026-12-04_answer_openai-gpt-oss-120b_8adff551.md) ($0.014, 7 failed calls out of 180). The option lengths, from `docs/research/scripts/quality_phase_stats.py` with the three runs as arguments.

## Correctness: the reviewed sample

8 documents out of 16, drawn at random by genre (seed 20261204): the 2 with invented facts, 2 short texts out of 4, 3 real documents, 1 long historical text. All their delivered questions, i.e. 90. Same protocol as the [run 1 reference](../easy-single-reference/README.md): Claude blind, Mistral as second opinion, arbitration of disagreements. Claude and Mistral give the same labels on 89 questions; the only disagreement is the defect above, which the arbiter confirms.

## Files

| File | Content |
|---|---|
| `items.jsonl` | The 90 questions of the sample, with the intended correct answer: for the computation, never shown to the annotators |
| `labels-claude-high.json` | Claude Opus 5.5, extended reasoning, blind, 3 batches of documents |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), one call per document, $0.05; a few "service overloaded" refusals (429) retried automatically |
| `labels-arbitration.json` | The disagreement, settled by Claude with maximum reasoning, which sees both opinions as A and B in a random order (`order` field) and the whole text |
| `labels-final.json` | The reference, built by `evals.bench.annotate.reference_labels`: 89 questions at high confidence, 1 low (arbitration) |
| `compare.md` | Copy of the `quiztonic quality compare` report |

**How to redo it**, for free, with [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py): `items <run> <output> esl` extracts the run's questions, `batches` prepares the blind batches (outside the repository), `final` builds the reference.

**Access checks.** According to their logs, the Claude annotators and arbiter read only their instruction and their batch (or their arbitration file), and wrote only their label file.

## Limits

- **A single run with the lever.** The comparison did not call for a second run, and the verdict does not rest on a small gap: guessability goes the wrong way on invented facts, and the worst time clearly exceeds the threshold.
- **The two settings are measured together.** The length check alone was not measured: its own cost would be about 6 % more attempts (11 rejections out of 182), without the instruction's extra cost.
- **Correctness sample:** 90 questions, half the run. It shows that correctness does not clearly decline, not that it is identical.
- **Anthropic family:** Claude annotates questions written by Haiku, and the arbiter is also a Claude; Mistral serves as a counterweight.
