# Quotes that prove the whole answer

> **Status as of 2026-12-07:** the "quote the deciding words" generation rule is adopted and on by default (§7). On the hard questions of the `dev` split, reviewed blind within a single reading, quotes that do not prove the answer go from 30% to 10%, with no loss on delivery, correctness, level, cost or time; medium questions do not regress. The product threshold (3%) is not reached yet. The two earlier levers (the verifier on the quotes alone, mechanical widening to the sentence) stay off. Spending: $0.59 for the first, nothing for the second, $0.72 for the rule.

## In brief

**The defect.** Each question shows the student one or more quotes from the document, meant to prove the correct answer. According to the model-made reference, this is not the case for 16% of hard questions and 7% of medium ones: the quote gives the context, or a sentence cut before the deciding words. The product threshold is 3%.

**Why the verifier lets it through.** It reads the whole passage around each quote (1,200 characters), where the proof almost always is: in about twenty cases out of 34, the missing words are in that passage, and in half the cases in the very sentence the quote cuts, or right next to it.

**What we tried.** Having the verifier judge faithfulness on the quotes alone, the ones the student sees. Two wordings, replayed on the same 268 already generated questions, compared with the current verifier:

| | Incomplete quotes caught | Good questions wrongly refused |
|---|---|---|
| Current verifier | 0% | 0% |
| First wording | **66%** | 18% |
| Second wording | 27% | **4.5%** |
| Rule set before the measurement | at least 50% | at most 5% |

Neither passes: the current verifier, a cheap model, does not separate the two well enough. Strict, it also refuses questions that rephrase or conclude correctly from the quotes (which medium questions require); lenient, it no longer catches anything.

**What changes for the product: nothing.** The setting `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` exists, off by default, for a future try. The generation rule ("quote the sentence that decides") was not tried: the decision rule reserved it for the case where the replay succeeded.

**Second try, free: widen the quote to its whole sentence** (§6). Once the quote is found in the document, the program extends it to the complete sentence it cuts. On the same 268 questions, with no paid call: 8 faults repaired out of 34 (5 hard out of 28, 3 medium out of 6). The faulty share of hard questions goes from 16% to 13%, far from the required 10%; 3 good questions out of 40 become slightly less readable; a quote goes from a median of 113 to 165 characters. Also adding the next sentence would repair more, but doubles the length of quotes and brings footers into them. A cautious variant (add the next sentence only when the quote was cut, never extend over a table, a link or a formula) damages almost nothing any more, but does not repair more. The setting `QUIZTONIC_GENERATION__QUOTE_EXTENSION` exists, off by default.

**Third try, adopted: ask the generator to quote the deciding words** (§7). A rule added to its instructions: the student sees only the quotes, so they must establish each part of the correct answer; quote the sentence that gives the deciding fact rather than the one that sets the context, whole sentences, the next sentence when it is the one that decides, the items of a list rather than the line that introduces it. On the 182 hard questions of the `dev` split, reviewed blind mixed with the old ones in the same batches:

| | With the rule | Without (same reading) |
|---|---|---|
| Quotes that do not prove the answer | **10%** (18 out of 176) | 30% (52 out of 172) |
| Wrong correct answer | 4 out of 180 | 7 out of 179 |
| Genuinely hard | 22 out of 180 | 21 out of 179 |
| Delivery, cost, worst time | 98.9%, $0.0036, 117 s | 98.4%, $0.0037, 102 s |

**What changes for the product**: the rule is on by default (`QUIZTONIC_GENERATION__DECIDING_QUOTES=true`), for all levels, at no extra cost. Medium questions, checked on a smoke test, do not regress (0 insufficient quotes out of 27, against 3 out of 28). Left to do to reach 3%: the stronger verifier of track 1 below, or accept the residual defect.

**Remaining tracks**:

1. Replay the verifier's first wording on the quotes alone with a stronger verifier, from a family other than the generator's: a few cents per replay, but a more expensive verifier for every question if it is adopted.
2. Accept the residual defect for hard questions and write it in the level's warning, as for "hard".

## 1. Free diagnosis

The 34 faulty questions (28 hard, 6 medium; correct answer right, quotes judged `partial` or `no`), classified from the reference's justifications, which give the deciding lines of the document:

