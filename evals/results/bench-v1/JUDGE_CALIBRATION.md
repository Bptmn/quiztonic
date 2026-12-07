# Calibration of the evaluation judge (bench-v1 1.2.0)

> **Status as of 2026-12-04:** up to date. The judge is calibrated for exact key and citation faithfulness ([C-28](../../../docs/decisions.md)); its other scores stay indicative. Redo it only if the judge's model, reasoning effort or prompt changes.

Date: 2026-12-04. Judge: `google/gemini-4-hydrogen` (Google), default reasoning effort, prompt `judge.md` (`03b91c2fe417`). Reference: the verifier's annotation reference (Claude with extended reasoning, a second opinion from Mistral Large, disagreements arbitrated), `evals/datasets/bench-v1/components/verifier/labels-final.json`.

## In short

**What was done.** The judge is the model that scores delivered questions, for evaluations only: the product does not use it. This work checked that it can be trusted. To do so, it was compared with the reference (220 questions annotated one by one) and with errors deliberately slipped into good questions. Tuning was done on the development split (`dev`), then measured once on the exam split (`test`).

**What can be trusted:**

- **Is the right answer exact?** Yes, the judge is reliable on this point. On the exam split it caught all 8 wrong questions out of 8, and wrongly accused none of the 22 good ones. On the development split: 9 out of 10, and 18 good ones out of 18. The PRD threshold (8 defects out of 10 caught, 9 good questions out of 10 kept) is met.
- **Do the cited passages justify the answer?** Yes, with a caveat. The judge caught all 11 shifted citations out of 11, and wrongly accused only one good question out of 45. But almost all these defects were crude: a citation replaced by the neighbouring passage. The reference holds only one natural defect of this kind, subtler, and the judge saw it.
- **Plausible distractors, difficulty, stem understandable on its own: no.** The reference does not cover these criteria, so there is no way to know whether the judge is right. Their scores stay indicative. One sign to be wary of them: the judge finds the difficulty correct for only 6 good questions out of 10.

**One change, free.** The judge counted as an error any wrong answer that was "undeterminable" from the document. It now follows the PRD definition: the true answers must be exactly the announced right answers. This has been the product's rule since rule (b). Under the old rule it wrongly accused 15 to 20 % of good questions, above the 10 % tolerated. And it accused them precisely on the reference's least certain labels.

**One trial rejected.** Shorter reasoning (effort `low`) costs 43 % less, but it let all 3 shifted citations out of 3 through.

**For the benchmark.** The judge costs about $0.024 per question, about $4.4 for a development run and $8.7 for a full run. That is about 8 times the cost of generation. Recommendation:

- do not turn it on by default;
- turn it on (`--judge`) on a development run when a change can affect answer correctness: generation or verification model or prompt;
- also turn it on for a version's full reference run.

Only exact key and citation faithfulness are published as measurements.

**For the maintainer to decide:**

1. Approve this recommendation for the benchmark.
2. Run, or not, the check of the pedagogical criteria proposed in section 6: about $1.5 to $2.

**Spend:** $1.93 against a cap of $2.

## 1. What the reference covers

The reference labels each option (true, false, undeterminable from the document) and says whether the cited passages support the key (`support`). So it covers correctness, not pedagogy.

| Judge criterion (`judge.md`) | Covered by the reference? | Truth used |
|---|---|---|
| `key_exact`, exact key | Yes | Option labels against the key; planted defects `wrong_key` and `true_distractor` |
| `faithfulness`, citation faithfulness | Yes, in part | `support` field (only 1 "no" out of 220); planted defects `wrong_passage` |
| `distractors_plausible` | No | None |
| `difficulty_matches` | No | None |
| `self_contained` | No | None |

Two readings of the exact key are computed from the same calls:

- **strict rule** (GUIDE §7 of the reference): any option that does not have the expected status is a defect. An undeterminable wrong answer therefore counts as a defect;
- **definition of the PRD** ([product.md](../../../docs/product.md), metrics): the options true according to the document are exactly the key. An undeterminable right answer is still a defect; an undeterminable wrong answer is not.

## 2. Method

