# Test and benchmark strategy

> **Status as of 2026-12-04:** historical. The principles hold and are applied (frozen set, `dev` and `test`, ranges rather than single figures, calibrated judge: [C-25 and C-28](../decisions.md)). The `bench` commands are now called `quality`, and the LangSmith experiments of §9 are retired (C-29): the current instructions are in [`docs/quality-bench.md`](../quality-bench.md).

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Basis** | PRD 0.14 (N-1, N-2, N-3, F-38), DESIGN 0.15 (C-25), [document audit](benchmark-v1-audit.md), [benchmark v1](../../evals/datasets/bench-v1/README.md) |
| **Question** | How should QuizTonic be measured so that two measurements, weeks apart, are truly comparable? |
| **Method** | Review of published practice (statistics of LLM evaluations, dataset governance, contamination, LLM judges, drift of models served by API) and of the LangSmith documentation, then comparison with the existing tooling in `evals/` |
| **Cost** | No paid call |

## 1. In short

**What changes for the product.** QuizTonic now has a fixed quality measure: the same batch of documents, filed once and for all, serves every comparison of models or prompts. Two measurements taken weeks apart can finally be compared.

1. **The batch of documents no longer moves.** Each file has a fingerprint, and a test blocks any quiet modification. To fix something, we create a new version, as serious public benchmarks do. Those that fixed in place made their old results unusable.
2. **Part of the batch stays closed.** Prompts are tuned on one half (`dev`). The other (`test`) opens only at major milestones, at most three times per version, with a written reason. Otherwise we end up learning the exam by heart.
3. **A result is a range, not a figure.** The same model never answers the same way twice: on about forty questions, a rate moves by about 7 points from one measurement to the next. So we compare document by document, with a margin of error, and we do not conclude on a gap of a few points.
4. **The automatic grader (the "judge") and the verifier are checked against a reference made by more powerful models** (decision of 2026-12-03, §6.4): Claude with extended reasoning, Mistral Large as a second opinion, adjudication of disagreements, and Claude's score on public questions corrected by humans to know how far to trust it. The original plan, about a hundred questions annotated by the maintainer, took too much time.
5. **Models change without warning at OpenRouter.** Each measurement records the models, the prompts and the code version. After a model change, we redo a reference measurement.
6. **Alert thresholds are written in advance**, and a command applies them. When noise prevents a decision, it answers "inconclusive" instead of inventing a verdict.

**Decided by the maintainer on 2026-12-03:** the accepted licences, the backup copy of the files on GitHub, the budget of the first measurement (about $2.2, $2.5 at most, then about $2.85 with the annotation reference) and an annotation reference made by models, with no human annotation. **Still to decide:** replace the judge-check criterion, "85% agreement with the human", with "it spots at least 8 bad questions in 10 and keeps at least 9 good ones in 10" (§6.2 explains why agreement alone misleads).

## 2. A versioned, immutable dataset

**The finding.** Public benchmarks corrected in place become incomparable from one year to the next. Benchmarks maintained over time do the opposite:

- **Semantic versioning.** TensorFlow Datasets and the Croissant format (MLCommons) number datasets MAJOR.MINOR.PATCH. MAJOR changes when results are no longer comparable. lm-evaluation-harness gives each task a version and prints it with every result. HELM (Liang et al., 2023) dates each version of its scenarios.
- **Errors: a new version, never a fix in place.** MMLU-Redux (Gema et al., 2024) estimates that 6.5% of MMLU questions are wrong. SWE-bench Verified was built because 38% of the original tasks were poorly specified; it was itself abandoned in February 2026, with 59% of its tasks judged defective. In both cases, the correction took the form of a new named set, not a change to the old one.
- **Datasheet.** *Datasheets for Datasets* (Gebru et al., 2021) and Google's *Data Cards*: composition, provenance, licences, intended and discouraged uses, maintenance.
- **Sources disappear.** 38% of the web pages of 2013 were no longer reachable in 2023 (Pew Research Center, 2024). Research data disappear at about 2.6% a year (Briney, 2024). A set that keeps only URLs loses documents.

