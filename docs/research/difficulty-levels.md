# Difficulty levels: three levels that can be checked

> **Status as of 2026-12-07:** both parts are measured. Medium questions pass the new level floor (55% confirmed on the mixed run, for 50%, target 80%), but not the quote threshold (7%). Hard questions pass delivery, correctness, cost and time, and fail on level (8% for 80%) and on quotes (16% for 3%; the "quote the deciding words" rule, on by default since, brings them from 30% down to 10% in one strict review, without changing the share of genuinely hard ones: [citation-support.md](citation-support.md) §7); three corrections tried change nothing, the last being the distractor grid built in a structured output (§7.7, setting off), and they are delivered as they are, described honestly: two distinct passages cited, not yet genuine multi-step reasoning (§7.6, Q-15). The final mixed run passes the bench thresholds; its slowest time (97 s) exceeds the 90 s of N-7, like the references (§8).

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Base** | PRD 0.28 (F-10, Q-13 settled, D15) and 0.29 (Q-15, Q-16), DESIGN 0.41 (C-48) and 0.43, quality bench `bench-v1` 1.2.0, configurations `44748ea0` (first instructions), `ec54b189` (strict definition, abandoned), `47c6db2c` (tightened generator instructions, kept), `cd2a34ce` (crossed instructions for hard questions, withdrawn) `67c733bb` ("necessary to choose" in the hard definition, withdrawn) and `a1e3387f` (hard-question grid, `HARD_GRID` setting off, §7.7); rule 12 (no question about the document itself) changes the fingerprint again, without a paid run; comparison references: `2026-12-04_dev_f6d0da0a_nojudge-3` (mixed profile) and `2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1` (`easy-single` profile) |
| **Decisions** | taken on 2026-12-07 by delegation (the maintainer delegated quality decisions to Claude on 2026-12-07) and recorded by the coordination session; they are reopened only if a measurement contradicts them |
| **Spend** | $2.22 for the whole task, against a cap of €2.40 (about $2.79): $0.95 for the first part (§6.1), $1.26 for the second (§7.1); then $0.12 for the grid (§7.7), against a cap of €1.50 (about $1.74); judge off, no trace |
| **Rate** | 1 $ = 0.86 €, as in [cost-levers.md](cost-levers.md) |
| **Computations** | [`scripts/difficulty_levels.py`](scripts/difficulty_levels.py) and [`scripts/levels_reference.py`](scripts/levels_reference.py), free and offline |

## In brief

**What changes for the product.**

- The three difficulty levels are defined by what the learner must do: **recognize** a fact that a sentence states (easy), **understand or apply** a passage (medium), **combine** facts from two distinct places in the document (hard). The generator, the verifier and the judge read the same text.
- A hard question that rests on only one place in the document is refused before the verifier, at no cost. A document too short for two distinct places gets medium questions instead, and the quiz says so.
- For medium questions, the generator aims higher than this minimum: an answer that no sentence gives ready-made.

**What the measurements of medium questions show.**

- The training run (182 questions, first instructions) passes delivery (100%), correctness (2 wrong keys, 1%) and cost ($0.0021 per question, at the threshold). The slowest time, 91 s for a threshold of 90, is inconclusive.
- But **only one "medium" question in three really is medium** according to the reference (two blind readings by Claude, then an adjudication): the others ask for a fact or a cause that a sentence of the text gives, barely rephrased. The quotes do not prove the whole answer in 4% of cases, for a threshold of 3%: too close to decide.
- Two corrections tried on the quick test (28 questions):
  - a stricter definition for everyone: the verifier then refuses most attempts, 82% of questions are delivered and the cost is multiplied by 2.5. Abandoned;
  - more demanding instructions for the generator alone: delivery, time and cost roughly unchanged, and **57% confirmed medium instead of 29%** on the same documents. Kept.

**Decided for medium questions** (2026-12-07): the tightened instructions stay the default; the level threshold becomes a blocking floor of 50% and a target of 80%. With the current generator, the confirmed share levels off around 55%; a stronger generator would cost twenty times more (§6.6). One rule is added for all levels: no question about the document itself (its genre, its invented or real facts, its author, its title).

**What hard questions show** (182 requested, §7):

- 98% delivered, 3% wrong keys, $0.0037 per question, 102 s at worst: these thresholds pass.
- All rest on two distinct places in the document, but **in nine cases out of ten, a single place is enough to choose the correct answer**: only 8% are genuinely hard according to the reference.
- Three corrections tried on the quick test change nothing: asking the generator for "crossed" distractors, then writing "necessary to choose" in the definition the verifier also reads, finally having the generator build a grid (the two facts, then the role of each distractor) that a program re-reads (§7.7: 6 genuinely hard out of 28, against 9 without the grid, and more expensive). The first two are withdrawn, the grid stays behind a setting that is off.
- **Their quotes do not prove the whole answer in 16% of cases**: they give the context, not the deciding sentence, which the verifier finds in the surrounding passage. The defect also affects medium questions (7% on the mixed run).

**The final mixed run** (the default product, §8): 100% delivered, fewer retries, $0.0023 per question (+15%, flagged without blocking), slowest time 97 s, above the 90 s of N-7 like the two references (106 and 120 s).

**Decided for hard questions** (§7.6): they are delivered as they are, and the word "hard" is used honestly: the correct answer cites two distinct passages, which is enforced; genuine multi-step reasoning is not yet reached (8%). The question stays open (Q-15). The quote replay has been done since (setting off, [citation-support.md](citation-support.md)), and the grid too (§7.7): no effect. What remains: have the verifier check each cell of the grid, or a stronger generator for hard questions, above the cost bound (Q-16).

**Spend**: $2.22 for the whole task, against a cap of €2.40 (about $2.79); then $0.12 for the grid (§7.7).

## 1. Why redefine the levels

The three levels had existed since the MVP, but their definitions overlapped:

- **easy** was "recall of an explicit fact from a single passage", **medium** "comprehension or application (rephrasing, example)". A question that rephrases a single explicit fact was both at once. The verifier and the judge classified it differently, and the November tuning ran into it (Q-13, [TUNING.md](../../evals/results/TUNING.md));
- **hard** was "inference or synthesis across several passages". Nothing checked that the passages were really distinct: two neighbouring passages overlap by 150 characters, and a question could cite both without combining anything. Nearly half of the refused questions were hard questions judged too simple, that is 11 to 13% of the cost ([cost-levers.md](cost-levers.md), point 2).

The goal: three levels defined by what the learner must do, each with marks that a program or a model can check.

## 2. The starting decisions

Taken by delegation on 2026-12-07, with their reason:

| Decision | Reason |
|---|---|
| **Easy questions**: the proposal of [quality-phase.md](quality-phase.md) §6 is adopted. "Recognition of a fact stated in one sentence, two consecutive sentences at most"; in the PRD, "recall" becomes "recognition" and "a single passage" becomes "one sentence of a passage"; the thresholds of §3 of that document are adopted | Its two indicators, measured on 2026-12-04, did not call for changing it |
| The verifier threshold (#4 of the easy questions) is read **on the correct answer alone** (99%). Its refusals for distractors that are too easy are tracked separately and do not block | This is Belebele's reading, the measurement closest to a human truth; refusals on distractors cost a retry, not a wrong question |
| **Correctness** is measured by the model-made reference; the judge serves only at the release milestone | Fifteen times cheaper, and the reference was used to calibrate the judge |
| **Guessability**: questions are on the important content of the document, without requiring it to be specific to it, and generation does not test whether a question can be guessed (D15) | A quiz checks that the essentials were retained; MCQ item-writing guidelines ask to avoid trivial details (Haladyna, Downing and Rodriguez, 2002). A test without the document would rewrite three quarters of the questions of real documents |
| Guessability on **invented facts** stays an indicative threshold: there it comes from writing defects | No knowledge helps on an invented document |
| The **distractor** work stays paused | Its first lever brought nothing (quality-phase.md §4.6) |
| **F-41 formats**: the default settings are confirmed as they are (image slide of an ODP ignored; subtitles cut into paragraphs of about 500 characters; `chapter` field reserved for EPUB; batched generation as an option, off) | No measurement called for changing them |
| **Three levels by cognitive demand** (revised Bloom's taxonomy, Webb levels 1 to 3), with checkable marks (MAFIG, 2026). Difficulty never comes from a trick wording, an ambiguous key or an obscure detail | See §3 |
| **After measurement**: the generation instructions for medium questions aim at an answer that no sentence gives, even rephrased; the shared definition, which the verifier checks, stays the agreed text | The reference classified two medium questions in three as easy; an equally strict shared definition made the verifier refuse most attempts (§6.4, §6.6) |

## 3. The three levels

### 3.1 What the references say

- **The revised Bloom's taxonomy** (Anderson and Krathwohl, 2001; Krathwohl, 2002) sorts objectives by process: remember (recognize, recall), understand (rephrase, explain, compare, infer), apply, analyze. It serves as vocabulary, not as a measure: it does not say how to recognize the level of a given question.
- **Webb's depth-of-knowledge levels** (Webb, 1997 and 2002) describe what a task demands: level 1, recall or recognize; level 2, one more processing step (relate, classify, explain a relationship); level 3, reasoning over several elements, with evidence. The University of Florida guide (Brophy, module 3e) stresses a point that matters here: **a question's cognitive complexity is not its difficulty**. Complexity is what the question demands; difficulty is the share of learners who get it wrong, and it also depends on what they know.
- **Checkable marks come from reading research.** Sugawara et al. (2018) show that a good share of the questions in reading datasets can be solved with only the sentence of the text closest to the question: these are the easy questions. Hwang, Kim and Lee (2025) describe the complexity of a reading question on two measurable axes: the span of evidence (one sentence, several sentences) and the degree of transformation (word reuse, rephrasing, inference). MAFIG (Hwang et al., ACL 2026) constrains generation by such features and checks each one with a dedicated evaluator.
- **Controlled difficulty**: Gao et al. (2019) define an easy question as one that an automatic reader solves, and a hard one as one where it fails; Tomikawa and Uto (2025) train a generator to target a level. The RACE datasets (Lai et al., 2017) contrast lookup questions and reasoning questions.
- **Estimating real difficulty.** Asking a model "is this question hard?" works poorly; simulating learners who answer works better (Acquaye et al., 2026). Hence the ordering indicator of §5.3: a small model that answers, rather than a model that rates.

### 3.2 The definitions

The exact text is in `DIFFICULTY_DEFINITIONS` (`src/quiztonic/generation/generator.py`), the single source for the generator, the verifier and the judge. In English:

| Level | What the learner does | Marks |
|---|---|---|
| **Easy** (Webb 1) | **Recognizes a fact** stated in one sentence (two consecutive ones at most). The stem asks for this fact directly; the correct answer may reuse the sentence's words; the distractors are of the same type, taken from the document | Anchoring: the correct answer reuses most of the words of a cited sentence; a single passage cited |
| **Medium** (Webb 2) | **Understands a passage**, instead of spotting its words, through at least one of: (a) the fact said differently, at most 4 consecutive words reused (names and technical terms aside); (b) a relationship that the passage explains: cause, consequence, purpose, comparison, order; (c) a new example, or the application of a rule or a definition; (d) the link between two or more sentences of the passage | A single passage establishes the answer (a second one can only be its overlapping neighbour); share of rephrased questions; the level given by the reference is not "easy" |
| **Hard** (Webb 3) | **Combines at least two facts** located in at least two distinct passages: a chain of facts, a conclusion that no sentence states, or a fine distinction between close notions. A conclusion drawn from a single passage is medium. The correct answer never reuses a single sentence; the distractors are almost-right conclusions | At least two cited passages that do not overlap, each necessary; necessity indicator: a small model with a single passage fails more often than with all of them; weak anchoring |

For the medium level, this definition is the floor that the verifier checks; the generator's instructions aim higher, an answer that no sentence gives ready-made (§6.6).

Two writing rules hold for all three: no definition names another level (the verifier sees only the definition of the targeted level, C-12), and difficulty comes from reasoning, never from a trick wording.

## 4. The checks

### 4.1 Free, during generation

- **A hard question must cite, in support of its correct answer, at least two passages that do not overlap** (`hard_one_passage`). Otherwise it is refused before the verifier, and the generator gets a message telling it what to do: combine a fact from a related passage, or from a main passage that is not its neighbour, and cite both.
- **The related passages offered to hard questions exclude the zone's neighbours** that overlap it; otherwise the generator often received as "another passage" the edge of its own zone.
- **Document too short**: when the targeted zone does not have two distinct passages, the requested hard questions become medium, with the warning `hard_as_medium`. A hard question would be impossible there; better to say so than to fail.

### 4.2 Free, in every run's report

- **Passages behind the correct answer**, per level: a single passage, or two or more distinct ones.
- **Rephrased questions**, per level: the stem and the correct answer do not copy more than 4 consecutive words from the cited excerpts, proper nouns and numbers aside. Lowercase technical terms count as copied words: the indicator is slightly stricter than the definition.
- **Anchoring** (since 2026-12-04): the correct answer reuses at least half of the content words of a quote.

Rephrasing stays an indicator, not a check: it is only one of the four routes to a medium question, and a question that explains a cause can legitimately reuse the words of the text. Making it a precheck would refuse good questions (§6).

### 4.3 By the verifier

The verifier's criterion (d) judges the level with the new definition. It does not see passage boundaries: it judges the reasoning, the precheck judges the structure.

### 4.4 On demand, a few cents

- **Ordering indicator** (`answer-check --condition retrieved_passage`): see §5.3.
- **Necessity indicator** (`--condition single_passage --condition cited_passages`): for each hard question, a small model answers with all the cited passages, then with each one alone. A question where each passage is necessary is solved with all of them and with none alone.

## 5. The thresholds

### 5.1 Single-answer medium questions (`medium-single`, training split)

| # | Threshold | Value | Blocking |
|---|---|---|---|
| 1 | Questions delivered | ≥ 98% | yes |
| 2 | Wrong key (reference) | ≤ 3% | yes |
| 3 | Quote that does not prove the answer (reference) | ≤ 3% | yes |
| 4 | Level confirmed by the reference (medium or above) | ≥ 50%, target 80% (85% before measurement, §6.6) | yes for the floor |
| 5 | Cost per delivered question | ≤ €0.0018 (about $0.0021) | yes |
| 6 | Slowest time (p95 per document) | ≤ 90 s | yes |
| 7 | Refusals at the first attempt | ≤ 20% | no |
| 8 | Guessable without the document, invented facts | ≤ 40% | indicative |

### 5.2 Single-answer hard questions (`hard-single`)

The same, except: delivered ≥ 95%, level confirmed ≥ 80%, cost ≤ €0.0035 (about $0.0041), refusals at the first attempt ≤ 30% (non-blocking), and slowest time ≤ 120 s, the per-document deadline (decided on 2026-12-07: a hard question reads more text; the mixed profile keeps the 90 s of N-7). A hard question asks more work of the generator and the verifier: it costs more, and more first attempts fail.

### 5.3 The ordering indicator

If the levels really measure an increasing demand, a hurried learner should succeed less often from easy to medium, then to hard. We simulate this with a **hurried reader**: a small model receives the question and the **single passage of the document closest to the stem**, found by the product's embeddings, like a learner who searches for the keyword and reads the surrounding paragraph.

Why this reader:

- it is the skimming strategy studied by QuALITY (Pang et al., 2022), where hurried readers succeed at lookup questions and miss those that require the whole text;
- it is the difficulty definition of Gao et al. (2019): easy if an automatic reader solves it;
- it answers instead of rating, as Acquaye et al. (2026) recommend;
- it costs less than $0.00025 per question, when a learner who reads the whole document would cost a hundred times more and would succeed at almost everything.

**The chosen model is weak: Llama 3.1 8B**, without reasoning. The first attempt, with the verifier's model (gpt-oss-120b), solved almost everything at all levels (§6.5): a reader that is too strong separates nothing.

**The chosen measure**: among the single-answer questions that this reader **does not guess** from the options alone, the share it solves with the closest passage. Questions that ask "why" are often guessed by common sense, and general knowledge would mask reading: this is the Florida guide's distinction between complexity and difficulty.

The result is read per level, without a threshold: it is a consistency check, not a score.

## 6. Measurements: medium questions

### 6.1 What was run

In order, from cheapest to most expensive. Actual spend, judge off, no trace:

| Measurement | What it says | Spend |
|---|---|---|
| Free figures on the recorded runs ([`scripts/difficulty_levels.py`](scripts/difficulty_levels.py) `stored`) | What the new checks would have changed in the mixed runs of 2026-12-04 | $0 |
| Verifier replay with the new definitions, on the 224 questions of the reference mixed run | What it now refuses for level, before paying for a run | $0.13 |
| Quick test `medium-single` (3 documents, 28 questions) | The plumbing | $0.05 |
| Training run `medium-single` (16 documents, 182 questions) | The thresholds of §5.1 | $0.32; 13% of calls replayed from the cache (the quick test) |
| Answer checks: guessability (gpt-oss-120b, options only) and hurried reader (gpt-oss-120b, then Llama 3.1 8B) on the easy, mixed and medium runs | Threshold #8 and ordering indicator (§6.5) | $0.20 |
| Model-made reference on the 182 medium questions (§6.4) | Thresholds #2, #3 and #4 | $0 (no OpenRouter credits) |
| Quick test `hard-single`, configuration `44748ea0` (§7) | The plumbing of hard questions | $0.09 |
| Quick test `medium-single`, strict definition (`ec54b189`, §6.6) | First correction of the level | $0.10 |
| Quick test `medium-single`, tightened generator instructions (`47c6db2c`, §6.6), and its reference | Second correction of the level | $0.06 |
| **Total** | | **$0.95** |

### 6.2 Before the run: what the recorded runs said

- **Hard questions**: in the three mixed runs of 2026-12-04, 69 to 82% of the delivered hard questions base their correct answer on two distinct passages. The new check would therefore have refused 18 to 31% of the hard questions delivered that day: a retry cost to watch in PR 2, but it is exactly what the definition excludes.
- **Medium questions**: 51 to 61% were rephrased (at most 4 words copied). As a precheck, rephrasing would have refused 4 medium questions out of 10, many of which explain a cause or apply a rule with the words of the text. It stays an indicator.
- **The verifier replayed with the new definitions** refuses for level 10 of the 88 medium questions delivered that day. Eight of these ten copy more than 4 words of the text, whereas it refuses only 2 of the 46 rephrased questions: it applies the new boundary between easy and medium. It also refuses 12 of the 40 delivered hard questions, with no clear link to the number of passages (it does not see their boundaries): hence the free check of §4.1. Its other additional refusals are mostly about a distractor it cannot decide, a case that the blind check catches in the product, unrelated to the definitions.

### 6.3 The thresholds

Run `2026-12-07_dev-medium-single_44748ea0_nojudge` (configuration `44748ea0`, first instructions). 95% Wilson intervals, which count the questions as independent: somewhat optimistic (quality-phase.md §3.2).

| # | Threshold | Measure | Interval | Verdict |
|---|---|---|---|---|
| 1 | Questions delivered ≥ 98% | **100%** (182 out of 182) | 97.9 to 100% | passes |
| 2 | Wrong key ≤ 3% (reference) | **1.1%** (2 out of 182) | 0.3 to 3.9% | passes |
| 3 | Quote that does not prove the answer ≤ 3% (reference) | **3.9%** (7 out of 180) | 1.9 to 7.8% | **inconclusive** |
| 4 | Level confirmed by the reference ≥ 85% (floor of 50% since, §6.6) | **32%** (59 out of 182) | 26 to 40% | **fails** |
| 5 | Cost per delivered question ≤ €0.0018 (about $0.0021) | **$0.0021** | one run | passes, at the threshold |
| 6 | Slowest time (p95 per document) ≤ 90 s | **91 s** | about ±20 s from one run to the next | **inconclusive** |
| 7 | Refusals at the first attempt ≤ 20% (non-blocking) | **18.1%** | | passes |
| 8 | Guessable without the document, invented facts ≤ 40% (indicative) | **65%** (13 out of 20) | 43 to 82% | above (easy: 50%) |

- **The two wrong keys**: an ambiguous attribution (two defensible options) and a question where no option is true.
- **The seven insufficient quotes** are specific to medium questions: the correct answer combines two elements and the quote covers only one (half of a double option, interpretation of an observation), a formula cut by the PDF reading, and three questions on a course outline (a list of headings that the quote does not connect). The tightened instructions ask to cite every sentence the answer needs (§6.6).
- **The slowest time** is one second from the threshold, within the run-to-run noise; a second run was not paid for, the budget going to the level correction.
- **The guessability of invented facts** (65%) is above the indicative threshold, like that of easy questions (50%): a question that asks "why" is more often guessed by common sense. This threshold stays indicative (§2).

Comparison with the medium questions of the two reference mixed runs (same split, same core, old definitions; the profile differs, so `quality compare` does not apply):

| | `medium-single` run | Medium questions of mixed run `-3` | Medium questions of mixed run `-2` |
|---|---|---|---|
| Refusals at the first attempt | 18.1% | 18.0% | 21.3% |
| Rephrased (at most 4 words copied) | 78% | 57% | 61% |
| Anchored (half of the correct answer's words in a quote) | 53% | 68% (measurement of quality-phase.md §4.8) | — |
| Correct answer on a single passage | 97% | 91% | 93% |

The new definitions move medium questions where they were expected: more rephrasing, less reuse of the text, a single passage, with no more refusals at the first attempt.

### 6.4 The model-made reference

The protocol of the easy questions ([quality-phase.md](quality-phase.md) §4.3), with one more label: the level the question really demands ([INSTRUCTIONS.md](../../evals/results/bench-v1/components/levels-reference/INSTRUCTIONS.md)). Two blind passes by Claude Opus 5.5 with high reasoning effort, on batches split differently (6 then 5), then an adjudication by Claude with maximum reasoning effort on the 36 questions whose verdict or level differs. The annotator chooses **the lowest level whose definition fits entirely**, and the lowest when in doubt. Files and biases: [`levels-reference/`](../../evals/results/bench-v1/components/levels-reference/README.md).

**What it says about the 182 medium questions:**

| Level according to the reference | Questions | Share |
|---|---|---|
| easy | 122 | 67% |
| medium | 59 | 32% |
| hard | 1 | 1% |

- The two passes agree on the level of 147 questions out of 182 (81%); 34 of the 35 disagreements were between easy and medium, and the adjudication settled 31 of them as easy.
- **What the reference classifies as easy**: the question asks for a fact or a cause that a sentence states ("parce que", "c'est pourquoi", a definition), and the correct answer shares that sentence's distinctive words, even slightly rephrased or dressed up as a case. 93 of these 122 questions nevertheless pass the report's "rephrased" indicator (at most 4 consecutive words copied): a single distinctive word is enough to locate the sentence.
- **What it confirms as medium**: a link between several sentences of the passage (36 times), the fact really said differently (29), a relationship that the passage explains without giving it ready-made (25), a rule applied to a new case (16).

The shared definition let these questions through: a fact "said differently" or a relationship "that the passage explains" is medium for the verifier, whereas a reader recognizes it in a sentence. This is the measurement that contradicts the starting decision on this point (§2); the two corrections tried are in §6.6.

### 6.5 The ordering indicator

**First attempt, with gpt-oss-120b: it saturates.** With the passage closest to the stem, it finds the correct answer of 94% of the single-answer easy questions, 98% of the medium ones and 96% of the hard ones (reference mixed run). A reasoning model that knows the world solves almost everything, whatever the level: it separates nothing.

**Second attempt, with a weaker "learner", Llama 3.1 8B**, a small model without reasoning, which knows less. Raw, it does not separate the levels either, because it guesses many medium and hard questions without reading: 83% of the medium and 84% of the hard questions of the mixed run, against 69% of the easy ones. A question that asks "why" is often guessed by common sense; a question that asks for a date taken from the text is not. This is the Florida guide's distinction: a question's complexity is not its difficulty.

**The chosen indicator**: among the questions that the weak learner **does not guess** without the document, the share it solves with the closest passage. This removes what general knowledge solves, and what remains is reading. Single-answer questions:

| Run | Level | Not guessed | Solved with the passage |
|---|---|---|---|
| Mixed `-3` (old definitions) | easy | 11 | 64% (35 to 85) |
| | medium | 11 | 45% (21 to 72) |
| | hard | 4 | 25% (5 to 70) |
| `easy-single` `_r1` | easy | 60 | 53% (41 to 65) |
| `medium-single` (new definitions) | medium | 38 | 47% (32 to 63) |
| `hard-single` (`47c6db2c`, §7.4) | hard | 53 | 25% (15 to 38) |

The direction is right. Between easy and medium, the gap stays within the noise: about three times more non-guessed questions would be needed to separate them; hard questions separate from easy ones (§7.4). The indicator costs about $0.05 per run (two calls per question).

### 6.6 Correcting the medium level: two attempts

On the quick split (3 documents, 28 questions, same slots), compared with the 28 questions of the first instructions on these documents (the training run replayed those of the quick test, 27 identical out of 28):

| | First instructions (`44748ea0`) | Attempt 1: strict definition (`ec54b189`) | Attempt 2: tightened generator instructions (`47c6db2c`) |
|---|---|---|---|
| What changes | — | The shared definition: no sentence may give the answer, even rephrased | The shared definition goes back to the agreed text; only the generator's instructions aim higher |
| Questions delivered | 28 out of 28 | **23 out of 28** | 28 out of 28 |
| Refusals at the first attempt | 10.7% | **57.1%** | 7.1% |
| Cost per delivered question | $0.0019 | **$0.0045** | $0.0022 ($0.00215) |
| Slowest time (p95) | 79 s | **119 s** | 80 s |
| Wrong key, insufficient quote (reference) | 0, 0 | not measured | 0, 0 |
| **Confirmed medium (reference)** | **29%** (8 out of 28) | not measured | **57%** (16 out of 28; 39 to 74%) |

**Attempt 1, the strict definition, abandoned.** The verifier, which reads the same definition, refused 25 attempts for level, with the expected reason: "a sentence states the answer", including when the question dresses the sentence up as a case, which the reference also classifies as easy. The verifier therefore follows the boundary; it is the generator that cannot, on short and explicit texts, write enough questions whose answer no sentence gives. After three attempts, 9 slots out of 32 (including 4 replacements) failed: 5 questions are missing, and the cost is multiplied by 2.5.

**Attempt 2, the generator's instructions alone, kept.** The definition, which the verifier checks, is the floor agreed at the start. The generation instructions (`generation.md`, `generation_batch.md`) aim higher:

- aim at an answer that no sentence gives, even rephrased;
- preferably, in this order: a case or an example that differs from what the passage describes (other people, place, numbers or objects); what several distinct sentences establish together; a relationship that follows from the passage without a sentence stating it;
- never ask again for a cause, a consequence or a fact that a sentence already gives ("parce que", "c'est pourquoi", "afin de", a definition), even rephrased;
- cite every sentence the answer needs.

Delivery, time and refusals stay those of the first instructions, and the share of confirmed medium questions doubles. The gain (28 points on the same slots) exceeds what a quick test detects (about 15 points), but the interval stays wide: the mixed run of the second PR will measure it on more questions. The cost rises a little ($0.00215 against $0.00191 on the same test), probably through more numerous quotes: to watch against the €0.0018 threshold (about $0.0021).

**What stays easy with attempt 2** (12 questions out of 28): a cause, a purpose or a consequence that a sentence gives, asked again despite the instructions (5); a case that reuses the situation the text already describes (4); a sequence that a single sentence states (1); and two questions on the invented document's disclaimer ("ces faits sont imaginaires", "these facts are imaginary"), a separate defect: a question should not be about a document's notice.

**The final mixed run confirms it on the full split** (§8): 55% of the 89 medium questions are confirmed (45 to 65%), against 32% with the first instructions. The share that stays easy has the same causes; the two questions on the invented document's disclaimer now have a separate generation rule (rule 12: never ask about the document itself, its genre, its invented or real facts, its author, its title).

**Decided on 2026-12-07** (coordination session, by delegation): the tightened instructions stay the default configuration, and the level threshold of medium questions becomes

- **a blocking floor: at least 50%** of the delivered medium questions confirmed medium or above by the reference, that is "more than recognizing a sentence" for at least half;
- **a target of 80%**, tracked at every step.

**The limit, stated honestly**: with the current generator (Claude Haiku 5.5), the confirmed share levels off around 55 to 57%. The two routes to go higher cost more than the cost threshold: have the verifier enforce the requirement (attempt 1: 82% of questions delivered, cost multiplied by 2.5), or a stronger generator.

**The attempt with Claude Sonnet 5.5 was not run** (decided on 2026-12-07 by the coordination session). It was planned on the same 28 slots, with a rule set in advance: route medium questions to it if it reaches 80% confirmed medium and at most 3% wrong keys, for at most €0.005 (about $0.0058) per question. The computation, done on the tokens (word pieces) that the quick test of the tightened instructions made the generator read and write (127,000 input, 59,000 output), at Sonnet's prices ($2 and $10 per million, twenty times Haiku): about $0.85 of generation, that is **$0.03 per question** and $0.86 for the test. That is more than five times the €0.005 bound, and fifteen times the current cost of a medium question ($0.00215): whatever the level reached, the rule could not lead to routing. **A generator per level stays an open question** (Q-16), to revisit if a cheaper strong model appears or if the cost bound changes.

## 7. Measurements: hard questions

### 7.1 What was run

In order, from cheapest to most expensive. Actual spend, judge off, no trace:

| Measurement | What it says | Spend |
|---|---|---|
| Quick test `hard-single`, first instructions (`44748ea0`, already counted in §6.1) | The plumbing | $0.09 |
| Training run `hard-single` (16 documents, 182 questions, configuration `47c6db2c`) | The thresholds of §5.2 | $0.65 |
| Answer check by Llama 3.1 8B on this run: options only, each cited passage alone, all cited passages together, closest passage | Necessity and ordering indicators (§7.4) | $0.14 |
| Model-made reference on the 179 delivered questions, then strict review of those that both passes classify as hard (§7.3) | Thresholds #2, #3 and #4 | $0 (no OpenRouter credits) |
| Final mixed run (§8) and reference of its 89 medium questions | The default product against the reference of 2026-12-04 | $0.30; 25% of calls replayed from the cache |
| Quick test `hard-single` with crossed instructions (`cd2a34ce`, §7.5) and its reference | A correction of the hard level | $0.08 |
| Quick test `hard-single` with "necessary to choose" in the shared definition (`67c733bb`, §7.5) and its reference | A second correction, authorized by the coordination session (a single quick test, under €0.15, about $0.17) | $0.09 |
| **Total of the second part** | | **$1.26** |

**Total of the task: $2.22**, against a cap of €2.40 (about $2.79), raised from €2.00 to €2.40 (about $2.33 to $2.79) by the coordination session on 2026-12-07.

### 7.2 The thresholds

Run `2026-12-07_dev-hard-single_47c6db2c_nojudge`. 95% Wilson intervals, somewhat optimistic (§6.3).

| # | Threshold | Measure | Interval | Verdict |
|---|---|---|---|---|
| 1 | Questions delivered ≥ 95% | **98.4%** (179 out of 182) | 95.3 to 99.4% | passes |
| 2 | Wrong key ≤ 3% (reference) | **2.8%** (5 out of 179) | 1.2 to 6.4% | passes, at the threshold |
| 3 | Quote that does not prove the answer ≤ 3% (reference) | **16%** (28 out of 174) | 11 to 22% | **fails** |
| 4 | Level confirmed hard by the reference ≥ 80% | **8%** (14 out of 179) | 5 to 13% | **fails** |
| 5 | Cost per delivered question ≤ €0.0035 (about $0.0041) | **$0.0037** | one run | passes |
| 6 | Slowest time (p95 per document) ≤ 120 s | **102 s** | about ±20 s from one run to the next | passes |
| 7 | Refusals at the first attempt ≤ 30% (non-blocking) | **32%** | average per document | above, non-blocking |
| 8 | Guessable without the document, invented facts ≤ 40% (indicative) | **30%** (6 out of 20, Llama 3.1 8B) | 15 to 52% | passes |

- **The five wrong keys**: three where the document does not give the expected answer (the text says the king is tried for treason, never what it consists of), two in Maspero's biography, where the correct answer attributes a role or a date to the wrong person or the wrong period.
- **The insufficient quotes** are the new defect: the two passes agree on 24 of the 28. The quote reuses the context or a fragment, not the sentence that decides the answer. For example, a question asks what to do when the data collected differ from the data expected: the quote recalls that the survey collects data and that one must stay attentive to discrepancies, but not the sentence that says to adjust the method and check data quality. The verifier reads the whole passage around the quote (1,200 characters), where the evidence is: it accepts. The learner, though, sees only the quote. The defect also exists for medium questions (4% then 7%, §6.3 and §8); it is more frequent for hard questions, which need more facts. 8 of the 28 come from the same English book (Ball).
- **The slowest time** passes the 120 s threshold; it would exceed the 90 s of N-7, which apply to the mixed profile (§8).
- **The guessability of invented facts** is measured with Llama 3.1 8B, weaker than the verifier's model used for medium questions (on medium questions, Llama guesses 55%, gpt-oss-120b 65%): it is a lower bound.

### 7.3 The model-made reference

The protocol of medium questions (§6.4) on the 179 delivered questions: two blind passes by Claude Opus 5.5 with high reasoning effort, on batches split differently (6 then 5), then an adjudication with maximum reasoning effort of the 39 questions whose verdict or level differs (opinions A and B in random order, seed 20261209). One step is added: the strict review.

**The two passes read "hard" in two ways.** They agree on the level of 140 questions out of 179 (78%): 38 hard, 79 medium, 23 easy. 28 of the 39 disagreements are between hard and medium. The justifications show why:

- some batches judge the level by what is needed to **prove** the correct answer as written: it combines two facts from two places, so hard;
- the others by what is needed to **choose** it among the four options: if a single place in the text, or the stem itself, already rules out all the distractors, the learner has nothing to combine, so medium.

The instructions ask for the lowest level that fits entirely: the second reading follows from that. It is also the shortcut described by Min et al. (2019) and Jiang and Bansal (2019): a question that combines two facts is often solved with only one, when the distractors do not prevent it.

**The adjudication** makes this reading explicit ("necessary to choose"): none of the 39 disputed questions is hard.

**The strict review.** The 38 questions that both passes classify as hard were re-read one by one by the same adjudicator, with maximum reasoning effort, with the same explicit reading (seed 20261212): 14 stay hard, 24 become medium. The two passes were not wrong: they applied the "prove" reading.

**The reference**: 14 hard out of 179 (8%), 129 medium, 36 easy. What stays genuinely hard are "two facts, two distractors each" grids: each distractor is right on one fact and wrong on the other, and both places must be read to rule it out. The files are in [`levels-reference/hard/`](../../evals/results/bench-v1/components/levels-reference/README.md), with the strict review (`labels-strict-check.json`).

### 7.4 Necessity and ordering: the small model

**The necessity indicator.** For each hard question that cites at least two distinct passages (177), Llama 3.1 8B answers three times in a row: with each cited passage alone, then with all of them together. A question where each passage is necessary is solved with all of them and with none alone.

| | All questions | Those it does not guess without the document (52) |
|---|---|---|
| Solved with all the cited passages | 79% | 42% |
| Solved with a single passage (per call) | 73% | 28% |
| Each passage necessary | 6 out of 136 | 4 out of 52 |

The direction is right (a passage alone helps less than all of them), but the indicator measures little: the small model often fails even with all the passages, and it guesses 69% of hard questions without reading. The reference (§7.3) stays the level check; this indicator stays on demand.

**The ordering indicator** (§5.3), among the questions the small model does not guess:

| Run | Level | Not guessed | Solved with the closest passage |
|---|---|---|---|
| `easy-single` `_r1` | easy | 60 | 53% (41 to 65) |
| `medium-single` (`44748ea0`) | medium | 38 | 47% (32 to 63) |
| `hard-single` (`47c6db2c`) | hard | 53 | **25%** (15 to 38) |

Hard questions clearly separate from easy ones: a reader who reads only the paragraph found by the keyword solves half as many. Between easy and medium, the gap stays within the noise.

### 7.5 Correcting the hard level: two attempts

The hard questions ruled out by the reference are not badly built: their correct answer does combine two facts from two places in the document, but **a single one of these places is enough to rule out all the distractors**. This is the shortcut described by Min et al. (2019) and Jiang and Bansal (2019) for "multi-hop" questions: a question that combines two facts is often solved with only one when the distractors do not prevent it.

**The attempt** (configuration `cd2a34ce`, quick test `2026-12-07_smoke-hard-single_cd2a34ce_nojudge`, $0.08): the generation instructions for hard questions ask that each passage be necessary to **choose**, not only to confirm; "crossed" distractors (one right on the first fact and wrong on the second, another the reverse); neither of the two facts in the stem. Compared with the 28 questions of the training run on the same three documents, with the same reference (two passes, adjudication, strict review by the same adjudicator, both series mixed document by document):

| Same 3 documents, 28 questions | Training-run instructions (`47c6db2c`) | Crossed instructions (`cd2a34ce`) |
|---|---|---|
| Refusals at the first attempt | 36% (10 out of 28) | **7%** (2 out of 28) |
| Cost per delivered question | $0.0036 | **$0.0028** |
| Time per document (the longest) | 67 s | 60 s |
| Hard according to both passes, before strict review | 11 | 21 |
| **Confirmed hard, strict reading** | **5** | **5** |
| Wrong key | 1 | 2 |
| Quote that does not prove the whole answer | 4 | 3 |

The generator writes questions that **look** harder (the two passes classify twice as many as hard), and the verifier accepts them more often at the first attempt; but a single place is still enough to choose in the same proportions. **The instructions miss their goal: they are withdrawn**, and the run stays in the history as a negative result. What stays genuinely hard, in both series, are "two facts, two distractors each" grids (a salinity threshold and a prohibition rule, for example): the generator can write them, but not on command.

**Before the second attempt, a free check.** The questions ruled out by the strict review fall into three groups, according to the adjudicator's justifications: the two places follow each other and read as one ("in the same section"); the stem itself gives one of the two facts; or a single paragraph rules out all the distractors, the second fact being true but useless for choosing. The first two causes could have been checked at no cost. But neither the distance between the quotes (600, 1,200 or 2,000 characters) nor citing two different sections separates the genuinely hard questions from the others: the cause lies in the meaning of the options, not in where the quotes are.

**The second attempt** (configuration `67c733bb`, quick test `2026-12-07_smoke-hard-single_67c733bb_nojudge`, $0.09) therefore targets the cause itself: the shared definition of the hard level, which the generator and the verifier read, specifies that each passage is necessary **to choose** the correct answer ("with the stem and only one of these passages, at least one distractor cannot be ruled out"). Until then the verifier judged the level by the reasoning that establishes the correct answer. Rule set before the run: keep this change only if at least half of the delivered questions are genuinely hard, with at least 26 questions out of 28 and at most €0.0035 (about $0.0041) per question.

To compare under the same protocol, the 28 new questions and the 28 of the training run on the same documents were mixed document by document, under neutral numbers, and labelled in a single strict reading by three Claude annotators with maximum reasoning effort, one per document ([`levels-reference/hard-smoke-pick/`](../../evals/results/bench-v1/components/levels-reference/README.md)):

| Same 3 documents, 28 questions, same blind reading | Current definition (`47c6db2c`) | "Necessary to choose" (`67c733bb`) |
|---|---|---|
| Questions delivered | 28 out of 28 | 28 out of 28 |
| Refusals at the first attempt | 36% | 37% |
| Cost per delivered question | $0.0036 | $0.0034 |
| Time per document (the longest) | 67 s | 92 s |
| **Genuinely hard** | **5** (18%) | **6** (21%) |
| Medium, easy | 18, 5 | 18, 4 |
| Wrong key | 1 | 0 |
| Quote that does not prove the whole answer | 5 | 1 |

The reading of the old questions finds the 5 hard questions of the full reference: the single reading is faithful to the long protocol. **The change does not move the level** (one more question, within the noise): the verifier refuses 7 attempts for level, as many as before, and the questions it then accepts stay medium. **It is withdrawn**; the run stays in the history as a second negative result. The more complete quotes (1 out of 28 against 5) are a signal to follow, not a proof on so few questions.

### 7.6 What is decided, what stays open

**The assessment.** Hard questions pass delivery, correctness, cost and time. They fail two blocking thresholds: level (8% for 80%) and quotes (16% for 3%). Two corrections were tried, one on the generator side, the other on the shared-definition and verifier side: neither moves the level (§7.5).

**Decided on 2026-12-07** (coordination session): hard questions are delivered as they are, and described honestly. **"Hard" means today: the correct answer cites two distinct passages of the document, which a free check enforces; genuine multi-step reasoning is not yet reached (8% of hard questions according to the reference).** In nine cases out of ten, a single place in the document is enough to rule out the distractors: the question is a good medium question, rarely an easy one. The question stays open in the product reference (Q-15).

**What we know of the routes to go further:**

| Route | What we know of it | Cost |
|---|---|---|
| Ask the generator for "crossed" distractors | Tried (§7.5): the questions look harder, they are not harder (5 out of 28 in both cases) | withdrawn |
| Write "necessary to choose" in the definition that the generator and the verifier read | Tried (§7.5): 6 out of 28 against 5; the verifier does not refuse more attempts, and so sees the difference no better than the generator | withdrawn |
| A stronger generator for hard questions | Not measured. Claude Sonnet 5.5 costs twenty times Haiku per token: about $0.06 per question according to this run's tokens, for a threshold of €0.0035 (about $0.0041) (Q-16) | outside the threshold |
| Build the grid instead of asking for it: the generator first states the two facts, then builds the four options as a grid (each distractor right on one fact, wrong on the other) in a structured output, which a program can re-read | Tried (§7.7): 6 genuinely hard out of 28, against 9 for the old questions in the same reading; the generator fills in the grid without respecting it, and costs 20% more | setting off |

**For the quotes** (measured since, see [citation-support.md](citation-support.md): the replay finds no wording of the current verifier that spots these quotes without refusing too many good questions; the setting stays off), independently of the level: the defect also affects medium questions (7% on the mixed run). The cheapest measurement is a verifier replay on the training run, having it judge faithfulness on the quotes alone rather than on the whole passage (about $0.12); if it spots them, a generation rule ("the quote contains the sentence that gives each part of the correct answer, not only its context") would follow.

**Recommendation for what comes next**: first the quote replay, cheap and useful at every level; then, if the hard level stays a priority, the built grid, which needs design work before any test.

### 7.7 Third attempt: the built grid

> **Status as of 2026-12-07:** measured on a quick test; the grid does not make the questions harder and costs more. The `QUIZTONIC_GENERATION__HARD_GRID` setting stays off; the training run was not paid for (DESIGN 0.47, C-53; PRD 0.30, Q-15).

**In brief.** The first two attempts asked in free text for "crossed" distractors. This one has them **built**: for a hard question, the generator first fills in a grid, then writes the question, and a program re-reads the grid at no cost. Out of 28 questions, 6 are genuinely hard, against 9 for the old questions of the same documents re-read blind in the same batches, and the cost goes to $0.0044 per question, above the €0.0035 threshold (about $0.0041). The generator declares distractors "right on one fact, wrong on the other" that in reality a single passage, or the stem, rules out. The setting stays off.

**What was built** (configuration `a1e3387f`, quick test `2026-12-07_smoke-hard-single_a1e3387f_nojudge`, $0.12). With the setting, the generator's response for a hard slot starts with four fields, before the question itself:

| Field | What the generator writes in it |
|---|---|
| `fact_a` | a fact from a main passage, with its passage number |
| `fact_b` | a second fact, from a passage that does not overlap the first |
| `bridge` | the conclusion that the two facts give together, and neither alone: the correct answer |
| `distractor_plan` | for each distractor, its text, and whether fact A alone rules it out, whether fact B alone rules it out |

The instructions ask for at least one distractor right on fact A and wrong by fact B, another the reverse, and a stem that gives neither fact. The program refuses, before the verifier, a grid whose two facts come from the same passage (or from two overlapping neighbours), where a passage is not cited for the correct answer, whose plan does not reproduce the distractors exactly, or in which one of the facts alone rules out all the distractors. This is exactly the reference's criterion ("with the stem and only one of the passages, at least one distractor cannot be ruled out"); but these are the generator's declarations, which a program cannot verify.

**The rule, set before labelling**: pay for the training run (about $0.64) only if at least 9 of the 28 questions of the quick test are genuinely hard (about 30%, the adoption threshold set for the training run), against 5 out of 28 in the full reference of these documents.

**The measurement.** Same protocol as for the second attempt (§7.5): the 28 new questions and the 28 of the training run on the same three documents, mixed document by document under neutral numbers, a single strict reading by three Claude annotators with maximum reasoning effort, one per document, with the same instructions ([`levels-reference/hard-grid-smoke/`](../../evals/results/bench-v1/components/levels-reference/README.md), seed 20261215):

| Same 3 documents, 28 questions, same blind reading | Without grid (`47c6db2c`) | With grid (`a1e3387f`) |
|---|---|---|
| Questions delivered | 28 out of 28 | 28 out of 28 |
| Refusals at the first attempt | 36% (10) | **21%** (6), of which 5 by the grid check |
| Cost per delivered question | $0.0036 | **$0.0044** |
| Time per document (the longest) | 67 s | 99 s |
| **Genuinely hard** | **9** (32%) | **6** (21%, interval 10 to 40%) |
| Medium, easy | 17, 2 | 22, 0 |
| Wrong key | 0 | 0 |
| Quote that does not prove the whole answer | 5 | 4 |

The rule is not met (6 for 9): **the training run is not launched**, and the setting stays off.

- **This reading is broader than the previous one.** The same 28 old questions count 9 hard ones in it, against 5 in the reading of the second attempt and in the full reference; these 5 are among the 9, and the two readings agree on 21 questions out of 28. Hence the comparison within one reading: the grid does worse than without it, not better.
- **Why the grid fails**, according to the annotators' justifications on the 22 new questions judged medium: the stem itself gives one of the two facts (8 questions), despite the instructions; the two facts follow each other in the same section and read as a single place (7), whereas the program sees them in two distinct passages; a single passage rules out all the distractors (7), including the one the generator declared "right on fact A". These are the three causes already seen (§7.5): the grid does not make them recede.
- **What stays hard** has the same shape as before: a numerical threshold and a rule (a lagoon at 39 grams per litre, a vaccination coverage for a given reproduction rate). Four of the six hard questions form two pairs on the same case.
- **The cost rises** by 20%: the generator writes the grid, and above all reasons longer (about 50% more words produced per question). The grid check saves verifier refusals, but not enough to compensate.

**What we take from it.** The small generation model can fill in a grid, but it cannot judge whether a single passage rules out a distractor: it declares the grid crossed when it is not. A free check can only re-read its declarations. The remaining leads go through a second opinion: have the verifier check each cell of the grid (one precise question per distractor, easier to judge than "necessary to choose", which gave nothing in §7.5; about $0.00035 more per question, estimated from the verifier's current cost), or a stronger generator for hard questions, above the cost bound (Q-16).

## 8. The final mixed run

Run `2026-12-07_dev_47c6db2c_nojudge`: the default profile (the manifest as is, about 30% easy, 50% medium, 20% hard, one third with several correct answers), configuration `47c6db2c`, that of PR 1; the crossed instructions of §7.5 are not in it. Compared with `quality compare` to the two reference runs of 2026-12-04 (`f6d0da0a_nojudge-3` and `-2`, same text read, same profile), document by document:

| | Reference (average of the two runs) | Final run | Gap (95% CI) | Bench verdict |
|---|---|---|---|---|
| Questions delivered | 98.8% (178 and 182 out of 182) | **100%** (182 out of 182) | +1.2 pt (−0.4 to +2.7) | stable |
| Document coverage | 92.7% | 93.0% | +0.4 pt (−4.2 to +5.0) | stable |
| Refusals at the first attempt | 21.5% | 17.6% | −3.9 pts (−11.0 to +3.1) | stable |
| Cost per delivered question | $0.0020 | **$0.0023** | +15% (+$0.0001 to +$0.0005) | **increase** (threshold $0.0002, non-blocking) |
| Average time per document | 59 s | 48 s | −11 s (−24 to +2) | stable |
| Slowest time (p95 per document) | 120 s and 106 s | **97 s** | | |

The manifest's hard thresholds (delivery ≥ 95%, all quotes valid, no document error) pass.

**What the new levels change, level by level:**

| | Easy | Medium | Hard |
|---|---|---|---|
| Questions delivered | 52 | 89 | 41 |
| Refusals at the first attempt, final run | 17% | **7%** | 39% |
| Refusals at the first attempt, references | 19% and 12% | 18% and 21% | 39% and 29% |
| Based on two distinct passages | 8% | 7% | **100%** (69% on 2026-12-04) |
| Rephrased (at most 4 words copied) | 29% | **75%** (57%) | 71% (67%) |

- **Medium questions** are almost always accepted at the first attempt, rephrased three times out of four, and **55% are confirmed medium** by the reference (49 out of 89; 45 to 65%, single-answer as well as multiple-answer), against 32% with the first instructions on the training run: on the full split, the tightened instructions deliver what the quick test showed (57%). No wrong key. On the other hand, their quotes do not prove the whole answer in 7% of cases (6 out of 89; 3 to 14%), above the 3% threshold: the name of a work, of a programme, or a value left in the previous sentence, outside the quote. The reference (two passes, adjudication of the 14 disagreements, all settled as "easy") is in [`levels-reference/medium-mixed/`](../../evals/results/bench-v1/components/levels-reference/README.md).
- **Hard questions** all rest on two distinct passages, at the price of as many refusals at the first attempt as before: the free check refuses some of them, which the generator corrects.
- **The cost rises by 15%** although the run makes fewer attempts (221 against 238): the generator writes 40% more text per call, mostly more numerous quotes, as the medium instructions ask. The verifier costs as much as before. $0.0023 per question stays in the order of magnitude of the reference; it is the only gap the bench flags.
- **The slowest time drops** (97 s against 106 to 120 s): fewer retries, and no document hits the 2-minute deadline.

## 9. Sources

Checked online on 2026-12-07 (abstract, page or record read), unless stated otherwise; those already checked on 2026-12-04 for [quality-phase.md](quality-phase.md) are marked (QP).

- Anderson, L. W. and Krathwohl, D. R. (eds.) (2001). *A Taxonomy for Learning, Teaching, and Assessing*. Longman. (QP)
- Krathwohl, D. R. (2002). *A Revision of Bloom's Taxonomy: An Overview*. Theory Into Practice 41(4), 212-218. https://doi.org/10.1207/s15430421tip4104_2 (QP)
- Webb, N. L. (1997). *Criteria for Alignment of Expectations and Assessments in Mathematics and Science Education*. Research Monograph 6, National Institute for Science Education and CCSSO. ERIC ED414305, https://files.eric.ed.gov/fulltext/ED414305.pdf
- Webb, N. L. (2002). *Depth-of-Knowledge Levels for Four Content Areas*. Unpublished paper, Wisconsin Center for Education Research, 28 March 2002 (school copies only, no stable official address).
- Brophy, T. S. *Difficulty and Cognitive Complexity*, module 3e, University of Florida, Office of Assessment. https://www.assessment.aa.ufl.edu/media/assessmentaaufledu/practical-guide-materials/Module-3e---Difficulty-and-Cognitive-Complexity.pdf
- Haladyna, T. M., Downing, S. M. and Rodriguez, M. C. (2002). *A Review of Multiple-Choice Item-Writing Guidelines for Classroom Assessment*. Applied Measurement in Education 15(3), 309-333. https://doi.org/10.1207/s15324818ame1503_5 (QP)
- Sugawara, S. et al. (2018). *What Makes Reading Comprehension Questions Easier?* EMNLP. https://arxiv.org/abs/1808.09384 (QP)
- Lai, G. et al. (2017). *RACE: Large-scale ReAding Comprehension Dataset From Examinations*. EMNLP. https://arxiv.org/abs/1704.04683 (QP)
- Gao, Y. et al. (2019). *Difficulty Controllable Generation of Reading Comprehension Questions*. IJCAI. https://arxiv.org/abs/1807.03586 (QP)
- Pang, R. Y. et al. (2022). *QuALITY: Question Answering with Long Input Texts, Yes!* NAACL. https://arxiv.org/abs/2112.08608 (QP)
- Hwang, S., Seo, J., Kim, H. and Lee, G. (2026). *A Multi-Agent Framework for Feature-Constrained Difficulty Control in Reading Comprehension Item Generation* (MAFIG). ACL 2026, pp. 27466-27488. https://aclanthology.org/2026.acl-long.1267/ : reading-question generation under constraints on difficulty-related features, each feature checked by a dedicated evaluator, and constraint sets ordered for increasing difficulty.
- Hwang, S., Kim, H. and Lee, G. G. (2025). *Can LLMs Estimate Cognitive Complexity of Reading Comprehension Items?* https://arxiv.org/abs/2510.25064 : two axes, the span of evidence (one sentence, several sentences) and the degree of transformation (word reuse, rephrasing, inference).
- Tomikawa, Y. and Uto, M. (2025). *Difficulty-Controllable Multiple-Choice Question Generation Using Large Language Models and Direct Preference Optimization*. https://arxiv.org/abs/2510.19265 (IEEE Access, 2026).
- Acquaye, C., Huang, Y. T., Carpuat, M. and Rudinger, R. (2026). *Take Out Your Calculators: Estimating the Real Difficulty of Question Items with LLM Student Simulations*. https://arxiv.org/abs/2601.09953 : classes simulated by models, scored with item response theory, recover the difficulty measured on real learners, whereas models judge difficulty poorly when asked directly.

## Appendix: computations

All these commands are free and offline, except the runs and the answer checks (paid, budget passed as an argument).

```bash
# Free figures on the recorded runs (§6.2) and ordering indicator (§6.5)
PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py stored evals/results/bench-v1/runs/2026-12-04_dev_f6d0da0a_nojudge-3.json
PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py ordering evals/results/bench-v1/components/2026-12-07_answer_meta-llama-llama-3.1-8b-instruct_*_options-only+retrieved-passage.json

# Runs (paid)
uv run quiztonic quality run --tier smoke --profile medium-single --budget-usd 0.15
uv run quiztonic quality run --tier dev --profile medium-single --budget-usd 0.6

# Reference (§6.4, §6.6): questions, blind batches outside the repository, disagreements, reference, thresholds
R=evals/results/bench-v1/components/levels-reference/medium
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev-medium-single_44748ea0_nojudge.json $R/items.jsonl ms
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py batches $R/items.jsonl <folder outside the repository> 6
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py disputes $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <folder outside the repository> 20261207
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py final $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json $R/labels-arbitration.json $R/labels-final.json
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py score $R/items.jsonl $R/labels-final.json medium
```

The `medium-smoke/` folder is rebuilt the same way, with the prefix `m2`, 1 then 2 batches and the seed 20261208.

```bash
# Hard questions (§7): run, Llama answer check, reference with strict review
uv run quiztonic quality run --tier dev --profile hard-single --budget-usd 0.8
uv run quiztonic answer-check --from evals/results/bench-v1/runs/2026-12-07_dev-hard-single_47c6db2c_nojudge.json --model meta-llama/llama-3.1-8b-instruct --condition options_only --condition single_passage --condition cited_passages --condition retrieved_passage --out evals/results/bench-v1/components --budget-usd 0.15
R=evals/results/bench-v1/components/levels-reference/hard
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev-hard-single_47c6db2c_nojudge.json $R/items.jsonl hs
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py disputes $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <folder outside the repository> 20261209
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py strict $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json <folder outside the repository> 20261212
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py final $R/items.jsonl $R/labels-claude-high-pass1.json $R/labels-claude-high-pass2.json $R/labels-arbitration.json $R/labels-strict-check.json $R/labels-final.json
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py score $R/items.jsonl $R/labels-final.json hard

# Medium questions of the mixed run (§8): only the questions of one level
R=evals/results/bench-v1/components/levels-reference/medium-mixed
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_dev_47c6db2c_nojudge.json $R/items.jsonl mm medium
```

The `hard-smoke/` folder (crossed instructions, §7.5) is rebuilt the same way, with the prefix `h2`, and its strict review was done in the same batches as that of `hard/`, document by document.

```bash
# Hard-question grid (§7.7): quick test, then a single blind strict reading mixed with the old questions
QUIZTONIC_GENERATION__HARD_GRID=true uv run quiztonic quality run --tier smoke --profile hard-single --budget-usd 0.2
R=evals/results/bench-v1/components/levels-reference/hard-grid-smoke
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py items evals/results/bench-v1/runs/2026-12-07_smoke-hard-single_a1e3387f_nojudge.json <folder outside the repository>/items-g1.jsonl g1
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py mix <folder outside the repository>/items-g1.jsonl evals/results/bench-v1/components/levels-reference/hard/items.jsonl <folder outside the repository> 20261215
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py batches <folder outside the repository>/items-blind.jsonl <folder outside the repository>/batches 3
PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py unmix $R/items.jsonl $R/mapping.json $R/labels-strict.json
```
