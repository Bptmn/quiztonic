# Reference of easy single-answer questions (2026-12-04)

> **Status as of 2026-12-04:** current. This is the reference of the `easy-single` starting measurement ([quality-phase.md](../../../../../docs/research/quality-phase.md), §4). It is made by models; no label was checked by a person.

**What it is.** The 182 questions delivered by the run `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` were labelled option by option, from the document alone, following the verifier's annotation guide ([GUIDE.md](../../../../datasets/bench-v1/components/verifier/GUIDE.md), §10). Each option is true, false or undeterminable, and the question gets a verdict: do the citations prove the answer?

**What it says:** 3 defects out of 182: one correct answer that the document does not establish, and 2 citations that do not prove the answer well enough. The detail is in §4.3 of the proposal.

| File | Content |
|---|---|
| `items.jsonl` | The 182 questions, with the intended correct answer: for the computation, never shown to the annotators |
| `labels-claude-high.json` | Claude Opus 5.5, extended reasoning, blind, 6 batches of documents; justification per question with line numbers |
| `labels-mistral-large.json` | Mistral Large (`quality annotate-llm`), one call per document; three documents retried after "service overloaded" refusals (429), cumulative cost $0.116 |
| `labels-arbitration.json` | The 4 verdict disagreements, settled by Claude with maximum reasoning, which sees both opinions as A and B in a random order (`order` field) |
| `labels-final.json` | The reference, built by `evals.bench.annotate.reference_labels`: 178 questions at high confidence (same labels), 4 at low confidence (arbitration) |

**How to redo it**, for free, with [`docs/research/scripts/easy_reference_items.py`](../../../../../docs/research/scripts/easy_reference_items.py):

- `items` extracts the delivered questions of a run;
- `batches` prepares the blind batches (document text, outside the repository, never committed);
- `final` builds the reference.

**Access checks.** The Claude annotators' logs show that they read only the instruction and their batch (or the arbitration file), and wrote only their label file.

**Biases to keep in mind:**

- **Anthropic family.** Claude annotates questions written by a Claude model (Haiku), and the arbiter is also a Claude. Mistral serves as a counterweight, but it sees almost no defect: the 3 defects come from Claude and the arbitration.
- **Partial arbitration.** The question on Thiers (`es-0090`) was arbitrated on verbatim excerpts of the document, because the whole text no longer fitted in the arbiter's context.
- **A single run.** With 182 questions, the upper bound of the defect rate is 4.2 %.