**Where to keep the immutable copy:**

| Option | Limits | Verdict |
|---|---|---|
| Files in git | Every MB stays in the history forever | For small files (texts, generated variants: 3.3 MB) |
| Git LFS | 10 GiB free, but every download in CI consumes billed bandwidth | No |
| GitHub release | Files under 2 GiB, no bandwidth limit, immutable releases since October 2025 | **Chosen** for the 35 MB of downloads |
| Zenodo | 50 GB per record, long-lived DOI | Later, for the public showcase |

**What QuizTonic does** (C-25): one folder per major version (`evals/datasets/bench-v1/`), a manifest that pins each file, a `SHA256SUMS` whose fingerprint is pinned per version in `tests/unit/test_bench_freeze.py`, and the fingerprint of the "core" (what a run measures) pinned per major version. A datasheet, a CHANGELOG, an `ERRATA.md` in case of error, and a "bridge" run that replays the reference configuration on the old and the new major version.

## 3. Keeping a test set aside

**The risk.** Every time a decision rests on the test set, it loses a little of its value: by keeping what works on it, we learn its peculiarities.

- Dwork et al. (2015, *The reusable holdout*) formalize it: adaptive reuse of a test set biases the estimates, and only limited, noisy access preserves it. Blum and Hardt (2015, *The Ladder*) apply the same idea to Kaggle leaderboards.
- Recht et al. (2019) rebuilt a new test set for ImageNet: every model loses 11 to 14 points, but their ranking is preserved. Roelofs et al. (2019) find little overfitting in 120 Kaggle competitions, because the private set is read only once.
- Automatic prompt tuning overfits quickly: the gains of OPRO and similar methods on the tuning set exceed those on the held-out set by 5 to 20 points.

**What QuizTonic does.** The 9 documents seen during tuning are in `dev`; the manifest refuses to load a `tuning_exposed` document in `test`. `quiztonic bench run --tier test` requires `--reason` and refuses beyond 3 reads per version (`history.jsonl`). We tune on `dev`, and confirm on `test` only once per milestone.

## 4. Noise: repetitions, intervals, paired comparisons

### 4.1 The same run never gives the same result twice

- **Even at zero temperature.** He and Thinking Machines (2025) get 80 distinct answers out of 1,000 identical calls; the cause is the server's batched computation, which changes the order of floating-point additions. Atil et al. (2024) measure up to 15 points of accuracy difference between "deterministic" runs, Yuan et al. (2025) up to 9 points depending on numerical precision.
- **At QuizTonic,** questions are regenerated at every run: the variance comes from the generator, the verifier and the judge. On `mini` (36 questions), a rate of 27% has a standard deviation of 7.4 points per run, and the difference between two runs a standard deviation of 10.5 points (`TUNING.md`).
- **Repeating runs** (Miller, 2024, *Adding error bars to evals*) reduces the variance due to sampling the answers, not the variance due to the choice of documents. More documents beat more repetitions, once two or three repetitions are done.

### 4.2 The right intervals for small samples

- **Proportions: Wilson interval**, not the normal approximation (Brown, Cai and DasGupta, 2001). Bowyer et al. (ICML 2025) restate it for LLM evaluations: below a few hundred data points, the "± 1.96 standard deviations" interval covers poorly, especially near 0% or 100%.
- **Questions from the same document are correlated.** If a document is hard, all its questions are. The cluster effect inflates the variance by a factor DEFF = 1 + (m − 1) × ICC: with 10 questions per document and an intra-document correlation of 0.1, DEFF is 1.9. We therefore compute intervals **per document**: a t interval with G − 1 degrees of freedom (G documents), and a bootstrap resampling documents. With few clusters, "cluster-robust" tests reject too often (Cameron and Miller, 2015): the verdict requires **both** intervals to exclude zero.
- **Compare by pairing.** The plan is deterministic and seeded: a document receives the same zones in both runs. So we compare document by document (candidate − reference), which removes the variance due to documents. For questions paired one to one, the mid-p McNemar test (Fagerland et al., 2013); for continuous metrics, the paired bootstrap (Koehn, 2004). Dror et al. (2018) give the choice of test by metric.

