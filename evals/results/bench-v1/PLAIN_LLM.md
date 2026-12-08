# QuizTonic against a plain model (bench-v1 benchmark, development split)

> **Status as of 2026-12-08 (second pass):** up to date. The plain models now get the product's full generation rules, assembled from the same rule files as QuizTonic's prompts, plus a self-review on the verifier's criteria (C-59). All four plain models were re-measured with that prompt; see "Plain models with the product's full rules" below. The sections after it used a hand-written condensed prompt (about 500 words against about 2,300) and are **superseded**, kept as history. Redo the comparison when the generation rules or models change ([C-35](../../../docs/decisions.md)).

## Plain models with the product's full rules (2026-12-08)

*Measured on 2026-12-08: 16 documents, 182 questions requested, one pass per plain model, judge on 20 questions per plain model. QuizTonic: the run of the current default settings, `2026-12-07_dev_f529e94b_nojudge`, with no new generation.*

### What changed in the plain arm

On 2026-12-04, and in the first 2026-12-08 pass, the plain model got `evals/bench/baseline_prompt.md`, a hand-written condensed copy of the rules: about 500 words against about 2,300 for QuizTonic's generator. It had drifted. It lacked the deciding-quotes rule (C-55, on by default), most of the distractor rules (rules 2 and 7 of `generation.md`), and any check of the verifier's criteria. The plain arm was weaker than it should have been, which flattered QuizTonic.

Since C-59 the rules live once, as fragments in `src/quiztonic/llm/prompts/rules/`. QuizTonic's generation prompts are assembled from them, byte-identical to before, so no prompt version moved. The plain prompt (`f9b876e2aa9d`, about 2,100 words) includes the following:
- every rule fragment;
- the rules the product's default settings append (deciding quotes; the easy-distractor rule is off in the product, so it is off here too);
- a final self-review on the verifier's criteria (`prompts/verify/`).

A test fails if a product rule is missing. What stays out is what QuizTonic adds around a call: the coverage plan, the deterministic checks, verification by a second model, the blind check and regeneration. The comparison measures exactly that.

### In short

- **The full rules help the plain models on clues, not on reliability.** The right answer is the longest option less often (41 to 47 %, against 38 to 62 % before), and in first position less often for GPT-6 Luna (49 % against 87 %). Opus and Gemini Flash write less guessable questions (75 and 76 % guessable from the options alone, against 84 % for QuizTonic).
- **But a single long call gets fragile.** With 20 questions and a self-review, Haiku ran out of output room on the 3 longest documents and Opus on one: those quizzes came back unreadable (`ModelOutputError`, at the 32,000-token output cap kept from C-35). Haiku delivers 120 questions out of 182, Opus 162.
- **The product's checks still catch what a single call gets wrong.** Delivered questions that pass them: Opus 160 of 182, GPT-6 Luna 165, Gemini Flash 157, Haiku 117; QuizTonic 182 by design. The failures are hard questions resting on one passage (2 to 4 per model), quotes not found or straddling two passages (GPT-6 Luna 11, Gemini Flash 23, Haiku 2), and Haiku's two malformed questions.
- **Coverage stays QuizTonic's clearest edge:** 94 % against 86 % for Opus and 76 to 80 % for the others.
- **Correct answers: no gap seen.** The judge confirms 20/20 keys for Opus and GPT-6 Luna, and 19/20 for Haiku (one question of `mini-fr-revolution-francaise`, wrong and badly cited) and Gemini Flash (one of `long-fr-thiers-revolution`). Gemini Flash is still the weakest on quotes: 18/20 judged faithful (`zenodo-en-metadata-guide`, `dinum-fr-guide-ia-agents`). QuizTonic stands at 95 %, on its 2026-12-04 run. With ±15 points on 20 questions, only a large gap would show.
- **Guessability, where QuizTonic is behind.** QuizTonic is at 84 %, and so are Haiku and GPT-6 Luna; Opus is at 75 % and Gemini Flash at 76 %. The gap with Opus (9 points) is a little beyond the noise of one test (about ±6 points). It is the only proxy for plausible distractors (the judge is calibrated for exact key and faithfulness only, C-28), and it says a frontier model given the same rules writes harder-to-guess options than QuizTonic's Haiku pipeline.
- **Cost and time:** Opus costs $0.028 per delivered question, 12 times QuizTonic ($0.0023). Haiku alone costs $0.0013, GPT-6 Luna $0.0005, Gemini Flash $0.0060. With the full rules every plain model is slower than QuizTonic: 63 to 110 s on average per quiz against 43 s, and up to 215 s at the 95th percentile for Opus.

