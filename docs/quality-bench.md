# Quality bench and reading bench

This page covers how QuizTonic measures itself: the **quality bench**, a frozen set of documents that generates quizzes and measures their quality, and the **reading bench**, which checks how files are read, with no model and no cost. It says why the quality bench is frozen, how it is split and tiered, what it measures, how to read and compare a run, the commands, the replay tools, the reference results and the known limits. Guide sections: [The two benches](README.md#the-two-benches) and [Reading a result](README.md#reading-a-result).

Related pages:

- **Method and sources:** [research/benchmark-strategy.md](research/benchmark-strategy.md); choice of the documents: [research/benchmark-v1-audit.md](research/benchmark-v1-audit.md).
- **Datasheet of the documents:** [`evals/datasets/bench-v1/README.md`](../evals/datasets/bench-v1/README.md) (not repeated here).
- **Procedure for an agent:** the project skill `.claude/skills/benchmark`.
- **Results:** every run in [`evals/results/bench-v1/HISTORY.md`](../evals/results/bench-v1/HISTORY.md), the conclusion documents in [`evals/results/README.md`](../evals/results/README.md), the current references in [status.md](status.md).
- **Design choices:** C-25 (frozen bench), C-37 (two benches), and the others cited below, in [decisions.md](decisions.md).

> **In brief**
>
> - **What it is for:** telling whether a change of prompt, model or setting makes QuizTonic better, worse or no different, on 33 documents that never change.
> - **Day to day:** the free tests on every change; the quick test (under $0.10) to check nothing breaks; the `dev` split (about $0.45) to measure ([costs](#splits-and-tiers)); then the comparison, which says whether the gap is larger than chance.
> - **What version 1 says:** 99 % of the requested questions are delivered, and 2 % of the delivered questions have a defect according to the reference. But 4 questions in 5 can be guessed without reading the document, where chance would give 1 in 4.
> - **How far to trust the reference:** it is made by models (Claude, checked by Mistral), not by people. Claude rarely gets the correct answer wrong, but it is severe: some of the defects it flags are probably false alarms.
> - **Further:** key figures in [Reference results](#reference-results-version-1), decisions still open in [What remains to decide](#what-remains-to-decide).

## Names

- Since 2026-12-04 (C-37) the benchmark is called the **quality bench**: it generates quizzes and measures their quality. Its neighbour, the **reading bench**, only checks how files are read ([Reading bench](#reading-bench)).
- The folder and its runs keep the name `bench-v1`, which the pins, the history and the fingerprints reference.
- The former eval suites `mini`, `fiction` and `long`, `quiztonic eval` and `quiztonic benchmark` are retired (C-37): their documents are, byte for byte, in the quality bench's `dev` split, and every measurement goes through it ([History of the retired tools](#history-of-the-retired-tools)).
- Former command names (`quiztonic bench …`, `make bench-…`, `make corpus`, `make corpus-check`, `make bench-check`, `make eval`) were removed on 2026-12-08.

## Why a frozen bench

- Changing a prompt or a model can improve one thing and damage another. Telling which needs a **ruler that does not move**: the same documents, the same requested questions, the same calculations, at every measurement. The bench is that ruler.
- It answers one question: **does this change make QuizTonic better, worse, or no visibly different?** It is not meant to compare QuizTonic with other tools.
- The quality reference is this frozen set, no longer the `mini`, `fiction` and `long` suites, which were used for tuning (C-25).

## What is measured

For each delivered question:

- **Is the correct answer right?** Does the document really establish it?
- **Are the wrong answers really wrong?** A wrong answer that the document confirms, or does not let the reader rule out, makes the question unfair.
- **Does the quote prove the answer?** The quoted passage must exist in the document (checked at 100 %, no exception) and be enough to justify the answer.

For each quiz:

| Metric | In plain words |
|---|---|
| Coverage | The share of the document's parts that have at least one question (Coverage@N). |
| Guessable questions | The share of questions a model answers right **without reading the document**. Too high, and the quiz tests common sense more than reading. |
| Delivered questions | The share of requested questions that arrive. A question the verifier refuses is redone; if time runs out, it is missing. |
| First-pass refusal | The share of questions the verifier refuses the first time. Each refusal costs a new attempt. |
| Cost per question | In dollars, everything included: generation, verification, passage search. |
| Duration | The time for a whole document, and above all the usual worst time (95 % of documents do better). |

For the verifier itself, **errors planted on purpose**: take questions it accepted, damage them deliberately, and have it read them again. Three kinds of error:

- the intended correct answer replaced by a wrong one;
- a wrong answer replaced by a true statement;
- the quoted passage replaced by its neighbour in the document ("shifted quote").

The count of errors it catches is the measure ([Replay tools](#replay-tools)).

### What the per-document evaluator computes

- **Execution:** the per-document evaluator (`evals/runner.py`), which `quiztonic quality run` calls for each document of a tier, calls `QuizService` directly, without HTTP. Until 0.27 it was `quiztonic eval --suite mini`.
- **Deterministic metrics,** from the same structures as the product's report: valid citations, Coverage@N, delivery rate, first-pass refusal, cost, latency.
- **Judge scores** (`judge`), criterion by criterion, on each delivered question; exact key and faithfulness are calibrated (C-28; see [The judge](#the-judge)).
- **Instrumentation (C-18, C-19):**
  - the JSON keeps, for each slot, the history of failed attempts (reasons and rationales, plus the candidate question when the attempt is refused on its content; it is absent when a model or embeddings call failed), and the delivered questions;
  - the report breaks refusals down by reason and by difficulty, and gives the cost per delivered question and the tokens per task.
- **Anchoring** (C-45; `evals/anchoring.py`, `totals.anchoring_by_difficulty`), by difficulty:
  - the share of delivered questions where each correct answer has at least half of its content words in one of its quotes, and the share where all of them are;
  - content words: words of at least three letters, outside function words, compared on their first five letters, plus numbers; the quote that supports the option, otherwise any quote;
  - an easy question reuses a quoted sentence, a medium one rephrases. It is a difficulty indicator, not a check: it does not catch wrong questions. Earlier runs read back with an empty anchoring.
- **Level indicators** (C-48; report section "Level indicators (free)", `totals.level_features_by_difficulty`), by difficulty:
  - the share of questions whose quotes supporting the correct answer come from a single passage, or from two or more distinct passages (`DocumentReport.answer_passages`, recorded during the run; empty for earlier runs);
  - the share of **rephrased** questions, whose stem and each correct answer reuse at most four consecutive words of the quoted extracts, words with digits and proper nouns aside (`copied_run`, mark (a) of the definition of "medium");
  - indicators, not prechecks: a medium question may reuse words if it carries a relation, an application or a link between sentences.
- **Repeats:** `--repeat N` launches N runs in a row (`…_r1` to `…_rN`); `quality compare` aggregates the repeats with an interval. Until 0.27, `eval` also wrote a mean / min / max summary (`…_xN`).

## The documents

- **33 documents, 364 requested questions.** 25 in French, 8 in English, from 2 to 86 pages.
- **Varied fields:** law, medicine and pharmacy, chemistry, physics, economics, management, history, sociology, computer science, cybersecurity, artificial intelligence, plus school lessons and official texts.
- **Several formats:** text, Markdown and PDF today; the same content also exists as Word, PowerPoint, HTML, scanned PDF, OpenDocument and EPUB, to measure the effect of the format.
- **Open licences only,** recorded for each file: public domain, CC0, CC BY, Licence Ouverte, and CC BY-SA for data. Never a personal document.

Two choices matter most:

- **Recent documents.** Most added documents were published in 2025 or 2026, after the models' training period. A model that had already read them could answer from memory and skew the measure.
- **Texts with invented facts.** Three lessons describe places, laws and dates that do not exist. On them, guessing is impossible: only reading lets the reader answer. They show what is guessable elsewhere.

### The data folder

- **One folder per major version:** `evals/datasets/bench-v1/` (33 documents, 364 questions, 75 % in French, 2 to 86 pages), with datasheet, CHANGELOG, LICENSE and `manifest.yaml`.
- **Pins:** the manifest pins each file by SHA-256 and size.
- **Main file and variants:** a document has a main file readable today (text, Markdown, PDF) and variants: original exports or files generated (DOCX, PPTX, HTML, scanned PDF) from the same content, to measure the effect of the format in P1.
- **Downloads** (`downloads/`, ignored by Git) come, in order, from the corpus, from the archive of the GitHub release `bench-v<N>` (immutable copy), then from the versioned original URL, and are kept only if their SHA-256 matches.
- **Contamination level** of each document: C0 written for QuizTonic, C1 published after the training cut-off of the reference generation model, C2 public but little exposed, C3 widely reproduced.

## Splits and tiers

The documents are split in two sets, like a student who revises on exercises and then sits an exam:

- **`dev`** (16 documents) is for tuning prompts and models, as often as needed. It contains every document already seen during earlier tuning (`tuning_exposed`, which the manifest refuses in `test`).
- **`test`** (17 documents) is never seen during tuning. It is read only at milestones, **at most 3 times per version** (`test_reads_per_version`), with `--reason`, counted in `history.jsonl`. Otherwise, by looking at its results again and again, QuizTonic would end up tuned for it, and it would no longer say anything new.

Tiers: `smoke` (3 documents), `dev`, `test`, `full`. A `dev` run can also read only the `screen` subset (6 documents), a cheap first filter ([below](#screening-subset-stage-1-before-dev)).

```mermaid
flowchart LR
    A["Free<br/>tests, document reading<br/>on every change"] --> B["Quick test<br/>3 documents"]
    B --> S["screen<br/>6 dev documents"]
    S --> C["dev<br/>16 documents"]
    C --> D["Full<br/>33 documents"]
    C -.-> E["test<br/>17 documents<br/>3 times per version"]
```

| Tier | When to run it | Cost |
|---|---|---|
| **Free:** automated tests, file integrity, document reading | On every code change | $0 |
| **`smoke`** (3 documents, 28 questions) | To check a change breaks nothing before measuring | ≈ $0.07 |
| **`dev` subset `screen`** (6 documents, 68 questions) | To screen a model swap or a big prompt change for a large effect before `dev` | ≈ $0.16 |
| **`dev`** (16 documents, 182 questions) | To compare two settings | ≈ $0.43 |
| **`full`** (33 documents, 364 questions) | For a new reference | ≈ $0.85 |
| **`test`** (17 documents, 182 questions) | At milestones only, with a written reason | ≈ $0.43 |

- These costs are the free estimate of 2026-12-08 (`make quality-estimate TIER=…`, `ARGS="--subset screen"` for `screen`), from the cost per question of the default configuration's last run (`2026-12-07_dev_f529e94b_nojudge`, $0.0023 per question), without the judge. They are the single source of the tier costs: other pages link here. Run the estimate again before a measurement; a profile (`--profile hard-single`) or another model changes it.
- The quality judge adds about $0.024 per question: about $4.4 for `dev`, $8.7 for `full`, 10 times the cost of generation. It does not run by default ([The judge](#the-judge)).
- Every paid command requires a spending cap and stops when it is reached.

### Request profiles: measuring one kind of question

The frozen manifest sets, document by document, the requested questions: their number, and a mix of difficulties (20 to 30 % easy) and types (about 30 % `multiple`, with several correct answers). This mix never moves, since the folder is frozen. The quality phase starts with **easy single-answer questions**, and moves on only once they are good. To measure them alone without touching the folder, a run can take a **profile** (C-39; `evals/bench/profiles.py`):

- `mixed` (default): the bench's mix, as is;
- `easy-single`: only easy single-answer questions, the first step of the quality phase ([research/quality-phase.md](research/quality-phase.md));
- `medium-single` and `hard-single` (C-48): likewise, only medium or only hard single-answer questions ([research/difficulty-levels.md](research/difficulty-levels.md)).

How profiles behave:

- `quality run --profile <name>` replaces, for the whole run, each document's distribution of difficulties and types, and keeps its number of questions, its focus, its language and its seed. Example: `make quality-smoke ARGS="--profile easy-single"`.
- The run records its profile: `pins.profile`, run name `<date>_<tier>-<profile>_<config>…` outside `mixed`, report header, a column of `HISTORY.md`. Runs made before profiles read as `mixed`.
- `compare` refuses two profiles (exit code 2), as it refuses two read texts: they did not ask the same questions.
- The replays (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`) and `baseline-compare` refuse, before any call, to read runs of two profiles together. A replay's profile is that of the runs it reads; the plain-LLM baseline follows the manifest, so `mixed`.
- `estimate --profile` takes the cost per question of the last run of the same configuration and profile, otherwise of another profile of the same configuration, and says so.
- A profile's definition never changes once a run has used it (pinned by a test): another mix takes another name.

### Screening subset: stage 1 before `dev`

A model swap or a large prompt change costs $2 to $5 to measure on the whole `dev` split, judge or repeats included. Most ideas tried this way turn out worse or no better. Since C-60, a cheaper **first stage** runs the same configuration on a fixed **subset** of six `dev` documents, `screen` (68 questions of 182, [cost](#splits-and-tiers)), to see whether a large effect shows; only a promising idea goes on to the full split (`evals/bench/subsets.py`).

The six documents cover the strata that matter: two short courses (French and English), the English invented-fact fiction (the only guessability test immune to world knowledge), a 20-question history book, technical lecture notes and a long practical guide. Five are PDFs. The list never changes once used (pinned by a test): another list takes another name. Reasons, noise and cost: [`evals/results/bench-v1/SCREEN.md`](../evals/results/bench-v1/SCREEN.md).

How it works:

- `make quality-screen` (`quality run --tier dev --subset screen --budget-usd …`; `ARGS=` as for the other tiers, `--profile` included). `make quality-estimate TIER=dev ARGS="--subset screen"` prices it.
- The run records its subset: `pins.subset`, run name `<date>_dev-screen[-<profile>]_<config>…`, report header, `dev (screen)` in the Tier column of `HISTORY.md`.
- **Free baseline.** `compare --subset screen` (`make quality-compare … SUBSET=screen`) first restricts every run to the six documents: a stored full `dev` run of the baseline configuration serves as the screening baseline, and nothing is paid for it. For the current defaults it is `2026-12-07_dev_f529e94b_nojudge`. Without `--subset`, `compare` refuses a screening run against a full run (exit code 2), and the replays and `baseline-compare` refuse to read them together.
- **Stage 2 is mostly free for the screened documents.** The full `dev` run of the same configuration replays their calls from the response cache: it pays roughly the other ten documents (about $0.28 instead of $0.43 for the current defaults). Change nothing between the two stages, keep the cache on, and do not count the replayed documents as a second sample.

**Decision rule, fixed before the run.** Screening sees large effects only: its 95 % intervals are 1.5 to 1.9 times wider than `dev`'s, measured on stored repeats: about ±2.5 points on delivery, **±10 points on coverage**, ±13 points on first-attempt rejection, ±23 % on cost per question and ±60 % on latency. Before running, write down the target metric and the limits on cost and latency, then:

- **Drop** the idea when the candidate is clearly worse: a hard gate fails, a blocking `regression`, the target metric worse by more than its width above, or cost or latency beyond the limits written down.
- **Promote** it to a full `dev` run when the target metric improves by more than its width (more than about 10 points of coverage, 13 points of first-attempt rejection) with no blocking regression. The `dev` run, not screening, decides the adoption.
- Otherwise it is **inconclusive**: go to `dev` only if the reasons for the idea are strong, else drop it. Never re-run screening for another draw.
- A verdict label alone is not enough: on nine pairs of identical configurations, screening still gave three non-blocking "regression" or "improvement" verdicts out of 45. Read the size of the gap.
- Not for small prompt tweaks or anything expected to move a metric by a few points: go to `dev` with `--repeat`. Latency against N-7's 90 s is checked on `dev`.

## The reference: who says a question is good?

Checking the verifier needs a reference: for each question, a reliable opinion on each proposed answer. 220 questions written by QuizTonic, accepted or refused by the verifier and drawn from the reference run, were annotated this way.

**No human check in this version.** Annotating 220 questions meant hours of reading. The reference is made by models stronger than the product's, with safeguards:

1. **Claude, with extended reasoning,** reads each document in full and judges each answer: true, false, or impossible to settle from the document. It sees neither the intended correct answer nor the verifier's opinion.
2. **Mistral Large,** from another model family, does the same work on its own. It is an independent second opinion: Claude and the product's generator are both Anthropic models, and could share the same blind spots.
3. **When the two do not reach the same conclusion,** an arbitration pass reads the document and both reasonings, without knowing which came from whom. These questions are marked "low confidence".
4. **Claude's reliability is measured** on 200 public reading questions (Belebele, published by Meta) whose correct answer was checked by people. Claude finds the correct answer 195 times out of 200 (97.5 %). But it is severe: on the 148 affirmative questions, all correct (the others are "Which is not…" questions, counted apart), it marks almost 1 in 5 as defective, most often because it judges a wrong answer impossible to settle from the text. If it tolerated that case, it would mark only 1 in 15.

Each label carries its source and its confidence (`evals.bench.annotate.reference_labels`, a rule fixed before reading the labels). The reference is in `components/verifier/` from version 1.2.0 ([Components](#components)).

**Result.**

- Claude and Mistral give the same label to 98 % of the proposed answers, but do not flag the same questions as defective: Claude sees 12, Mistral 6, 2 of them in common.
- The 14 disagreements were arbitrated, always in Claude's favour: the second opinion changed no verdict.
- The reference therefore counts 12 defective questions out of 220; 204 questions are high confidence, 14 low confidence, 2 in between.
- Given Claude's severity on Belebele, **some of these 12 defects may be false alarms**: 6 of them rest only on a wrong answer judged impossible to settle, and 10 are low confidence.

**What it shows.** The verifier lets few defects through: 2 % of delivered questions. But it refuses many good questions, above all when a wrong answer stays "impossible to settle": the document says neither that it is true nor that it is false.

Hence **rule (b)**, adopted on 2026-12-04 ([verification.md](verification.md)):

- in that case, the question is no longer refused outright;
- a third model, from a family other than the first two, reads the question and its passages without knowing the correct answer; if it finds another defensible answer, the question is refused and regenerated;
- on the 220 questions, the verifier then keeps 83 % of good questions instead of 54 %, and stops 9 defects out of 12 instead of 10;
- the extra defect that gets through is a borderline case: a wrong answer the reference itself cannot settle, low confidence.
- Details: [`evals/results/bench-v1/RULE_B.md`](../evals/results/bench-v1/RULE_B.md).

**The limits, honestly:**

- It is a **model-made reference**, not human truth. The Belebele score says how far to trust it, on short texts.
- **Family bias:** Claude judges questions written by another Claude model. Mistral is a counterweight, but an error both share would get through. And the arbiter is also a Claude: the second opinion points to debatable cases more than it corrects Claude.
- **Recommendation:** have about ten questions checked by a person, later, to consolidate. It is optional; the annotation page stays available.

Sensitivity and specificity, the shares of defective questions a check stops and of good questions it lets through, have floors of 0.80 and 0.90 in the product requirements ([product.md](product.md)).

## The judge

The judge is a Google model that scores delivered questions, for evaluation only, never in the product.

**Calibrated in part (C-28).**

- The judge configuration measured against the annotation reference (N-2, N-3) is pinned in `evals/report.py` (`CALIBRATED_JUDGE`: model, reasoning setting, version of `judge.md`).
- When a run uses it, the reports carry the banner "judge calibrated for exact key and quote faithfulness only": those two rates are measurements; the other three criteria stay indicative and are not an exit criterion.
- Any other judge configuration keeps the banner "judge not calibrated".
- The configuration hash includes the prompt and rubric versions, and the reasoning settings when one is set.

**Scored in turn (2026-12-04)** against the reference and against errors slipped into good questions on purpose:

- **Exact correct answer:** reliable. On `test`, it spots 8 wrong questions out of 8 and wrongly accuses none of the 22 good ones.
- **Quote proving the answer:** reliable, with a reservation. It spots the 11 shifted quotes out of 11 and wrongly accuses only one good question in 45, but almost all these defects were crude.
- **Plausible wrong answers, difficulty, stem understandable on its own:** the reference does not cover them. The judge's scores on them stay indicative.

**Exact key definition.**

- The judge's exact key follows the definition of the product requirements (the options true according to the document are exactly the key; [product.md](product.md)): an undeterminable correct answer fails, an undeterminable wrong answer does not.
- The judge no longer counts a wrong answer that is only "impossible to settle" as an error: rule (b) of the product handles that case. With the former rule, it wrongly accused 15 to 20 % of good questions.
- Exact-key scores judged before 2026-12-04 followed the strict rule and do not compare with later ones.
- Details: [`evals/results/bench-v1/JUDGE_CALIBRATION.md`](../evals/results/bench-v1/JUDGE_CALIBRATION.md).

**When to run it** (C-30): not by default; `quality run` calls it only with `--judge`.

- Turn it on for `dev` when a change can affect answer correctness (generation or verification model or prompt), and for a version's full reference run.
- Reports without the judge are suffixed `_nojudge`, so they never overwrite a judged measurement, and say the judge did not run.

## Running a run

`quality run --tier --budget-usd [--judge] [--repeat] [--reason] [--langsmith] [--no-cache] [--profile]`:

- **Order of checks:** the `test` rule, then the estimate against the cap, then the model catalog. It stops between two documents when spending reaches the cap. The cap applies to the money actually spent.
- **Output:** each run writes `evals/results/bench-v1/runs/<date>_<tier>_<config>[_nojudge][_r<k>].json` and `.md`, and adds a line to `history.jsonl` and `HISTORY.md`. These versioned files are the only source of truth.
- **Pins** in each run: version, fingerprints of the manifest, of `SHA256SUMS` and of the core, read text, commit and clean state, models, reasoning, prompt versions, seed, reason, profile.
- **LangSmith:** off by default (C-29); `--langsmith` gives one trace per document. Since 0.20 no LangSmith experiment is sent automatically; before, `aevaluate` sent one per evaluation as soon as `LANGSMITH_API_KEY` was set (30 in November, without serving a decision). Experiments already sent stay in the LangSmith workspace. To mirror a run on purpose, see [Mirror in LangSmith](#mirror-in-langsmith).

### Read text

- **`pins.ingestion`** (C-34) gives, per document, the SHA-256 of the text ingestion extracts from its main file (the same `text_sha256` as `ingestion.json`, or `error:<code>`), and a fingerprint of the whole, repeated in the run's report and in `history.jsonl`.
- It is computed offline before the first paid call.
- Since 0.27, when OCR is on and the file has pages to read by vision, the document's value also carries `+ocr:<model>:<pages>`: the text of those pages depends on the OCR model, and two runs that read it with different models do not compare.
- Only the text counts, not the passages or sections: segmentation is a setting a comparison can study; the extracted text is the bench's input.

### Recorded reading

- Each document of a run keeps how it was read (`DocumentReport.reading`): the SHA-256 of the text the questions come from and, when OCR read pages of the PDF, its raw transcripts per page. The text itself is not stored: the file is in the bench, and only the pages OCR read depend on a model.
- The commands that read a run again (`replay-verifier`, `retrieval-check`, `answer-check`, `key-rules`, `blind-solve`, `judge-calibrate`, `annotate-page`, `annotate-llm`) rebuild the same document (`evals.replay.recorded_documents`): pages OCR read take back their transcripts, and the text must match the recorded fingerprint.
- Otherwise the command refuses, rather than replaying on other passages: ingestion changed since the run, runs read two different texts of the same document, or a run older than recorded readings read pages by OCR (its OCR text is lost). An older run without OCR reads back with today's ingestion.
- The metrics and the judge of `quality run` also apply to the document as the service read it, OCR included. The service hands this document to the evaluation through the `on_document` hook of `QuizService.generate`, which the API does not use.

### Spending and the response cache (C-30)

- `quality run` replays identical model calls from the response cache (`--no-cache` pays every call).
- The cache key covers the model, the full messages, every request parameter (temperature, reasoning, provider routing) and the structured-output schema; embeddings are replayed the same way.
- Each run `k` of a `--repeat` series has its own space, and each occurrence of an identical request within a run its own sample:
  - running a configuration again replays the run already recorded (a copy, not a new sample, flagged by 100 % replayed calls);
  - `--repeat 2` after a single run pays for run 2 only.
- After a change to the verifier alone, a rerun with the same seed replays every first generation and pays only verification (and what follows from it).
- The key holds neither the tier nor the other documents: a `dev` run replays what `smoke` or a screening run recorded for their documents with the same configuration ([SCREEN.md](../evals/results/bench-v1/SCREEN.md), last section).
- Reports give the product cost, the money actually spent and the replay rate; replayed latency is the recorded duration of each call.

## Reading a result without mistakes

- **A measurement varies on its own.** Two identical runs do not give the same result, as models never answer twice the same way. Between three identical runs, delivered questions varied by about 3 points and first-pass refusals by 6 points.
- **A confidence interval** brackets the true value: "98 % [95 ; 99]" means the true value is very probably between 95 and 99 %. The more questions, the narrower the interval. Reports give results by split, language, contamination and genre, with Wilson intervals.
- **Compare only runs of the same bench version and tier, that read the same text.** When the way documents are read changes (a PDF split differently, for example), runs before and after no longer cover the same text. Each run records a fingerprint of the text it read, and the comparison tool refuses two runs whose fingerprints differ. Runs recorded before the fingerprint existed (8 early `bench-v1` runs, such as `2026-12-04_dev_243cce92_nojudge`) have none: the tool compares them anyway, with a warning. The current references all have one.
- **Compare only runs of the same profile** ([Request profiles](#request-profiles-measuring-one-kind-of-question)): a run of easy questions and a run of the usual mix did not ask the same questions. The comparison tool and the replays refuse to mix them.
- **Compare document by document,** not global averages: each document is its own control, which removes much of the chance.
- **Never conclude on a few points from a single run.** If the gap is small, repeat the measurement (at most 3 times on each side, decided in advance).

### How `quality compare` decides

- **Refusals (exit code 2):** runs of different cores, tiers or request profiles, or whose read text differs, including between the repeats on one side. The refusal names the documents whose text changed. After an ingestion change, a reference recorded before it therefore needs a new run on the current code.
- **Runs older than 0.25,** including the reference `243cce92` measured after the change of line structure (C-32, C-33), do not pin the read text: `compare` accepts them with a warning (error output and report header), and the Git history of `ingestion.json` says whether an ingestion change separates them.
- **Pairing:** since questions are regenerated, it pairs **documents** (seeded plan): mean gap per document, t interval with G − 1 degrees of freedom, and bootstrap by document.
- **Verdict:** both intervals must exclude zero and the gap must exceed the manifest's threshold. Verdicts:
  - `regression` (blocking according to the rule, exit code 1);
  - `inconclusive` (add runs, at most 3 on each side, decided in advance);
  - `improvement`;
  - `stable`;
  - `not measured`.
- **Absolute gates** apply to the candidate alone: citations 100 %, delivery at least 95 %, no document error.

## Comparing with a plain model

What does going through QuizTonic bring, compared with giving the whole document to a model and asking for a quiz? `quality baseline` (C-35) measures it. Conclusions: [`evals/results/bench-v1/PLAIN_LLM.md`](../evals/results/bench-v1/PLAIN_LLM.md).

- **One call per document:** `quality baseline --tier smoke|dev [--model provider/model[@effort]]... --budget-usd`. The whole extracted text, text layer only (`ingest`, without OCR; since 0.27 its `pins.ingestion` therefore names no OCR page, `read_pin`, while a QuizTonic run may read some pages by OCR).
- **The prompt** (`evals/bench/baseline_prompt.md`, outside the configuration fingerprint) is assembled from the product's own rule fragments (since 2026-12-08, C-59): every fragment of `llm/prompts/rules/`, the rules the product's default generation settings append (deciding quotes today), and a final self-review on the verifier's criteria (`llm/prompts/verify/`). Around them, a whole-document framing: the tier's number of questions, distribution of difficulties and types, language, coverage of the whole document, and how the per-passage wording of the rules reads for a whole document. `tests/unit/test_prompt_fragments.py` fails if a product rule is missing. Each baseline report records the assembled prompt's version (`prompt_version`). Before that change the prompt was a hand-written condensed copy of about 500 words (prompt `fb259094ea27`); the baselines made with it are history.
- **Nothing is verified or retried** (except a saturated provider, which costs nothing): this is what a user would receive.
- **Checks afterwards:** the answers go through the product's deterministic checks (`precheck`, quotes searched across the whole text). A question with invalid options or key is not delivered; the other failures (quote not found, correct option without a quote, inverted stem, wrong language) count against the product's contract.
- **Context window:** a document that does not fit the model's window (estimate rounded up) is not sent and is listed.
- **`--dry-run`** (free, no key) shows the selection and the rounded-up estimate per arm: generation, answer test, judge on a sample.
- **`test` is refused.**
- **Output:** each arm writes `evals/results/bench-v1/baselines/<date>_<tier>_<model>_<config>.json` and `.md`, in the `pins` and `report` format of a run, outside `runs/` and the history. `answer-check` reads them as they are; `quality compare` does not apply (another system).
- **`quality baseline-judge --from <run> --sample K --budget-usd`** sends a reproducible sample (spread over the documents) of a run's questions, baseline or recorded QuizTonic run, to the calibrated judge (exact key and quote faithfulness only, C-28).
- **`quality baseline-compare --run ... [--judge ...] [--answers ...]`** (free) lines the systems up in a table.

## Replay tools

They measure a part again on questions already generated, without generating quizzes: much less noise and cost than a new run. `replay-verifier`, `retrieval-check` and `answer-check` read the quality bench runs by default (`--suite bench-v1`); `key-rules` and `blind-solve` take the folder recorded in each run. Runs of the retired suites no longer replay from the working tree: their documents are in the Git history, and their copies in bench-v1 carry other ids. Raw reports go to `evals/benchmark/` by default.

### `replay-verifier`

`quiztonic replay-verifier --from <report.json> --model <model> --budget-usd <cap>` replays the candidate questions recorded in evaluation reports through another verifier, without regenerating, so verifiers are compared on the same questions.

- **Cap:** checked before each verification; one starts only if spending so far plus the mean cost of the finished verifications fits (no estimate before the first). Verifications in progress finish, and the report says the replay was stopped by the cap.
- **Before any verification,** it refuses questions that cite a passage absent from the re-ingested document.
- The suffix assembly adds to the stem of a delivered multiple-answer question is removed before the replay.
- **Invalid output** (wrong option indices) is not a verdict: counted apart from call errors and, like them, excluded from agreement and refusals.
- **Report** (JSON and Markdown): agreement with the original verifier, "n/a" with no verdict, errors, invalid outputs, missed critical refusals with the list of questions, extra refusals, cost per verification.
- **Since 0.44 (C-50):** `--quote-faithfulness` replays with faithfulness judged on quotes alone ([verification.md](verification.md)), `--delivered-only` keeps only delivered questions (not refused attempts) and `--difficulty` (repeatable) only the questions of one level. The file name takes `_quotes`, `_delivered` and the levels, and each outcome keeps the rationale of refused criteria (`criterion_rationales`).

### Planted defects: `replay-verifier --plant`

`quiztonic replay-verifier … --plant <defect>` (repeatable, with `--per-kind`, 50 by default, and `--seed`, 0 by default) measures what the verifier is sure to catch. Instead of replaying the recorded questions, it replays only questions the reference accepted, damaged on purpose:

| Defect | What it does | Expected code |
|---|---|---|
| `wrong_key` | Replaces a correct answer of the key with a distractor's | `key_exact` |
| `true_distractor` | Turns a multiple-answer question into a single-answer one by keeping one correct answer, the other true ones staying among the options | `key_exact` |
| `wrong_passage` | Replaces each cited passage with the nearest neighbour in document order (the next, then the previous, then further) that is not originally cited and contains no quoted extract; a question without such a neighbour is not eligible | `faithfulness` |

- **Draw:** per kind, `random.Random(f"{seed}:{type}")` over eligible items, taking `min(per-kind, eligible)`, so it is reproducible.
- Planted items carry `defect`, `reference_accepted=False` and the expected code.
- **Report:** `defect_detection` (per kind: items judged, detected for any reason, detected with the expected code; errors and invalid outputs excluded) and a "Planted defects" section; the report records `seed` and `per_kind`, and for `wrong_passage` the mean distance, in passages, between each cited passage and its replacement.
- Planted items are replayed alternating kinds (one of each in turn), so a stop by the cap cuts every kind equally.
- Files carry `_plant-<kinds>` in their name, followed by `_s<seed>_n<per-kind>` when the seed or count differs from the defaults, so an existing report is never overwritten.
- **`wrong_passage` detection is a lower bound:** the neighbouring passage may still support the answer (passages overlap by 150 characters and only extracts are excluded, not paraphrases), and the evidence the verifier retrieves across the whole document may contain the original passage.

### `answer-check`: are questions guessable?

`quiztonic answer-check --from <report.json> --model <model> --budget-usd <cap>` asks a cheap model to answer the delivered questions.

- The model passed as argument is the one called, and its catalog entry is checked before any spending.
- **Shuffling:** options are shuffled per question with `random.Random(f"{seed}:{index}")` (`--seed`, 0 by default) and the key renumbered, since questions recorded before shuffling at assembly have their correct answer in A in 63 % of cases. An answer is right when the chosen set equals the key (an index out of range or duplicated makes it wrong).
- The model never sees the key or the explanation, and sees the quoted extracts only under the `cited_sentence` condition (prompt `answer.md`, outside the configuration hash).
- **Conditions** (`--condition`, repeatable; without it, the first two):

| Condition | Calls | Report |
|---|---|---|
| `options_only` | Stem and options alone | Overall accuracy, by type, by difficulty, and for single-answer questions whether the correct answer is the longest option (ties included) or not, to compare with 25 % chance |
| `single_passage` | For each hard question citing at least two distinct passages, one call per cited passage | Number of such questions, how many are solved with at least one passage alone, accuracy per call |
| `cited_sentence` (C-45) | One call per question with a quote, with its quoted extracts alone as passages | Overall and per difficulty. An easy question should be solved this way ([research/quality-phase.md](research/quality-phase.md) §2.3); a failure flags a quote that does not carry the answer |
| `cited_passages` (C-48) | One call per hard question citing at least two distinct passages, with all its cited passages together | Read with `single_passage`, it gives the **necessity indicator**: share of questions solved with all passages and with no passage alone |
| `retrieved_passage` (C-48) | The **hurried reader**: one call per question, with only the passage nearest to the stem (passage index built per document with the product's embeddings, cost counted) | Overall and per difficulty. It should succeed less often from easy to medium to hard: the **order indicator** of the levels ([research/difficulty-levels.md](research/difficulty-levels.md)) |

- The calls of each condition are spread over the whole test (the `single_passage` calls evenly among the `options_only` calls), so a stop by the cap does not remove them all; the report gives the number of questions whose calls were all judged.
- The report warns that an `options_only` score above chance mixes guessability with the model's general knowledge.
- Cap and concurrency as `replay-verifier`; call errors counted apart.
- **Output:** `evals/benchmark/<date>_answer_<model>_<fingerprint>.json` and `.md`; with conditions other than the defaults, the name takes their suffix (`…_cited-sentence`), so a default report is not overwritten.

### `key-rules` and `blind-solve`

- `quiztonic key-rules --runs <report.json> --replay <replay.json> --blind <solver.json>` recomputes offline, with no model call, first-pass refusal, attempts, delivered questions and cost per delivered question under several key rules (strict, (a), (c), (b)), from the recorded verdicts.
- `quiztonic blind-solve --model <model> --budget-usd <cap>` (paid) sends those candidates through the product's blind solver (same prompt, same shuffling, `blind` route) and records its verdict and latency per call.

### `ocr-check`

`quiztonic ocr-check --budget-usd <cap> [--model] [--reasoning] [--set wikisource|synthetic|images|latency] [--case] [--side-px] [--quiz --count N]` (paid) measures OCR through the product's path (`read_pages`, that is `extract_pdf_pages` or, for an image, `read_image`, then `transcribe_pages`, with the same time budget, parallelism and output cap).

- **Character error rate (CER) per page** against a ground truth: the 19 Wikisource pages of `components/ocr/`; the corpus's generated scans, whose truth is the source text; a PDF with vectorized text drawn from a text of the former `mini` suite; set `images`: the corpus's sendable images as they are, including the 19 Wikisource pages as JPEG. Plus cost and duration of each page.
- The CER compares texts after the product's normalization, with case, spaces, table bars and leader dots set aside; a failed page counts as 100 %.
- No response cache: latency is part of the measure.
- `--quiz` generates a full quiz per document and gives OCR's share of its cost and latency.
- The cap is checked before each document, and a report (`evals/results/ocr/`) never overwrites another. Conclusions: [`evals/results/OCR.md`](../evals/results/OCR.md).

## Components

Measurements of separate parts, in `evals/datasets/bench-v1/components/`:

- **`components/verifier/`:** annotation guide; 220 questions drawn from the reference run; from 1.2.0, the model-made annotation reference ([The reference](#the-reference-who-says-a-question-is-good)); verifier reference and judge calibration: TPR, TNR, kappa, AC1, by batch; judge calibration by `judge-calibrate` (C-28).
- **`components/belebele/`** (1.1.0): 100 public reading questions corrected by humans, in French and in English, checked as they are and then with a wrong key slipped in by `plant_defects`. Inverted questions ("Which is not…") are counted apart, as the verifier has no rule for them. The same sample, labelled blind by the main annotator, measures its reliability.
- **`components/ocr/`:** 19 printed pages and their proofread transcription, the CER ground truth; measured by `quiztonic ocr-check --set wikisource`, with generated scans and a latency case; reports in `evals/results/ocr/`, summary in [`evals/results/OCR.md`](../evals/results/OCR.md).

## Comparing models

The model benchmark (F-38) varies one model at a time. It is one quality bench run per configuration (`QUIZTONIC_MODELS__<TASK>=… quiztonic quality run`), compared with the reference by `quality compare`. Its main metric is the cost per delivered question, under quality gates, and reasoning effort is a per-model dimension (C-17).

## Mirror in LangSmith

`quiztonic quality publish RUN... [--yes]` (`make quality-publish`; C-58) copies a recorded run into a LangSmith experiment, generating nothing and calling no model (`evals/bench/publish.py`, one `POST /api/v1/datasets/upload-experiment`, which the SDK does not wrap).

- **Dataset:** one externally managed dataset per bench and tier (`quiztonic-bench-v1-dev`); one row per document, with an id derived from the bench and the document, so a tier's runs line up in the comparison view.
- **Inputs:** id, language, format and requested count, never the text. **Outputs:** the delivered questions, as in the versioned report.
- **Scores:** the document's metrics, judge scores, counts and cost, at most 4 decimals (the endpoint's limit), dollar amounts in thousandths (`*_musd`); tokens and cost per task as run metadata (the endpoint takes no cost field).
- **Timing:** the run keeps no per-document start time: rows are laid end to end from the run's start, each as long as its document took.
- **Safety:** without `--yes` it only prints the trace count; an experiment name already in LangSmith is refused.
- **Cost of keeping:** each row is a long-lived trace (400 days): publish references and milestone runs, not every trial.
- The versioned report stays the measure (C-21, C-25).

## Evolving the bench

- **A frozen version never changes.** `SHA256SUMS` lists the committed files; `tests/unit/test_bench_freeze.py` pins its fingerprint per version and the fingerprint of the **core** (documents, splits, options, fingerprint of the read files, levels, thresholds, seed) per major version. Changing a single character makes the automated tests fail.
- **Adding without changing what is measured** (labels, documentation, a component) gives a minor or patch version: 1.0.0, then 1.1.0, then 1.2.0. Older runs stay comparable.
- **Changing the documents, the requested questions or the thresholds** (anything a run measures) gives a new major version in a new folder, `bench-v2`, linked to the old one by a "bridge" run of the reference configuration.
- **Backup copy:** the downloaded files (about 40 MB of PDFs and documents) are also stored in the GitHub release `bench-v1`, since a link can die. If the repository is recreated, this release must be copied.

## Reading bench

The **reading bench** (C-37) measures how files are read, with no model, network or spending: it calls `ingest()` locally and compares the result with a recorded expectation.

- **Multi-format corpus** (`evals/datasets/corpus/`, datasheet in its `README.md`):
  - `make reading-fetch` downloads the listed files (about 150 files of every format), checks their SHA-256 and generates the synthetic files;
  - `make reading-check` runs each document through the current ingestion and compares with the manifest's `expected.today` (report `results/ingestion_check.md`); an upload becomes the `FileSource` the API would build;
  -, an accepted document with a ground truth (`*.truth.txt` or source text: the whole text; `*.truth.json`: page by page) also gets the character error rate (CER) of the text read, layout and case aside (the OCR bench's function), checked against `expected.today.max_cer` when set;
  - the scripts run under `python -I`, and the files are treated as data;
  - files generated from the texts of the former `mini` suite read their copies in bench-v1.
- **Text of the quality bench's files:** `quiztonic reading check` (`make reading-bench-check`) compares the fingerprint of the text extracted from each readable bench-v1 file with `evals/results/bench-v1/ingestion.json`; a difference flags an ingestion change. Since 0.27, a PDF's fingerprint also lists the pages the product would send to OCR (`ocr_pages`), computed without a call. `--update` records the new fingerprints after an intended ingestion change.
- **Names:** until 0.27, `make corpus`, `make corpus-check` and `make bench-check` (deprecated aliases, removed on 2026-12-08); `check [--update]` moved from `quiztonic bench` to `quiztonic reading check` in 0.28.

## Commands

Quality bench (`quiztonic quality`, `make quality-*`):

| Command | What it does | Cost |
|---|---|---|
| `make test` | All automated tests, including the bench's integrity | $0 |
| `make quality-fetch` (`fetch [--release]`) | Downloads the documents and checks their fingerprints | $0 |
| `make quality-verify` (`verify`) | Checks that nothing changed in the bench | $0 |
| `make quality-estimate TIER=dev` (`estimate`) | Estimates a run's cost (`ARGS="--profile easy-single"` for a profile) | $0 |
| `make quality-smoke` | Quick test, 3 documents (`ARGS="--profile easy-single"`: easy single-answer questions) | [Tiers](#splits-and-tiers) |
| `make quality-screen` | Screening run, 6 `dev` documents, stage 1 before `dev` ([Screening subset](#screening-subset-stage-1-before-dev)) | [Tiers](#splits-and-tiers) |
| `make quality-dev` | `dev` split | [Tiers](#splits-and-tiers) |
| `make quality-test REASON="…"` | `test` split, at milestones | [Tiers](#splits-and-tiers) |
| `make quality-compare BASE=… CAND=…` (`compare`) | Says whether the gap between two runs exceeds chance (`SUBSET=screen`: restricts both sides to the screening documents) | $0 |
| `make quality-publish RUN=…` (`publish`) | Mirrors a recorded run into a LangSmith experiment | $0 |
| `quiztonic quality reference`, `annotate-items`, `annotate-page [--annotator]`, `belebele-sample`, `pack` | Reference and annotation tools | $0 |
| `quiztonic quality belebele --budget-usd` | The verifier alone on the 200 Belebele questions | ≈ $0.16 |
| `quiztonic quality annotate-llm --model --budget-usd` | Annotation by a model of a family other than the generator and the verifier: one call per document, one rationale per question, prompt `annotation.md` outside the configuration fingerprint; a saturated provider (429 from a shared quota) is retried with growing waits | ≈ $0.30 |
| `quiztonic quality belebele-labels` | An annotator's score against Belebele's human key | $0 |
| `quiztonic quality agreement` | Agreement between annotators, verifier quality | $0 |
| `quiztonic quality judge-calibrate --split dev\|test --budget-usd` | Scores the judge against the reference and planted errors (C-28). `test` requires `--reason`; `--model`, `--reasoning`, `--prompt-file` try another judge configuration, refused if it is of the generator's, verifier's or solver's family; `--dry-run` shows the selection and estimate without a call | ≈ $0.85 per split |
| `quiztonic quality judge-report` | Rewrites the readable report of a judge calibration from its JSON | $0 |
| `quiztonic quality baseline --dry-run` | Estimates what the plain-model comparison would cost | $0 |
| `quiztonic quality baseline` | What a plain model produces reading each whole document, without verification ([Comparing with a plain model](#comparing-with-a-plain-model)) | ≈ $0.05 to $0.5 per model |
| `quiztonic quality baseline-judge` | The judge on a sample of a run's questions | ≈ $0.024 per question |
| `quiztonic quality baseline-compare` | Side-by-side table of QuizTonic and the plain models | $0 |

Reading bench, free and offline:

| Command | What it does | Cost |
|---|---|---|
| `make reading-bench-check` | Shows what changed in the reading of the quality bench's documents | $0 |
| `make reading-fetch` | Downloads the multi-format corpus (about 150 files of every format) and builds its synthetic files | $0 |
| `make reading-check` | Reads the whole corpus and compares with the expected result | $0 |

Replay tools: `replay-verifier`, `retrieval-check`, `answer-check`, `key-rules` (free, offline), `blind-solve`, `ocr-check` ([Replay tools](#replay-tools)).

## Reference results (version 1)

Configuration measured on 2026-12-03: generation by Claude Haiku 5.5, verification by gpt-oss-120b (OpenAI). Judge not run: it was not calibrated yet.

| Metric | Result |
|---|---|
| Delivered questions | 359 out of 364 (99 %). The 5 missing come from the 2-minute deadline. |
| Quotes found in the document | 100 % |
| Document coverage | 92 % |
| First-pass refusal | about 1 question in 3, against about 1 in 4 on the small `mini` suite, whose four school-textbook texts are well known to models. Here, documents known to models are refused 20 % of the time, the most recent ones 41 %, and hard questions 48 %. |
| Cost per question | about $0.003, that is $1 for the whole bench |
| Usual worst time | about 115 s per document: above the product requirements' 90 s target, but bench documents ask for up to 20 questions, against 10 for the target quiz (the `mini` suite, 8 to 10 questions per document, is at 84 s). |
| Questions guessable without reading | 4 in 5, where chance gives 1 in 4; 38 % on the invented-fact texts. An older measurement gave 56 % on two of these texts: other questions (59 over three runs, against 29 here on a single one), and samples too small to tell the two figures apart. |
| Planted errors caught | 38 replaced correct answers out of 38, 76 wrong answers made true out of 76, but only 9 shifted quotes out of 38: the verifier hardly checks that the quoted passage is the right one. |
| Defects among delivered questions, according to the reference | 2 % |
| Good Belebele questions refused by the verifier | more than 1 in 3; 1 in 8 with rule (b) |
| Reliability of Claude, the reference (Belebele) | correct answer in 97.5 % of cases |
| Agreement between Claude and Mistral | 98 % of labels; 14 disagreements on the verdict, arbitrated |

- Between two identical runs, delivery varied by about 3 points and first-pass refusal by 6 points. Full summary: [`evals/results/bench-v1/REFERENCE.md`](../evals/results/bench-v1/REFERENCE.md).
- **Since 2026-12-04 (rule (b), and "Which is not…" questions forbidden),** on `dev`: every question delivered (182 out of 182), about 1 first-pass refusal in 5 instead of 1 in 3, a cost per question down about 20 % ($0.0022) and documents served faster. A single run, but the gaps clearly exceed the noise. Details: [`evals/results/bench-v1/RULE_B.md`](../evals/results/bench-v1/RULE_B.md).
- Later runs and the current references: [`HISTORY.md`](../evals/results/bench-v1/HISTORY.md) and [status.md](status.md).

## What remains to decide

| Decision | Recommendation | Cost |
|---|---|---|
| **The judge in the bench** | Not by default; turn it on for `dev` when a change affects answer correctness, and for a version's full reference run ([The judge](#the-judge)). | [Tiers](#splits-and-tiers) |
| **Checking the judge's teaching criteria** (plausible wrong answers, difficulty) | Reuse the labels of the guessability study for wrong answers, and label a small sample for difficulty, once the easy/medium boundary is settled. | ≈ $1.5 to $2, then ≈ $1 to $1.5 |
| **Optional:** about ten questions checked by a person | Take them among the 14 low-confidence ones. | $0, about half an hour |

## Known limits

- **Questions too easy to guess:** without reading the document, a model finds the correct answer of 4 questions in 5, where chance gives 1 in 4 (38 % on the invented-fact texts; see [Reference results](#reference-results-version-1) for the former 56 %).
- **The 2-minute deadline per document** makes a few questions go missing on long documents.
- **The verifier still refuses good questions:** with rule (b), it keeps 83 % of them on the reference sample, under the product requirements' 90 % threshold. "Which is not…" questions are no longer produced: generation forbids them and an automated check refuses them.
- **The judge is calibrated only for the correct answer and the quote:** its scores on wrong answers, difficulty and stem are not published as measurements. It is also expensive: about 8 times the cost of generation.
- **The reference is model-made,** with no human check ([The reference](#the-reference-who-says-a-question-is-good)).
- **The exact OpenRouter provider serving each call** is not yet recorded in the pins ([research/benchmark-strategy.md](research/benchmark-strategy.md) §7).

## History of the retired tools

Kept so older reports can be read; none of these tools runs any more.

- **`mini` suite** (retired in 0.28): 4 original documents written for the project (CC0; 2 FR, 2 EN; text, Markdown, 2 PDFs generated with reportlab), described in a `manifest.yaml` (path, licence, language, quiz options). The real licensed corpus was planned for iteration 1 (N-1).
- **Outputs until 0.27:** `evals/results/<date>_<config>.json` and `.md`, kept as history; since then, the quality bench runs in `evals/results/bench-v1/runs/`.
- **Noise on `mini`:** a single run varied by about 10 points on first-pass refusal, so series of 3 runs were compared.
- **`quiztonic benchmark`** (retired in 0.28, C-37, with the suites it ran; F-38, C-21):
  - `quiztonic benchmark --task generation|verification --candidates <file.toml> --budget-usd <cap>` measured each candidate of the versioned TOML file (`evals/benchmark/<date>_<task>_<step>.toml`, tables `[[generation]]` or `[[verification]]`, with optional `reasoning`) by running the evaluation runner with only the task's model replaced;
  - candidates excluded by the family rule or by judge independence were not run;
  - the cap was mandatory and checked before each candidate: if spending so far plus the cost of the last measured candidate would exceed it, the remaining candidates were not launched; a candidate whose evaluation failed counted for the cost of the last measured candidate (no estimate before the first measurement), and the report flagged that spending included estimates;
  - options: `--repeat N` (new passes per candidate), `--judge` (off by default, C-30), `--no-cache` (C-30), `--langsmith` (off by default, C-29), `--reference` (JSON reports of the current configuration, all of the same configuration; a gap between their prompt versions and the code's was logged and flagged in the report) and `--prior` (JSON reports of earlier runs, repeatable: each joined the new passes of the candidate whose configuration hash it had, covering models, reasoning and prompts; already paid, they did not count in spending, and `--repeat 0` decided on those runs alone);
  - the code applied the decision rule (quality gates, then cost per delivered question). A candidate's p95 latency threshold was the larger of 90 s and the reference's p95, which itself missed the target; the reference kept 90 s. Configurations that did not cost less than the reference left the choice before the tie-break;
  - it wrote `evals/benchmark/<date>_<task>_<candidates file fingerprint>[_nojudge]_x<N>.json` and `.md`, with, for each configuration, the gates failed, not measured or without threshold.