### 4.3 What a run can detect (power)

Card et al. (2020) show that most comparisons in NLP lack power. Minimum detectable difference between two runs, 5% risk, 80% power:

| Base rate | Questions | Independent | Paired (ρ = 0.5) | Independent, clusters (ICC 0.1) |
|---|---|---|---|---|
| 95% (delivery) | 182 (`dev`) | 6.4 points | 4.5 points | 8.8 points |
| 95% | 364 (`full`) | 4.5 points | 3.2 points | 6.2 points |
| 27% (first-pass rejection) | 182 | 13.0 points | 9.2 points | 18.0 points |
| 27% | 364 | 9.2 points | 6.5 points | 12.7 points |

**Consequence.** The `smoke` tier (28 questions) sees only breakdowns (more than 15 points). A 3-point gap in delivery is visible only paired on `full`, or with repetitions. We do not conclude on a gap of a few points measured once.

### 4.4 Several metrics, several chances of a false alarm

Six metrics each tested at 5% give a 26.5% chance that at least one fires wrongly. The Holm correction handles this on p-values. QuizTonic keeps a simpler rule: a regression requires both an interval that excludes zero **and** a gap beyond a threshold set in advance. Only 4 rules block; cost, latency and first-pass rejection only warn. The residual risk is accepted and written here.

### 4.5 Latency

The p95 of 25 requests cannot be bounded: it is the second slowest. Latency is compared as a median per document, with a wide relative threshold (+20%) that does not block.

## 5. Contamination: has the model already read the document?

- **Models memorize.** Carlini et al. (2021, 2023) extract whole passages of training data; Chang et al. (2023, *Speak, Memory*) show that GPT-4 knows widely circulated public-domain books by heart; Cooper et al. (2025) confirm it on open models. The BIG-bench canary, a string meant to exclude the set from training corpora, was found in GPT-4.
- **Detecting contamination is hard.** Membership inference attacks do barely better than chance on LLMs (Duan et al., 2024). Guided completion (Golchin and Surdeanu, 2024), the TS-Guessing test (Deng et al., 2024) or Min-K% (Shi et al., 2024) give hints, not proof.
- **The strongest defence is the date.** LiveBench (White et al., 2025) uses only questions later than the models evaluated. Counterfactual tasks (Wu et al., 2024) and invented facts prevent answering from memory. An "options only" baseline reveals guessable multiple-choice questions: Balepur et al. (2024) beat chance on 11 of the 12 sets tested without showing the question.
- **Training cutoffs** of the reference models: Claude Haiku 5.5, June 2026; gpt-oss-120b, June 2024; Gemini 4 Hydrogen, not published.

**What QuizTonic does.** Each document has a level, from C0 (written for QuizTonic) to C3 (widely reproduced online), and the reports present results by level. 6 documents are later than June 2026 (C1). The texts with invented facts measure guessability. `acl-en-bert` serves as a probe: a jump on that document alone signals memory. A gap between C0/C1 and C3 is a signal to dig into, not proof (Kaushik and Lipton, 2018: a model can succeed while barely reading).

## 6. The LLM judge, calibrated on human labels

### 6.1 Known biases

- **Position:** a judge often prefers the first answer presented; GPT-4 stays consistent when the order is swapped in only 65% of cases (Zheng et al., 2023).
- **Self-preference:** a model recognizes and favours its own texts (Panickssery et al., 2024). Hence QuizTonic's rule: generator, verifier and judge from different families.
- **Criteria drift:** while looking at the outputs, human evaluators change their criteria (Shankar et al., 2024, *Who validates the validators?*). A frozen guide and a record of the added rules are needed.
- **Percentage agreement misleads** (Thakur et al., 2024, *Judging the judges*): a judge can reach high agreement with badly ordered scores.

### 6.2 How to measure agreement

