# Rule (b) and negated stems: measurement on bench-v1 (2026-12-04)

> **Status as of 2026-12-04:** current. Rule (b) and the ban on negated stems measured here are in production (C-26 and C-27). Its runs read the text from before the PDF reading changes: they are no longer a comparison baseline.

## In brief

- **What changes.** When the verifier cannot settle a wrong answer, the question is no longer rejected outright: a third model (DeepSeek), which does not know the correct answer, checks that no other option is defensible. Generation no longer writes "Which one is not…" questions, and an automatic check rejects them (design version 0.18, C-26 and C-27; product requirements 0.17).
- **What it gives on the `dev` split** (16 documents, 182 questions), compared with the two baseline runs:
  - every question is delivered (182 of 182, against 180 and 174);
  - about 1 question in 5 is rejected at the first attempt, against 1 in 3;
  - cost per question falls by about 20 % ($0.0022 against $0.0028);
  - a document is served in 47 s on average, against 77 s.
- **Quality, according to the 220-question reviewed reference:** the verifier keeps 83 % of correct questions instead of 54 %, and stops 9 defects out of 12 instead of 10. The extra defect that gets through is a borderline case that the reference itself cannot settle.
- **What remains to know.** A single run on each side: the gaps are clear, but latency also depends on the provider's load that day. Specificity stays below the product's 0.90 threshold (N-3). Nothing to decide before merging.

Cost of the measurement: $0.45 ($0.43 for the `dev` run, $0.025 for the blind solver replayed on the two baseline runs).

## 1. Configurations compared

| | Baseline | Candidate |
|---|---|---|
| Configuration | `4627ea8a` | `6d19ee12` |
| Runs | `2026-12-03_dev_4627ea8a_nojudge_r1`, `_r2` | `2026-12-04_dev_6d19ee12_nojudge` |
| Generation | `anthropic/claude-haiku-5.5`, `generation` prompt without rule 11 | same model, prompt with rule 11 (negated stems forbidden) |
| Verification | `openai/gpt-oss-120b`, strict rule | same model, rule (b) |
| Blind solver | none | `deepseek/deepseek-v4-flash-0731`, effort `low`, 60 s deadline |
| `negated_stem` precheck | no | yes |

The candidate run started on commit `679515f4` with uncommitted changes; the code executed is that of commit `3ded063`, which changed nothing in the code after launch. Same benchmark core (`f650c78e05de4895`), same tier, same plan seed (12). Two variables change together, rule (b) and rule 11: section 3 shows that almost all the effect comes from rule (b).

## 2. Paired comparison (`quiztonic bench compare`)

16 documents, baseline = mean of the two `4627ea8a` runs.

| Metric | Baseline | Candidate | Gap | 95 % CI (t) | 95 % CI (bootstrap) | Verdict |
|---|---|---|---|---|---|---|
| Delivery | 97.7 % | 100.0 % | +2.3 pt | +0.5 to +4.0 pt | +0.9 to +3.9 pt | stable |
| Coverage | 88.5 % | 92.7 % | +4.2 pt | −0.4 to +8.8 pt | −0.1 to +8.1 pt | stable |
| First-attempt rejection | 34.2 % | 20.8 % | −13.5 pt | −19.9 to −7.0 pt | −19.2 to −7.9 pt | improvement |
| Cost per delivered question | $0.0028 | $0.0022 | −$0.0006 | −$0.0008 to −$0.0003 | −$0.0008 to −$0.0004 | improvement |
| Latency per document | 77.1 s | 46.5 s | −30.6 s | −42.6 to −18.6 s | −41.2 to −20.0 s | improvement |

Candidate's hard thresholds: valid citations 100 %, delivery 100 %, no document error. The gaps on rejection, cost and latency exceed the noise measured between two identical runs (±10 pts of rejection, about 20 s of latency drift): no extra run, per the rule "only when inconclusive".

| Run | Delivered | Attempts | First-attempt rejections | p50 / p95 (s) | Total cost | Deadlines exceeded |
|---|---|---|---|---|---|---|
| `4627ea8a_r1` | 180/182 | 284 | 63 | 68 / 111 | $0.512 | 2 |
| `4627ea8a_r2` | 174/182 | 281 | 67 | 89 / 115 | $0.505 | 17 |
| `6d19ee12` | 182/182 | 238 | 39 | 37 / 90 | $0.428 | 0 |

**Reading the latency.** It falls because there are fewer attempts (238 against 281 to 284) and no exceeded deadline. The `r2` run suffered from a slow provider (17 deadlines): part of the gap is the day's load, not the rule. The 90 s p95 is right at the product target (90 s), on documents that request up to 20 questions.