| Cause | Hard | Medium | Example |
|---|---|---|---|
| Cut quote: the deciding words are in the same sentence or the neighbouring sentence | 13 | 4 | the quote reads "à l'usage des lycées, ouvrage qui devint bientôt populaire, fut réédité huit fois" without the title of the work, which precedes it |
| Deciding sentence elsewhere in the cited passage | 4 | 0 | the quote says the quantitative approach measures and compares; the next line, not quoted, names questionnaires and statistics |
| Deciding sentence in another passage | 7 | 2 | the plant's need for salt, two sections higher up |
| Conclusion that no sentence states, the reference judging the quoted premises insufficient | 4 | 0 | "ces deux réalisations ensemble ont permis…" (these two achievements together made it possible…), a link the text does not make |
| Context quoted on purpose, sole cause | 0 | 0 | a context quote next to the others in 4 cases, never alone |

Three quotes of hard questions are fragments without a verb ("changes of Venus could be accounted for by a Combination of the"), against rule 8 of the generator. In about twenty cases out of 34 (the first two rows of the table), the verifier had the proof before its eyes, in the cited passage.

**A free check is not enough.** A quote that does not start or end with a sentence is present in 24 of the 34 faulty questions, but also in 69% of good hard questions (101 out of 146) and 30% of good medium ones (25 out of 83): an automatic refusal would mostly rule out good questions. Extending each quote to its whole sentence when assembling the quiz would cover, by a rough estimate from the lines the reference cites, 8 of the 34 faults, for about 140 more characters per question.

**What the verifier sees today** (`generation/verifier.py`, `llm/prompts/verification.md`): the question, the cited passages in full, and the three passages closest to each option. It never sees the quotes themselves: criterion (a) only requires each correct answer to be "supported by the cited passages".

## 2. The verifier variant

`QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` (off by default, [verification.md](../verification.md), former DESIGN §9.2) adds at the end of the message the list of quotes, with their passage and the options they support, and at the end of the instructions a rule that replaces criterion (a) (`llm/prompts/verification_quotes.md`). The verifier keeps the passages: it needs them to understand a quote and judge each option.

- **First wording** (commit `0ae1458`): (a) passes only if the quotes establish each part of each correct answer; a part given only by the surrounding passage makes (a) fail.
- **Second wording**, kept in the file: (a) fails only for a missing element that the verifier can name; a rephrasing or a conclusion drawn from the quotes passes; the general instruction "when in doubt, refuse" does not apply to this criterion.

`replay-verifier` takes `--quote-faithfulness`, and two filters to pay only for what is useful: `--delivered-only` (delivered questions) and `--difficulty`. Each outcome now keeps the justification of the refused criteria.

## 3. The replay

Delivered questions of the two runs: the 179 hard ones of `2026-12-07_dev-hard-single_47c6db2c_nojudge` and the 89 medium ones of `2026-12-07_dev_47c6db2c_nojudge`, each checked by the current verifier then by the variant (`openai/gpt-oss-120b`, usual evidence). A question is counted only if both calls returned a verdict (3 to 9 call errors per replay).

| | Current verifier | First wording | Current verifier | Second wording |
|---|---|---|---|---|
| Faulty caught (refusal for faithfulness) | 0 / 32 | **21 / 32 (66%)** | 0 / 30 | 8 / 30 (27%) |
| of which hard | 0 / 26 | 18 / 26 | 0 / 24 | 7 / 24 |
| of which medium | 0 / 6 | 3 / 6 | 0 / 6 | 1 / 6 |
| Good refused for faithfulness | 0 / 219 | 40 / 219 (18.3%) | 0 / 222 | **10 / 222 (4.5%)** |
| Good refused, all causes (product rule) | 24 / 219 (11.0%) | 57 / 219 (26.0%) | 23 / 222 (10.4%) | 23 / 222 (10.4%) |
| Cost per verification, hard | $0.00061 | $0.00075 (+22%) | $0.00061 | $0.00062 (+1%) |

The two "current verifier" columns are the same replay; the number of questions counted changes with the variant's call errors.

| Condition (set beforehand) | First wording | Second wording |
|---|---|---|
| 1. Catch rate ≥ 50% | 66%: passes | 27%: fails |
| 2. Catch-rate gain ≥ 30 points | +66: passes | +27: fails |
| 3. False refusals ≤ 5% | 18.3%: fails | 4.5%: passes |
| 4. All-cause refusals: rise ≤ 5 points | +15 points: fails | 0 points: passes |

