# Reference of the medium and hard levels (2026-12-07)

> **Status as of 2026-12-07:** current for medium questions (`medium/`, `medium-smoke/`, `medium-mixed/`) and hard questions (`hard/`, `hard-smoke/`, `hard-smoke-pick/`, `hard-grid-smoke/`), detail in [difficulty-levels.md](../../../../../docs/research/difficulty-levels.md) (§6 and §7, §7.7 for the grid); and for the deciding-quotes rule (`deciding-quotes-smoke/`, `deciding-quotes-dev/`, `deciding-quotes-medium-smoke/`), detail in [citation-support.md](../../../../../docs/research/citation-support.md) §7. It is made by models; no label was checked by a person.

**What it is.** The delivered questions of a run were labelled from the document alone, following the instruction [INSTRUCTIONS.md](INSTRUCTIONS.md): each option true, false or undeterminable, the strength of the citations, and **the level the question really requires** (easy, medium, hard). The annotator picks the lowest level whose definition fully fits, and the lowest when in doubt.

**What it says** (detail in §6.4, §7.3 and §8 of difficulty-levels.md):

| Folder | Run | Questions | Wrong correct answer | Citation that does not prove | Target level confirmed |
|---|---|---|---|---|---|
| `medium/` | `2026-12-07_dev-medium-single_44748ea0_nojudge` (first instruction) | 182 | 2 (1.1 %) | 7 (3.9 %) | medium: 59 (32 %) |
| `medium-smoke/` | `2026-12-07_smoke-medium-single_47c6db2c_nojudge` (tightened generator instruction) | 28 | 0 | 0 | medium: 16 (57 %) |
| `medium-mixed/` | the 89 medium questions of `2026-12-07_dev_47c6db2c_nojudge` (mixed run) | 89 | 0 | 6 (6.7 %) | medium: 49 (55 %) |
| `hard/` | `2026-12-07_dev-hard-single_47c6db2c_nojudge` | 179 | 5 (2.8 %) | 28 (16 %) | hard: 14 (8 %) |
| `hard-smoke/` | `2026-12-07_smoke-hard-single_cd2a34ce_nojudge` (crossed instruction, withdrawn) | 28 | 2 | 3 | hard: 5 (18 %) |
| `hard-smoke-pick/` | `2026-12-07_smoke-hard-single_67c733bb_nojudge` ("necessary to choose" in the definition, withdrawn), mixed with the 28 questions of `hard/` on the same documents; a single strict reading, `labels-strict.json`, and `mapping.json` for the source of each neutral number | 28 + 28 | 0 and 1 | 1 and 5 | hard: 6 (21 %) against 5 (18 %) |
| `hard-grid-smoke/` | `2026-12-07_smoke-hard-single_a1e3387f_nojudge` (hard-question grid, setting off), mixed with the 28 questions of `hard/` on the same documents; a single strict reading, `labels-strict.json`, and `mapping.json` (§7.7) | 28 + 28 | 0 and 0 | 4 and 5 | hard: 6 (21 %) against 9 (32 %) |
| `deciding-quotes-smoke/` | `2026-12-07_smoke-hard-single_fb1649a4_nojudge` (deciding quotes), mixed with the 28 questions of `hard/` on the same documents; a single strict reading, `labels-strict.json`, and `mapping.json` (citation-support.md §7.1) | 25 + 28 | 0 and 1 | 2 and 7 | hard: 4 (16 %) against 7 (25 %) |
| `deciding-quotes-dev/` | `2026-12-07_dev-hard-single_fb1649a4_nojudge` (deciding quotes), mixed with the 179 questions of `hard/`; a single strict reading, one batch per document (citation-support.md §7.2) | 180 + 179 | 4 and 7 | 18 and 52 | hard: 22 (12 %) against 21 (12 %) |
| `deciding-quotes-medium-smoke/` | `2026-12-07_smoke-medium-single_fb1649a4_nojudge` (deciding quotes), mixed with the 28 questions of `medium-smoke/` (citation-support.md §7.3) | 28 + 28 | 1 and 0 | 0 and 3 | medium: 20 (71 %) against 15 (54 %) |

Files in each folder:

| File | Content |
|---|---|
| `items.jsonl` | The delivered questions, with the intended correct answer: for the computation, never shown to the annotators |
| `labels-claude-high-pass1.json`, `labels-claude-high-pass2.json` | Two blind passes by Claude Opus 5.5, extended reasoning, on batches split differently (for `medium/`: 6 batches then 5); justification per question with line numbers |
| `labels-arbitration.json` | The questions whose verdict or level differs between the two passes, settled by Claude with maximum reasoning, which sees both opinions as A and B in a random order (`order` field) |
| `labels-strict-check.json` | `hard/` and `hard-smoke/` only: the questions both passes classify as hard, reread one by one by the same arbiter, with maximum reasoning, with the explicit reading "necessary to **choose** the correct answer" (§7.3 of difficulty-levels.md); the two series were mixed document by document in the same batches |
| `labels-final.json` | The reference (`levels_reference.py final`): options and citations per the verifier guide's rule (§10), level common to both passes (confidence `high`) or the arbitration's (`low`); for hard questions, the strict reread's level replaces that of the two passes (`level_source: strict-check`, the old one kept in `level_before_strict_check`) |

**How to redo it**, for free, with [`docs/research/scripts/levels_reference.py`](../../../../../docs/research/scripts/levels_reference.py): `items` (with a level as last argument, only the questions of that level, for a mixed run), `batches` (blind batches, outside the repository, never committed: they contain the documents' text), `disputes`, `strict` (strict reread batches), `mix` and `unmix` (a blind strict reading that mixes a trial with the old questions of the same documents), `final` (with, as optional fourth file, the strict reread), `score`.

**Access checks.** Each annotator received only the instruction and its batch (or the arbitration batch), with a ban on opening any other file, and wrote only its label file.

**Biases to keep in mind:**

- **Anthropic family.** Claude annotates questions written by a Claude model (Haiku), and the arbiter is also a Claude. There is no second opinion from another family for these folders: the budget went to the runs, and the second pass is a second blind reading by Claude.
- **An annotator strict by construction.** "The lowest level that fits, the lowest when in doubt" classifies as easy a question whose correct answer shares a distinctive word with the sentence that gives it, even dressed up as a case. The two passes agree on the level of 81 % of the questions of `medium/` (147 of 182); the arbitrations almost all came down on "easy".
- **Two readings of "hard".** The passes sometimes judged what it takes to prove the correct answer as written, sometimes what it takes to choose it among the options. The arbitration and the strict reread apply the second, which follows from "the lowest level that fits": the reference is therefore stricter than each pass alone on this point (agreement of the two passes on the level: 78 % for `hard/`).
- **Citation policy.** The arbiter read "the citations prove" a little more broadly than the two passes: a detail of the option that only names what the citation refers to does not count as missing. The reference keeps the passes' reading, except on arbitrated questions.