**What it means for QuizTonic.** Against a plain model given exactly its rules, QuizTonic's measured value is reliability and coverage, not answer correctness:
- every question meets the guarantees, and the full count arrives on long documents;
- the whole document is covered;
- fewer length clues;
- faster, and far cheaper than a frontier model.

It does not write less guessable options than a frontier model with the same rules; distractor quality is where a stronger generator would help. Whether verification makes answers more correct is still not shown.

### Table

Raw table: `baselines/2026-12-08_dev_comparison.md` (`quiztonic quality baseline-compare`).

| Measure | QuizTonic (run `f529e94b_nojudge`, 2026-12-07) | Opus 5.5 alone | Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|---|
| Failed documents | 0/16 | 1/16 | 3/16 | 0/16 | 0/16 |
| Questions delivered | 182/182 | 162/182 | 120/182 | 180/182 | 182/182 |
| Compliant with the product's checks | 182/182 (100 %) | 160/182 (88 %) | 117/182 (64 %) | 165/182 (91 %) | 157/182 (86 %) |
| Citations found verbatim | 100 % | 100 % | 99.0 % | 97.5 % | 94.1 % |
| Exact key (calibrated judge, 20 q.) | 95 % (19/20, CI 76-99 %), 2026-12-04 run `243cce92_nojudge-3`, not re-judged | 100 % (CI 84-100 %) | 95 % (19/20, CI 76-99 %) | 100 % (CI 84-100 %) | 95 % (19/20, CI 76-99 %) |
| Citation faithfulness (calibrated judge, 20 q.) | 100 % (2026-12-04 run, as above) | 100 % | 95 % (19/20) | 100 % | 90 % (18/20, CI 70-97 %) |
| Document coverage | 94.0 % | 85.7 % | 77.1 % | 79.5 % | 76.0 % |
| Right answer in 1st position (chance: 25 %) | 15.9 % | 19.5 % | 22.5 % | 48.9 % | 32.6 % |
| Right answer = longest option | 33.3 % | 40.7 % | 43.8 % | 46.6 % | 40.7 % |
| Difficulty and type mix respected | (guaranteed by the plan) | 15/16 | 12/16 | 13/16 | 14/16 |
| Guessable from the options alone (gpt-oss-120b, shuffled options) | 84.1 % | 74.7 % | 84.2 % | 84.4 % | 76.4 % |
| Cost per delivered question | $0.0023 | $0.0282 | $0.0013 | $0.0005 | $0.0060 |
| Spent on the split (failed calls included) | $0.43 | $5.32 | $0.22 | $0.09 | $1.09 |
| Mean / p95 time per quiz | 43 s / 59 s | 105 s / 215 s | 99 s / 140 s | 63 s / 93 s | 110 s / 181 s |

### Method and caveats

- **Plain models:** `quiztonic quality baseline --tier dev --model anthropic/claude-opus-5.5 --model anthropic/claude-haiku-5.5 --model openai/gpt-6-luna --model google/gemini-3.8-flash --budget-usd 7.6`, prompt `f9b876e2aa9d`, temperature 0.7, model default reasoning, at most 32,000 output tokens (unchanged from C-35), no retry, no cache hit. Files: `baselines/2026-12-08_dev_*_{f84e0b8e,10e70b36,49df5d96,9f65d3d5}.*`.
- **Failed documents:** all four are 20-question documents (`long-fr-maspero-egyptologie` for Opus and Haiku, `long-fr-thiers-revolution` and `long-en-ball-great-astronomers` for Haiku). The answer did not parse; its cost is counted in the spend. A higher output cap might rescue them, at a higher price: not tried, so the plain arm keeps the 2026-12-04 settings.
- **Guessable tests:** `quiztonic answer-check --model openai/gpt-oss-120b --seed 0`, one per plain model (`2026-12-08_answer_openai-gpt-oss-120b_{e18963f1,6bdf74b0,528d0b7e,dfe6d1a2}`) and on the QuizTonic run (`8b81bc0c`). Each reads only the delivered questions: Haiku's 84 % is over 120 questions.
- **Judge:** `quiztonic quality baseline-judge --sample 20 --seed 0`, calibrated configuration, one sample per plain model. Gemini Flash was judged last, at Baptiste's request beyond the $8.5 cap. QuizTonic was not re-judged.
- **Text read:** the plain models read text `c0b903afcfd4` and QuizTonic `2eb088c123fa`. Only `dinum-fr-guide-ia-agents` differs: QuizTonic reads its image-only pages by OCR.
- **One pass per system:** conclusions concern gaps above about 6 points (coverage, clues, guessability) or 15 points (judge).
- **Actual spend for this pass:** plain generation $6.73 (Opus $5.32, Gemini Flash $1.09, Haiku $0.22, GPT-6 Luna $0.09), guessable tests $0.15, judge $1.89 (Opus $0.48, Haiku $0.51, GPT-6 Luna $0.39, Gemini Flash $0.51). **Total: $8.77.** With the first pass ($4.01), the task cost **$12.78**.