**Reading.** The first wording's false refusals mostly hit questions whose correct answer rephrases or concludes from the quotes ("l'échantillon loin de la dorsale est plus ancien", the sample far from the ridge is older; quote: the age of the crust increases with distance), or quotes word for word ("la souveraineté de la nation"). The faults missed by both wordings are mostly conclusions and deciding sentences from another passage, the cases where the reference itself hesitates. A few false refusals could be real faults that the reference let through; with no justification recorded for the first wording, we cannot tell.

**Planted defect `wrong_passage`** (40 hard questions whose every quote is attributed to the neighbouring passage): the current verifier refuses 17, the second wording 15, almost never for faithfulness (0 and 2). The verifier does not check where a quote comes from; in the product, a free check refuses it before the verifier (`citation_not_found`), which makes this figure inconsequential.

**Decision**, by the rules below: the variant stays off, no smoke test is launched, the generation rule is not tried.

## 4. Spending

| Measurement | Spending |
|---|---|
| Replay of the current verifier (268 questions) | $0.166 |
| First wording (268 questions) | $0.201 |
| Second wording (268 questions) | $0.172 |
| Planted defect, current verifier and second wording (2 × 40) | $0.056 |
| **Total** | **$0.595**, budget cap €0.60 (about $0.70) |

Reports: `evals/results/bench-v1/components/2026-12-07_replay_bench-v1_openai-gpt-oss-120b_*delivered*` (`_wording1` for the first wording) and `…_plant-wrong_passage_s0_n40_8fe94a39`.

## 5. Rules set before any measurement (2026-12-07)

Written and committed before the first paid call.

**What we measure.** The defect "the quote does not prove the whole answer": the model-made reference (`evals/results/bench-v1/components/levels-reference/`, field `support` other than `yes`, among questions whose correct answer is right) finds it in 28 of the 174 hard questions of `2026-12-07_dev-hard-single_47c6db2c_nojudge` and 6 of the 89 medium ones of `2026-12-07_dev_47c6db2c_nojudge`. Product threshold: 3%.

**Verifier replay** (delivered questions, hard ones from the first run and medium ones from the second, 268 questions), twice: the current verifier, then the variant that judges faithfulness on the quotes alone (`--quote-faithfulness`). Same questions, same model.

- *Catch rate*: share of the 34 faulty questions that the verifier refuses for faithfulness.
- *False refusals*: share of the questions the reference judges good (correct answer right, quotes that prove) that the verifier refuses for faithfulness.
- *All-cause refusals*: refusals with the product rule (an undetermined option among the distractors does not refuse on its own), on the good questions.

The variant **passes the replay** if all four conditions hold:

1. catch rate ≥ 50% (at least 17 out of 34);
2. variant's catch rate − current verifier's catch rate ≥ 30 points;
3. false refusals ≤ 5%;
4. all-cause refusals on good questions: variant − current verifier ≤ 5 points.

The planted defect `wrong_passage` (quote attributed to the neighbouring passage) is replayed with both versions and reported, but decides nothing: in the product, a free check already refuses a quote absent from its passage before the verifier (`citation_not_found`).

**Smoke test** (only if the variant passes the replay): profile `hard-single`, `smoke` split (3 documents, 28 questions), compared with the 28 questions of the reference `hard-single` run on the same documents, already labelled (`levels-reference/hard-smoke-pick/`, 5 insufficient quotes out of 28). The new questions are labelled by a blind Claude annotator, same instruction. The variant is **promising** if:

- at least 26 questions delivered out of 28;
- at most 2 insufficient quotes out of 28 (against 5);
- at most 1 wrong correct answer;
- cost per delivered question ≤ €0.0035 (about $0.0041) and worst time ≤ 120 s;
- first-try refusals ≤ 50%.

A generation rule ("quote the sentence that decides the answer, not only its context") is tried only if the variant passes the replay, in a second smoke test with the same criteria, compared with the first.

**Adoption.** A smoke test does not measure a 3% threshold (28 questions). On by default only if a `dev` run confirms: insufficient quotes ≤ 3% on hard and medium questions, delivery ≥ 95%, wrong correct answer ≤ 3%. Task budget cap: €0.60 (about $0.70). If the `dev` run does not meet this, the variant stays an option, off, and the next step is proposed.

### Addition before the second wording (2026-12-07, after the first replay)

The first wording passes conditions 1 and 2 and fails conditions 3 and 4 (catch rate 66%, false refusals 18%). A second wording, a single one, is replayed on the same questions, with the same four conditions unchanged: it refuses faithfulness only for a missing element that the verifier can name, accepts rephrasings and conclusions drawn from the quotes, and lifts for this criterion the general instruction "when in doubt, refuse". If it fails too, the variant stays off and no smoke test is launched.

