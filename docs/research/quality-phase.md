# Quality phase, step 1: easy questions with a single correct answer

> **Status as of 2026-12-07:** baseline measured (two runs of the `dev` split, a model-made reference on one run). The verifier is measured on our own rejected questions (§4.5). A first lever on the distractors was tried, with no gain: it stays off and the default configuration has not changed (§4.6). A semantic echo between the stem and the correct answer, measured afterwards on the stored questions, does not explain guessability: it comes mostly from invented documents that follow the real world (§4.7). The distractor work is paused. Both indicators of the definition are measured (§4.8): anchoring separates the difficulty levels and is in every run's report; answering with the cited sentence alone does not separate them and stays an on-demand measurement. Neither one detects defects. The decisions of §6 were taken on 2026-12-07, by delegation from the maintainer: the definition of "easy" and the thresholds are adopted, and the phase continues with the medium and hard levels ([difficulty-levels.md](difficulty-levels.md)), where the level threshold of medium questions became, after measurement, a floor of 50% and a target of 80%.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Basis** | PRD 0.23 (F-10, F-13, N-3, N-7), DESIGN 0.32 (C-39), 0.36 (C-43, the lever of §4.6) and 0.38 (C-45, the indicators of §4.8), quality bench `bench-v1` 1.2.0, current configuration `f6d0da0a`; `dev` references: `2026-12-04_dev_f6d0da0a_nojudge-3` (mixed profile) and `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (`easy-single` profile) |
| **Development order** | decided on 2026-12-04: formats first, then quality step by step, starting with easy single-answer questions |
| **Spend** | $1.21: quick `easy-single` test $0.03, baseline $0.62 (detail in §4.1), then the verifier on our rejected questions and the first lever $0.40 (§4.5, §4.6), the echo measurement $0.06 (§4.7) and the definition's indicators $0.10 (§4.8); judge off, no trace |
| **Calculations** | [`scripts/quality_phase_stats.py`](scripts/quality_phase_stats.py), [`scripts/easy_reference_items.py`](scripts/easy_reference_items.py), [`scripts/echo_stats.py`](scripts/echo_stats.py) and [`scripts/easy_indicators.py`](scripts/easy_indicators.py), free and offline (except `echo_stats.py similarities`, a fraction of a cent, and `easy_indicators.py sentence-items`, $0.03) |

## In short

**What is done.** The baseline of easy single-answer questions is measured. It comprises:

- two runs of the `dev` split, each of 182 questions;
- an answer check without the document;
- the verifier on the public Belebele questions;
- a model-made reference (Claude, then Mistral as a second opinion, then an adjudication) on the 182 questions of one run.

Actual cost: $0.62. Since then, four more measurements, for $0.56:

- the 32 questions the verifier rejected at the first attempt, reviewed the same way (§4.5);
- a first lever on the distractors, tried on a quick test then a run (§4.6);
- the semantic echo between the stem and the correct answer, measured on the stored questions, without a run (§4.7);
- the two indicators of the definition of "easy", measured on the stored questions (§4.8).

**What it says:**

- **Easy questions are almost all correct.** The reference finds 3 defects out of 182 (2%):
  - a correct answer that the document does not establish;
  - a question with two correct answers, because the same institute appears in it under two names;
  - a distractor that the document does not allow to rule out.

  All three come from long historical texts. 2 citations out of 182 do not prove the answer well enough.
- **The service keeps up:**
  - 100% of questions delivered;
  - $0.0010 per question, half of the mixed profile;
  - 45 s at worst per document, against 106 to 120 s in the mixed profile.
- **The weak point is guessability.**
  - 8 questions out of 10 can be guessed without reading the document, and all of them on the short general-knowledge texts.
  - On the documents with invented facts, 1 in 2 can be guessed, against 40% targeted.
  - When one option is clearly longer than the others, it is the correct answer 6 times out of 10, against 1 in 4 by chance (30 cases out of 53). Over all questions, the correct answer is the longest option only slightly more often than chance: 39% against 36%, ties included.
- **The verifier keeps our good questions.** Of the 32 easy questions it rejected at the first attempt, 26 were correct.
  - On the correct answer, it is almost never wrong: it keeps 99% of good questions (96 to 100), far from the 86% measured on Belebele, which paraphrases.
  - Its wrongful rejections come mostly from its judgement on the distractors. Counting all its reasons, it keeps 92% of good questions (87 to 96). These rejections cost a new attempt, not a wrong question.
- **The first lever brings nothing.** We asked the generator to take the distractors from the document, and added a free check that rejects a correct answer clearly longer than the others.
  - The length cue disappears, as expected.
  - Guessability does not drop: on invented facts, 12 questions guessed out of 19, against 10 out of 20 twice; the gap is within the noise.
  - The generator writes twice as much text at each attempt. The cost per question goes from $0.0010 to $0.0014 (+35%, still under the threshold), and the worst time from 45 to 120 s, above the 90 s threshold.
  - Correctness does not move: on 90 questions reviewed the same way, 1 defect, like the reference run on the same documents.

  Both settings therefore stay off: the default configuration does not change.
- **On invented facts, guessability comes from the real world, not from an echo.** We suspected a semantic echo between the stem and the correct answer ("blanche" calls up "cendre de lune"). Measured on the stored questions, it explains at most a quarter of guessability.
  - It is not luck: with the options in another order, half of the questions are guessed both times.
  - Of 29 of these questions, 16 are guessed because the correct answer is the only realistic one: the invented documents follow the real world (a salinity close to seawater, copper turning green in brackish water). 4 are guessed through an invented name that carries meaning, 4 or 5 through the form of the options, 3 because they ask whether the document is real.
  - No setting was therefore tried.
- **The two indicators of the definition do not play the same role** (§4.8).
  - **Anchoring** counts the words of the correct answer present in its citation. It ranks the levels in order: in the mixed run, 86% of easy questions are anchored, 68% of medium and 36% of hard. It is free and is in every run's report. But it sees none of the reference's defects: a wrong question does reuse the words of its citation.
  - **Answering with the sentence alone** shows that the citations carry the answer: 107 of the 108 easy questions that the model does not guess are solved with their citation alone. But so are medium and hard questions (99 and 97%): it checks the citation, not the level. It stays an on-demand measurement, for $0.0001 per question.

| Threshold | Result | Verdict |
|---|---|---|
| Questions delivered ≥ 98% | 100% (2 runs) | **passes** |
| Wrong correct answers ≤ 3% | 3 defects out of 182, true rate at most 4.2% | **passes** |
| Citations that do not prove ≤ 3% | 2 out of 182, at most 3.4% | **passes** |
| The verifier keeps ≥ 90% of good questions | Our questions: 99% on the correct answer (96 to 100), 92% all reasons (87 to 96). Belebele: 86% (80 to 91) | **passes** on the correct answer, as Belebele is read; **inconclusive** all reasons |
| The verifier catches a wrong key ≥ 95% | 99% | **passes** |
| Cost ≤ $0.0021 per question | $0.0010 | **passes** |
| Worst time ≤ 90 s | 44 and 48 s | **passes** |
| First-attempt rejections ≤ 15% (non-blocking) | 14% (10 to 20) | **inconclusive** |
| Guessable, invented facts ≤ 40% (indicative) | 50% (35 to 65) | **above**, inconclusive |

This table describes the default configuration, unchanged. The lever tried would miss the worst time (120 s) without lowering guessability (§4.6).