## 3. Where the effect comes from

Rejection reasons over the whole run (all attempts):

| Reason | `r1` | `r2` | Candidate |
|---|---|---|---|
| `key_exact` | 61 | 51 | 5 |
| `difficulty_matches` | 35 | 37 | 32 |
| `distractors_plausible` | 11 | 14 | 9 |
| `timeout` | 2 | 17 | 0 |
| `blind_defensible` | - | - | 1 |
| `negated_stem` | - | - | 0 |
| other | 15 | 11 | 12 |

- **Rule (b) does most of it:** `key_exact` rejections go from about 56 to 5. The offline recomputation on the recorded verdicts of the two baseline runs predicted a first-pass rejection of 24 % (`components/2026-12-04_key_rules_c7070f29.md`); the run measures 21 %, within the noise.
- **Blind solver:** 37 calls out of 230 verifications (16 %), 1 question rejected (document `long-fr-maspero-egyptologie`), no invalid output, no exceeded deadline. Cost: $0.015, i.e. 3.6 % of the run, about $0.0004 per call. Replayed on the 71 candidates of the baseline runs, it answers in 3.8 s median and 8.3 s at p95 (maximum 9.8 s), far from the 60 s deadline (`components/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.md`).
- **Negated stems:** no `negated_stem` rejection in the run. The precheck already flagged only 2 of the 3,682 recorded stems; the prompt's rule 11 has no measurable effect on rejection at this scale.

## 4. Quality according to the reference (offline, free)

The 220 questions of the verifier's reference (`evals/datasets/bench-v1/components/verifier/`, labels `labels-final.json`, "LLM reference, Claude, arbitrated") come from the reference run `full_4627ea8a`. Under rule (b), a question rejected only for an undeterminable option takes the blind solver's recorded verdict (reports `components/*_blind_*.json`). 64 questions are in this case; the solver accepts 60.

| Rule | Sensitivity (defects stopped) | Specificity (correct questions kept) | Accepted | Defects among accepted |
|---|---|---|---|---|
| Strict (before) | 10/12 = 83 % [55; 95] | 113/208 = 54 % [48; 61] | 115 | 2 |
| Rule (b) | 9/12 = 75 % [47; 91] | 172/208 = 83 % [77; 87] | 175 | 3 |

95 % Wilson intervals. The sample over-represents rejected questions (half): these rates are not the product's, but the comparison between rules holds on the same questions.

- **The extra defect that gets through** (`v1-h-0039`, document `nist-en-sp1270`): the reference judges the correct answer true, two distractors false and the third "undeterminable", at low confidence. The reference counts an undeterminable distractor as a defect, which rule (b) accepts by construction when the solver does not find it defensible. It is not a wrong key.
- **Criterion N-3** (sensitivity ≥ 0.80, specificity ≥ 0.90): specificity goes from 0.54 to 0.83, still below the threshold; sensitivity, on 12 defects, has an interval of more than 40 points and does not allow a conclusion. The planted defects complete it: on the planted replay of bench-v1 (`components/2026-12-03_key_rules_dc21c0d8.md`), rule (b) stops the same defects as the strict rule.
- **Correct questions still rejected:** 36 under rule (b). Reasons: `key_exact` 35 (the verifier disputes the key, or finds nothing to confirm a correct answer, or the solver refuses: 4 cases), `distractors_plausible` 25, `difficulty_matches` 11 (several reasons per question). The next specificity gain is in the verifier's key verdict.
- **No defect rate for the candidate run:** its questions have no reference labels.

## 5. Reproduce

```bash
R=evals/results/bench-v1/runs
uv run quiztonic bench run --tier dev --budget-usd 0.70 --no-judge --no-langsmith
uv run quiztonic bench compare --baseline $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --baseline $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --candidate $R/2026-12-04_dev_6d19ee12_nojudge.json
uv run quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.05 --runs $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --results-dir $R --out evals/results/bench-v1/components
uv run quiztonic key-rules --runs $R/2026-12-03_full_4627ea8a_nojudge.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r1.json --runs $R/2026-12-03_dev_4627ea8a_nojudge_r2.json --blind evals/results/bench-v1/components/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_f0bd131e.json --blind evals/results/bench-v1/components/2026-12-04_blind_deepseek-deepseek-v4-flash-0731@low_01f76e69.json --results-dir $R --out evals/results/bench-v1/components
```

The paid commands load `.env` (`uv run --env-file .env …`). The computation in section 4 reads the files above with `evals.bench.annotate.human_defect` and `evals.bench.stats.wilson`.
