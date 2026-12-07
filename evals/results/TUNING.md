# Log of the quality tuning (task 12b)

> **Status as of 2026-12-04:** historical — difficulty tuning at the MVP (2026-11-27), measured on the `mini` suite, retired since. What worked is in production (shared difficulty rubric, C-12 in [decisions.md](../../docs/decisions.md)); current measurements are in [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

`mini` suite (4 documents, 36 requested questions), models unchanged: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-6-luna`, judge `google/gemini-4-hydrogen`, embeddings `openai/text-embedding-3-small`. Intermediate iterations are measured without the judge (`--no-judge`); only the final measurements go through the judge. A single execution per configuration: at 36 questions, a gap of 2 to 3 questions is noise.

Columns: delivery = delivered / requested (overall); 1st-pass refusal = mean per document; reasons = number of failed criteria (one attempt can combine several); cost = generation for the whole suite (4 quizzes), judge excluded.

## Initial diagnosis (configuration `30d59308`)

Throwaway script on `plate-tectonics` and `photosynthese` (36 recorded verifications, $0.052):

- **Difficulty:** the 14 `difficulty_matches` failures all concern `hard` slots (1 verification accepted out of 15 for `hard`, against 60 to 67 % for `easy` and `medium`). 10 are generator errors ("hard" question whose correct answer reuses a single sentence), 4 are verifier severity (genuine synthesis across passages judged "elementary inference"). Common cause: the definition of "hard" is not operational.
- **Distractors:** 11 failures, 10 of them generator errors (absurd distractors, or ones the stem itself rules out) and 1 verifier severity (distractor refused because "contradicted by the document").
- **Exact key:** 6 failures, all `not_determinable` distractors (a statement the document does not settle: a term never defined, a later discovery). No disagreement on a correct answer, no missing context: the evidence (`k = 3`) was not changed.
- **Self-containment:** 2 generator failures ("the explanation", an experiment cited without its protocol).
- Outcome: 28 failures out of 33 come from the generator, 5 from the verifier.

## Iterations

| # | Config. | Hypothesis | Change | Delivery | 1st-pass refusal | Refusals by reason | p95 | Cost | Kept |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `30d59308` | Reference (task 12) | — | 72.2 % (26/36) | 56.2 % | difficulty 33, distractors 21, key 18, faithfulness 3, self-containment 2, citation 1, options 1 | 114.1 s | $0.112 | — |
| 1 | `c6065f6f` | An operational, shared difficulty rubric and instructions for building distractors remove the generator's refusals | Single rubric (`DIFFICULTY_DEFINITIONS`, rendered in the 3 prompts) with "easy" and "medium" made precise; distractors refuted by the document, plausible, mutually exclusive; hard question = at least two passages; criterion (c) clarified for the verifier and the judge | 72.2 % (26/36) | 60.6 % | difficulty 43, key 9, distractors 7, faithfulness 2, self-containment 1, citation 1 | 73.1 s | $0.115 | No: `hard` fixed (8/13 accepted), key and distractors halved, but 39 `medium` questions reclassified as "easy" |
| 2 | `6cc90ff8` | The generator copies the source sentence: it must be told how to write each level | Instructions per level (medium = rephrase in its own words, or cause, consequence, example); self-containment bans extended to the quiz language | 69.4 % (25/36) | 58.1 % | difficulty 36, distractors 9, key 7, self-containment 3, options 1 | 64.8 s | $0.116 | No: the verifier judges even a close paraphrase "easy" (31 `medium` failures) |
| 3 | `c3a60a95` | Overly precise "easy" / "medium" definitions create the boundary: go back to the requirements' text | "easy" and "medium" taken word for word from F-10, "hard" stays operational; (d) = "the question satisfies the target definition" | 75.0 % (27/36) | 60.6 % | difficulty 35, distractors 8, key 7, citation 2, faithfulness 1, self-containment 1 | 80.7 s | $0.117 | No: the verifier, which sees all three levels, still compares with "easy" (27 `medium` failures) |
| 4 | `5758e830` | The verifier classifies instead of checking because it sees the whole rubric | Generator: full rubric; verifier and judge: definition of the target level only (same source `DIFFICULTY_DEFINITIONS`, as in the reference) | **94.4 % (34/36)** | **21.2 %** | difficulty 13, key 8, distractors 5, faithfulness 1, self-containment 1 | 104.5 s | $0.090 | **Yes** (commit `9ba8a2d`) |
| 5 | `22866666` | (a) An easy `multiple` question necessarily has two facts: 4 of the 5 "easy" failures come from it; (b) with 8 parallel tasks, slots 9 and 10 of a 10-question quiz start 7 to 12 s late | (a) Criterion (d) applied "to each correct option" for a `multiple` question; (b) `max_concurrency` 8 → 10 | 91.7 % (33/36) | 50.0 % | difficulty 28, key 7, distractors 5, options 2 | 93.6 s | $0.116 | No: (b) works (slots 9 and 10 launched at 0.5 s), but (a) now requires each correct option of a medium or hard `multiple` to be itself medium or hard |
| 6 | `9a2b7b73` | Limit the clarification to the easy case only | (d): "for a `multiple`, one explicit fact per correct option is still easy recall"; `max_concurrency` 10 kept | 77.8 % (28/36) | 52.5 % | difficulty 34, key 10, distractors 4, self-containment 2, faithfulness 1, invalid key 1, options 1 | 78.3 s | $0.119 | No: medium `multiple` 0/10, medium `single` 10/37 accepted. Same mechanism as in iterations 1 to 3: as soon as the verifier's prompt mentions "easy" or "recall", it compares medium questions with the easy level |
| 7 | `63329ada` | The clarification "one fact per correct option" must appear only when the target is easy and the question `multiple` | Verifier and judge prompts identical to iteration 4; the target definition gets the clarification only for easy + `multiple` (`target_definition`, same source for all three prompts); `max_concurrency` 10 | **97.2 % (35/36)** | 37.5 % | difficulty 16, key 6, distractors 3, faithfulness 1, self-containment 1 | 109.1 s | $0.096 | **Yes:** easy 9/9 accepted at the first attempt, no more easy + `multiple` failures; the p95 comes from a single document (117 s, deadline) |
| 8 | `3ccef5ac` | A short example per level (topic outside the corpus: yeast and gluten) helps the generator write genuine medium questions | Illustration of the three levels in the generator's prompt | 94.4 % (34/36) | 48.1 % | distractors 13, difficulty 12, key 7, self-containment 2 | 87.0 s | $0.110 | No: difficulty failures for `medium` 5/30 (against 8/27), but "scenario" stems rule out distractors themselves (13 failures against 3); change reverted |
| F | `63329ada` | Final measurement **with the judge** of the configuration kept (iteration 7), by `quiztonic eval --suite mini` | — | **100 % (36/36)** | 48.1 % | difficulty 15, distractors 9, key 5, options 1, self-containment 1 | **85.7 s** | $0.105 (judge $0.638) | Replaced by R1 (files `2026-11-27_63329ada.{json,md}` kept, outdated) |
| R1 | `6e97ef0b` | Review (rule R26): criterion (c) must follow F-13, (d) must read as conformity, the rubric must enter the version | (c): "same nature as the correct answers, neither absurd nor trivially false", contradiction by the document "is not on its own a reason to fail"; (d): "neither simpler nor more demanding than the target definition"; `rubric_version()` in the prompt versions, the configuration hash and the trace; reports without the judge suffixed `_nojudge` | **100 % (36/36)** | 47.5 % | difficulty 14, distractors 11, key 6, self-containment 1 | **83.9 s** | $0.100 (judge $0.589) | **Final configuration:** `2026-11-27_6e97ef0b.{json,md}` |

## Final result against the targets

| Metric (`mini` suite) | Reference `30d59308` | Final `6e97ef0b` | Target | Met |
|---|---|---|---|---|
| Delivery rate | 72.2 % (26/36) | 100 % (36/36) | ≥ 90 % | yes |
| First-pass refusal | 56.2 % | 47.5 % (before the review fix, the iteration 7 configuration measured 37.5 % without the judge and 48.1 % with it) | ≤ 35 % | no |
| Latency p50 / p95 | 94.1 s / 114.1 s | 45.2 s / 83.9 s (p95 measured for the configuration kept: 109.1 s, 85.7 s then 83.9 s) | p95 ≤ 90 s | not reliably: yes on both final measurements, no at iteration 7 |
| Judge: faithfulness / exact key | 100 % / 100 % | 100 % / 100 % | ≥ 95 % each | yes |
| Judge: plausible distractors / difficulty | 84.6 % / 88.5 % | 80.6 % / 88.9 % | ≥ 85 % / ≥ 75 % | no / yes |
| Valid citations | 100 % | 100 % | 100 % | yes |
| Cost per quiz (generation) | ≈ $0.028 | ≈ $0.025 | ≤ $0.10 | yes |
| Coverage (tracked, no target here) | 84.3 % | 72.5 % (lower bound, see below) | — | — |

**Coverage: lower bound.** The versioned results (`30d59308`, `6e97ef0b`) were computed with only the first citation of each question. The product requirements (metrics, [product.md](../../docs/product.md)) count the zones containing at least one cited passage, whichever the citation: the calculation was corrected afterwards (commit `fix(generation): compute Coverage@N from every citation of each question`). The published 72.5 % and 84.3 % are therefore lower bounds. Hard questions often cite a neighbouring passage first, which partly explains the apparent drop between the reference and the final configuration. No paid rerun was made to recompute these values.

The product requirements (metrics) set no target for first-pass refusal: it is a tracked indicator, and a rate close to 0 % would suggest an overly lax verifier. The 35 % target comes from task 12b.

The judge's rates do not compare strictly with the reference. The reference judged only the 26 delivered questions, and the hard slots, the hardest to get right, were missing from it. Difficulty match is measured against the shared rubric tuned during this task ("hard" made operational, definition of the target level only), not against the reference's rubric. At 36 questions, the standard deviation of a rate close to 80 % is about 7 points.

**Gap on distractors, unexplained.** The judge refuses distractors the verifier accepted: 4 questions out of 26 in the reference, 8 out of 36 with `63329ada`, 7 out of 36 with `6e97ef0b`. On the verifier's side, (c) failures go from 21 (out of 72 attempts) in the reference to 9 (64 attempts) then 11 (58 attempts). Two hypotheses remain open:
1. The judge (`gemini-4-hydrogen`) may be more severe than the verifier (`gpt-6-luna`) on plausibility.
2. The tuning may have loosened the verifier on (c), through the absolute wording of iteration 1 ("never fail (c) for this reason") or through the effect of the other instructions.

Going back to the requirements' text (R1) does not change the gap beyond the noise (77.8 % → 80.6 %, 8 → 7 questions). The data cannot settle it: the results file keeps only booleans, without the judge's rationales.

## Conclusion

- **What worked:** an operational definition of "hard" (facts from two passages, an unwritten conclusion or a precise contrast; reusing a sentence is never hard), instructions for building distractors on the generator's side (refuted by the document, plausible, not ruled out by the stem) and the definition of the target level only on the verifier's side. The verifier's and judge's criterion (c) follows the requirements' text (R1). Hard slots get through (from 1/15 to about half of the verifications) and delivery rises from 72 % to 94 to 100 %. `max_concurrency` 10 launches the first wave of a 10-question quiz at once.
- **What did not work:** showing the verifier the whole rubric, or any mention of "easy" or "recall" in its prompt (iterations 1 to 3, 5 and 6). It then compares medium questions with the easy level and refuses them. The requirements' "easy" and "medium" definitions overlap on "rephrased recall". The short example per level (iteration 8) moved the refusals to the distractors.
- **Remaining causes, quantified:**
  1. Distractors according to the judge (80.6 %, 7 questions out of 36 accepted by the verifier then refused by the judge): unexplained gap, see the two hypotheses above.
  2. First-pass refusal (47.5 % on the final configuration): difficulty (medium questions judged "almost word for word", hard questions whose options reuse a sentence), then distractors judged not plausible (c), then `not_determinable` distractors (exact key).
  3. Latency: about 15 s per attempt (generation 6.3 s, verification 7.9 s, evidence 1 s on average). A document goes over 90 s as soon as a slot fails three times and its replacement also fails (5 to 8 attempts in a row). With 4 documents, the p95 is that of the slowest document.
- **Levers proposed for iteration 1:** record the judge's rationales per question in the evaluation JSON. Benchmark the verifier (F-38) also on the recall of weak distractors, and calibrate the judge on human annotations (N-2). Clarify in the product requirements the easy / medium boundary (F-10) after annotation. Add a deterministic precheck of word-for-word overlap between the correct option of a medium question and its citation. For latency: continuous replacement (C-8) and a single regeneration per slot before replacement (change of the F-14 default, to be decided). Repeat each measurement two or three times, or enlarge the suite, before concluding on a gap of a few points.