- **Items** (`quiztonic bench judge-calibrate`, `evals/bench/judge_calibration.py`), per split:
  - every reference item with medium or low confidence: 8 in `dev`, 8 in `test`. They carry the reference's 12 defects (7 in `dev`, 5 in `test`);
  - 14 (`dev`) or 16 (`test`) sound high-confidence items, drawn at random (seed 0);
  - defects planted by `evals.replay.plant_defects` in other sound high-confidence items: 3 wrong keys, 3 distractors made true, 5 shifted citations. In `test`, one sound item also serves as the base of a planted defect.
- **What the judge sees:** as in `quiztonic eval`, the question, its cited passages and the 3 passages closest to each option in the whole document (per-document embedding index).
- **Why plant defects:** the 204 high-confidence items contain no defect. Without planted defects, sensitivity could only be measured on the least certain items. This is what PRD N-3 provides for.
- **Strata:** "high confidence" (sound high-confidence items and planted defects) and "all items".
- **Dev then test:** choices on `dev`, a single measurement on `test` with a written reason. No question is regenerated: like the other component commands, the measurement rereads the reference run `2026-12-03_full_4627ea8a_nojudge` and does not count among the benchmark's 3 reads of `test`.
- **Intervals:** Wilson at 95 %.

## 3. Results

### 3.1 Exact key: before and after the rule change

Same calls (default effort), two readings. "Before" is the strict rule, "after" the PRD definition, adopted.

| Split | Items | Before: sensitivity | Before: specificity | After: sensitivity | After: specificity |
|---|---|---|---|---|---|
| `dev` | high confidence | 100 % [61 ; 100] (6/6) | 86 % [60 ; 96] (12/14) | 100 % [61 ; 100] (6/6) | 100 % [78 ; 100] (14/14) |
| `dev` | all | 69 % [42 ; 87] (9/13) | 80 % [55 ; 93] (12/15) | 90 % [60 ; 98] (9/10) | 100 % [82 ; 100] (18/18) |
| `test` | high confidence | 100 % [61 ; 100] (6/6) | 81 % [57 ; 93] (13/16) | 100 % [61 ; 100] (6/6) | 100 % [81 ; 100] (16/16) |
| `test` | all | 82 % [52 ; 95] (9/11) | 84 % [62 ; 94] (16/19) | **100 % [68 ; 100] (8/8)** | **100 % [85 ; 100] (22/22)** |

- Every planted defect is detected: 6 wrong keys out of 6 and 6 distractors made true out of 6, under both readings.
- Reference defects: under the PRD, 3 out of 4 in `dev` and 2 out of 2 in `test`. Under the strict rule, 3 out of 7 and 3 out of 5. Under the strict rule, 5 of the 6 missed defects are wrong answers that the reference calls undeterminable and the judge calls false. The only defect missed under both readings, `v1-h-0096` (`dev`, low confidence), is an announced right answer that the reference calls undeterminable and the judge calls true.
- The 6 good questions wrongly accused under the strict rule (3 in `dev`, 2 of them high confidence, and 3 in `test`, all high confidence) all are for the same reason: the judge calls "undeterminable" a wrong answer that the reference calls false.
- `dev` and `test` combined, under the PRD: sensitivity 94 % [74 ; 99] (17/18), specificity 100 % [91 ; 100] (40/40). This figure is slightly optimistic, because the rule was chosen while looking at `dev`.

### 3.2 Citation faithfulness

| Split | Items | Sensitivity | Specificity |
|---|---|---|---|
| `dev` | high confidence | 100 % [57 ; 100] (5/5) | 100 % [78 ; 100] (14/14) |
| `dev` | all | 100 % [61 ; 100] (6/6) | 100 % [85 ; 100] (21/21) |
| `test` | high confidence | 100 % [57 ; 100] (5/5) | 94 % [72 ; 99] (15/16) |
| `test` | all | **100 % [57 ; 100] (5/5)** | **96 % [80 ; 99] (23/24)** |

- `dev` and `test` combined: sensitivity 100 % [74 ; 100] (11/11), specificity 98 % [88 ; 100] (44/45).
- 10 of the 11 defects are planted shifted citations (the cited passage replaced by its neighbour), which the product's verifier sees only 9 times out of 38. The only natural defect, `v1-l-0082` (`dev`), is detected.
- The false alarm in `test` is `v1-h-0085`, a sound high-confidence question.

### 3.3 Option-by-option agreement

