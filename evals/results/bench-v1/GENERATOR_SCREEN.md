# Bigger generators on the screening subset: guessability and hard questions

> **Status as of 2026-12-08:** current. Screening runs only (6 `dev` documents, C-60), one run per configuration, no judge. Nothing promoted: the default generator stays Haiku 5.5, the new `guess_resistance` rule stays off. Actual spend $1.68 (cap $3.50).

## In brief

**The question.** Would a bigger generator, used for every question or only for hard ones, write questions that are harder to guess without the document? Today about 4 questions in 5 can be guessed from the stem and the options alone.

**The answer, on this subset: no.**

- **A new prompt rule changes nothing.** It asks that the answer depend on the document rather than on general knowledge of the subject. Haiku with the rule: 79 % guessable, the same as without it (54/68 both times).
- **Bigger models are not less guessable.** DeepSeek V4 Pro gives 79 % (44/56) and Mistral Large 4 also 79 %, on only 14 questions. Haiku's 79 % is from its stored run. On single-answer questions DeepSeek is even a little worse (84 % against 90 %).
- **They fit the pipeline badly.**
  - At their default settings, both "think" for 60 to 70 seconds per call. That is beyond the 60-second limit per call, and Mistral delivered 14 questions out of 68.
  - With thinking turned off (only DeepSeek allows it), DeepSeek fails the delivery gate (82 %). The verifier rejects 44 % of its first drafts, against 12 % for Haiku. It costs 4.3 times more per delivered question.
- **Hard questions:** routing them to DeepSeek would not help.
  - Guessability: 88 % against 91 % for Haiku.
  - Questions that really need both of their passages: 1 in 43, against 0 in 68 for Haiku.
  - It would cost 4.4 times more per hard question and deliver only 63 % of them. That roughly doubles the cost of a mixed quiz and loses a third of its hard questions.

**What it means.** On this subset, what makes the questions guessable is not the size of the generator. It is what the questions are about: a course teaches things a well-read model already knows (see [guessability.md](../../../docs/research/guessability.md)). A `dev` validation is not warranted.

**To decide (maintainer):** nothing now. One technical lead is open if a stronger model is tried again: OpenRouter's catalog says Mistral Large 4 and DeepSeek V4 Pro do not accept a "low" thinking level, but their providers do. With it they answer in 24 to 35 s. The product's startup check trusts the catalog and refuses it. This was not measured.

## Decision rule (written 2026-12-08, before the runs)

Fixed from C-60 ([SCREEN.md](SCREEN.md)) before any result was read; unchanged afterwards.

- **Target metric:** guessability, the share of delivered questions that `openai/gpt-oss-120b` answers right from the stem and shuffled options alone (`answer-check --condition options_only --seed 0`), on the 6 screen documents.
- **Baseline:** Haiku 5.5, run `2026-12-07_dev_f529e94b_nojudge` restricted to the 6 documents (its stored answer check `8b81bc0c`, filtered, free).
- **Promote** a generator to a full `dev` run if its guessability is lower than Haiku's by **more than 10 points**, with no blocking regression in `quality compare --subset screen` and no gap beyond the screen widths against it (delivery −2.4 pts, coverage −10 pts).
- **Drop** on a hard gate failure, a blocking regression, guessability not lower by 10 points, or a clear cost stop: more than **5 times** Haiku's cost per delivered question ($0.0115 on the mixed profile). Latency is read but not a stop on screen (±58 %): N-7 is checked on `dev`.
- **Guessability rule** (Haiku with the new rule on): same 10-point threshold.
- **Hard questions** (`hard-single` profile, step 2): routing hard questions to the bigger model is worth a `dev` check if, on hard questions, guessability drops by more than 10 points **or** the share of two-passage questions where each passage is needed (`answer-check --condition single_passage --condition cited_passages`) rises by more than 10 points, without a delivery loss beyond 2.4 points. Its price is the extra cost per mixed quiz: 20 % of the questions times the gap in cost per hard question.
- With about 68 questions per run, a single binomial 95 % interval on guessability is about ±9 points; a 10-point gap is at the edge of what one screen run can show, so a promotion means "worth a `dev` run", never adoption.

## Step 0: the generation rules against guessability

Audit of `llm/prompts/rules/`, `generation.md` and the verifier criteria (`prompts/verify/`), against four kinds of guidance:

| Guidance | Where it already is | Gap |
|---|---|---|
| Distractors plausible to someone who knows the topic but not the document | Rule 7: "a learner who knows the subject in general but has not read these passages could believe it"; a named confusion per distractor; a final reread "as if you had never seen the passages" | none |
| No option that world knowledge alone settles | Rule 7 forbids options "eliminated by logic, common sense or length", absurd options and absolutes. The verifier's criterion (c) fails "off-topic" or "trivially false" options | **partial**: nothing about a distractor that is false by knowledge of the subject, or a key that is the only textbook-true option |
| No length, specificity or grammar cue | Rule 2: same nature, form and length; the key not the longest, most detailed or most nuanced; no stem echo; two-fact halves balanced | none |
| Answers that hinge on what only the document says | nothing (D15 does not require it) | **missing** |

The missing part is the "domain knowledge" share of guessable questions, about a third of them ([guessability.md](../../../docs/research/guessability.md) §3.4). It is now a rule fragment, `llm/prompts/guess_resistance.md`, behind `QUIZTONIC_GENERATION__GUESS_RESISTANCE` (off by default; C-61). Off, the prompt and the configuration hash are byte-identical. It asks to:

- prefer the document's own figures, cases and positions over textbook facts;
- write no distractor that general or domain knowledge refutes;
- not make the key the only "textbook answer";
- before returning, answer as an expert who has not read the passages.

The generator comparison below ran with the rule **off**, so that the model is the only thing that changes.

## Step 1: mixed profile (the product's question mix)

| | Haiku 5.5 (baseline) | Haiku + rule | DeepSeek V4 Pro (thinking off) | Mistral Large 4 (thinking default) |
|---|---|---|---|---|
| Run | `f529e94b` (stored, restricted) | `e4e249fe` | `e2b09609` | `4ec6bedb` |
| Delivered | 68/68 | 68/68 | **56/68** (gate fails) | **14/68** (gate fails) |
| First-draft rejection | 12 % | 13 % | 44 % | 71 % (timeouts) |
| Coverage | 96 % | 98 % | 88 % | 86 % |
| Cost per delivered question | $0.0023 | $0.0023 | $0.0100 (4.3×) | $0.0155 (6.7×) |
| Latency per document, mean / p95 | 40 s / 57 s | 46 s / 63 s | 66 s / 98 s | 120 s / 120 s |
| **Guessable from the options alone** | **79 %** (54/68, 68–87) | **79 %** (54/68, 68–87) | **79 %** (44/56, 66–87) | 79 % (11/14, 52–92) |
| single answer / multiple answer | 90 % / 50 % | 86 % / 61 % | 84 % / 55 % | 77 % / 1 of 1 |
| Key is the longest option (single, ties) | 38 % | 38 % | 27 % | 38 % |
| `compare --subset screen` | — | stable on every metric | blocking: delivery; first-draft rejection and cost regress | blocking: delivery; every metric regresses |

Intervals: Wilson 95 % per run. Product cost for the screen documents; latency over 6 documents.

- **Guessability noise on screen, measured.** Five stored answer checks of identical `dev` configurations, restricted to the six documents (`4627ea8a` ×2, `243cce92` ×3, `f6d0da0a` easy-single ×2) differ by 2.1 points on average, at most 4.4: a 95 % band of about ±5 points between two runs. That is narrower than the binomial ±9, because the same documents give questions of similar guessability. Every gap above is inside that band.
- **The rule (Haiku):** 0 points on guessability, nothing moves in the comparison; per document 5/10 on the fiction against 6/10. Verdict: **drop**, setting off.
- **DeepSeek V4 Pro:** −1 point, a delivery gate failure, 4.3 times the cost. Verdict: **drop**.
  - Its failures are malformed keys (22), quotes not found (17), hard questions on one passage (11) and wrong keys (9).
  - Three documents ran out of their attempt budget.
- **Mistral Large 4:** the delivery gate fails at its default thinking level.
  - 91 calls ran past the 60-second limit, and a direct test call took 71 s with 5,800 reasoning tokens.
  - Its provider refuses thinking off. The catalog accepts no lower level (below).
  - Verdict: **drop on a latency stop**. Its 14 questions say nothing on guessability.

### Why DeepSeek with thinking off, and not GPT-6.1 Terra

- **The cheaper of the two.** At the public prices, DeepSeek V4 Pro costs about half as much as GPT-6.1 Terra for the same tokens.
- **It changes less of the pipeline.** A GPT generator would share the verifier's family (OpenAI) and force a verifier swap, a much bigger confound than DeepSeek's: DeepSeek only shares the blind check's family.
- **The blind check moved to `google/gemini-3.1-flash-lite`** (effort `low`), a fast, cheap third family, for DeepSeek's runs only. It ran on few questions (undetermined options only), but it is a confound: it was never measured as a blind solver.
- **The thinking level.** Both models think by default for 60 to 70 s per call (direct test calls: 9,200 and 5,800 reasoning tokens; Haiku: 1,400 tokens, 9 s). OpenRouter's catalog lists only `high` and `none` for both, and the product's startup check trusts it. So `none` was the only setting DeepSeek could run within the 60-second limit.
  - DeepSeek V4 Pro was therefore measured without the thinking that Haiku has by default. This handicaps it, and it may explain part of its high rejection rate.
  - Both providers accept `low` in a direct call (24 s for DeepSeek, 35 s for Mistral), but the startup check refuses it.

