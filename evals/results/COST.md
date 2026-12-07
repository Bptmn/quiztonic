# Log of the cost-per-question reduction (2026-12-01)

> **Status as of 2026-12-04:** historical — cost-reduction round of 2026-12-01, measured on the `mini` suite, retired since. Its conclusions are in C-17 to C-20 ([decisions.md](../../docs/decisions.md): no setting beats the noise, cost depends mostly on the models); current costs are in [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

`mini` suite (4 documents, 36 requested questions). Models unchanged:
- generation: `anthropic/claude-haiku-5.5`;
- verification: `openai/gpt-6-luna`;
- judge: `google/gemini-4-hydrogen`;
- embeddings: `openai/text-embedding-3-small`.

Design: [docs/superpowers/specs/2026-12-01-cost-levers-design.md](../../docs/superpowers/specs/2026-12-01-cost-levers-design.md). Plan: [docs/superpowers/plans/2026-12-01-cost-levers.md](../../docs/superpowers/plans/2026-12-01-cost-levers.md).

**Protocol.**
- Each configuration is measured by 3 runs without the judge (`quiztonic eval --suite mini --no-judge --repeat 3`). The mean and the min–max range of the 3 runs are given.
- The configuration kept is then measured once with the judge.
- A change is kept only if it improves a metric beyond the range observed on the reference, while respecting the design's gates.
- Limit: a document that fails entirely (error path) adds no cost to `generation_cost_usd` or to `cost_per_delivered_usd` in the report. None of the 16 runs of this round had a failed document.

**Measurement noise.**
- On the reference configuration, first-pass refusal varies from 22.5 % to 42.5 % from one run to the next.
- Between two series of 3 runs, first-attempt acceptance varies by 6 points while nothing that influences it changed: 0.66 in C1, 0.60 in C2'.
- Neither the figure of task 12b (47.5 %, on a single run with the judge) nor this log allows a conclusion on a gap of less than 10 points.
- The judge's rates, on 35 to 36 questions, have a standard deviation of about 7 points.

## Measurements

Columns:
- **cost / question:** generation cost per delivered question, judge excluded;
- **attempts / question:** attempts per delivered question;
- **1st-pass refusal:** mean per document;
- **acceptance:** share of first attempts accepted, and share of regenerations accepted;
- **output / call:** output tokens per call, reasoning included.

| # | Config. | Change | Cost / question | Attempts / question | Delivery | 1st-pass refusal | Acceptance 1st attempt / regen. | Output / call (gen. / verif.) | p50 / p95 | Kept |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 | `9630741d` | Reference (code after instrumentation 1f, behaviour unchanged) | $0.0028 (0.0026–0.0031) | 1.60 (1.50–1.71) | 97.2 % | 33.5 % (22.5–42.5) | 0.66 / 0.56 | 1,439 / 895 | 69 s / 113 s | — |
| C3-A | `2be39812` | 1a (enriched feedback) + 2b (short rationales) | $0.0035 (0.0032–0.0037) | 1.97 (1.82–2.16) | 89.8 % | 38.3 % (35.6–41.3) | 0.56 / 0.42 | 1,492 / 881 | 88 s / 116 s | No: 2b reverted |
| C3-B | `3ab6efb1` | C3-A + `low` effort for generation and verification | $0.0032 (0.0027–0.0040) | 2.76 (2.22–3.43) | 74.1 % | 57.7 % (45.6–71.3) | 0.39 / 0.34 | 633 / 485 | 46 s / 62 s | No |
| C2' | `5fcda47c` | 1a alone (2b reverted) | $0.0031 (0.0030–0.0032) | 1.75 (1.71–1.82) | 95.4 % | 39.0 % (34.4–43.8) | 0.60 / 0.52 | 1,481 / 927 | 82 s / 95 s | No: no gain (see C5) |
| C3-C | `c7ab54a1` | 1a + `low` effort for verification alone | $0.0035 (0.0027–0.0044) | 2.04 (1.71–2.54) | 88.0 % | 38.5 % (28.1–48.8) | 0.57 / 0.38 | 1,661 / 515 | 76 s / 104 s | No |
| C5 | `5fcda47c` | Single run **with the judge** of C2' (1a) | $0.0027 | 1.60 | 97.2 % | 39.4 % | — | 1,453 / 854 | 52 s / 109 s | No: difficulty according to the judge 80 % (gate ≥ 85 %), see below |

C5, judge (not calibrated):
- faithfulness: 100 %;
- key exactness: 100 %;
- difficulty match: 80 %;
- distractor plausibility: 80 %;
- self-containment: 100 %.

Judge cost: $0.588. Report: `2026-12-01_5fcda47c.{json,md}`.

After reverting 1a and 2b, the code returns exactly to the reference configuration `9630741d` (same hash). It keeps:
- the evals' instrumentation;
- the history of attempts per slot;
- the reasoning setting, empty by default.

First-pass refusals by difficulty on reference C1, over the 3 runs combined:
- easy: 7 out of 27;
- medium: 16 out of 54;
- hard: 13 out of 27.

`difficulty_matches` refusals, over all attempts: 25 hard, 12 medium. On hard questions, the verifier's rationales almost always say the answer is found in a single passage, even when two passages are cited. This is a generator error, and the verifier is right.

## What each lever gave

- **1f, instrumentation: kept.** The evaluation JSON now keeps:
  - the full history of each slot (refused questions, reasons and rationales);
  - the delivered questions;
  - the tokens per task.

  The report breaks refusals down by reason and by difficulty, and gives the cost per delivered question. `--repeat N` writes a mean / min / max summary. This is what made the noise and each effect below visible.
- **1b, copy precheck: dropped before implementation, at no cost.** Calibration on the 3 reference runs does not separate refused questions from accepted ones:
  - The criterion was to catch at least half of the difficulty refusals (medium and hard) with at most one false positive. No threshold of consecutive copied words achieves it:
    - at 4 words: 25 refusals out of 37 caught, but 39 false positives;
    - at 8 words: 6 out of 37, with 8 false positives;
    - at 11 words: 3 out of 37, with 1 false positive.
  - Two other clues fail too:
    - the share of the option that is copied;
    - the number of cited passages, or of passages supporting the correct answer: only 5 hard refusals out of 25 have a single passage, against 2 accepted out of 24.
  - Refusals of hard questions are semantic: a single sentence is enough to answer, while two passages are cited. They are not literal copies.
- **2b, short rationales: reverted (C3-A).**
  - The visible text did get shorter: 16.3 words on average per verifier rationale instead of 30.5, and 38.3 words per generator explanation instead of 47.9.
  - But the verifier's total output did not drop (881 tokens per call against 895): what disappears from the visible text moves into the invisible reasoning.
  - At the same time, acceptance falls, from 0.66 to 0.56 at the first attempt and from 0.56 to 0.42 in regeneration. Difficulty refusals of medium questions go from 12 to 29.
  - Against C2' (1a alone, the cleanest base), C3-A stays worse: first-attempt acceptance 0.56 against 0.60, regeneration acceptance 0.42 against 0.52, and `difficulty_matches` for medium questions 29 against 15.
- **2a, reduced reasoning effort: setting kept, value `low` set aside for these models.**
  - C3-B: `low` for both roles roughly halves the output. But quality collapses: 24 hard first attempts refused out of 27, 31 medium out of 54, and 74 % delivery. The cost per delivered question does not drop.
  - C3-C: `low` for the verifier alone cuts its output by 44 %. But it refuses more hard questions (21 out of 27), succeeds on only 0.38 of regenerations, and delivers 88 %.
  - The reasoning of these two models carries the quality. The `QUIZTONIC_REASONING__*` setting stays available, empty by default, and validated against the catalog. The benchmark will treat it as a per-model dimension.
- **1a, enriched feedback: reverted (C2' and C5).**
  - What it changed: at each regeneration, the generator received the reasons of all refused attempts, and for `key_exact`, the disputed option with the verifier's rationale.
  - Cost per question and attempts stay within the noise, slightly above the reference. Regenerations do not succeed better (0.52 against 0.56).
  - Its run with the judge misses the difficulty gate (80 % against ≥ 85 %). This gap is probably noise, but the protocol's rule is to keep only a change that improves a metric beyond the noise.
  - The history of attempts per slot, introduced for it, stays in place: the evals record it.
- **1c, operational "medium" rubric: postponed.**
  - Difficulty refusals come mostly from hard questions.
  - 1c targets only the medium level. At best, it would gain about 4 points of first-pass refusal, below the measured noise, even with 6 runs.
  - It would also change the definition the judge uses.
  - Q-13 stays open until human annotation (N-2).

## Conclusion

- With these two models, no lever tested lowers the cost per delivered question beyond the noise. The invisible reasoning and the visible text are part of the model's work: compressing them moves the tokens or degrades acceptance, and each extra refusal costs more than what was saved.
- First-pass refusal of the current configuration is about 33 to 39 % over 3 runs, rather than the 47.5 % of task 12b's single run. Hard questions have the highest first-pass refusal rate (13 out of 27, against 16 out of 54 for medium ones) and concentrate 25 of the 37 difficulty refusals.
- Difficulty match according to the judge on the current code is not known precisely. It was 88.9 % on 2026-11-27, on an earlier generation prompt, and 80 % in C5 with 1a. A run with the judge of reference `9630741d` will open the benchmark.
- The main cost lever is therefore the choice of models. This round's instrumentation is its tool: cost per delivered question, breakdown of refusals, repeats, per-model reasoning setting.
- Cost of this round: about $2.20 of OpenRouter credits, that is about $1.51 for the 15 runs without the judge and $0.68 for the run with the judge (generation $0.096, judge $0.588).
