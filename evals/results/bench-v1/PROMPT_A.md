# "Rival answers" prompt (track A): measurement on bench-v1 (2026-12-04)

> **Status as of 2026-12-04:** current. The "rival answers" prompt measured here is the product's prompt (C-31). Its runs read the text from before the PDF reading changes (line structure, OCR): they are no longer a comparison baseline.

## In brief

- **What changes.** The generator gets a rewritten instruction for its wrong answers:
  - each must be a real competing answer to the exact question (a cause for a "why", a value for a "how many");
  - before returning its question, it rereads the four options as if it had not read the document;
  - the correct answer no longer reuses the words of the stem.

  The verifier, the automatic checks and rule (b) do not change (design version 0.22, C-31). This is track A of the guessability study (`docs/research/guessability.md`, PR #6), realigned on rule (b).
- **Quality: slightly fewer wrong answers that plain common sense rules out.**
  - Questions where a reader without the document rules out at least two wrong answers: 46 % → 38 % on this run.
  - Pooled with the study's run, the drop is about 7 points (95 % interval: −12 to −2).
  - The gain is modest and uneven: this time it is mostly on multiple-answer questions, in the study on single-answer questions.
- **What does not change.**
  - Without the document, a model still finds about 8 correct answers out of 10 (80 % before, 80 % after). What remains guessable is domain knowledge.
  - Every question is delivered (182 of 182 in all three runs), and first-attempt rejection stays stable (21 % → 23 %).
- **The price.** The generator writes about 15 % more text per call.
  - Cost per question rises by about 8 % ($0.0024 → $0.0025), i.e. $0.002 more for a 10-question quiz.
  - A document is served in 59 s on average instead of 47 s. Part of that gap comes from provider load: there is only one baseline run, measured earlier in the morning, and two identical runs already differ by ±20 s per document. The extra text probably explains a few seconds.
  - The p95 goes from 90 s to 103-104 s. The product target is 90 s (N-7), already borderline before; the configurations before rule (b) were at 111-115 s.
- **What the maintainer must decide.** Whether to merge. I recommend merging: the quality gain is real and goes in the direction of the product requirements (plausible distractors, F-13 c), for a small extra cost. The strong levers on guessability remain the study's product decisions G and H (questions on what only the document says, share of multiple-answer questions).

Cost of the measurement: **$1.04** of OpenRouter credits (cap $1.10): two `dev` runs ($0.44 and $0.48) and three guessability tests ($0.11). Blind annotation by Claude uses no credits. No judge. Architecture unchanged: only the text of the generation prompt changes.

## 1. Configurations compared

| | Baseline | Candidate |
|---|---|---|
| Configuration | `6d19ee12` (rule b, design version 0.18) | `243cce92` |
| Runs | `2026-12-04_dev_6d19ee12_nojudge` | `2026-12-04_dev_243cce92_nojudge`, `…_nojudge-2` |
| `generation` prompt | `0946f1cb666e` | `42d101490d62`: track A rules 2 and 7, rule 11 kept |
| Other prompts, models, rubric | identical (verification `d24dc2fa7f02`, rubric `6984f819d42d`, Haiku 5.5, gpt-oss-120b, DeepSeek v4 flash for the blind check) | identical |

Same benchmark core (`f650c78e05de4895`), same `dev` tier (16 documents, 182 questions), same plan seed (12). Only the generation prompt changes.

- **Commits.** The first candidate run ran on commit `fa73a89`, with no local change. The second is marked "uncommitted changes": these are only the annotation scripts in `docs/research/scripts/` and their data, nothing under `src/`.
- **Traces.** The second run and the guessability tests ran without LangSmith traces (`LANGSMITH_TRACING=false`, `--no-langsmith`). The first run started before that instruction; LangSmith refused its traces (quota exhausted, 429 responses).

**What changed in the prompt** (full diff: `git show fa73a89`):

- **Rule 2.** The correct answer does not reuse a distinctive word or phrase of the stem, unless every option reuses it. When options combine two facts, each half appears in exactly two options, so that counting halves does not give the answer away.
- **Rule 7, plausibility.** A distractor is a rival answer to the exact question: it gives the same kind of answer as the correct one, respects every word and every presupposition of the stem, and a learner who knows the subject in general without having read these passages could believe it. "A true statement that does not answer the question is not a distractor."
- **Rule 7, reread.** Before returning the question, the generator rereads the stem and options as if it had never seen the passages, and rewrites weak options.
- **Unchanged.** A distractor stays false according to the passages: it contradicts a stated fact, or attributes a notion of the document to the wrong thing; never a statement the passages do not settle. Rule 11 (no negated stem) stays in place.

## 2. Paired comparison (`quiztonic bench compare`)

16 documents, candidate = mean of the two `243cce92` runs.

| Metric | Baseline | Candidate | Gap | 95 % CI (t) | 95 % CI (bootstrap) | Verdict |
|---|---|---|---|---|---|---|
| Delivery | 100.0 % | 100.0 % | +0.0 pt | 0 to 0 | 0 to 0 | stable |
| Coverage | 92.7 % | 90.3 % | −2.4 pt | −7.2 to +2.4 pt | −6.7 to +1.8 pt | stable |
| First-attempt rejection | 20.8 % | 23.5 % | +2.7 pt | −4.8 to +10.2 pt | −4.2 to +9.1 pt | stable (non-blocking) |
| Cost per delivered question | $0.0022 | $0.0025 | +$0.0002 | −$0.0000 to +$0.0005 | +$0.0000 to +$0.0004 | inconclusive (non-blocking) |
| Latency per document | 46.5 s | 59.1 s | +12.6 s | +3.0 to +22.2 s | +4.3 to +21.1 s | regression (non-blocking) |

Candidate's hard thresholds: valid citations 100 %, delivery 100 %, no document error. With the first run alone, latency was "inconclusive" (+13.3 s, CI −0.4 to +27.1 s): that is what triggered the second run, per the criterion set before the measurement.

| Run | Delivered | Attempts | First-attempt rejections | p50 / p95 (s) | Total cost | Cost per question | Deadlines exceeded |
|---|---|---|---|---|---|---|---|
| `6d19ee12` | 182/182 | 238 | 39 | 37 / 90 | $0.428 | $0.00235 | 0 |
| `243cce92` | 182/182 | 235 | 41 | 53 / 104 | $0.444 | $0.00244 | 3 |
| `243cce92-2` | 182/182 | 247 | 46 | 55 / 103 | $0.481 | $0.00264 | 1 |

## 3. Cost and latency: where the gap comes from

Tokens per call (mean over all attempts):

| Task | `6d19ee12` | `243cce92` | `243cce92-2` |
|---|---|---|---|
| Generation, input | 4,608 | 4,803 | 4,839 |
| Generation, output | 1,591 | 1,823 | 1,843 |
| Generation, cost per call | $0.00126 | $0.00139 | $0.00141 |
| Verification, output | 1,080 | 1,078 | 1,103 |
| Blind check, output | 1,030 | 681 | 679 |

- **The extra cost comes from the generator.** The prompt is longer (+200 input tokens) and, above all, the generator writes 15 % more (rereading the options). The generation call costs 10 to 12 % more. The track A run in the study showed the same gap against its two baselines (1,805 output tokens against 1,643 and 1,699). So it is an effect of the prompt, not chance: about +8 % per delivered question, since generation is two thirds of the cost.
- **Latency is mostly noise, with a small real effect.**
  - The 15 % extra text lengthens each generation call by 1 to 2 s. A slot chains at most 2 to 4 attempts, so the expected effect is a few seconds per document.
  - The per-document gap is very noisy. Between the two identical candidate runs, it is −1.4 s on average with an interval of −23 to +20 s. For example, `hal-fr-magnetostatique` goes from 120 s to 37 s from one run to the other.
  - Only 9 of 16 documents are slower in both candidate runs.
  - The baseline run is a single run and faster than all earlier runs (p95 of 90 s against 111 to 115 s on 2026-12-03).
  - Without a baseline run re-run at the same time, the prompt's effect cannot be separated from provider load. That run would have cost $0.43 more, above the cap.

## 4. Rejections and blind check

Rejection reasons over the whole run (all attempts):

| Reason | `6d19ee12` | `243cce92` | `243cce92-2` |
|---|---|---|---|
| `difficulty_matches` | 32 | 32 | 30 |
| `distractors_plausible` | 9 | 8 | 15 |
| `key_exact` | 5 | 4 | 4 |
| `citation_not_found` | 3 | 2 | 6 |
| `key_invalid` | 2 | 3 | 4 |
| `self_contained` | 4 | 0 | 3 |
| `options_invalid` | 2 | 2 | 3 |
| `blind_defensible` | 1 | 0 | 1 |
| `answer_unsupported` | 1 | 0 | 0 |
| `timeout` | 0 | 3 | 1 |

- **Blind check (rule b).** 37 calls for the baseline, 31 and 33 for the candidate; 1, 0 and 1 rejection. The fear was that distractors "plausible to someone who knows the subject" would more often stay undeterminable or become defensible. It is not borne out.
- **No new rejection reason.** The second run has more "implausible distractors" rejections (15 against 9 and 8) and citations not found (6 against 3 and 2). The first run does not: these gaps stay within one run's noise (first-attempt rejection stable, §2).

## 5. Distractor quality: blind annotation

**Protocol** (the same as the study, §3.4 and §5.2 of `docs/research/guessability.md`):

- **The questions.** The 182 delivered questions of the baseline and the 182 of the first candidate run, shuffled without marks into 6 batches.
- **The batches.** Each batch contains both versions, but never both versions of the same slot (`docs/research/scripts/cue_batches.py`).
- **The annotators.** Six Claude instances (Opus 5.5) read only the guide (`docs/research/results/guessability/cue_guide.md`) and their batch, without the document or the key.
- **Two passes.** A lay reader rules out what common sense, the stem or the form allow. Then Claude answers with all its knowledge.
- **The computation.** `docs/research/scripts/cue_stats.py` does the counts. It reproduces exactly the figures published by the study from its labels (1.35 → 1.17 distractors ruled out per question, 48 % → 38 %).

**The criterion set before the measurement:** the share of questions with at least two distractors ruled out by common sense must be lower or equal.

| Measure (paired gap per document, 95 % CI) | All (182 / 182) | Real, single answer (89 / 89) | Real, multiple answers (37 / 37) |
|---|---|---|---|
| Distractors ruled out by the lay reader, per question | 1.35 → 1.25; −0.08 [−0.32; +0.16] | 1.51 → 1.45; −0.03 [−0.44; +0.38] | 1.19 → 0.84; −0.36 [−0.75; +0.03] |
| At least two distractors ruled out | 46 % → 38 %; −6 pts [−15; +3] | 52 % → 51 %; +0 pt [−14; +14] | 46 % → 22 %; −25 pts [−43; −7] |
| Lay reader confident and right | 54 % → 51 %; −2 pts [−11; +7] | 58 % → 58 % | 43 % → 24 %; −22 pts [−38; −6] |
| Claude with its knowledge: right | 96 % → 94 % | 98 % → 100 % | 95 % → 78 %; −18 pts [−33; −3] |

Full detail, with the cues and the fiction documents: `docs/research/results/guessability/cue_prompt_a_rule_b/stats.md`.

**Pooled with the study's run.**

- **The method.** Each measurement compares track A with its own baseline, taken at the same time: `4627ea8a` before rule (b) for the study, `6d19ee12` here. The two per-document gaps are averaged, then the interval is computed over the 16 documents.
- **The approximation.** The two baselines and the two prompts are not identical (rule 11 added here).

| Measure | Study | This run | Pooled, 95 % CI (t) |
|---|---|---|---|
| Distractors ruled out per question | −0.19 | −0.08 | **−0.13** [−0.27; −0.00] |
| At least two distractors ruled out | −8 pts | −6 pts | **−7 pts** [−12; −2] |
| Lay reader confident and right | −10 pts | −2 pts | −6 pts [−14; +2] |
| Real, single answer: at least two ruled out | −15 pts | +0 pt | −7.5 pts [−15; −0.4] |

**What it shows.**

- **The criterion is met**, on this run (46 % → 38 %) and pooled (−7 pts, the interval excludes zero). The gain is smaller than in the study and not in the same place: multiple answers here, single answer in the study. Read it as a modest, real effect, not as a precise figure.
- **Eliminations for an absolute** ("always", "only") fall from 34 to 20. Eliminations because the option does not answer the stem do not fall this time (79 → 87). They were already rarer in the rule (b) baseline (79) than in the study's (113).
- **"Expert" Claude is wrong more often on the candidate's multiple-answer questions (95 % → 78 %). These are not wrong keys.**
  - I reread the 8 cases with their citations, and the document confirms the key every time. The French MDN puts JavaScript redirects before `<meta>` ones. Ball's book says Galileo resides in Florence in 1616. The ANSSI guide cites 28 thematic sheets, not 17. The sociology course calls "indicator" what the option names "variable".
  - These questions are more about what this specific document says. They are less guessable, which goes in the direction of the study's decision G.
- **Fiction** (2 documents, 20 questions per version): no readable effect (0.95 → 0.95 distractors ruled out), as in the study.

**Limits.**

- A single annotator, Claude, from the same family as the generator, with no human check.
- A single annotated candidate run. The instance-to-instance stability measured by the study is good (kappa 0.73 to 0.83).
- Within a batch, questions from the same document can inform each other. One annotator flagged it for 3 fiction questions (expert pass only). This was already the case in the study and affects both versions the same way.

## 6. Guessability by a model (`quiztonic answer-check`)

`openai/gpt-oss-120b` gets the stem and the shuffled options, without the document.

| Questions | `6d19ee12` | `243cce92` | `243cce92-2` | Paired gap (mean of the two runs), 95 % CI |
|---|---|---|---|---|
| All | 80.2 % | 81.8 % | 78.5 % | −0.9 pt [−8.2; +6.4] |
| Single answer | 87.1 % | 89.3 % | 84.0 % | −0.0 pt [−6.2; +6.2] |
| Multiple answers | 62.0 % | 62.0 % | 64.0 % | −3.6 pts [−20.0; +12.8] |
| Fiction | 9/20 | 13/20 | 10/20 | too few questions |

No effect, as in the study: when common sense is no longer enough, domain knowledge takes over. Components: `components/2026-12-04_answer_openai-gpt-oss-120b_9ba51940` (baseline), `_d495145a` and `_e5dd0a9c` (candidate).

## 7. Conclusion

The criteria were set before the measurement.

| Criterion | Result |
|---|---|
| Delivery, first-attempt rejection, cost per question: no "regression" in `compare` | met: stable, stable, "inconclusive" |
| p95 within the known provider drift (about 20 s) | met: +13-14 s |
| Distractors ruled out by common sense: down or stable | met: −6 pts on this run, −7 pts [−12; −2] pooled |

**Recommendation: adopt the prompt.**

- **The gain.** The quality gain is modest but consistent over two independent measurements, with no extra model call.
- **The price.** About +8 % cost per question, real and explained. Latency rises by a few seconds per document, plus provider noise.
- **The N-7 target.** The product's 90 s p95 is met by no candidate run. The baseline only just met it, and no run before rule (b) did. If N-7 must become a release criterion, it will need separate treatment: deadline, parallelism or a faster generation model.

**Possible follow-ups** (not started):

- **A baseline run re-run at the same time as a candidate run** (about $0.9) to measure the prompt's effect on latency;
- **A new benchmark reference.** The reference configuration (`REFERENCE.md`, `4627ea8a`) predates rule (b) and this prompt. A `full` run counts as one read of the `test` split.
- **The study's product decisions G and H**, the only strong levers on guessability.

## Appendix: files, commands and cost

| File | Content |
|---|---|
| `src/quiztonic/llm/prompts/generation.md` | Generation prompt `42d101490d62` |
| `runs/2026-12-04_dev_243cce92_nojudge.*`, `runs/2026-12-04_dev_243cce92_nojudge-2.*` | The two candidate runs (in `history.jsonl` and `HISTORY.md`) |
| `components/2026-12-04_answer_openai-gpt-oss-120b_{9ba51940,d495145a,e5dd0a9c}.*` | Guessability tests of the baseline and the two candidate runs |
| `docs/research/results/guessability/cue_prompt_a_rule_b/` | Blind batches, Claude's labels, keys (`keys.json`) and `stats.md` |
| `docs/research/scripts/cue_batches.py`, `cue_stats.py` | Batch building and paired-gap computation |

Commands (paid commands without LangSmith traces):

```bash
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false uv run --env-file <checkout>/.env quiztonic bench run --tier dev --budget-usd 0.50 --no-judge --no-langsmith
uv run quiztonic bench compare --baseline runs/2026-12-04_dev_6d19ee12_nojudge.json --candidate runs/2026-12-04_dev_243cce92_nojudge.json --candidate runs/2026-12-04_dev_243cce92_nojudge-2.json
LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false uv run --env-file <checkout>/.env quiztonic answer-check --suite bench-v1 --from runs/<run>.json --model openai/gpt-oss-120b --budget-usd 0.05 --out evals/results/bench-v1/components
PYTHONPATH=. uv run python docs/research/scripts/cue_batches.py --run base=runs/2026-12-04_dev_6d19ee12_nojudge.json --run cand=runs/2026-12-04_dev_243cce92_nojudge.json --out <annotators folder> --keys docs/research/results/guessability/cue_prompt_a_rule_b/keys.json --seed 7
PYTHONPATH=. uv run python docs/research/scripts/cue_stats.py --keys docs/research/results/guessability/cue_prompt_a_rule_b/keys.json --labels docs/research/results/guessability/cue_prompt_a_rule_b --base base --cand cand
```

(`runs/` and `components/` paths relative to `evals/results/bench-v1/`)

| Item | Cost |
|---|---|
| `dev` run `243cce92` | $0.444 |
| `dev` run `243cce92-2` | $0.481 |
| Guessability tests (baseline and two candidate runs) | $0.110 |
| **Total** | **$1.035** |