## Step 2: hard questions only (`hard-single`)

| | Haiku 5.5 | DeepSeek V4 Pro (thinking off) |
|---|---|---|
| Run | `f529e94b` hard-single | `e2b09609` hard-single |
| Delivered | 68/68 | **43/68** (63 %, gate fails) |
| First-draft rejection | 26 % | 69 % |
| Regenerations | 22 | 65 |
| Main rejection reasons | level not reached (18) | hard question on one passage (33), quote not found (24), level (22), wrong key (11) |
| Cost per delivered hard question | $0.0037 | $0.0163 (4.4×) |
| Guessable from the options alone | 91 % (62/68, 82–96) | 88 % (38/43, 75–95) |
| Two distinct passages behind the key | 68/68 (enforced) | 43/43 (enforced) |
| Answered with one of the two passages alone | 68/68 | 42/43 |
| Each passage needed | **0/68** | **1/43** |

- **No measurable quality gain.**
  - Guessability is 3 points lower, inside the noise.
  - The share of hard questions that truly need both passages stays near zero for both: a single passage answers them (the Q-15 finding, unchanged).
- **The cost of routing hard questions to it.**
  - A 10-question mixed quiz has about 2 hard questions (15 of 68 here).
  - Replacing Haiku's hard questions by DeepSeek's adds about $0.025, roughly doubling the $0.023 of the quiz.
  - It loses about a third of the hard questions, unless their slots get more attempts.
- **Verdict: drop.** No `dev` run.
- **The Haiku hard-single baseline cost nothing.** 198 of its 199 calls were replayed from the response cache, because the stored hard-single `dev` run `fb1649a4` had sent identical requests. On these six documents it is the same sample as that run, not a new one.

## Method and caveats

- **Runs (stored in `runs/`, listed in `HISTORY.md`).**
  - Haiku + rule: `QUIZTONIC_GENERATION__GUESS_RESISTANCE=true quiztonic quality run --tier dev --subset screen --budget-usd 0.35` (`2026-12-08_dev-screen_e4e249fe_nojudge`).
  - Mistral: `QUIZTONIC_MODELS__GENERATION=mistralai/mistral-large-4-0` (`…_4ec6bedb_…`).
  - DeepSeek: `QUIZTONIC_MODELS__GENERATION=deepseek/deepseek-v4-pro QUIZTONIC_REASONING__GENERATION=none QUIZTONIC_MODELS__BLIND=google/gemini-3.1-flash-lite` (`…_e2b09609_…`).
  - Hard questions: the same with `--profile hard-single` for Haiku (`…-hard-single_f529e94b_…`) and DeepSeek (`…-hard-single_e2b09609_…`).
  - All untraced, judge off.
- **Comparisons.** `quality compare --subset screen` against `2026-12-07_dev_f529e94b_nojudge`, and the hard-single DeepSeek run against the Haiku one. Reports: `components/generator-screen/`.
- **Guessability.**
  - New answer checks, `answer-check --model openai/gpt-oss-120b --seed 0` with `options_only`, plus `single_passage` and `cited_passages` for hard questions: `components/2026-12-08_answer_openai-gpt-oss-120b_{2dc1aca2,9e7066f7,4c85fce2,59f6ba18,372f1b84}_*`.
  - The baseline's figure filters its stored answer check `baselines/…_8b81bc0c` to the six documents, for free.
  - Script: `docs/research/scripts/generator_screen.py`, which also prints the noise of identical-config pairs.
- **One run per configuration.** The conclusions concern gaps above about 10 points. A model that is better by 5 points would not show here.
- **Delivered questions only.** DeepSeek's guessability is measured on the 56 (43) questions that survived. Its question mix shifted (11 multiple-answer questions delivered of 18), which pulls its overall figure up a little: multiple-answer questions are guessed less.
- **The guessing model is `gpt-oss-120b`**, the verifier's model and the same reader as in [PLAIN_LLM.md](PLAIN_LLM.md). Its 79 % for Haiku here matches the 84 % on all of `dev` within the subset's spread.
- **Actual spend: $1.68.**
  - Runs $1.51: Haiku + rule $0.15, Mistral $0.22, DeepSeek $0.56, DeepSeek hard $0.58, Haiku hard $0 from the cache.
  - Answer checks $0.09.
  - Direct latency test calls about $0.07.