**Decided on 2026-12-07 (by delegation from the maintainer, §6):**

1. **The definition of "easy" and the thresholds** are adopted as proposed (§2.3, §3).
2. **The verifier threshold** (#4) is read on the correct answer alone (99%, passes); its rejections for distractors that are too easy are tracked separately.
3. **The postponed product decision:** questions are about the important content of the document; no guessability test during generation. Guessability on fiction stays an indicative threshold, and the distractor work stays paused.

The next step, the medium and hard levels, is in [difficulty-levels.md](difficulty-levels.md). What comes back from it to this phase:

4. **The level threshold of medium questions** (decided on 2026-12-07, after measurement): a blocking floor of 50% of medium questions confirmed by the reference, and a target of 80%, tracked at every step. The previous threshold, 85%, cannot be reached with the current generator: the confirmed share plateaus around 55% (57% on the quick test, 55% on the mixed run). The two ways to go higher, a stricter verifier or a stronger generator, cost more than the cost threshold.
5. **The level of hard questions** is awaiting a decision: a single place in the document is most often enough to choose the correct answer ([difficulty-levels.md](difficulty-levels.md) §7.6).

The proposal itself (definition, thresholds, order of the work) has not changed. §2 and §3 detail it, §4 gives the measurement results and §5 the order of the work, updated.

## 1. The starting point

### 1.1 What the benchmark asked for

The frozen manifest sets, for each document, the number of questions and their mix. On 31 documents out of 33, that is about 30% easy, 50% medium and 20% hard, with 30% of questions with several correct answers. A measurement of the whole product therefore mixes all kinds of question. An improvement of easy questions would be drowned in it: they weigh only about 50 questions out of 182 in the `dev` split, of which 37 have a single correct answer.

The `easy-single` profile keeps each document's number of questions, its zone if any and its seed, and changes only the kind requested. The 182 questions of the `dev` split all become easy and single-answer. The comparison rule stays the same: same benchmark version, same tier, same text read, and now same profile.

### 1.2 What we already know about easy questions

In the two `dev` runs of the current configuration that read today's text (`f6d0da0a`, `mixed` profile: `nojudge-2` and the reference `nojudge-3`):

- **first-attempt rejections:** 4 and 5 easy single-answer questions out of 37 (11 and 14%), against 18 to 24% for medium and 36 to 46% for hard, always single-answer. Reasons: distractors judged too easy to rule out (4), correct answer disputed (2), invalid options (1), difficulty judged non-compliant (1), timeout (1);
- **guessable without the document:** 74% of easy questions, against 84% of medium and 80% of hard. Chance gives 25%. For easy questions, it is mostly domain knowledge that allows guessing: 46% of guessed questions, against 53% common sense for medium ([guessability.md](guessability.md), §3);
- **defects according to the reference:** 2 easy single-answer questions out of 55 reviewed (4%). Both have a distractor that the document does not allow to rule out.

The quick `easy-single` test (3 documents, `2026-12-04_smoke-easy-single_f6d0da0a_nojudge`):

| Measure | Result |
|---|---|
| Questions delivered | 28 out of 28 |
| First-attempt rejections | 5 questions out of 28 (17.5% on average per document). Reasons: distractors too easy to rule out (3), duplicate (2), correct answer disputed (1) |
| Coverage | 82.5% |
| Cost per delivered question | $0.0012 |
| Worst time (p95) | 23 s per document |

A quick test only sees gaps of more than 15 points ([benchmark-strategy.md](benchmark-strategy.md), §4.3): these figures show that the tool works, not a quality level. Two signals to watch on the baseline, without concluding:

- **duplicates**, which did not appear in the mixed profile;
- **coverage**, lower than that of the last mixed quick test (97%). But that test dates from another configuration, and the randomness of the quick test is too large to compare.

## 2. A firm definition of "easy"

### 2.1 What is written today

| Where | Text |
|---|---|
| F-10 ([product.md](../product.md)) | "recall of an explicit fact from a single passage" |
| Generator instructions | ask for a fact that **one sentence** of the main passages states; the correct answer may reuse its words |
| Verifier, criterion (d) | the question matches "recall of an explicit fact from a single passage", "neither simpler nor more demanding", judged on the reasoning needed to establish the correct answer |
| Judge, difficulty criterion | same definition; **not calibrated**: it finds the difficulty compliant for only 6 good questions out of 10 ([JUDGE_CALIBRATION.md](../../evals/results/bench-v1/JUDGE_CALIBRATION.md)) |
| Q-13 (open question, [product.md](../product.md)) | the definitions of easy and medium overlap on paraphrased recall; lead noted: "medium" requires other words, "easy" accepts near-literal reuse |

Two vague points:

- **"Passage" is not "sentence".** For the product, a passage is a chunk of 1,200 characters, that is several sentences. The generator aims at a sentence, the verifier at a passage: a question that combines two sentences of the same passage is "easy" for the verifier, and not for the generator.
- **"Recall" does not exist in a multiple-choice question.** A multiple-choice question shows the answers: the learner recognizes the correct one, they do not retrieve it from memory.

### 2.2 What the references say

- **Revised Bloom** (Anderson and Krathwohl 2001; Krathwohl 2002): the "remember" level groups **recognizing** and **recalling**. The "understand" level starts with **interpreting**, of which paraphrasing is a synonym. The taxonomy classifies the learner's work, not the writing of the question. It follows (this is a reading, not a quote) that spotting a statement written as in the document belongs to "remember", and making the link with a paraphrase belongs to "understand". This is exactly the current boundary between easy and medium in the generator instructions.
- **Public datasets do not define difficulty by the question itself, but by who fails:**
  - ARC (Clark et al. 2018): a question is "Challenge" if a search engine and a word co-occurrence model both fail;
  - Gao et al. (2019): easy if two reading models answer, hard if both fail;
  - QuALITY (Pang et al. 2022): hard if at least 3 hurried readers out of 5 get it wrong;
  - Sugawara et al. (2018): **easy if the answer is in the sentence of the text closest to the question**.
- **RACE's levels** (Lai et al. 2017) follow the age of the exam, not a measured difficulty. But its authors rank questions from simplest to hardest: word matching, paraphrasing, single-sentence reasoning, multi-sentence reasoning.
- **Belebele** (Bandarkar et al. 2024) has no levels. Its guidelines ask for the opposite of our "easy": paraphrase, and remove the questions that a word-matching model solves.
- **Classical test theory** defines the difficulty of a question by the share of learners who get it right: "easy" from 85% success (University of Washington).

Our "easy" therefore matches the lowest rung of these scales: RACE's word matching, Sugawara's "easy". This is deliberate: these questions check that the document was read and retained, not understood.

### 2.3 Proposed definition

> **Easy:** the learner **recognizes a fact that the document states explicitly in one sentence** (two consecutive sentences at most).
>
> - **The stem** asks for that fact directly: who, what, when, how many, which term.
> - **The correct answer** may reuse the words of that sentence.
> - **The three distractors** are of the same type and come from the document: values, names or terms that it attaches to something else. Only someone who has spotted the sentence can decide.
> - **No combination of two facts, no conclusion, no paraphrase needed:** with a paraphrase, the question becomes medium.
>
> **Operational test:** a reader given **only the cited sentence** finds the correct answer, and the key words of the correct answer appear in that sentence.

This test makes the definition measurable without an uncalibrated judge:

- **Anchoring** (free, coded and measured in §4.8): the share of easy questions whose correct answer reuses most of the key words of a single cited sentence (at least half of its words). This is Sugawara's definition applied to our citations. It has been in every run's report since 2026-12-04, for each difficulty level.
- **Answering with the sentence alone** (a few cents, coded and measured in §4.8): a small model receives the question and only the cited sentences, and must find the correct answer (`answer-check --condition cited_sentence`). This is the "answerable with the text" measure of Säuberli and Clematide (2024). We expected it to also check the key: if the model picks another option with the right sentence in front of it, the question is ambiguous. In practice, it flags only one defect out of 16.

Measured on 2026-12-04 (§4.8), the two criteria of the test do not play the same role. The second (the words of the correct answer in the cited sentence) distinguishes the easy level: that is anchoring. The first (the sentence is enough to answer) is true of every good question, whatever its level: it checks the citation. The test can stay as it is.

Changes to make if the definition is adopted (not in this PR, since nothing is tuned here):

- in the PRD (F-10), "recall" becomes "recognition" and "a single passage" becomes "one sentence of a passage";
- the verifier and the judge receive the same text (`DIFFICULTY_DEFINITIONS`);
- the two indicators above are added to the report. This is done for anchoring, without waiting for adoption, since it changes nothing in the product; the sentence alone stays an on-demand measurement (§4.8).

### 2.4 What the verifier checks, and what it does not

For each question, the verifier (gpt-oss-120b) judges each option, true, false or undetermined, against the best passages of the whole document. Then it judges five criteria:

- **(a) faithfulness:** the cited passages support the correct answers;
- **(b) exact key:** exactly one true option;
- **(c) plausible distractors;**
- **(d) compliant difficulty;**
- **(e) stem understandable without the document**.

Before it, free automatic checks verify:

- four distinct options and a valid key;
- citations found word for word;
- each correct answer supported by a citation;
- the language;
- no "which one is not";
- no duplicate of an already accepted question.

If a distractor stays undetermined, a third model rereads the question without the key (rule (b)).

It does not check:

- **that the correct answer fits in a cited sentence.** For an easy question, that is the very definition. When the cited passage is deliberately replaced by its neighbour, the verifier notices only 9 times out of 38 ([REFERENCE.md](../../evals/results/bench-v1/REFERENCE.md));
- **that the question cannot be guessed without reading.** Its criterion (c) rules out absurd distractors, not those that a well-read reader eliminates;
- **form cues**, such as the length of the options or words reused from the stem: the generator instructions forbid them, but nothing measures them.

## 3. The exit thresholds

"Quality is good on easy single-answer questions" means: on the `dev` split in the `easy-single` profile, with the candidate configuration, **all blocking thresholds pass**. The `test` split is used only at the end, to confirm once (at most 3 reads per benchmark version).

### 3.1 Table

Costs of a `dev` run (182 questions). "Free" means read from the run's report. The "Today" column gives the state before the baseline; its results are in §4.2.

| # | Threshold | Value | How it is measured | Cost per run | Runs to decide | Today |
|---|---|---|---|---|---|---|
| 1 | Questions delivered | **≥ 98%**, blocking floor 95% (manifest) | run report | free (the run itself: $0.21 to $0.39) | 1 if 181 or 182 out of 182; otherwise 2 | 100% (smoke); 98 and 100% (mixed dev, 2 runs; the reference delivers 178 out of 182) |
| 2 | Exact correct answer | **≤ 3%** of delivered questions wrong: at most 5 out of 182 | model-made reference, or calibrated judge | $0.25 as reference; $4.4 with the judge | 1 annotated run; 2 for a tighter bound | ~2% (reference, mixed profile) |
| 3 | Citation that proves the answer | **≤ 3%**: at most 5 out of 182 | same | included in #2 | same | ~1 natural defect out of 220 (reference) |
| 4 | The verifier keeps good questions | **≥ 90%** (N-3) | Belebele, 139 affirmative questions with a human key; as a supplement, the reviewed easy questions of the reference | $0.16; reference free | 1 (the sample is fixed) | **87%** (80 to 92) Belebele; **83%** (71 to 91) reference: **missed** |
| 5 | The verifier catches a wrong key | **≥ 95%** | Belebele, wrong key planted on purpose | included in #4 | 1 | 98% |
| 6 | Cost per delivered question | **≤ $0.0021**, that is no more than the current mix | run report | free | 1 | $0.0012 (smoke) |
| 7 | Worst time (p95 per document) | **≤ 90 s** (N-7) | run report | free | 1 if ≤ 70 s; otherwise 2 (±20 s depending on provider load) | 23 s (smoke, short documents); 106 and 120 s (mixed dev, 2 runs): **above** in the mixed profile |
| 8 | First-attempt rejections | **≤ 15%**, non-blocking (cost and delay) | run report | free | 2 (one run: ±7 points) | 18% (smoke, 28 questions); 11 and 14% (easy single-answer questions of the mixed dev) |
| 9 | Guessable without the document, documents with invented facts | **≤ 40%** (chance: 25%), **indicative** | `answer-check` on the 2 `fiction-*` documents of the `dev` split (20 questions per run) | $0.035 for the whole run | 3 (60 questions: ±11 points) | **50%** of single answers (10 out of 20, reference); 59% pooling 61 questions ([guessability.md](guessability.md)): **above** |
| 10 | Guessable without the document, all documents | **tracking only**, no threshold | `answer-check` | included in #9 | — | 74% of easy questions (reference) |

Guards already in the manifest, unchanged:

- 100% of citations found;
- no document error;
- coverage that does not drop by more than 5 points against the `easy-single` baseline.

### 3.2 How to read a threshold

Each measure has an interval. The questions of a same document resemble each other: the intervals below therefore count 182 questions as 91 independent ones, a cautious assumption ([benchmark-strategy.md](benchmark-strategy.md), §4.3; Miller 2024, who recommends clustering errors by passage).

- **Passes:** the whole interval is on the right side of the threshold.
- **Fails:** the whole interval is on the wrong side.
- **Inconclusive:** the interval overlaps the threshold. One run is added, at most 3 in total, a number decided before looking. We do not rerun until it passes.

For the defect thresholds (#2 and #3), the interval is read differently: we count the defects and check that the upper bound stays reasonable.

| Defects found out of 182 questions | True defect rate at most (95%) |
|---|---|
| 0 | 1.6% |
| 2 | 3.4% |
| 5 | 5.7% |
| 8 | 7.8% |

The rule "at most 5 out of 182":

- passes 84 times out of 100 when the true rate is 2%;
- passes 53 times out of 100 when it is 3%;
- passes only 10 times out of 100 when it is 5%.

With two annotated runs (364 questions, at most 9 defects), the bound drops to 4.3%. Proving a low defect rate takes many questions. A sample of 100 judged questions ($2.40) is not enough: with 2% true defects, it would pass the rule "at most 1 defect" only 40 times out of 100.

### 3.3 Why these thresholds, and not others

- **Delivery (#1).** Easy questions are the fastest to write and verify: 98% is reachable and leaves a margin under the manifest's 95% floor. One run is enough, as 182 out of 182 already gives an interval of 96 to 100%.
- **Correctness and citations (#2, #3).** This is the product's promise: every question is correct and proven. The judge is calibrated only on these two points ([JUDGE_CALIBRATION.md](../../evals/results/bench-v1/JUDGE_CALIBRATION.md)). It found 8 wrong questions out of 8 and wrongly accused none of the 22 good ones. So it is brought out only at milestones. Between two milestones, the model-made reference costs fifteen times less:
  - Claude with extended reasoning, blind, outside OpenRouter credits;
  - Mistral Large as a second opinion, about $0.25 for 182 questions;
  - an adjudication of disagreements.

  It was used to calibrate the judge, and Claude finds the correct answer for 97.5% of the Belebele questions corrected by people.
- **The verifier (#4, #5).** The PRD (N-3) requires it to keep at least 9 good questions out of 10, and Belebele is the closest measure to a human truth that we have: 100 passages, each question in French and in English, keys corrected by people. Its affirmative questions resemble our easy and medium questions, and only the verdict on the key is read. Belebele does not follow our style rules, so full acceptance does not count. Today, with rule (b) simulated, the verifier confirms 87% of correct keys: that is under the threshold, but the interval (80 to 92%) overlaps it. On the reviewed easy questions of the reference, it keeps 44 out of 53 (83%). The 9 it rejects are rejected on a disputed key, which rule (b) does not catch. Rerun on the current code on 2026-12-04: 86.4% (§4.2).
- **Cost and delay (#6, #7).** No new requirement: do no worse than the current mix, and meet the PRD target.
- **First-attempt rejections (#8).** This is a cost, not a visible defect: a rejection costs a new attempt. This threshold is not blocking, as in the manifest.
- **Guessability (#9, #10).** This is the largest known quality gap: 74% of easy questions can be guessed without reading. But for an easy question, it is mostly domain knowledge that allows guessing, and only the two product decisions postponed on 2026-12-04 would reduce it: questions on what only the document says, and a share of questions with several correct answers. A blocking threshold would therefore be impossible to reach by tuning. Proposal instead:
  - track the rate on all documents, with no threshold;
  - set an indicative threshold on the **documents with invented facts**, where no knowledge helps. Above chance (25%), what can be guessed there comes from writing defects: cues in the stem, distractors ruled out by common sense. This is the "guessability" measure of Säuberli and Clematide (2024). Balepur et al. (2024) show that models beat chance from the proposed answers alone.

  With 20 questions from these documents per run, three runs are needed for an interval of ±11 points. The 40% target is that of datasets written carefully by people: without the text, 37% (OneStopQA) to 47% (RACE) of the answers are found ([guessability.md](guessability.md), §4). Our single-answer questions are at 50 to 59%: this is the target of work item 2 (§5).

## 4. The baseline (done on 2026-12-04)

### 4.1 What was run

| Step | Command | Actual cost |
|---|---|---|
| Two `easy-single` `dev` runs | `quiztonic quality run --tier dev --profile easy-single --repeat 2 --budget-usd 0.8` | $0.325 (estimate $0.42) |
| Guessability of both runs | `quiztonic answer-check --model openai/gpt-oss-120b --budget-usd 0.1`, once per run | $0.033 |
| The verifier on Belebele, current code | `quiztonic quality belebele --budget-usd 0.2` | $0.142 |
| Correctness and citations of run 1 | Claude (Opus 5.5, extended reasoning) blind, 6 batches; Mistral Large as a second opinion (`quality annotate-llm`, three documents rerun after "service overloaded" refusals); adjudication of the 4 disagreements by Claude with maximum reasoning | $0.116 (Mistral); Claude outside OpenRouter credits |
| **Total** | | **$0.615**, under the $1.26 budget cap |

Versioned results:

- **runs:** `evals/results/bench-v1/runs/2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` and `_r2`. Run 1 is the `easy-single` reference of the `dev` split; run 2 serves as a second sample, to be passed with it as the baseline of `quality compare`.
- **answer checks:** `components/2026-12-04_answer_openai-gpt-oss-120b_44cf8c2e` and `_4da7f586`.
- **Belebele:** `components/2026-12-04_belebele_bench-v1_openai-gpt-oss-120b_c85f3220`.
- **reference:** [`components/easy-single-reference/`](../../evals/results/bench-v1/components/easy-single-reference/README.md).

### 4.2 The thresholds

95% intervals. For per-run rates, the questions of a same document count for half (cluster effect of 2, §3.2). For defects, the upper bound of the true rate is given.

| # | Threshold | Result | Interval | Runs | Verdict |
|---|---|---|---|---|---|
| 1 | Questions delivered ≥ 98% | 182 out of 182, twice | 97.9 to 100% | 2 | **passes** (rule of §3.1: 181 or 182 out of 182) |
| 2 | Exact correct answer: at most 5 defects out of 182 | **3 out of 182** (1.6%) | true rate at most 4.2% | 1 annotated run | **passes** |
| 3 | Citation that proves: at most 5 out of 182 | **2 out of 182** (1.1%) | at most 3.4% | 1 annotated run | **passes** |
| 4 | The verifier keeps ≥ 90% of good questions | Belebele, 147 affirmative questions: **86.4%** (rule b simulated); 63.9% with the strict rule. Our easy questions (§4.5): **98.8%** on the correct answer, 92.4% all reasons | Belebele 80 to 91%; our questions 95.8 to 99.7% (correct answer), 87.4 to 95.5% (all reasons) | 2 measurements on Belebele (87% on 2026-12-03), 1 on our questions | **passes** on the correct answer, as Belebele is read; **inconclusive** all reasons (reading to decide, §6) |
| 5 | The verifier catches a wrong key ≥ 95% | 98.6% (rule b); 99.3% (strict rule) | 95 to 100% | 1 | **passes** |
| 6 | Cost per delivered question ≤ $0.0021 | $0.0011 and $0.0010 | — | 2 | **passes** |
| 7 | Worst time (p95) ≤ 90 s | 48 and 44 s | — | 2 | **passes** (under 70 s) |
| 8 | First-attempt rejections ≤ 15% (non-blocking) | 10.8 and 16.2% per document; 51 questions out of 364 (14%) | 10 to 20% | 2 | **inconclusive** |
| 9 | Guessable, invented facts ≤ 40% (indicative) | 10 out of 20, twice: **50%** | 35 to 65% | 2 (3 planned) | **above**, inconclusive |
| 10 | Guessable, all documents (tracking) | 297 out of 364: **82%**; short general-knowledge texts 72 out of 72, real documents 81%, invented facts 50% | 75 to 86% | 2 | tracking |

Guards: 100% of citations found word for word, no document error. Coverage is 89.6 and 91.2%, against 92.5% for the reference in the mixed profile; this is the non-regression baseline of the `easy-single` profile.

**Verdict.** All blocking thresholds measured on the questions pass. The verifier threshold (#4) was first measured only on Belebele, whose range overlaps the threshold; measured since on our own questions (§4.5), it passes if, as on Belebele, only the verdict on the correct answer is read.

#4 could not be settled by rerunning Belebele: the sample is fixed, 147 questions, and two measurements already give 86 and 87%. A measurement on our own easy questions was needed:

- **indirect, free.** The verifier rejects only 32 first attempts out of 364 (9%, from 6 to 14%), of which 6 on the correct answer. Even if all these questions were good, it would keep 91% of them.
- **direct, $0.08 (§4.5).** These 32 rejected questions were annotated, like run 1: Claude blind, Mistral as a second opinion, then an adjudication. The share of good questions among them gives the true rate of wrongful rejection.

### 4.3 What the questions show

- **The 3 defects** (reference, low confidence: each went through adjudication):
  - *Egyptology (Maspero)*: "Quel volume ouvre la série en 1900 ?" ("Which volume opens the series in 1900?"). The document does not name the opening volume, and the proposed correct answer is one of the following volumes. The citation proves nothing.
  - *Egyptology*: "Quelle fonction exerce Foucart depuis 1915 ?" ("What position has Foucart held since 1915?"). The document calls the same institute by three names, and a distractor reuses one of them. There are therefore two correct answers.
  - *Revolution (Thiers)*: "Quel ministre renvoyé déclencha la colère des Parisiens ?" ("Which dismissed minister sparked the Parisians' anger?"). Montmorin is dismissed in the same news as Necker; the document therefore does not allow ruling him out.

  All three defects stem from the length and style of 19th-century texts: names that vary, lists of works. None comes from a question that would combine several facts.
- **First-attempt rejections** (51 questions out of 364):
  - distractors judged too easy to rule out: 23 reasons;
  - duplicates of an already accepted question: 9;
  - citations not found word for word: 6;
  - correct answer disputed: 6;
  - difficulty judged non-compliant: 4;
  - other: 8.

  Duplicates are confirmed (2.5% of first attempts), but they cost little: each requires only a new attempt.
- **Guessability comes from two sources.**
  - **General knowledge.** The four short general-knowledge texts (Revolution, vaccines, photosynthesis, plate tectonics) are guessed 100%: these questions do not check reading.
  - **Writing defects.** On invented facts, 1 question in 2 can be guessed. And when one option is clearly longer than the other three (at least 10 characters and 10% more), it is the correct answer 30 times out of 53 (57%, against 25% by chance): this is a form cue that item-writing guides advise against (Haladyna et al. 2002, rules 24 and 28). Over all questions, the gap is small: the correct answer is the longest option in 39% of questions, against 36% expected by chance counting ties. A first version of this document compared these 39% with 25%, without counting ties, which exaggerated the cue. The test model does not use it: it guesses less well when the correct answer is the longest (75%) than when it is not (86%).
- **Annotator agreement.** Claude and Mistral give the same labels on 178 questions out of 182 (99% of options). Mistral sees almost no defects: of the 4 disagreements, the adjudication confirms the 3 defects seen by Claude and corrects one shifted label from Mistral.

### 4.4 Limits

- **A reference made by models, not a human truth:**
  - Claude annotates questions written by another Claude model;
  - Mistral, from another family, serves as a counterweight, but it sees fewer defects;
  - the adjudicator is also a Claude.

  An error shared by Claude and Mistral would go unnoticed.
- **A single annotated run.** With 182 questions, the upper bound of the defect rate stays at 4.2%: this is enough for the 3% threshold as written (at most 5 defects), not to prove a rate under 2%.
- **A partial adjudication.** For the question on Thiers, the adjudicator judged on word-for-word excerpts of the document, extracted by an agent limited to the adjudication file: the whole text no longer fit in its context. Its verdict agrees with Claude's.
- **Three documents replayed.** For the three documents of the quick test, run 1 replays the quick test's sample as is (response cache). This is not a problem for this measurement, but the quick test and run 1 are not independent on these 28 questions.
- **Belebele measures short passages**, written by people who paraphrase: it is a substitute for threshold #4, not the measurement of the product.

### 4.5 The verifier on our rejected questions (2026-12-04)

**What was done.** The 32 first attempts that the verifier rejected in both runs, for one of its five criteria, were reviewed option by option with the reference protocol: Claude blind, Mistral as a second opinion ($0.08), then the adjudication of the 3 disagreements. Nothing changed in the verifier. Detail and files: [`components/easy-single-rejected/`](../../evals/results/bench-v1/components/easy-single-rejected/README.md).

**26 of the 32 rejected questions are correct.** The other 6 have a real defect, and the rejection was deserved.

| Rejection reason | Questions | Correct (wrongful rejection) | Defects (deserved rejection) |
|---|---|---|---|
| The correct answer or its citation | 8 | 4 | 4 |
| Distractors too easy only | 21 | 19 | 2 |
| Difficulty or stem only | 3 | 3 | 0 |
| **Total** | **32** | **26** | **6** |

**Threshold #4.** Among the first attempts the verifier judged, there are about 343 good questions: 26 wrongly rejected, and about 317 accepted (322 accepted, of which 1.6% defects as in the run 1 reference). 95% intervals, cluster effect of 2:

| Reading | Good questions kept | Interval | Verdict |
|---|---|---|---|
| Verdict on the correct answer only, as Belebele is read | **98.8%** (4 wrongful rejections) | 95.8 to 99.7% | **passes** |
| All rejection reasons | **92.4%** (26 wrongful rejections) | 87.4 to 95.5% | **inconclusive** |
| All reasons, except the 7 rejections where Claude also sees a weak distractor | 94.3% | 89 to 97% | inconclusive |

- **On the correct answer, the verifier makes few mistakes:** 4 correct keys disputed out of about 340, far from the 14% that Belebele suggested. Belebele paraphrases; our easy questions reuse the words of the document.
- **Its wrongful rejections come mostly from the "plausible distractors" criterion:** 19 good questions. The reference does not judge plausibility; Claude, asked to flag weak distractors, sees at least one in 7 of these 19 questions. Such a rejection costs a new attempt, never a wrong question.
- **In both readings, fewer than 10% of good questions are rejected**, the criterion that §5 (point 3) had set itself. Only the interval of the "all reasons" reading overlaps the 90% threshold. Which reading counts is a decision (§6); the recommendation is the first one, that of the threshold as it is measured on Belebele.
- **In passing:** the verifier stops 6 defects at the first attempt, against about 5 that get through (3 out of 182 delivered in the run 1 reference). On these small numbers, it stops about one natural defect in two.

**Limits:** only 32 questions; rejected attempts are never shuffled, so the correct answer is often the first option (the annotators did not know this); the defect rate among accepted questions comes from run 1, not from the first attempts of run 2.

### 4.6 First lever on the distractors: no gain (2026-12-04)

**What was tried.** Two settings, off by default (C-43), switched on together for the measurement:

- **Distractors taken from the document** (`QUIZTONIC_GENERATION__EASY_DISTRACTORS`). A section added to the generator instructions ([`easy_distractors.md`](../../src/quiztonic/llm/prompts/easy_distractors.md)) asks, for an easy question, for three distractors of the same type as the correct answer, that the document attaches to something else: another date, another name, another term it cites. It also asks to check that the document does not make them true, and for four options of the same form and the same length. It adds no form cue. This is the definition of §2.3, and rule 29 of Haladyna et al. (2002): plausible distractors.
- **A free length check** (`QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`). Before the verifier, it rejects a single-answer question whose correct answer exceeds every distractor by at least 10 characters and 10%, and asks the generator to rebalance. Haladyna et al. (2002) ask for options of roughly equal length (rule 24) and no correct answer that stands out (rule 28). The check looks only at the correct answer: it is the one that gives the cue, and requiring four equal lengths would force padding.

Cheapest measurement first: a quick test ($0.04), then a `dev` run ($0.22), compared with the two reference runs with `quiztonic quality compare`, same profile and same text read. The comparison returns no "inconclusive": no second run. Detail: [`components/easy-single-levers/`](../../evals/results/bench-v1/components/easy-single-levers/README.md).

| Measure | Reference (r1, r2) | With the lever | Reading |
|---|---|---|---|
| Questions delivered | 182 and 182 out of 182 | 180 out of 182 | stable (−0.9 point, −2.4 to +0.5) |
| Coverage | 89.6 and 91.2% | 86.3% | stable (−4.1 points, −10.3 to +2.1), under the 5-point limit |
| First-attempt rejections, per document | 10.8 and 16.2% | 16.2% | stable (+2.7 points, −3.0 to +8.5) |
| of which distractors too easy | 9 and 14 | 6 | within the noise |
| of which length (new check) | — | 10 | — |
| of which timeout | 1 and 1 | 7 | **worse** |
| Cost per delivered question | $0.0011 and $0.0010 | $0.0014 | +35 to 40% (+$0.0002 to +$0.0005), non-blocking regression; under threshold #6 |
| Worst time (p95 per document) | 48 and 44 s | **120 s** | **threshold #7 missed** |
| Guessable, all documents | 82% (297 out of 364) | 76% (132 out of 173) | −4.8 points paired (−11.8 to +2.3): noise |
| Guessable, invented facts | 10 out of 20, twice (50%) | 12 out of 19 (63%, 33 to 86) | **no gain** |
| Correct answer = longest option, ties included | 39% (chance 36%) | 35% (chance 38%) | within the noise |
| Clearly longer option that is the correct answer | 30 out of 53 | 0 out of 16 | removed, by construction |
| Defects, model-made reference on 8 documents | 1 out of 90 (run 1) | 1 out of 90 | identical; no insufficient citation on either side |

**Correctness.** 8 documents out of 16, drawn at random by genre (the 2 with invented facts, 2 short texts, 3 real documents, 1 long historical text), that is 90 questions, were reviewed with the reference protocol: Claude blind, Mistral as a second opinion ($0.05), adjudication of the single disagreement. Result: 1 defect out of 90, like run 1 on the same documents. The defect comes from the lever itself: for "Que rejette une plante le jour ?" ("What does a plant release during the day?"), the distractor "De l'eau" ("Water") is taken from what the document attaches to respiration, but it also says that the leaves let water vapour out. This is the risk the instructions name ("check that the document does not make the distractor true"), realized once.

**Why it is slower.** With the new instructions, the generator writes on average 1,050 tokens (pieces of words) per attempt, against 450: it looks for three alternatives in the text. The generation cost goes from $0.09 to $0.17 per run, and 13 attempts exceed the timeout, against 1 per run. The 120 s deadline per document is then reached, and 2 questions are missing.

**Why guessability does not drop.** The distractors do come from the document, but the origin of the distractors is not enough. Reading the guessed questions, we first saw a semantic echo with the stem: a material described as "blanche" ("white") calls up "cendre de lune" ("moon ash"), and the names in the story carry their meaning (the island "Ténu", the first capital "Port-Hélice"). The measurement that followed (§4.7) shows that this echo concerns only a few questions: the main cause is that the invented documents follow the real world.

**A side effect.** With the check, a clearly longer option is never the correct answer: a shrewd learner could rule it out. This affects 16 questions out of 180 (9%), a weak cue.

**Verdict: no gain.** Neither guessability nor the share of correct answers that are the longest moves beyond the noise, and the worst time exceeds the threshold. Both settings stay off; the default configuration does not change. The length check alone was not measured separately: it removes a cue that learners exploit but that the test model does not use, for about 6% more attempts, without the extra cost of the instructions. It can be retried alone if the aim is shrewd learners rather than measured guessability.

### 4.7 The echo between the stem and the correct answer: does not explain guessability (2026-12-04)

**What was done.** On the already stored questions of the three `easy-single` runs (r1, r2 and the lever), without a new run, two echo signals between the stem and each option were measured:
- semantic proximity, computed with the product's word vectors (`text-embedding-3-small`, $0.0007);
- shared words.

They were compared with the questions guessed by the answer check. The check was also rerun with the options in another order ($0.058), to separate luck from real cues. The decision rule was set before any calculation: the echo had to explain at least half of the guessability above chance on invented facts, with a clear gap. Detail and files: [`components/easy-single-echo/`](../../evals/results/bench-v1/components/easy-single-echo/README.md).

**Result: no.** On the 59 questions of the two documents with invented facts:

| Measure | Semantic proximity | Shared words |
|---|---|---|
| The correct answer is the option closest to the stem | 19% (chance: 25%) | 2% |
| Guessed when it is / otherwise | 64% / 52%, within the noise | — |
| Share of above-chance guessability explained | 25% | 4% |

- **It is not luck.** With a second order of the options, 29 questions out of 58 are guessed both times. Luck alone would give about 4.
- **Why they can be guessed.** Two Claude instances classified the cue of each of the 29 questions, each blind to the other. They agree on 28:
  - **16 through the real world:** the correct answer is the only realistic one. A salinity close to that of seawater, copper turning green in brackish water, an old clock now in a museum.
  - **4 through an invented name that carries meaning:** the island "Ténu", the alloy "pewterine", "Port-Hélice". This is the suspected echo, but it is rare.
  - **4 or 5 through the form of the options:** the only option of the right kind, or a correct answer that shares an element with each distractor.
  - **3 because they ask whether the document is real.**
  - **1 or 2 with no visible cue.**
- **The questions never guessed** ask for an arbitrary value, with equally plausible distractors: a year among nearby years. The same fact flips depending on what is asked. "En quelle année le Conseil classe-t-il les lagunes en réserve ?" ("In what year does the Council make the lagoons a reserve?") is never guessed; "Que décide le Conseil en 1964 ?" ("What does the Council decide in 1964?") always is.
- **The free check considered would aim badly.** Rejecting a correct answer clearly closer to the stem than the distractors would affect 12 to 28% of questions, but only 1 or 2 of the 59 questions with invented facts. On real documents, the correct answer is more often the closest (42%), and these questions are guessed more, but through general knowledge: word vectors bring a known question close to its known answer.
- **Two minor form cues.** When the options are numbers, the correct answer is in the middle of the values 68% of the time, against 50% by chance; the test model does not use it. And 6 questions out of 544 are about the licence or the fictional nature of a document whose text mentions it.

**Verdict: the echo does not explain guessability, and no setting was tried.** The main cause, invented documents that follow the real world, would call for distractors as realistic as the correct answer. Two instructions already asked for this with no clear gain: the "rival answers" rule (+7 points) and the lever of §4.6. The lever that would target the measurement directly would be a guessability test during generation; it joins the postponed product decision (§5, point 2, and §6).

**Limits:** 59 questions in two documents; a single model guesses; the classification of cues says what is plausible, not what the model actually used.

### 4.8 The two indicators of the definition: anchoring separates the levels, the sentence alone checks the citation (2026-12-04)

**What was done.** The two criteria of the operational test (§2.3) were coded, then measured on the already stored questions, without a new run:

- **anchoring**, free (`evals/anchoring.py`): the share of key words of each correct answer (words of at least three letters excluding function words, compared on their first five letters, and numbers) that appear in one of its citations. A question is anchored from half, fully anchored when all of them appear;
- **answering with the sentence alone:** `answer-check --condition cited_sentence` gives gpt-oss-120b the stem, the shuffled options and only the question's citations ($0.10 for 942 questions).

The runs measured are the three `easy-single` runs and, as a contrast, the reference run in the mixed profile. The defects come from the three model-made references: run 1, the lever sample and the verifier reference, that is 16 defects, of which 6 on easy questions. The decision rule was set before the calculation: an indicator goes into the report if it separates easy from medium questions (at least 15 points, Fisher test under 5%) or if it detects defects (twice as many defects among the questions it flags), and if it is free. Detail and files: [`components/easy-single-indicators/`](../../evals/results/bench-v1/components/easy-single-indicators/README.md).

| | Anchoring | Cited sentence alone |
|---|---|---|
| Easy questions of the `easy-single` runs | 91%, 91% and 93% anchored | 99% solved |
| Mixed run: easy, medium, hard | 86%, 68%, 36% (fully: 55%, 15%, 3%) | 92%, 99%, 97% |
| Separates easy from medium | **yes:** +18 points, p = 0.025 | **no** |
| Detects defects | **no:** the 6 easy defects are all anchored | **not shown:** 1 defect out of 16 |
| Verdict | **in every run's report**, free | **on demand**, $0.0001 per question |

- **Anchoring measures difficulty, not correctness.** It ranks the three levels in order, and the verifier reference, drawn from another run, gives the same order (92%, 71%, 47%). But a wrong question does reuse the words of its citation: a question with two correct answers, or with a distractor that cannot be ruled out, stays anchored. Even the two citations "that do not prove" in the reference of easy questions contain the words of the correct answer.
- **What the non-anchored easy questions signal.** Of the 17 in run 1, read one by one:
  - 5 have the answer outside the citation: the cited sentence states the fact, but names the answer with a pronoun;
  - 7 paraphrase or infer the correct answer, and are in fact medium ("the principle of least privilege", which the sentence describes without naming it);
  - 5 are calculation artefacts: added first names, symbols.

  Anchoring therefore signals fairly well the questions that are not easy in the proposed sense. But that does not make it a check: rejecting these questions would discard 9% of easy questions, all correct according to the reference.
- **The sentence alone checks the citation.** Of the 108 easy questions that the model does not guess without the document, 107 are solved with the citation alone: the citations carry the answer, as the reference says (2 insufficient citations out of 182). But medium and hard questions are also solved with their citations: this is a property of every good question, not a mark of easy ones. And an ambiguous question is solved with its citation, since the citation supports the proposed correct answer: of 491 annotated questions, the test flags only 2, of which one defect.

**Verdict.** Anchoring goes into every run's report (`quality run`, section "Anchoring of correct answers by difficulty", and `totals.anchoring_by_difficulty` in the JSON); it is an indicator, not a product check. The sentence alone stays an `answer-check` condition, to run when a change may affect the citations. The definition does not need to change.

**Limits:** only 16 defects, of which 6 easy; anchoring counts words and does not see a synonym; the sentence-alone model knows the world, hence the reading on the questions it does not guess; 51 easy questions in the mixed run, and a gap with medium questions that only narrowly exceeds the set threshold; the classification of the 17 questions is a reading by Claude, indicative.

## 5. The order of the work

Each work item is measured first by the cheapest route: replay of the stored questions (a few cents), then a quick test ($0.03), then the `dev` split ($0.23 to $0.41 per run). Its success is read on the thresholds of §3.

1. **Baseline and definition (§2.3, §4).** The baseline is done ($0.62), and so are the two indicators of the definition (§4.8, $0.10): anchoring separates the levels and is in every run's report; the sentence alone checks the citation and stays an on-demand measurement. What remains is the definition, to be validated.
2. **Distractors that are harder to rule out.** The baseline confirms it as the first work item:
   - it is the first reason for first-attempt rejection (23 reasons out of 51 rejected questions);
   - 1 question in 2 can be guessed on invented facts;
   - a clearly longer option than the others is the correct answer 30 times out of 53 (over all questions, 39% against 36% by chance).

   This finding matches the three mixed runs of §1.2 (7 reasons out of 15). It is also what remains guessable through writing defects: one single-answer question in two is solved by common sense ([guessability.md](guessability.md)), and the "rival answers" instruction gained only 7 points ([PROMPT_A.md](../../evals/results/bench-v1/PROMPT_A.md)).
   - **First lead, tried on 2026-12-04: no gain (§4.6).** Distractors taken from the document, plus a free check on the length of the correct answer. Guessability does not drop, the worst time goes to 120 s. Both settings stay off.
   - **Second lead, measured on 2026-12-04 without a run: the semantic echo does not explain guessability (§4.7).** On invented facts, it comes mostly from documents that follow the real world: the correct answer is often the only realistic one.
   - **What would remain:** a guessability test during generation. A small model answers each easy question without the document, twice, options shuffled, for about $0.0001 per question. A question it guesses both times is rewritten with this feedback.
     - It would target the measurement directly. But it would also affect three quarters of the questions of real documents, guessed through general knowledge: it joins the postponed product decision.
     - **Measurement:** quick test then run, about $0.41; guessability on invented facts, first-attempt rejections, cost per question, worst time.
   - **Paused since 2026-12-04**, as recommended. Guessability stays tracked, with its indicative threshold; the guessability test during generation awaits the postponed product decision.
3. **The good questions the verifier wrongly rejects.** These rejections cost a new attempt and delay, and can cause a zone of the document to be missed.
   - **Measured on 2026-12-04 (§4.5):** it wrongly rejects 1% of good questions on the correct answer, 8% counting all its reasons. Both are under the 10% this point had set itself: the work item is dropped, unless the maintainer adopts the "all reasons" reading of threshold #4, whose interval overlaps 90%.
   - **If a setting came later,** it would target the "plausible distractors" criterion, not the key: 19 of the 26 wrongful rejections come from it.
4. **The citation check.** The verifier spots only 9 deliberately shifted citations out of 38.
   - **The lead:** for an easy question, a free automatic check that verifies that the words of the correct answer are in a cited sentence. This is the anchoring indicator of §2.3, used as a check.
   - **Weakened by §4.8:** anchoring would reject 9% of easy questions, all correct according to the reference, and would let through the reference's two insufficient citations, which contain the words of the correct answer. It would remain useful only against a citation shifted to another passage, a defect the reference did not find in our easy questions.
   - **Measurement, if it is resumed:** replay with deliberately shifted citations (`replay-verifier --plant wrong_passage`, a few cents).
   - **Low priority:** the baseline finds 2 insufficient citations out of 182, and the sentence alone confirms that the citations carry the answer (§4.8).
5. **Duplicates.** They are confirmed on the baseline (9 rejections out of 364 first attempts), and coverage is about 2 points under the mixed profile. Easy questions converge on the most salient facts. The lead would be to tell the generator about the facts already taken in neighbouring zones. Low priority: a duplicate costs only a new attempt.

Outside this step:

- the **product decisions on guessability**, postponed by the maintainer;
- the **definition of a hard question** ([cost-levers.md](cost-levers.md), point 2), which awaits the end of the easy questions;
- the **cost levers**: an easy question already costs less than average.

After the easy questions, the same tool will serve for medium questions: a `medium-single` profile is added in one line (skill `benchmark`).

## 6. The decisions (taken on 2026-12-07)

The maintainer delegated these decisions on 2026-12-07 (best practice first; the maintainer tests a stable version). They were taken that day, with their reasons, in [difficulty-levels.md](difficulty-levels.md) §2; the "Proposed" column keeps the original recommendation.

| Decision | Proposed | Decided on 2026-12-07 | Cost |
|---|---|---|---|
| Definition of "easy" (§2.3), word "recognition" in the PRD, Q-13 settled on the easy side | Adopt | Adopted: F-10 says "recognition" and "one sentence of a passage"; Q-13 is closed, with the medium and hard levels ([difficulty-levels.md](difficulty-levels.md) §3) | $0; $0.10 spent on the indicators |
| Exit thresholds (§3) | Validate, with guessability as tracking and the verifier at 90% | Adopted as they are | $0 |
| Measure the verifier on our rejected easy questions (§4.2) | Done on 2026-12-04 (§4.5): 26 wrongful rejections out of 32 | Done | $0.08 spent |
| Reading of the verifier threshold (#4): the correct answer alone, or all its reasons (§4.5) | The correct answer alone | The correct answer alone (99%); rejections for distractors that are too easy are tracked separately and do not block | $0 |
| First work item (§5) | The distractors (point 2), paused since 2026-12-04 | Stays paused; the rest of the quality phase is about the medium and hard levels ([difficulty-levels.md](difficulty-levels.md)) | $0.33 for the lever, $0.06 for the echo |
| Guessability test during generation (§4.7, §5 point 2) | To decide with the postponed product decision | No test during generation: questions are about the important content of the document, not about what only the document says (Haladyna et al., 2002: avoid trivia). Guessability on fiction stays an indicative threshold | $0 |
| Answer correctness: model-made reference or judge? | The reference for the steps; the judge at the exit milestone | Adopted: the model-made reference measures each step, the judge only the exit milestone | $0.25 against $4.40 per run |
| Level threshold of medium questions, after measurement ([difficulty-levels.md](difficulty-levels.md) §6.6) | 85% before measurement | A blocking floor of 50% and a target of 80%: the confirmed share plateaus around 55% with the current generator | $0 |

## 7. Sources

Checked online on 2026-12-04 (abstract or section read).

- Anderson, L. W. and Krathwohl, D. R. (eds.) (2001). *A Taxonomy for Learning, Teaching, and Assessing*. Longman. Summary: Heer, R. (2012), *A Model of Learning Objectives*, Iowa State University, https://www.bu.edu/provost/files/2013/10/Anderson-Krathwohl-Revision-to-Blooms-Taxonomy-of-Educational-Objectives.pdf
- Krathwohl, D. R. (2002). *A Revision of Bloom's Taxonomy: An Overview*. Theory Into Practice 41(4), 212-218. https://doi.org/10.1207/s15430421tip4104_2
- Clark, P. et al. (2018). *Think you have Solved Question Answering? Try ARC*. https://arxiv.org/abs/1803.05457
- Lai, G. et al. (2017). *RACE: Large-scale ReAding Comprehension Dataset From Examinations*. EMNLP. https://arxiv.org/abs/1704.04683
- Pang, R. Y. et al. (2022). *QuALITY: Question Answering with Long Input Texts, Yes!* NAACL. https://arxiv.org/abs/2112.08608
- Sugawara, S. et al. (2018). *What Makes Reading Comprehension Questions Easier?* EMNLP. https://arxiv.org/abs/1808.09384
- Gao, Y. et al. (2019). *Difficulty Controllable Generation of Reading Comprehension Questions*. IJCAI. https://arxiv.org/abs/1807.03586
- Bandarkar, L. et al. (2024). *The Belebele Benchmark*. ACL. https://arxiv.org/abs/2308.16884
- University of Washington, Office of Educational Assessment. *Understanding Item Analyses*. https://www.washington.edu/assessment/scanning-scoring/scoring/item-analysis/
- Haladyna, T. M., Downing, S. M. and Rodriguez, M. C. (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment*. Applied Measurement in Education 15(3), 309-333. https://doi.org/10.1207/s15324818ame1503_5
- Moore, S. et al. (2023). *Assessing the Quality of Multiple-Choice Questions Using GPT-4 and Rule-Based Methods*. EC-TEL. https://arxiv.org/abs/2307.08161: automatic rules find 91% of the item-writing flaws spotted by people, GPT-4 79%.
- Kaushik, D. and Lipton, Z. C. (2018). *How Much Reading Does Reading Comprehension Require?* EMNLP. https://arxiv.org/abs/1808.04926
- Säuberli, A. and Clematide, S. (2024). *Automatic Generation and Evaluation of Reading Comprehension Test Items with Large Language Models*. READI, LREC-COLING. https://arxiv.org/abs/2404.07720: answerability with the text, guessability without the text, and their difference.
- Balepur, N. et al. (2024). *Artifacts or Abduction: How Do LLMs Answer Multiple-Choice Questions Without the Question?* ACL. https://arxiv.org/abs/2402.12483
- Zheng, L. et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. NeurIPS. https://arxiv.org/abs/2306.05685
- Thakur, A. S. et al. (2025). *Judging the Judges: Evaluating Alignment and Vulnerabilities in LLMs-as-Judges*. https://arxiv.org/abs/2406.12624: a high agreement rate can hide very different scores, hence a criterion-by-criterion calibration.
- Miller, E. (2024). *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations*. Anthropic. https://arxiv.org/abs/2411.00640: errors clustered by passage, paired differences, power calculation.

## Appendix: calculations

`PYTHONPATH=. uv run python docs/research/scripts/quality_phase_stats.py` (free, offline) gives:

- the exact bounds of the defect thresholds (Clopper-Pearson, one-sided 95%);
- the probabilities of passing depending on the true rate;
- the Wilson intervals with a cluster effect of 2;
- the verifier on the reference questions, by difficulty and by type;
- the first-attempt rejections of easy single-answer questions in the stored runs;
- the length of the options of delivered questions: correct answer the longest (ties included) against chance, and options clearly longer than the others (at least 10 characters and 10% more than the next one). The runs are passed as arguments, for example the two `easy-single` runs and the lever run.

`docs/research/scripts/easy_indicators.py` gives the indicators of the definition (§4.8): `anchoring` the anchoring of delivered questions by run and by difficulty, `reference` the anchoring against the defects of the three references, `sentence` the results of the sentence alone (free); `sentence-items` runs the sentence alone on the questions of the verifier reference, rejected ones included ($0.03).

`docs/research/scripts/echo_stats.py` gives the echo measurement (§4.7): `similarities` computes the semantic proximity and the shared words between the stem and each option (a fraction of a cent), `analyze` compares them with the guessed questions and counts the questions guessed with two orders of the options (free).

The reference draws as many accepted questions as rejected ones: its rates describe the verifier on these questions, not the frequency of defects in a delivered quiz.

| Measure | 95% interval (cluster effect 2) |
|---|---|
| Delivery 182 out of 182 | 95.9 to 100% |
| Delivery 180 out of 182 | 94.0 to 99.8% |
| First-attempt rejections 12% | 6.9 to 20.4% |
| First-attempt rejections 15% | 9.4 to 24.2% |
| Guessable 74% (all documents) | 63.7 to 81.6% |
| Guessable 7 out of 20 (invented facts, one run) | 18 to 57% |
| Guessable 21 out of 60 (invented facts, three runs) | 24 to 48% |
| Belebele, correct key confirmed 87.1% (139 questions) | 80 to 92% |
| Reference, good easy questions kept 44 out of 53 | 71 to 91% |