- **When defects are rare, kappa collapses and percentage agreement flatters.** With 100 questions, a kappa measured at 0.75 has an interval of ± 0.15 if 27% of the questions are defective, and of ± 0.45 if only 5% are. A judge that always says "correct" gets 95% agreement in the second case.
- **So we report** the percentage, Cohen's kappa, Gwet's AC1 (more stable when one class dominates) and above all **TPR** (share of defects detected, target ≥ 0.80) and **TNR** (share of good questions accepted, target ≥ 0.90), with their Wilson interval.
- **Correcting the judge's rates.** Knowing TPR and TNR, the Rogan-Gladen correction (1978) estimates the true defect rate from the observed rate. Prediction-powered inference (Angelopoulos et al., 2023; Boyeau et al., 2025) combines a small labelled set and many judge scores for a valid interval; Lee et al. (2025) show how to allocate the calibration labels.

### 6.3 How to annotate

- **Blind.** Showing an LLM's suggestion anchors the annotator on it (Schroeder et al., 2025; Choi et al., 2024). The annotation page shows neither the key, nor the verifier's verdict, nor the judge's score.
- **How many.** Husain and Shankar recommend 100 to 200 labels per failure mode. 110 questions, half rejected by the verifier, over-representing rejections on the key: about 50 expected defects, enough to estimate the TPR to ± 0.11.
- **Time.** 2 to 3 minutes per question for an annotator discovering the document, about 75 seconds with QuizTonic's page (document, search and cited passages on screen): 2 h 15 for 110 questions.
- **Two annotators.** Claude annotates the same questions without seeing the human labels; the maintainer adjudicates only the disagreements. We get inter-annotator agreement without doubling the maintainer's time.
- **Two batches.** The maintainer asked for readable documents, in fields they know. Their 110 questions therefore come from a list of documents fixed before the run (simple texts, computing, AI for the general public, cybersecurity, economics, entrepreneurship, geopolitics). Claude also annotates 110 questions from the other documents, marked "LLM-only annotator". Two biases to keep in mind: maintainer-Claude agreement measures Claude's reliability on easy texts, not on law or medicine; and Claude judges questions written by another Claude model, which can make it lenient. The verifier's measurements are given per batch.

### 6.4 Since benchmark 1.2.0: a reference made by models

The maintainer will not annotate by hand. §6.3 remains the recommended practice; here is what replaces it, and what we lose.

- **An annotator stronger than the system measured.** Claude, with extended reasoning and the whole document, annotates the 220 questions written by Haiku and judged by `gpt-oss-120b`. A strong LLM judge reaches, with humans, an agreement close to that of humans among themselves (Zheng et al., 2023), but it keeps its biases (§6.1).
- **A second opinion from another family.** Mistral Large annotates the same questions: self-preference (Panickssery et al., 2024) affects Claude, which judges another Claude, not Mistral. Disagreements on the defect verdict are adjudicated by a Claude pass that reads both justifications without knowing which comes from whom (position bias, §6.1), and marked "low confidence".
- **An indirect human anchor.** Claude also annotates, blind, 200 Belebele questions whose answer was checked by people. Its score there bounds its reliability, on short passages.
- **Result** (`evals/results/bench-v1/REFERENCE.md`, §3.6 and §3.7). Claude and Mistral agree on 98% of option labels, but hardly at all on defective questions (kappa 0.19: Claude sees 12, Mistral 6, 2 in common). Adjudication sided with Claude 14 times out of 14: the second opinion points to debatable cases more than it corrects. On Belebele, Claude finds the correct answer 97.5% of the time, but would wrongly flag nearly one good question in five: its errors lean towards severity.
- **What we lose.** No human check on QuizTonic's questions: an error shared by Claude and Mistral goes through. The verifier's TPR and TNR are therefore given "according to the LLM reference", by confidence level. About ten questions checked by a person, taken from the low-confidence cases, would consolidate the reference (optional).

## 7. Models change under our feet

