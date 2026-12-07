# The two indicators of the definition of "easy" (2026-12-04)

> **Status as of 2026-12-04:** current. Measurement for §4.8 of [quality-phase.md](../../../../../docs/research/quality-phase.md). Anchoring separates the difficulty levels and goes into every run's report. Answering with the cited sentence alone does not separate them: it remains an on-demand measurement of citations. Neither spots the reference's defects. The definition remains a proposal, for the maintainer to validate.

**The question.** The proposed definition of "easy" (quality-phase §2.3) ends with a test: a reader given only the cited sentence finds the correct answer, and the words of the correct answer appear in that sentence. Both halves were turned into automatic indicators, and measured on the questions already recorded:

- **anchoring**, free: the share of the correct answer's content words that appear in one of its citations. A question is **anchored** when that is at least half, **fully anchored** when it is all of them;
- **answering with the sentence alone**, a few cents: a small model (gpt-oss-120b) receives the stem, the shuffled options and only the question's citations, and must find the correct answer.

The runs measured are the three `easy-single` runs of the training split (`2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` and `_r2`, and the lever run `_e8401df7_nojudge`). The reference run in the mixed profile (`2026-12-04_dev_f6d0da0a_nojudge-3`) serves as contrast. The defects come from the three references made by models: the 182 questions of run 1, the 90-question sample of the lever, and the 220 questions of the verifier's reference, rejected ones included. In all, 16 defects, 6 of them on easy questions.

**The decision rule**, set before computing: for each indicator, say whether it

- **(a) separates easy from medium questions** in the mixed run: at least 15 points of gap, and a Fisher exact test under 5 %;
- **(b) spots the reference's defects:** among the questions it flags, at least twice as many defects as among the others, with the same test;
- **(c) deserves to go into the run report:** yes if it meets (a) or (b) and is free. For the sentence alone, it also needs a use that anchoring does not cover.

## What it says

| | Anchoring | Cited sentence alone |
|---|---|---|
| Easy questions of the `easy-single` runs | 91 %, 91 % and 93 % anchored | 99 % solved (539 of 542) |
| Mixed run: easy, medium, hard | 86 %, 68 %, 36 % | 92 %, 99 %, 97 % |
| (a) Separates easy from medium | **yes:** +18 points, p = 0.025 | **no:** −7 points |
| (b) Spots defects | **no:** none of the 6 easy defects is flagged | **not shown:** 1 defect out of 16, p = 0.06 |
| (c) In the run report | **yes**, free | **no:** stays in `answer-check`, on demand |
| Cost | $0 | $0.10 for 942 questions |

### Anchoring measures difficulty, not correctness

- **It ranks the levels in order.** In the mixed run, 86 % of easy questions are anchored, 68 % of medium and 36 % of hard. The gap widens when all words are required: 55 %, 15 % and 3 %. The verifier's reference, drawn from another run, gives the same order: 92 %, 71 % and 47 %.
- **It does not see defects.** The reference's 6 wrong easy questions are all anchored, 5 fully. A question with two correct answers, or one whose wrong answer cannot be ruled out, does reuse the words of its citation. Even the easy reference's two citations "that do not prove" contain the words of the correct answer. The defect lies in the meaning, not the words.
- **What the 17 non-anchored easy questions of run 1 point to**, read one by one by Claude (indicative reading):

| Cause | Questions | Example |
|---|---|---|
| **The answer is outside the citation:** the cited sentence states the fact, but names the answer with a pronoun or stops before it | 5 | « Qui a arrêté la députation… ? » ("Who stopped the deputation…?") cites « plus véhément que jamais, l'arrête », without Mirabeau's name |
| **The correct answer rephrases or infers:** the question is actually medium | 7 | "the principle of least privilege", which the cited sentence describes without naming it |
| **A computation artefact:** first names added, symbols, a correct answer that reuses the stem's words | 5 | "Pierre-Joseph Proudhon" when the citation says "Proudhon" |

The first two causes, 12 questions out of 17, are real departures from the definition. Anchoring therefore flags fairly well the questions that are not "easy" in the proposed sense. But it does not make it a check: rejecting these questions would discard about 9 % of easy questions, all correct according to the reference.

### The sentence alone checks the citation, not the level

- **Citations carry the answer.** Of the 108 easy questions the model does not guess without the document, 107 are solved with the citation alone. The result agrees with the reference: 2 insufficient citations out of 182.
- **But this holds at every level.** Medium (99 %) and hard (97 %) questions are also solved with their citations: it is a property of any good question, not a mark of easy ones. The 4 easy failures of the mixed run are questions with several correct answers, where all must be found.
- **It barely spots defects.** Of 491 annotated questions, it flags only 2, one of them a defect. An ambiguous question is solved with its citation, since the citation supports the proposed correct answer.
- **The 3 single-answer easy questions it flags** all have the answer outside the citation (« il se rendit en toute hâte… », « par le même encore », « le proclama commandant »); anchoring flagged them too.

## What this changes for the definition

The two halves of the test do not play the same role:

- "**the words of the correct answer appear in the cited sentence**" distinguishes the easy level. That is anchoring, now in every run's report (`quality run`, section "Anchoring of correct answers by difficulty");
- "**the cited sentence is enough to answer**" is true of any good question. It checks the citation, and stays available on demand (`quiztonic answer-check --condition cited_sentence`, about $0.0001 per question).

The definition's test can stay as it is. These measurements only show that its second criterion does not distinguish the easy level.

## Files

| File | Content |
|---|---|
| `anchoring.jsonl` | The anchoring of the 722 delivered questions of the four runs, one line per question (free) |
| `analyze-anchoring.txt` | The output of the anchoring analysis, against the levels and against the reference |
| `sentence/` | The sentence-alone test on the four runs (`answer-check --condition cited_sentence`), $0.073 |
| `sentence-verifier-reference.json` | The same test on the 220 questions of the verifier's reference, rejected ones included, $0.027 |
| `analyze-sentence.txt` | The output of the sentence-alone analysis |

**How to redo it:** `PYTHONPATH=. uv run python docs/research/scripts/easy_indicators.py anchoring|reference|sentence …`, free from these files; the script's docstring gives the arguments. The two paid tests are rerun with `answer-check --condition cited_sentence` and `easy_indicators.py sentence-items`.

## Limits

- **Few defects:** 16 in the three references, 6 of them on easy questions. "Does not spot defects" means it was not seen, not that the opposite was proven. But the 6 easy defects are all fully anchored: a word indicator cannot see them.
- **Anchoring counts words**, cut to their first five letters. It does not see a synonym and counts as missing words added without changing the meaning: 5 of the 17 non-anchored questions of run 1 are artefacts of this kind.
- **The sentence-alone model knows the world.** A question it guesses without a document is also solved with any citation. Hence the reading on only the questions it does not guess.
- **A single pass**, seed 0, and 4 failed calls out of 942, left aside.
- **The mixed run has only 51 easy questions**, and the anchoring gap with medium ones (+18 points) barely exceeds the threshold set (15 points). The order of the three levels, found again on another run, is more solid than the size of the gap.