## Superseded: 2026-12-08 first pass, Claude Opus 5.5 with the condensed prompt

> **Superseded** by the full-rules measurement above: same day, same QuizTonic run, but the plain model got the old condensed prompt (`fb259094ea27`).

*Measured on 2026-12-08: same 16 documents and 182 questions, one pass for Opus, judge on 20 Opus questions. The QuizTonic column now comes from the run of the current default settings, with no new generation.*

### In short

- **A frontier model on its own does not beat the pipeline on what is measured, and costs 8 times more.** Plain Opus costs $0.019 per question (QuizTonic: $0.0023). Its answers and quotes are as good as the others' (judge: 19/20 exact keys, 20/20 faithful quotes; all quotes found verbatim).
- **Coverage stays QuizTonic's clearest edge:** 94 % of the document's parts have a question, against 86 % for Opus, the best plain model, and 72 to 84 % for the others. The gap with Opus (8 points) is above the noise of one run (about ±6 points).
- **Length clues:** with QuizTonic the right answer is the longest option 33 % of the time; plain models make it so 49 % (Opus) to 62 % (Haiku) of the time. Gemini Flash (38 %) is the exception. The gap with Opus is 16 points. **First position:** Opus spreads its keys on its own (19 %, QuizTonic 16 %), unlike Haiku (39 %) and GPT-6 Luna (87 %).
- **Product checks:** Opus fails them on 6 questions out of 182. Three hard questions rest on a single passage instead of two distinct ones. Three quotes exist in the document but run across two of the product's passages, which its quote check refuses. QuizTonic delivers none by design: such a question is rewritten or dropped.
- **Guessable from the options alone:** 84 % for QuizTonic, 78 % for Opus, 81 to 85 % for the others. With a margin of about ±6 points this is within the noise, and QuizTonic is at the top of the range, not the bottom. On 2026-12-04 QuizTonic scored 78 %: the current settings (deciding quotes, C-55) did not make questions less guessable, possibly the reverse, and one run cannot tell. This is the only proxy for plausible distractors; the judge is calibrated for exact key and faithfulness only (C-28).

**What it means for QuizTonic.** The 2026-12-04 conclusions hold with a frontier model in the table. What the pipeline adds is measured: coverage, the absence of length clues, the guarantee that every question passes the checks, and a cost far below a frontier model. Whether it makes answers more correct is still not shown: every system is within ±15 points on 20 judged questions.

### Table

Raw table: `baselines/2026-12-08_dev_comparison_condensed-prompt.md` (`quiztonic quality baseline-compare`).