- **Same name, different model.** Chen, Zaharia and Zou (2023) measure GPT-4 going from 84% to 51% success on a task between March and June 2023, under the same name. OpenRouter has retired more than 70 models. An open model is served by several providers, with different quantizations and settings: on AIME 2025, gpt-oss-120b scores from 93.3% down to 36.7% depending on the provider. Cai et al. (2025) detect model substitutions at some providers. OpenRouter launched the "Exacto" endpoints to limit this variance on tool calls.
- **OpenRouter's levers:** `provider.order` (ordered list of providers), `allow_fallbacks: false` (no silent fallback), `require_parameters: true` (providers that honour every parameter), `quantizations` (accepted precisions). The response and the `/generation` API state the provider that served the call (`provider_name`).
- **What QuizTonic does today.** Each run records the model identifiers, the reasoning level, the prompt versions, the configuration hash and the commit. **Not yet recorded:** the provider that served each call and its quantization. This is the main reproducibility gap: a gap between two gpt-oss-120b runs can come from a change of provider. Proposed next step: record `provider_name` per task in the report, then, for benchmark runs, pin the verifier's provider order without fallback.
- **Re-baseline rule.** A new model, a newly pinned provider or a retired model: we redo a `full` reference (with repetitions if the budget allows) before any comparison. A comparison only makes sense between runs of the same core and the same configuration, apart from the variable studied.

## 8. Regression thresholds

| Rule | Type | Threshold | Blocks |
|---|---|---|---|
| Valid citations | absolute, on the candidate | 100% | yes |
| Delivery rate | absolute, on the candidate | at least 95% | yes |
| Document errors | absolute, on the candidate | 0 | yes |
| Delivery | paired | − 3 points | yes |
| Coverage | paired | − 5 points | yes |
| Exact key (judge) | paired | − 3 points | yes |
| Faithfulness (judge) | paired | − 3 points | yes |
| First-pass rejection | paired | + 5 points | no |
| Cost per delivered question | paired, relative | + 10% | no |
| Latency | paired, relative | + 20% | no |

- **Verdict.** "Regression" when the gap exceeds the threshold and the interval excludes zero; "inconclusive" when it exceeds the threshold without the interval excluding zero. In that case, we add runs, at most 3 on each side, a number decided before looking. We do not rerun until it passes.
- **When to run what.** This is the practice of Anthropic (*Demystifying evals for AI agents*, January 2026; *A statistical approach to model evaluations*, 2024) and of Braintrust:
  - the free offline tests at every change;
  - `smoke` on a PR that touches generation;
  - `dev` to decide between two settings;
  - `test` and `full` at milestones.

## 9. LangSmith: what we use, what we don't

| Feature | What it does | Use in QuizTonic |
|---|---|---|
| Datasets, versions and tags | Every change creates a version; a tag marks a milestone; `as_of` reads a past version | The source of truth remains git (files and fingerprints). The LangSmith dataset carries the fingerprint of the manifest and of the tier in its name (`quiztonic-bench-v1-<tier>-<fingerprint>`): never modified, a new one is created if the manifest changes. |
| Splits | Named subsets of a dataset | Replaced by one dataset per tier, so that the `test` read rule goes through the CLI |
| Experiments, `num_repetitions` | A run of the system on a dataset, repeatable | Each `bench run` creates an experiment named `bench-v1-<tier>-<config>`; `--repeat` makes distinct runs, each recorded in `history.jsonl` |
| Experiment comparison | Side-by-side table, for example | Human reading of the traces; the statistical verdict comes from `quiztonic bench compare` |
| Annotation queues (single and pairwise, several reviewers) | Human review of runs with a rubric | Set aside for the verifier reference: 4 options with three values and searching a document of 80 pages are slow there, and the key would be visible in the trace. Useful later to compare two configurations pairwise. |

Sources: LangSmith documentation, *Evaluation concepts* (versions, tags, splits), *Repetition* (`num_repetitions`), *Annotation queues* (single and pairwise queues, December 2025).

## 10. Evaluating multiple-choice questions