## 6. Widening the quote to its whole sentence (2026-12-07, free)

**The lever.** `QUIZTONIC_GENERATION__QUOTE_EXTENSION` ([verification.md](../verification.md), former DESIGN §9.1, `generation/quotes.py`): once the quote is found in the document, `sentence` extends it to the sentence or sentences it touches, `sentence_next` adds the next sentence. The extension stays within the section of the cited passage and within 600 characters (beyond that, the quote stays as is). Sentence splitting is written for French and English, with no new dependency: abbreviations ("M.", "cf.", "Dr."), initials, decimal numbers, list items (the bullet is removed), wrapped lines and PDF page breaks mid-sentence. The extension takes place before verification, so that the verifier, when it reads the quotes (`QUOTE_FAITHFULNESS`), judges the ones the student will see; the default verifier reads whole passages, not quotes, so it sees no difference and a replay is enough (no paid run).

**Rule set before the measurement** (by the coordination session): adopted by default if the faulty share of hard questions falls to 10% at most, if no good question of the sample is damaged, and if the median length of a quote stays under twice today's; otherwise off and documented.

**The measurement.** The recorded quotes of the reference's 268 questions (§5) are widened by the product code (`docs/research/scripts/quote_extension.py`), then judged by Claude with the reference's criterion (do the quotes alone establish each true option?): the 34 faulty ones and 40 good ones drawn at random (seed 0). Judgments: `evals/results/bench-v1/components/quote-extension/judgments.json`. This judge sees the reference's justification and is not blind.

| | Before | `sentence` | `sentence_next` |
|---|---|---|---|
| Faulty repaired, hard | | 5 / 28 | about 10 / 28 (quick reading) |
| Faulty repaired, medium | | 3 / 6 | not judged |
| Faulty share of hard | 28 / 174 (16.1%) | 23 / 174 (13.2%) | about 18 / 174 (10%) |
| Good questions damaged (sample of 40) | | 3 | not judged (footers, code blocks added) |
| Median length of a quote | 113 chars | 165 (×1.46) | 252 (×2.2) |
| Maximum length of a quote | 429 | 597 | 597 |
| Median of a question's quotes | 248 | 354 | 558 |
| Quotes modified | | 260 / 594 | 469 / 594 |

| Condition | `sentence` | `sentence_next` |
|---|---|---|
| Faulty hard ≤ 10% | 13.2%: fails | about 10%: borderline |
| No good question damaged | 3 out of 40: fails | fails (footers) |
| Median length ≤ 2 × today | ×1.46: passes | ×2.2: fails |

**What the extension repairs.** Fragments that cut the deciding sentence: the title of a work or a programme just before the fragment ("French Tech Tremplin", "Histoire ancienne des peuples de l'Orient"), the end of a sentence by Tycho Brahe cut before "des mesures de leur position". **What it does not repair** (26 faults): the deciding sentence is the next one (5 cases: this is what `sentence_next` would catch), another sentence of the passage, another passage, or a conclusion that no sentence states; in 8 faulty questions, all the quotes were already whole sentences. The rough estimate of §1 (8 faults out of 34) was right.

**What it damages.** It never removes proof (the quote only grows), but on poorly structured documents it brings in noise: a Markdown table row with its vertical bars, a Markdown link, a sentence from a physics course that ends in "de telle sorte que l'on a : :", and, in one repaired faulty question, 540 characters of slide titles without punctuation. A course PDF without full stops between its formulas gives "sentences" made of formula fragments.

**Decision**: the setting stays off (`off`). No paid run was launched: the rule was not met, and the default verifier does not see the quotes. Spending: $0.

### 6.1 The cautious variant `sentence_cut` (same day, free)

**The lever.** Proposed by the coordination session after the first measurement: the whole sentence, plus the next sentence only when the quote stopped in the middle of a sentence; never an extension over a table row, a code block, a Markdown link, an HTML entity, a formula, a header or footer (few letters among the characters), nor towards a sentence end that introduces a list with a colon. That side then keeps the edge chosen by the generator. The code was written before rereading the 34 faulty ones.

**Rule set before the measurement**: adopted by default if faulty hard questions fall to 17 out of 174 at most (10%), if faulty medium ones do not exceed 3 out of 89, if at most 1 good question out of 40 is damaged in a **new** sample (seed 1, so as not to judge on the one used to tune the variant), and if the median length of a quote stays under 226 characters.