| Measure | QuizTonic (run `f529e94b_nojudge`, 2026-12-07) | Opus 5.5 alone | Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|---|
| Failed documents | 0/16 | 0/16 | 0/16 | 0/16 | 1/16 |
| Questions delivered | 182/182 | 182/182 | 181/182 | 181/182 | 172/182 |
| Compliant with the product's checks | 182/182 (100 %) | 176/182 (97 %) | 180/182 (99 %) | 174/182 (96 %) | 154/182 (85 %) |
| Citations found verbatim | 100 % | 100 % | 99.6 % | 99.0 % | 93.8 % |
| Exact key (calibrated judge, 20 q.) | 95 % (19/20, CI 76-99 %), run `243cce92_nojudge-3` of 2026-12-04, not re-judged | 95 % (19/20, CI 76-99 %) | 100 % (CI 84-100 %) | 100 % (CI 84-100 %) | 95 % (CI 76-99 %) |
| Citation faithfulness (calibrated judge, 20 q.) | 100 % (2026-12-04 run, as above) | 100 % (CI 84-100 %) | 100 % | 100 % | 85 % (CI 64-95 %) |
| Document coverage | 94.0 % | 85.7 % | 73.8 % | 83.8 % | 72.4 % |
| Right answer in 1st position (chance: 25 %) | 15.9 % | 18.9 % | 39.3 % | 87.1 % | 24.4 % |
| Right answer = longest option | 33.3 % | 49.2 % | 61.5 % | 53.0 % | 37.8 % |
| Difficulty and type mix respected | (guaranteed by the plan) | 16/16 | 14/16 | 16/16 | 13/16 |
| Guessable from the options alone (gpt-oss-120b, shuffled options) | 84.1 % | 78.0 % | 81.2 % | 84.5 % | 81.4 % |
| Cost per delivered question | $0.0023 | $0.0191 | $0.0007 | $0.0003 | $0.0048 |
| Cost of the split | $0.43 | $3.47 | $0.13 | $0.06 | $0.82 |
| Mean / p95 time per quiz | 43 s / 59 s | 61 s / 124 s | 53 s / 112 s | 39 s / 58 s | 71 s / 117 s |

The Haiku, GPT-6 Luna and Gemini Flash columns are the 2026-12-04 measurements, unchanged. The question the judge rejected for Opus is a hard question of `long-fr-thiers-revolution` (key judged inexact).

### Method and caveats

- **Opus:** `quiztonic quality baseline --tier dev --model anthropic/claude-opus-5.5 --budget-usd 7`, same prompt (`fb259094ea27`), temperature 0.7, model default reasoning, at most 32,000 output tokens, as on 2026-12-04. No retry, no cache hit.
- **Guessable tests:** `quiztonic answer-check --model openai/gpt-oss-120b --seed 0` on the Opus baseline (`2026-12-08_answer_openai-gpt-oss-120b_186bf9a4`) and on the QuizTonic run (`2026-12-08_answer_openai-gpt-oss-120b_8b81bc0c`).
- **Judge:** `quiztonic quality baseline-judge --sample 20 --seed 0`, calibrated configuration, on Opus only (`2026-12-08_dev_anthropic-claude-opus-5.5_f89f29fa_judge20_s0.json`). QuizTonic was not re-judged, to save about $0.45: its judged figures come from the 2026-12-04 run and are labelled so.
- **QuizTonic run:** `2026-12-07_dev_f529e94b_nojudge`, the dev run of the default settings after deciding quotes (C-55) and hedged verification (C-54). It is not marked as a reference in `HISTORY.md` (the three `801e2fcf` runs are), but it is the only dev run of the current defaults. It replayed 24 % of its calls from the cache, at their recorded cost; the cost shown is the product cost.
- **Text read:** the plain models read text `c0b903afcfd4`; the QuizTonic run read `2eb088c123fa`. Only one document differs: `dinum-fr-guide-ia-agents`, whose image-only pages QuizTonic reads with OCR. The other 15 documents are identical.
- **One pass per system:** conclusions concern gaps above about 6 points (coverage, length) or 15 points (judge).
- **Actual spend (2026-12-08):** Opus generation $3.47, guessable tests $0.11 ($0.05 + $0.06), judge $0.43. **Total: $4.01**, for an estimate of $6.3 (the estimate deliberately overstates reasoning tokens).

## Superseded: the 2026-12-04 comparison (condensed prompt)

> **Superseded** by the full-rules measurement at the top: the plain models got the old condensed prompt (`fb259094ea27`), without deciding quotes, most of the distractor rules or a self-review.

*Measured on 2026-12-04: 16 documents, 182 questions, one pass per system, judge on 20 questions per system.*

### In short

Three models, on their own, were each given every document of the development split in full, with QuizTonic's instructions in condensed form: number of questions, difficulties, verbatim citations, no "which of these is not". One call per document, with no verification at all. The three models are Claude Haiku 5.5 (QuizTonic's own generator), OpenAI's GPT-6 Luna (same price) and Google's Gemini 3.8 Flash (about 8 times more expensive).