- **Quality rubrics** (QGEval, Fu et al., 2024) separate fluency, relevance, correct answer, plausible distractors, answerability from the text. QuizTonic mainly measures the last three.
- **Rules versus LLM.** Moore et al. (2023) detect writing flaws in multiple-choice questions at 91% with rules, against 79% with GPT-4: the deterministic prechecks (`checks.py`) remain useful alongside the verifier.
- **Distractors.** In real nursing exams, only 52% of distractors are "functional", chosen by at least 5% of candidates (Tarrant et al., 2009). The distractor plausibility measured by the judge is therefore an estimate, to be confirmed with real students after launch.

## 11. Summary: from practice to code

| Practice | Implementation | Where |
|---|---|---|
| Frozen, versioned set | Folder per major version, SHA-256 per file, pinned `SHA256SUMS` | `evals/datasets/bench-v1/`, `tests/unit/test_bench_freeze.py` |
| Immutable copy | Archive of the downloads in a GitHub release | `quiztonic bench pack`, `make bench-fetch` |
| Datasheet and history | README, CHANGELOG, LICENSE, ERRATA | `evals/datasets/bench-v1/` |
| Test set kept aside | 3 reads per version, reason required | `evals/bench/run.py`, `history.jsonl` |
| Frozen ingestion | Fingerprint of the extracted text per file | `make bench-check`, `evals/results/bench-v1/ingestion.json` |
| Pins of each run | Set, core, commit, models, prompts, seed, budget | `evals/results/bench-v1/runs/*.json` |
| Intervals and paired comparison | Wilson, t per document, bootstrap per document | `evals/bench/stats.py`, `quiztonic bench compare` |
| Regression thresholds | In the manifest, applied by the CLI | `manifest.yaml`, `evals/bench/compare.py` |
| Contamination | Levels C0 to C3, results by level, probe | manifest, run report |
| Calibrated judge | Blind annotation, agreement, TPR and TNR | `quiztonic bench annotate-*`, `agreement` |
| Budget | Estimate before the run, stop at the budget | `quiztonic bench estimate`, `--budget-usd` |
| Procedure for Claude | Project skill and rules | `.claude/skills/benchmark/SKILL.md`, `CLAUDE.md` |

## 12. Sources

**Dataset governance**
- Gebru et al. (2021), *Datasheets for Datasets*, Communications of the ACM 64(12).
- TensorFlow Datasets, *Dataset versioning* (documentation); MLCommons, *Croissant* (specification); EleutherAI, *lm-evaluation-harness* (task versions).
- Liang et al. (2023), *Holistic Evaluation of Language Models*, TMLR.
- Gema et al. (2024), *Are We Done with MMLU?*, arXiv:2406.04127.
- OpenAI (2024), *Introducing SWE-bench Verified*; abandonment of SWE-bench Verified (February 2026).
- Rein et al. (2023), *GPQA* (canary and password-protected archive).
- Pew Research Center (2024), *When Online Content Disappears*.
- Briney (2024), on the loss of research data.
- GitHub (2025), immutable releases; Zenodo, preservation policy.

**Test set and overfitting**
- Dwork et al. (2015), *The reusable holdout*, Science 349.
- Blum and Hardt (2015), *The Ladder*, ICML.
- Recht et al. (2019), *Do ImageNet Classifiers Generalize to ImageNet?*, ICML.
- Roelofs et al. (2019), *A Meta-Analysis of Overfitting in Machine Learning*, NeurIPS.
- Yang et al. (2024), *Large Language Models as Optimizers* (OPRO), ICLR.