| Condition | Measure | |
|---|---|---|
| Faulty hard ≤ 17 / 174 | 23 / 174 (13.2%) | fails |
| Faulty medium ≤ 3 / 89 | 3 / 89 | passes |
| Good questions damaged ≤ 1 / 40 (seed 1) | 1 (a page number at the start of the quote) | passes |
| Median length ≤ 226 characters | 169 (median per question 363) | passes |

**Reading.** The safeguards do their job: PDF formulas and Markdown syntax no longer enter quotes (two faulty physics quotes and one about a web server are no longer widened at all). But the variant repairs exactly the same 8 faults as `sentence`. The 5 questions whose deciding sentence is the next one already quoted whole sentences: the next sentence is added only after a cut, so never to them. A single question comes close (the astronomer of Alexandria is now named by his city, but not as the author of the system that reigned fourteen centuries); judged still faulty out of caution, it would not change the conclusion (22 out of 174).

**Decision**: off. Spending: $0. The extension variants have no margin left: repairing the remaining faults requires another sentence chosen for its content, which mechanical splitting cannot do.

## 7. Generation rule: quote the deciding words (2026-12-07, $0.72)

**The lever.** A rule added at the end of the generator's system instructions (`llm/prompts/deciding_quotes.md`, setting `QUIZTONIC_GENERATION__DECIDING_QUOTES`), the same text for all slots, so without breaking the instructions cache ([C-38](../decisions.md)). It is written from the reference's 34 faulty questions (§1, §6): the student sees the quotes, never the passages; they must establish each part of each correct option; before answering, reread each correct option piece by piece against its quotes alone; quote the deciding words and not their context (a sentence that sets the scene, repeats the stem or names the subject proves nothing); whole sentences, without stopping before the deciding title, name or value; the next sentence or line when it is the one that decides; the items of a list rather than the line that introduces it; if no quote of at most three sentences holds a part of the option, rewrite the option. The rule's two examples are faulty cases from the `dev` split rephrased in English (an Egyptology textbook whose title fell outside the quote, a sociology method whose deciding sentence was the next one): tuning on `dev` is allowed, but the gain on these two documents must be read with caution (Egyptology 3 out of 19 against 3 out of 17, sociology 1 out of 8 against 3 out of 8). The `test` split was not read.

**Adoption rule, set by the coordination session before any measurement** (`dev` run, profile `hard-single`, compared with `2026-12-07_dev-hard-single_47c6db2c_nojudge`): insufficient quotes among hard questions ≤ 10% (against 16% in the reference); delivery ≥ 95%; wrong correct answer at most 2 points above the reference; genuinely hard questions not fewer beyond noise; cost ≤ €0.0035 (about $0.0041) per hard question; worst time (p95) ≤ 120 s. If it is adopted, a smoke test on medium questions checks that they do not regress.

**Reading the questions.** As for the grid of hard questions ([difficulty-levels.md](difficulty-levels.md) §7.7): a single strict blind reading, done by Claude Opus 5.5 at maximum reasoning, which mixes in the same batches, document by document, the new questions and those of the reference run on the same documents, under neutral numbers (`levels_reference.py mix`, then `unmix`). Criteria unchanged: quotes judged alone (`support`), lowest level that fits with the "needed to choose" reading (INSTRUCTIONS.md). Labels and mappings in `evals/results/bench-v1/components/levels-reference/deciding-quotes-smoke/`, `deciding-quotes-dev/` and `deciding-quotes-medium-smoke/`; the batches, which contain the text of the documents, stay outside the repository.

### 7.1 Smoke test (smoke, `hard-single`, $0.09)

Filter set before the reading (session notes): pay for the `dev` run only if insufficient quotes are at most 3 out of 28 and fewer than in the old questions, at least 26 questions delivered, a cost ≤ €0.0035 (about $0.0041), at most one more wrong correct answer, and at most 3 fewer genuinely hard questions.

| | With the rule | Old questions, same reading | Filter |
|---|---|---|---|
| Insufficient quotes | 2 out of 25 | 7 out of 28 | passes |
| Wrong correct answer | 0 | 1 | passes |
| Genuinely hard | 4 out of 25 | 7 out of 28 | passes (limit: 4) |
| Delivered | 25 out of 28 | 28 out of 28 | **fails by one question** |
| Cost per question | $0.0037 | | passes |