- **Answers are correct everywhere, within the precision of this measurement.** The judge confirms the right answer on 19 or 20 questions out of 20 for each of the four systems: 95 % for QuizTonic, 100 % for plain Haiku and GPT-6 Luna, 95 % for Gemini Flash. With 20 questions the margin of error is about ±15 points: the measurement only shows large gaps, and there are none. If QuizTonic's verification makes answers more correct, the gain is below about fifteen points on this split, perhaps much smaller. This measurement cannot see it.
- **Citations hold, except with Gemini Flash.** Plain Haiku and GPT-6 Luna find 99 % of their citations verbatim, and the judge finds them faithful. Gemini Flash invents more: 94 % found, 85 % judged faithful. Only 85 % of its questions pass the product's automatic checks, and one document out of 16 came back unreadable.
- **On its own, a model leaves clues.** GPT-6 Luna puts the right answer in first position 87 times out of 100, Haiku 39 times (chance: 25; QuizTonic: 14, because it shuffles the options). With plain Haiku the right answer is the longest 62 times out of 100, against 42 with QuizTonic. Shuffling could be added to a plain model at no cost; length could not. Yet a model guessing from the (shuffled) options alone does about as well everywhere: 78 % for QuizTonic, 81 to 85 % for the plain models, a gap within the noise.
- **QuizTonic covers the document better:** 88 % of the document's parts have a question, against 72 to 84 % for the plain models. On its own, a model lingers on some parts and forgets others.
- **Price per delivered question:** plain Haiku ($0.0007) and GPT-6 Luna ($0.0003) cost 3 to 8 times less than QuizTonic ($0.0025). Gemini Flash costs twice as much ($0.0048) for a worse result. Waiting times are comparable: 39 to 71 s on average per quiz, 57 s for QuizTonic.

**What it means for QuizTonic.** QuizTonic cannot be sold on the idea that "a plain LLM is often wrong": with good instructions, a good small model produces correct, well-cited questions, for much less. What is measured in QuizTonic's favour:
- coverage of the whole document;
- no position or length clues;
- the guarantee that every citation exists;
- robustness against a less reliable model (Gemini Flash), whose errors the pipeline would have filtered out.

The value of verification for answer correctness remains to be proven with a finer measurement.

**To decide (maintainer).**
1. Should the gain from verification be proven? It would take judging every question: about $4.4 per system, ~$17 for all four. Another route would be to measure on harder documents, where a plain model makes more mistakes.
2. Should the product pitch move towards coverage, guarantees and the absence of clues?
3. Should the pipeline's cost be revisited? It is 3 to 8 times more expensive than a single well-guided call.

### Full table

| Measure | QuizTonic (run `243cce92_nojudge-3`) | Haiku 5.5 alone | GPT-6 Luna alone | Gemini 3.8 Flash alone |
|---|---|---|---|---|
| Failed documents | 0/16 | 0/16 | 0/16 | 1/16 (unreadable response) |
| Questions delivered | 180/182 (99 %) | 181/182 (99 %) | 181/182 (99 %) | 172/182 (95 %) |
| Compliant with the product's automatic checks | 180/182 (99 %) | 180/182 (99 %) | 174/182 (96 %) | 154/182 (85 %) |
| Citations found verbatim | 100 % | 99.6 % | 99.0 % | 93.8 % |
| **Exact key (calibrated judge, 20 q.)** | 95 % (19/20, CI 76-99 %) | 100 % (20/20, CI 84-100 %) | 100 % (20/20, CI 84-100 %) | 95 % (19/20, CI 76-99 %) |
| **Citation faithfulness (calibrated judge, 20 q.)** | 100 % (CI 84-100 %) | 100 % (CI 84-100 %) | 100 % (CI 84-100 %) | 85 % (17/20, CI 64-95 %) |
| Document coverage (Coverage@N) | 88 % | 74 % | 84 % | 72 % |
| Negated stems | 0 % | 0 % | 0.6 % (1) | 0 % |
| Right answer in 1st position (chance: 25 %) | 14 % | 39 % | 87 % | 24 % |
| Right answer = longest option | 42 % | 62 % | 53 % | 38 % |
| Difficulty and type mix respected | (guaranteed by the plan) | 14/16 documents | 16/16 | 13/16 |
| Guessable from the options alone (gpt-oss-120b, shuffled options) | 78 % | 81 % | 85 % | 81 % |
| Cost per delivered question | $0.0025 | $0.0007 | $0.0003 | $0.0048 |
| Cost of the split (16 quizzes) | $0.45 | $0.13 | $0.06 | $0.82 |
| Mean / p95 time per quiz | 57 s / 116 s | 53 s / 112 s | 39 s / 58 s | 71 s / 117 s |