| Split | Items | Options | Agreement | Kappa |
|---|---|---|---|---|
| `dev` | high confidence | 56 | 96 % | 0.91 |
| `dev` | all | 88 | 90 % | 0.79 |
| `test` | high confidence | 64 | 94 % | 0.87 |
| `test` | all | 96 | 91 % | 0.82 |

The judge and the reference never contradict each other between true and false: every disagreement involves the "undeterminable" label. Across both splits, the judge calls "undeterminable" 9 options that the reference calls false, calls false 8 options that the reference calls undeterminable, and once (`v1-h-0096`) calls true an option that the reference calls undeterminable.

### 3.4 Reasoning effort `low` (rejected trial)

Trial on the first 20 `dev` items (in the drawn order), compared with the same items judged at default effort. The decision rule was set before the trial: no planted defect missed, at most 1 verdict changed out of 20 per criterion, and at least 30 % cheaper.

| | Default effort | Effort `low` |
|---|---|---|
| Cost per call | $0.0243 | $0.0139 (−43 %) |
| Median latency (whole run) | 15 s | 9 s |
| Exact key (PRD): identical verdicts | | 19/20 |
| Faithfulness: identical verdicts | | 17/20 |
| Faithfulness: shifted citations detected | 2/2 | **0/2** |
| Natural defect `v1-l-0082` detected | yes | **no** |

Effort `low` misses all three faithfulness defects: it is rejected. On the pedagogical criteria, verdicts change on 2 items out of 20 (distractors), 1 (difficulty) and 0 (self-containment).

### 3.5 Pedagogical criteria (no reference)

Share of the reference's sound items that the judge passes:

| Criterion | `dev` | `test` | Overall |
|---|---|---|---|
| `distractors_plausible` | 14/15 | 16/19 | 88 % |
| `difficulty_matches` | 10/15 | 11/19 | 62 % |
| `self_contained` | 14/15 | 17/19 | 91 % |

These rates do not say whether the judge is right. The low rate for difficulty matches the blurry boundary between "easy" and "medium" (PRD Q-13).

## 4. Decision per criterion

| Criterion | Decision | Why |
|---|---|---|
| Exact key, PRD definition | **Reliable** | N-3 met on `dev` and on `test`. Combined: sensitivity 94 % [74 ; 99], specificity 100 % [91 ; 100]. Every planted defect is caught |
| Citation faithfulness | **Reliable, with caveats** | Specificity 96 to 100 %, sensitivity 100 %. But sensitivity is measured almost only on crude shifted citations: on a subtle defect (a citation on the topic that does not establish the answer), it is unknown |
| Exact key, strict rule | **Not reliable** | Specificity 80 to 86 %, below 0.90. The disagreements all concern "undeterminable", the reference's least certain label |
| Plausible distractors | **Not reliable** (not measured) | Outside the reference |
| Difficulty correctness | **Not reliable** (not measured) | Outside the reference; only 62 % of sound questions pass |
| Self-contained stem | **Not reliable** (not measured) | Outside the reference |

The judge's exact key now follows the PRD definition in every report (`evals/judge.py`). Evaluation and benchmark reports say so in their banner. Exact-key scores judged before 2026-12-04 followed the strict rule and are not comparable with later ones. The benchmark history holds no judged run.

## 5. The judge in the benchmark

| Tier | Questions | Judge alone | Generation alone (measured) |
|---|---|---|---|
| `smoke` | 28 | ≈ $0.7 | ≈ $0.10 |
| `dev` | 182 | ≈ $4.4 | ≈ $0.51 |
| `full` | 364 | ≈ $8.7 | ≈ $1.04 |

The measured cost is $0.024 per question (about 3,000 input tokens and 2,600 output tokens, mostly reasoning). The `bench estimate` estimate now uses it (`DEFAULT_JUDGE_USD`).

**Recommendation:** the judge stays off by default. It is turned on with `--judge` in two cases:

- on a development run, when a change can move correctness: generation or verification model, generation or verification prompt, key rule;
- on a version's full reference run.

Reasons:

- The free metrics (delivery, coverage, rejections, cost) are enough for most tuning.
- The verifier lets few defects through (2 % of delivered questions according to the reference): the judge only moves the decision when a change touches correctness.
- $4.4 per development run exceeds the $1 threshold above which the maintainer must be asked: turning it on stays an explicit decision.

Reports publish exact key and faithfulness as measurements, the other three criteria as indications.

## 6. Pedagogical criteria: how to check them later

Proposal, with no spend in this task:

- **Plausible distractors:** reuse the guessability study run in parallel ([`docs/research/guessability.md`](../../../docs/research/guessability.md), not merged yet). In it, a reader without the document (Claude, blind) records, for almost every delivered question of the reference run, which distractors it eliminates by common sense alone, and why (excluded by the stem, inconsistent, absurd, absolute wording, of a different nature). These labels serve as truth for `distractors_plausible`: have the judge score 60 to 80 of these questions, drawn by stratum, and compute sensitivity and specificity as here. Cost: about $1.5 to $2 of judge, $0 of labelling.
- **Difficulty and self-contained stem:** a small sample (40 to 60 questions) labelled blind by Claude according to the definitions of F-10, cross-checked like the reference. OpenRouter cost: $0 for the labels, about $1 to $1.5 for the judge. The easy/medium boundary (Q-13) must be settled first, otherwise the judge and the reference will measure two different things.

## 7. Biases and limits

- **Model reference**, not human truth (Claude, cross-checked by Mistral). On Belebele, Claude proves strict on undeterminable wrong answers: this is the reason not to align the judge with the strict rule.
- **Family:** the reference (Claude) and the generator (Claude Haiku) are Anthropic models. The judge is from a fourth family (Google), distinct from the generator, the verifier (OpenAI) and the blind solver (DeepSeek).
- **Small samples:** 6 reference defects under the PRD out of 220 items. The lower bounds of sensitivities on a single split are 57 to 68 %. Meeting N-3 rests on the point estimates, with the intervals published beside them, as the PRD requires.
- **Shifted citations:** the planted `wrong_passage` defects are fairly visible, because the neighbouring passage often talks about something else. Their detection rate probably overestimates that of finer defects (a citation on the right topic that does not establish the answer). Conversely, a neighbour can still support the answer (passages overlap by 150 characters): a planted defect is then not one, which pulls the other way.
- **Candidate questions, not delivered ones:** the reference holds questions accepted and rejected by the verifier. Delivered questions are cleaner on average: specificity matters more there than sensitivity.
- **One run per configuration:** the judge's call-to-call variance is not measured. On 20 items judged twice at two different efforts, the exact key gave 19 identical verdicts.

## 8. Spend

| Command | Items | Cap | Spend | Per call |
|---|---|---|---|---|
| `dev`, default effort | 33 | $0.70 | $0.806 | $0.0243 |
| `dev`, effort `low` | 20 | $0.30 | $0.281 | $0.0139 |
| `test`, default effort | 35 | $0.88 | $0.843 | $0.0239 |
| **Total** | | **$2.00** | **$1.930** | |

The first run exceeded its cap by $0.106: the cap was only checked when each call started, and calls already in flight finished. `run_budgeted` now counts in-flight calls at the average cost (`reserve_in_flight`), and the two following runs stayed under their cap. The overall $2 cap is respected.

## 9. Reproduce

```bash
# free: selection and estimate
uv run quiztonic bench judge-calibrate --split dev --clean 14 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --dry-run
# paid (~$0.85 per split with these sizes; add --reasoning low --limit 20 for the rejected trial)
uv run --env-file .env quiztonic bench judge-calibrate --split dev --clean 14 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --budget-usd 0.9
uv run --env-file .env quiztonic bench judge-calibrate --split test --clean 16 --wrong-key 3 \
  --true-distractor 3 --wrong-passage 5 --budget-usd 0.9 --reason "…"
# free: rewrite a report's Markdown from its JSON
uv run quiztonic bench judge-report --report evals/results/bench-v1/components/<report>.json
```

Useful options: `--reasoning low|medium|high`, `--model <other judge>` (refused if it is from the family of the generator, the verifier or the solver), `--prompt-file <candidate prompt>`, `--limit N`.

## Files

- Reports: `components/2026-12-04_judge-calibration_dev_google-gemini-4-hydrogen_03b91c2fe417.{json,md}`, `…_dev_google-gemini-4-hydrogen@low_03b91c2fe417.{json,md}`, `…_test_google-gemini-4-hydrogen_03b91c2fe417.{json,md}`.
- Code: `evals/bench/judge_calibration.py`, `evals/judge.py`, commands `judge-calibrate` and `judge-report` in `src/quiztonic/cli/measure/judge.py`, tests `tests/unit/test_judge_calibration.py`.