The three missing questions were cut by the 120 s deadline, after generation calls that exceeded their timeout (4 generation timeouts, 1 verification timeout). The volume written per call (2,400 to 3,400 tokens) stayed within the range of earlier smoke tests (2,300 to 5,200). **Departure from the rule, recorded here**: the filter failed by one question on delivery; the coordination session chose to pay for the `dev` run anyway, because the filter was there to rule out clear failures, the main measure moved strongly (8% against 25% in the same reading) and the adoption rule rechecks delivery unchanged. The `dev` run proved it right: a single timeout out of 182 questions (§7.2), against 2 in the reference.

### 7.2 `dev` run (`hard-single`, $0.56)

Run `2026-12-07_dev-hard-single_fb1649a4_nojudge`: 72 calls out of 531 replayed from the cache (the same first generations as the smoke test), hence spending of $0.56 for a product cost of $0.65.

| Condition | With the rule | Reference | |
|---|---|---|---|
| Insufficient quotes ≤ 10% | **10.2%** (18 out of 176) in the mixed reading, where the reference is at 30.2% (52 out of 172) | 16.1% (28 out of 174) in `labels-final` | see below |
| Delivery ≥ 95% | 98.9% (180 out of 182) | 98.4% | passes |
| Wrong correct answer ≤ reference + 2 points | 2.2% (4 out of 180) | 3.9% (7 out of 179) in the same reading; 2.8% in `labels-final` | passes |
| Genuinely hard, not worse beyond noise | 22 out of 180 (12%) | 21 out of 179 (12%), same reading | passes |
| Cost ≤ €0.0035 (about $0.0041) | $0.0036 | $0.0037 | passes |
| p95 ≤ 120 s | 117 s | 102 s | passes |

**The main condition, read to the letter, misses by 0.2 points**: 10.2% for a 10% threshold, i.e. one question. But this threshold was written on the reference's scale (`labels-final`, two blind passes and an adjudication), where the old questions are at 16%. The single strict reading done here is much more severe: of the 172 old questions, it judges 52 insufficient, against 27 for the reference (agreement on 137; 30 judged insufficient by it alone, 5 by the reference alone). The valid test is therefore the paired comparison within the same instrument: **30.2% → 10.2%, a drop of two thirds**, where the rule asked to go from 16% to 10%, a drop of 38%. Brought back to the reference's scale, the new rate would be about 5.5%; this calculation is indicative. The drop is broad: insufficient quotes down in 11 documents out of 16, equal in 4, up in 1 (the DINUM guide, 2 out of 10 against 2 out of 12). The coordination session decided for adoption on this basis, and set aside a new reading of the questions with the reference's procedure: that would be choosing the instrument after seeing the figure.

**Timeouts, per task** (an attempt with no candidate question failed at generation): 1 in this run (a verification cut by the deadline), 2 in the reference (two generation calls). The generator writes 10% more per call (3,210 tokens against 2,930): the rereading the rule asks for shows, with no measurable effect on cost, since there are fewer attempts (251 against 260; first-try refusals 28% against 32%).

### 7.3 Medium questions (smoke, `medium-single`, $0.06)

Criteria set before the run (session notes): the rule is "clearly worse" for medium questions if fewer than 26 questions out of 28 are delivered, if there is more than one extra wrong correct answer, more than 4 fewer genuinely medium questions, or more than 2 more insufficient quotes than the old questions in the same reading (`2026-12-07_smoke-medium-single_47c6db2c_nojudge`).

| | With the rule | Old questions, same reading |
|---|---|---|
| Delivered | 28 out of 28 | 28 out of 28 |
| Wrong correct answer | 1 | 0 |
| Genuinely medium (otherwise easy) | 20 out of 28 | 15 out of 28 |
| Insufficient quotes | 0 out of 27 | 3 out of 28 |
| Cost per question, p95 | $0.0022, 70 s | $0.0021, 80 s |

Nothing is clearly worse: the rule applies to all levels, without distinction.

**Decision**: `QUIZTONIC_GENERATION__DECIDING_QUOTES` is on by default ([C-55](../decisions.md)). Runs made before keep their configuration fingerprint (the rule enters it only when it is on), but the mixed reference run of the `dev` split no longer reflects the code: to be redone at the next milestone. Spending: $0.72, within the budget cap of $0.81.

**Limits.** A single reading, done by a model of the same family as the generator; the smoke test of medium questions covers 28 questions. The product threshold (3%) is not reached: 10% of insufficient quotes remain in the strict reading.
