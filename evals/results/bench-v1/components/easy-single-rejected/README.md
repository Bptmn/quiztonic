# Easy questions rejected by the verifier (2026-12-04)

> **Status as of 2026-12-04:** current. Measurement of threshold #4 on our own easy questions ([quality-phase.md](../../../../../docs/research/quality-phase.md), §4.5 and §5 point 3). Reference made by models; no label was checked by a person.

**What it is.** The first 32 attempts that the verifier rejected in the two `easy-single` runs of the training split (`2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` and `_r2`), for one of its five criteria. Rejections by the automatic checks (duplicates, citations not found, etc.) never reached the verifier and are not included. Each question was labelled option by option from the document alone, with the same protocol as the [run 1 reference](../easy-single-reference/README.md): Claude blind, Mistral as second opinion, then an arbitration of disagreements.

## What it says

**26 of the 32 rejected questions are correct:** the correct answer is true, the other three are false. The other 6 have a real defect, and the verifier was right to reject them.

| Rejection reason | Questions | Correct (wrongly rejected) | Defects (rightly rejected) |
|---|---|---|---|
| The correct answer or its citation (exact key, unsupported answer) | 8 | 4 | 4 |
| Wrong answers too easy only | 21 | 19 | 2 |
| Difficulty or stem only | 3 | 3 | 0 |
| **Total** | **32** | **26** | **6** |

**Share of correct questions the verifier keeps**, on the first attempts it judged (322 accepted, 32 rejected; among the accepted, 1.6 % defects as in the run 1 reference). 95 % interval, questions of the same document counted as half:

| Reading | Correct questions kept | Interval |
|---|---|---|
| Key verdict only, as on Belebele (reading of threshold #4 as written) | **99 %** (4 wrong rejections out of 343) | 96 to 100 % |
| All rejection reasons | **92 %** (26 wrong rejections out of 343) | 87 to 96 % |
| All reasons, except the 7 wrong-answer rejections where Claude also sees a weak option | 94 % | 89 to 97 % |

- **On the correct answer, the verifier is rarely wrong:** it wrongly disputes 4 correct keys out of about 340, far from the 14 % Belebele suggested. Belebele rephrases; our easy questions reuse the document's words, and the verifier reads them easily.
- **Its wrong rejections come mostly from the "plausible wrong answers" criterion:** 19 correct questions. The reference does not judge plausibility; Claude, asked to flag weak wrong answers, sees at least one in 7 of these 19 questions. These rejections cost a new attempt, not a wrong question.
- **In passing:** 6 defects stopped at the first attempt, against about 5 that get past the verifier (3 out of 182 delivered in the run 1 reference). On these small numbers, the verifier stops about one natural defect in two.

## Files

| File | Content |
|---|---|
| `items.jsonl` | The 32 rejected questions, with the intended correct answer and the rejection reasons: for the computation, never shown to the annotators |
| `labels-claude-high.json` | Claude Opus 5.5, extended reasoning, blind, 5 batches of documents. In addition to the usual labels, the `implausible` field lists the wrong answers it judges weak (indicative, no second opinion) |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), one call per document, $0.08; a few "service overloaded" refusals (429) retried automatically |
| `labels-arbitration.json` | The 3 verdict disagreements, settled by Claude with maximum reasoning, which sees both opinions as A and B in a random order (`order` field); two arbiters, one per document file, each with the whole text |
| `labels-final.json` | The reference, built by `evals.bench.annotate.reference_labels`: 26 questions at high confidence, 3 medium, 3 low (arbitration) |

**How to redo it**, for free, with [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py): `rejected` extracts the questions of the two runs, `batches` prepares the blind batches (outside the repository), `final` builds the reference.

**Access checks.** According to their logs, the Claude annotators and arbiters read only their instruction and their batch (or their arbitration file), and wrote only their label file.

## Limits

- **Small sample:** 32 rejected questions. The "all reasons" interval overlaps the 90 % threshold.
- **Options in the generator's order:** a rejected attempt is never shuffled, and its correct answer is often the first option. The annotators did not know this, but the regularity could have influenced them.
- **Anthropic family:** Claude annotates questions written by Haiku, and the arbiter is also a Claude; Mistral serves as a counterweight.
- **Defects among the accepted are estimated:** the 1.6 % rate comes from the 182 delivered questions of run 1, not from the accepted first attempts of run 2.