CI: 95 % confidence interval (Wilson). One pass per system: gaps of a few points are within the noise. The "guessable" test has a margin of about ±6 points. The gaps in position, length, coverage and Gemini Flash's citations, on the other hand, are clear.

Detail:
- **Failures of the automatic checks**
  - Plain Haiku: one question with 3 options, one citation not found.
  - GPT-6 Luna: 6 citations not found, one invalid key, one negated stem.
  - Gemini Flash: 18 citations not found.
- **Questions rejected by the judge**
  - QuizTonic: one key judged inexact (`dinum-fr-guide-ia-agents`).
  - Gemini Flash: two unfaithful citations (`mdn-fr-redirections`) and one question both wrong and badly cited (`anssi-fr-cybersecurite-startups`).

Files, in `baselines/`:
- the three plain-model measurements: `2026-12-04_dev_*.json` and `.md`;
- the "guessable" tests: `2026-12-04_answer_*`;
- the judged samples: `*_judge20_s0.json`, drawn with seed 0 and spread across documents;
- the raw table: `2026-12-04_dev_comparison.md`, produced by `quiztonic bench baseline-compare`.

### Method

- **Command:** `quiztonic bench baseline --tier dev --model … --budget-usd …` ([quality-bench.md](../../../docs/quality-bench.md), C-35). One call per document: the full extracted text, the same one QuizTonic reads, with fingerprint `c0b903afcfd4`. The document's options: number, difficulties, types, language. The prompt `evals/bench/baseline_prompt.md` condenses the rules of `generation.md`. Temperature 0.7, like the product's generation, the model's default reasoning, at most 32,000 output tokens. No verification, no retry.
- **Scoring:** the product's deterministic checks (`precheck`), with citations searched in the whole text. A question with invalid options or key is not delivered. A citation not found, a correct option without a citation, a negated stem or a wrong language count against the contract. The free metrics (coverage, key position and length) are computed as for QuizTonic.
- **QuizTonic:** the recorded run `2026-12-04_dev_243cce92_nojudge-3`, with no new run. Its "guessable" test was redone on that run (`2026-12-04_answer_openai-gpt-oss-120b_44e2c9e6`, 78 %, like the 78.5 % of run `-2`).
- **Judge:** `quiztonic bench baseline-judge --sample 20 --seed 0`, calibrated configuration (Gemini 4 Hydrogen, `judge.md` 03b91c2fe417), with the same evidence as in a run (cited passages and three nearby passages per option). It is calibrated only for exact key and citation faithfulness (C-28).
- **Actual spend:** generation $0.13 (plain Haiku), $0.06 (GPT-6 Luna) and $0.82 (Gemini Flash); "guessable" tests $0.10; judge $1.60 ($0.34 to $0.45 per system). **Total: $2.71.** The unreadable Gemini call may need to be added, its cost was not reported (around $0.05). No model call was replayed from the cache, only a few text-similarity computations.

### Caveats

- **Text read:** the QuizTonic run predates the change in line structure of plain text (commit `d074e19`, C-33). For the 3 plain-text documents out of 16 (`mini-fr-revolution-francaise`, `fiction-en-halvren-tide-clock`, `long-fr-maspero-egyptologie`), it read a text with slightly different line breaks from the plain models'. The content is the same; the comparison stays indicative for these three documents.
- **Strong prompt:** the plain model receives QuizTonic's rules, condensed. A user who wrote "make me a quiz" would probably get worse. What is measured here is what the pipeline adds to a model that is already well guided.
- **One pass per system**, no repetition. The conclusions concern large gaps only.
- **Plain Haiku and the output cap:** on the two longest documents (20 questions), Haiku produced about 29,000 tokens, reasoning included, close to the 32,000 cap. No response was cut off.
- **Judge on 20 questions:** about ±15 points. It only sees large gaps. "No gap seen" does not mean "no gap".
- **Judge and Gemini Flash:** the judge (Gemini 4 Hydrogen) judged a model from its own family, with a risk of leniency. Even so, Gemini Flash is the worst on citations.
- **Gemini Flash and option shuffling:** its right answer is in first position only 24 times out of 100, without any shuffling on our side.