**Statistics of evaluations**
- Miller (2024), *Adding Error Bars to Evals*, arXiv:2411.00640.
- Bowyer et al. (2025), *Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints*, ICML (position).
- Brown, Cai and DasGupta (2001), *Interval Estimation for a Binomial Proportion*, Statistical Science 16(2).
- Cameron and Miller (2015), *A Practitioner's Guide to Cluster-Robust Inference*, Journal of Human Resources 50(2).
- Fagerland, Lydersen and Laake (2013), *The McNemar test for binary matched-pairs data*, BMC Medical Research Methodology.
- Koehn (2004), *Statistical Significance Tests for Machine Translation Evaluation*, EMNLP.
- Dror et al. (2018), *The Hitchhiker's Guide to Testing Statistical Significance in NLP*, ACL.
- Card et al. (2020), *With Little Power Comes Great Responsibility*, EMNLP.
- He and Thinking Machines Lab (2025), *Defeating Nondeterminism in LLM Inference*.
- Atil et al. (2024), on the non-determinism of "deterministic" settings.
- Yuan et al. (2025), *Give Me FP32 or Give Me Death?*, on numerical precision and reproducibility.
- Anthropic (2024), *A statistical approach to model evaluations*; Anthropic (2026), *Demystifying evals for AI agents*.

**Contamination**
- Carlini et al. (2021), *Extracting Training Data from Large Language Models*, USENIX Security; Carlini et al. (2023), *Quantifying Memorization Across Neural Language Models*, ICLR.
- Chang et al. (2023), *Speak, Memory: An Archaeology of Books Known to ChatGPT/GPT-4*, EMNLP.
- Cooper et al. (2025), on extracting books memorized by open models.
- Duan et al. (2024), *Do Membership Inference Attacks Work on Large Language Models?*, COLM.
- Golchin and Surdeanu (2024), *Time Travel in LLMs: Tracing Data Contamination*, ICLR.
- Deng et al. (2024), *Investigating Data Contamination in Modern Benchmarks*, NAACL.
- Shi et al. (2024), *Detecting Pretraining Data from Large Language Models* (Min-K%), ICLR.
- White et al. (2025), *LiveBench*, ICLR.
- Wu et al. (2024), *Reasoning or Reciting?*, NAACL.
- Balepur et al. (2024), *Artifacts or Abduction*, ACL.
- Kaushik and Lipton (2018), *How Much Reading Does Reading Comprehension Require?*, EMNLP.

**Judges and annotation**
- Zheng et al. (2023), *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, NeurIPS.
- Panickssery et al. (2024), *LLM Evaluators Recognize and Favor Their Own Generations*, NeurIPS.
- Shankar et al. (2024), *Who Validates the Validators?*, UIST.
- Thakur et al. (2024), *Judging the Judges*, arXiv:2406.12624.
- Rogan and Gladen (1978), *Estimating prevalence from the results of a screening test*, American Journal of Epidemiology.
- Angelopoulos et al. (2023), *Prediction-powered inference*, Science; Boyeau et al. (2025), *AutoEval Done Right*.
- Lee et al. (2025), on allocating a judge's calibration labels.
- Schroeder et al. (2025), on LLM-assisted annotation; Choi et al. (2024), on annotator anchoring.
- Husain and Shankar, *AI Evals for Engineers and PMs* (course and FAQ).
- Gwet (2008), *Computing inter-rater reliability and its variance in the presence of high agreement*, British Journal of Mathematical and Statistical Psychology.

**Models served by API**
- Chen, Zaharia and Zou (2023), *How Is ChatGPT's Behavior Changing over Time?*, arXiv:2307.09009.
- OpenRouter, *Provider Routing* documentation and `/generation` API; *Exacto* announcement (2025).
- Cai et al. (2025), on detecting model substitution by API providers.

**Multiple-choice questions**
- Fu et al. (2024), *QGEval*, EMNLP.
- Moore et al. (2023), *Assessing the Quality of Multiple-Choice Questions Using GPT-4 and Rule-Based Methods*, EC-TEL.
- Tarrant, Ware and Mohammed (2009), *An assessment of functioning and non-functioning distractors in multiple-choice questions*, BMC Medical Education.

**LangSmith** (docs.langchain.com, consulted on 2026-12-03)
- *Evaluation concepts*, section *Dataset organization* (splits, versions, tags).
- *Repetition* (`num_repetitions`).
- *Annotation queues* (single and pairwise queues, several reviewers).
- API *datasets/{id}/version* (`as_of`, tags).
