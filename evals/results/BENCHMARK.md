# Model benchmark log (2026-12-02)

> **Status as of 2026-12-04:** history — log of the model choice of 2026-12-02, measured on the `mini` suite, since retired. The choice holds (Claude Haiku 5.5 generates, gpt-oss-120b verifies: [models-and-costs.md](../../docs/models-and-costs.md)), but its figures do not compare with the quality bench, whose measurements are in [`bench-v1/HISTORY.md`](bench-v1/HISTORY.md).

`mini` suite: 4 documents, 36 questions requested. Cost target of PRD 0.7: **$0.001 per delivered question**.

References:
- Design: [docs/superpowers/specs/2026-12-02-model-benchmark-design.md](../../docs/superpowers/specs/2026-12-02-model-benchmark-design.md).
- Plan: [docs/superpowers/plans/2026-12-02-model-benchmark.md](../../docs/superpowers/plans/2026-12-02-model-benchmark.md).
- Commands: `quiztonic benchmark` and `quiztonic replay-verifier` ([quality-bench.md](../../docs/quality-bench.md), C-21).

Reference configuration `9630741d`:
- generation `anthropic/claude-haiku-5.5`;
- verification `openai/gpt-6-luna`;
- judge `google/gemini-4-hydrogen`;
- embeddings `openai/text-embedding-3-small`.

**Decision rule** (design §5, approved by the maintainer): the cheapest eligible configuration in cost per delivered question.

Guardrails:

| Guardrail | Threshold |
|---|---|
| Faithfulness | ≥ 95 % |
| Exact key | ≥ 95 % |
| Difficulty accuracy | ≥ 75 % |
| Distractors | at most 7 points below the reference |
| Mean delivery | ≥ 95 % |
| Mean p95 latency | at most the maximum of 90 s and the reference's p95 |
| Valid citations | 100 % |

The latency threshold was added by the final review (decision R6): the current configuration itself misses the PRD target of 90 s.

## Step 1: reference with judge

`2026-12-02_9630741d`: single run with judge, $0.70 (generation $0.11, judge $0.59).

| Measure | Value |
|---|---|
| Delivery | 33 / 36 (91.7 %) |
| Cost per delivered question | $0.0034 |
| p95 latency | 87 s |
| Faithfulness | 100 % |
| Exact key | 97.0 % |
| Difficulty | 84.8 % |
| Distractors | 69.7 % |
| Self-containment | 97.0 % |

With the 3 judge-free runs of 2026-12-01, the benchmark's reference line covers 4 runs:

| Measure (mean over 4 runs) | Value |
|---|---|
| Cost per delivered question | $0.00292 ($0.00260 to $0.00340) |
| Delivery | 95.8 % |
| p95 latency | 106.2 s |

**Breakdown of the reference cost**: verification by `gpt-6-luna` alone costs $0.0012 to $0.0014 per delivered question, above the $0.001 target. The target is therefore out of reach without changing the verifier.

## Step 2: screening the generators

1 judge-free run per candidate, verifier `gpt-6-luna`, default reasoning effort. Report: `evals/benchmark/2026-12-02_generation_cf5fad65_nojudge_x0.md`, rebuilt with the reviewed code from the recorded runs. Spend: $0.63.

| Generator | Cost / question | Delivery | First-pass rejection | Attempts / question | p95 | Main cause |
|---|---|---|---|---|---|---|
| `upstage/solar-mini-4-5` | $0.00228 | 66.7 % | 53.8 % | 2.88 | 109 s | rejections (difficulty, key, faithfulness) |
| `deepseek/deepseek-v4-flash-0731` | $0.00235 | 88.9 % | 38.8 % | 1.72 | 120 s | 120 s deadline (long reasoning) |
| `upstage/solar-mini4` | $0.00262 | 66.7 % | 52.5 % | 3.00 | 95 s | rejections |
| `inclusionai/ling-3.0-flash` | $0.00280 | 75.0 % | 55.6 % | 2.59 | 120 s | rejections and deadline |
| reference (Haiku 5.5) | $0.00292 | 95.8 % | 34.7 % | 1.67 | 106 s | — |
| `thinkingmachines/inkling-2-mini` | $0.00297 | 97.2 % | 26.9 % | 1.46 | 114 s | costly reasoning |
| `deepseek/deepseek-v4.1-flash-1017` | $0.00299 | 88.9 % | 34.4 % | 1.62 | 120 s | deadline (7 calls timed out) |
| `mistralai/mistral-small-3.2-24b-instruct` | $0.00312 | 52.8 % | 67.5 % | 3.79 | 71 s | rejections |
| `nvidia/nemotron-3-nano-30b-a3b` | $0.00470 | 58.3 % | 60.0 % | 3.29 | 120 s | rejections and deadline |

Findings:
- **No generator passes every guardrail** at its default effort. The models cheapest per token produce more rejections. Each rejection costs a verification by `gpt-6-luna`, so the cost per delivered question barely drops.
- **`inkling-2-mini` is the only candidate of equal or better quality than Haiku**: better delivery, fewer first-pass rejections. Its cost comes from its reasoning (`high` effort by default).
- **The two DeepSeek models are cheaper**, but the 120 s deadline cuts them off before they finish.

## Step 3a: reduced reasoning effort

The two models held back by their reasoning are rerun at a lower effort: 1 judge-free run each. Report: `evals/benchmark/2026-12-02_generation_ce82e8e4_nojudge_x1.md`. Spend: $0.25.

| Configuration | Cost / question | Delivery | First-pass rejection | Attempts / question | p95 |
|---|---|---|---|---|---|
| `inkling-2-mini@medium` | $0.00241 | 100 % | 27.5 % | 1.36 | 81 s |
| `deepseek-v4-flash-0731@low` | $0.00232 | 91.7 % | 30.6 % | 1.58 | 120 s |
| `inkling-2-mini@low` | $0.00266 | 94.4 % | 41.2 % | 1.85 | 76 s |

Findings:
- **`inkling-2-mini@medium` is the best generator measured**: 17 % below the reference, every question delivered, p95 under the PRD target of 90 s.
- **`low` effort degrades Inkling**: more rejections, hence a higher cost per question than at `medium`. It is the same effect as for Haiku in the 2026-12-01 round.
- **DeepSeek is still cut off by the 120 s deadline**, even at `low` effort.

## Step 3b: confirming `inkling-2-mini@medium`

2 more runs, merged with the run of step 3a (`--prior`). Report: `evals/benchmark/2026-12-02_generation_82e3d670_nojudge_x2.md`. Spend: $0.23.

| Configuration (3 runs) | Cost / question | Delivery | First-pass rejection | Attempts / question | p95 |
|---|---|---|---|---|---|
| `inkling-2-mini@medium` | $0.00292 ($0.00241 to $0.00332) | 99.1 % | 26.7 % | 1.48 | 88.6 s |
| reference (4 runs) | $0.00292 ($0.00260 to $0.00340) | 95.8 % | 34.7 % | 1.67 | 106.2 s |

Inkling's first run was a low draw. Over 3 runs, it costs exactly as much as Haiku:
- it is better in delivery, first-pass rejection and latency;
- its reasoning stays more costly per call.

The rule requires a cost strictly below the reference, so **the generator stays `claude-haiku-5.5`**. Inkling is the alternative to keep in mind if quality or latency come first.

## Step 4: verifier replay

The 398 candidate questions recorded on 2026-12-01 (243 accepted, 155 rejected by the verifier, 31 of them for faithfulness or key) are submitted to each verifier. The questions are exactly the same. The reports are `evals/benchmark/2026-12-02_replay_*_b18b24ba.md`. Spend: $0.88.

| Verifier | Cost / verification | Agreement with the reference | Critical rejections missed (out of 31) | Faithfulness caught | Key caught | Difficulty caught | Extra rejections |
|---|---|---|---|---|---|---|---|
| `gpt-6-luna` (control: the reference against itself) | $0.00071 | 78.4 % | 6 | 6 / 6 | 24 / 30 | 72 / 95 | 39 |
| `deepseek-v4-flash-0731@low` | $0.00058 | 70.9 % | 17 | 1 / 5 | 11 / 27 | 37 / 93 | 11 |
| `gpt-oss-120b` | $0.00044 | 66.3 % | 14 | 2 / 6 | 17 / 30 | 32 / 95 | 26 |
| `mistral-small-3.2-24b-instruct` | $0.00025 | 61.6 % | 30 | 0 / 6 | 1 / 30 | 1 / 95 | 0 |
| `solar-mini4` | $0.00022 | 61.1 % | 30 | 0 / 6 | — | — | 1 |

Findings:
- **The reference verifier is not stable.** Replayed on the same questions, `gpt-6-luna` changes its verdict on 21.6 % of them. That is the noise floor of every agreement measured here.
- **`mistral-small-3.2` and `solar-mini4` pass almost everything.** They are dropped.
- **`gpt-oss-120b` and `deepseek-v4-flash@low` are clearly more permissive than the noise floor**:
  - they let through 14 and 17 critical rejections, against 6 for the replayed reference;
  - they catch only one or two of the 6 unfaithful questions.
- **`gpt-oss-120b` is the only notable gain**: 38 % less per verification. It moves on to step 5. DeepSeek `low` is dropped, less attractive on both axes.

## Step 5: `gpt-oss-120b` in real conditions

Generator `claude-haiku-5.5`, verifier `gpt-oss-120b`, 3 judge-free runs. Report: `evals/benchmark/2026-12-02_verification_dd14b220_nojudge_x3.md`. Spend: $0.20.

| Configuration (3 runs) | Cost / question | Delivery | First-pass rejection | Attempts / question | p95 |
|---|---|---|---|---|---|
| Haiku + `gpt-oss-120b` | $0.00189 ($0.00177 to $0.00203) | 99.1 % | 26.9 % | 1.35 | 84 s |
| reference (Haiku + `gpt-6-luna`) | $0.00292 ($0.00260 to $0.00340) | 95.8 % | 34.7 % | 1.67 | 106 s |

The ranges do not overlap: the 35 % drop exceeds the noise. It has two sources:
- each verification costs less;
- the verifier, more permissive, rejects less, which also saves generations.

## Step 6: run with judge

One run with judge, merged with the 3 runs of step 5 (4 runs). Report: `evals/benchmark/2026-12-02_verification_dd14b220_x1.md`. Spend: $0.66.

| Configuration (4 runs) | Cost / question | Delivery | p95 | Faithfulness | Key | Difficulty | Distractors | Judged quality (mean of the 4) |
|---|---|---|---|---|---|---|---|---|
| Haiku + `gpt-oss-120b` | $0.00193 | 99.3 % | 84 s | 100 % | 97.1 % | 82.4 % | 73.5 % | 88.3 % |
| reference | $0.00292 | 95.8 % | 106 s | 100 % | 97.0 % | 84.8 % | 69.7 % | 87.9 % |

Every guardrail passes. On the delivered questions, the judge sees no drop in quality: the gaps stay within its noise of about 7 points over 34 to 36 questions.

Yet the step 4 replay shows that this verifier lets through more critical defects than the reference. The two measurements do not contradict each other: critical defects are rare (31 out of 398 candidates), and a 36-question run is unlikely to deliver one.

## Revised criterion (PRD 0.8)

After step 6, the maintainer dropped the $0.001 per question target. The criterion becomes the **best price/quality ratio**:
- faithfulness and exact key (≥ 95 %) remain hard limits;
- above these limits, the choice is argued on the frontier between cost per delivered question and judged quality (mean of faithfulness, key, difficulty and distractors).

To complete the frontier, the two configurations with `inkling-2-mini@medium` were measured in turn.

## Step 7: Inkling configurations

- **With `gpt-oss-120b`** (generation base set by the environment): 3 judge-free runs then 1 run with judge. Reports: `evals/benchmark/2026-12-02_verification_c212f64f_nojudge_x3.md` and `…_x1.md`.
- **With `gpt-6-luna`**: 1 run with judge, merged with the 3 runs of steps 3a and 3b. Report: `evals/benchmark/2026-12-02_generation_82e3d670_x1.md`.
  - Generation is complete.
  - During scoring, the OpenRouter key hit its **credit limit**: all 36 judge calls failed (`CreditLimitReached`), so this configuration has no judge scores.
- Spend: $1.02.

## Price/quality frontier

4 runs per configuration, 1 of them with judge. Judged quality is the mean of the judge's 4 criteria. The last column gives the quality points per thousandth of a dollar.

| Configuration | Cost / question (min to max) | Delivery | First-pass rejection | p95 | Faithfulness | Key | Difficulty | Distractors | Judged quality | Quality / $0.001 |
|---|---|---|---|---|---|---|---|---|---|---|
| **Haiku + `gpt-oss-120b`** | **$0.00193** ($0.00177 to $0.00207) | 99.3 % | 27.3 % | 84 s | 100 % | 97.1 % | 82.4 % | 73.5 % | **88.3 %** | **45.7** |
| Inkling `medium` + `gpt-oss-120b` | $0.00202 ($0.00174 to $0.00238) | 99.3 % | 25.6 % | 67 s | 100 % | 100 % | 85.3 % | 58.8 % | 86.0 % | 42.6 |
| Inkling `medium` + `gpt-6-luna` | $0.00285 ($0.00241 to $0.00332) | 99.3 % | 29.1 % | 87 s | — | — | — | — | not scored (credit limit) | — |
| Haiku + `gpt-6-luna` (MVP) | $0.00292 ($0.00260 to $0.00340) | 95.8 % | 34.7 % | 106 s | 100 % | 97.0 % | 84.8 % | 69.7 % | 87.9 % | 30.1 |

Reading:
- **Haiku + `gpt-oss-120b` dominates the MVP configuration**: 34 % cheaper, same judged quality, better delivery, p95 under 90 s.
- **Inkling + `gpt-oss-120b` is level on cost** (overlapping ranges). It is faster and has a perfect key, but its distractors are weaker on its scored run (58.8 %). It thus falls below the design's distractor guardrail (69.7 − 7 = 62.7 %).
- **Inkling + `gpt-6-luna` cannot win on the ratio, whatever its score.** At $0.00285, it would need more than 100 % judged quality to match 45.7 points per thousandth of a dollar.

## Decision and caveats

**Default configuration chosen: `anthropic/claude-haiku-5.5` for generation, `openai/gpt-oss-120b` for verification** (commit `222aff3`). The maintainer confirmed this choice on 2026-12-02, aware of the caveat on the verifier's permissiveness. The gain in short:
- from $0.0029 to $0.0019 per delivered question, that is about $0.029 to $0.019 for a 10-question quiz;
- 52 % more quality per dollar;
- no drop measurable by the judge.

Caveats:
- **The new verifier is more permissive.** On replay (step 4), it lets through 14 of the 31 critical defects flagged by the reference, against 6 for `gpt-6-luna` replayed against itself. It catches only 2 of the 6 unfaithful questions. The judge sees no trace of it over 34 delivered questions, but 36 questions are not enough to measure a defect rate of a few percent. Human annotation (N-2) and a larger corpus (N-1) will have to confirm it.
- **Each configuration was scored only once by the judge.** The difficulty and distractor gaps between configurations stay within its noise (about 7 points).
- **Inkling + `gpt-6-luna` has no judge scores.** A run with judge (about $0.60) would provide them once the credit limit is raised, without changing the decision.

Total benchmark cost: about $4.58 of OpenRouter credits.

| Item | Cost |
|---|---|
| Quick test | $0.01 |
| Step 1 | $0.70 |
| Step 2 | $0.63 |
| Step 3 | $0.48 |
| Step 4 | $0.88 |
| Step 5 | $0.20 |
| Step 6 | $0.66 |
| Step 7 | $1.02 |

## Planted-defect check (after the decision)

The step 4 replay did not say which of the two verifiers was right when they disagreed. So known defects are planted in questions accepted by the reference (`quiztonic replay-verifier --plant`, design `docs/superpowers/specs/2026-12-02-verifier-ground-truth-design.md`), then what each verifier rejects is counted. Reports: `evals/benchmark/2026-12-02_replay_*_plant-true_distractor+wrong_key+wrong_passage_b18b24ba.md`. Spend: $0.20.

| Planted defect | Items | `gpt-oss-120b`: rejected (expected reason) | `gpt-6-luna`: rejected (expected reason) |
|---|---|---|---|
| `wrong_key`: the key points to a distractor | 50 | 50 (50) | 50 (50) |
| `true_distractor`: a second true option outside the key | 48 | 48 (48) | 48 (48) |
| `wrong_passage`: the cited passage is replaced by its neighbour | 50 | 12 (0) | 10 (4) |
| Cost per verification | | $0.00055 | $0.00077 |

Reading:
- **Both verifiers catch every key error**, 98 out of 98 each. It is the most serious defect: a wrong answer presented as right. `gpt-oss-120b` detects it as well as `gpt-6-luna`. The step 4 caveat on keys is lifted.
- **The "missed" critical rejections of step 4 were therefore mostly the reference's noise.** `gpt-6-luna` replayed against itself already missed 6.
- **The neighbouring passage is almost never detected**, by either verifier. This rate is a lower bound:
  - the neighbour (mean distance of 1.06 passages) overlaps the original passage by 150 characters;
  - the evidence retrieved from the whole document often contains the original passage.

  In production, this case is largely covered before the verifier: a cited excerpt that is not in its passage is rejected deterministically (`citation_not_found`). The weakness both verifiers share concerns a subtler case that no measurement covers yet: an excerpt present in the passage but insufficient to justify the answer.

## Answer test

`openai/gpt-oss-120b` answers the 243 questions delivered on 2026-12-01 (`quiztonic answer-check`). The options are shuffled and the key is not shown. Report: `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_b18b24ba.md`. Spend: $0.05.

| Condition | Result |
|---|---|
| Options alone, no passage at all | 98.4 % correct answers (`single`: 195 / 195; `multiple`: 44 / 48). Chance gives 25 %. |
| Single answer, correct answer the longest or not | 100 % in both cases |
| Hard questions with two or more passages, only one passage given | 53 out of 54 solved with a single passage (96.6 % of calls) |

Reading:
- **On the `mini` suite, the model knows the answers without reading the document.** The four texts cover textbook topics: photosynthesis, the French Revolution, plate tectonics, vaccines. This test therefore cannot measure here either the guessability of the questions or the need for synthesis of hard questions: the model's general knowledge masks both.
- **The length of the correct answer is not the cue being used**: the score is the same when it is not the longest.
- **The single-passage result points the same way as the finding of 2026-12-01** (hard questions fit in a single passage), but does not prove it, for the same reason.
- **For these measurements to make sense**, the eval suite must contain at least one document with invented facts, which the model cannot know. On questions truly grounded in that document, the "options alone" condition should fall back near chance.

## `fiction` suite: an answer test that makes sense

Two original documents with invented facts make up the `evals/datasets/fiction/` suite: the Kerstal archipelago in French, the Halvren tide clock in English. A model cannot know their facts.

20 questions are generated with the default configuration (Haiku + `gpt-oss-120b`, 1 judge-free run, `2026-12-02_d89695ff_nojudge`): 20 out of 20 are delivered, for $0.00081 per question. `gpt-oss-120b` then answers them (report `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_81da4525.md`). Spend: $0.02.

| Condition | Correct | Reading |
|---|---|---|
| Options alone, overall | 11 / 20 (55 %) | Chance gives 25 %. The probability of getting at least 11 correct answers by guessing at random is 0.4 %. |
| Options alone, `easy` | 1 / 6 | Questions well anchored in the document |
| Options alone, `medium` | 5 / 8 | Guessable |
| Options alone, `hard` | 5 / 6 | Very guessable |
| Options alone, correct answer the longest | 5 / 6 | |
| Options alone, correct answer not the longest | 3 / 8 | |
| Hard questions, only one passage given | 4 out of 6 solved | |

Reading:
- **More than half of the questions can be guessed without the document** when the model cannot rely on its general knowledge. These are mostly medium and hard questions.
- **Two cues explain most of it**:
  - the correct answer is often the longest option (5 out of 6 found in that case, against 3 out of 8 otherwise);
  - the distractors of reasoning questions can be eliminated by logic.
- **This is the measurement the judge lacked, whose 70 % of plausible distractors was unreliable.**
- **The sample is small**: 20 questions, 14 of them single-answer. The gap with chance is clear, but the rates per difficulty remain indicative.
- **The measurement costs almost nothing**: less than $0.03 per configuration for 20 questions, without judge. It can be used to evaluate a distractor fix (step 4) cheaply.

## Step 4: distractor and length fix (adopted)

**Change tested.** Three instructions of the generation prompt are sharpened:
- **Rule 2**: the correct answer must be neither the longest, nor the most detailed, nor the most nuanced; if it carries a qualifier, each distractor gets a comparable one.
- **Rule 7**: before writing each distractor, the generator picks the precise confusion it represents. No distractor may be eliminable by logic, common sense or its length.
- **Rule 10**: the distractors of a hard question are false conclusions built like the correct one.

**Measurement.** `fiction` suite, 3 runs for each version, and answer test with the options alone. Reports:
- `evals/benchmark/2026-12-02_answer_openai-gpt-oss-120b_07803699.md` for the current prompt (`d89695ff`);
- `…_ada56fef.md` for the variant (`4627ea8a`).

A check on `mini` (3 judge-free runs, `2026-12-02_4627ea8a_nojudge_x3`) completes the measurement.

| Measure | Current prompt | Variant |
|---|---|---|
| Questions guessed with the options alone (59 questions) | 57.6 % | 55.9 % |
| Easy / medium / hard questions guessed | 33 % / 71 % / 65 % | 22 % / 79 % / 59 % |
| `mini`: correct answer = longest option | 58.4 % (history, 1,015 questions) | 35 % (3 runs) |
| `mini`: delivery / first-pass rejection / attempts per question | 99.3 % / 27.3 % / 1.36 | 100 % / 24.4 % / 1.36 |

Reading:
- **The variant does not make the questions less guessable.** The gap stays within the noise over 59 questions. The model guesses by reasoning, not only by length.
- **It clearly reduces the length bias on `mini`.** The correct answer is the longest in only 35 % of cases, instead of 58 %. For four options, chance gives about 25 %, a little more with ties.
- **It degrades neither verifier acceptance nor delivery.** Judged quality was not measured, for lack of a run with judge.

**Cost anomaly.** From the `fiction` runs on, around 3 p.m., OpenRouter returns a zero cost for every call to `claude-haiku-5.5`; a quick test confirms it (`cost_present=yes cost=0.0`). The generation cost is therefore missing from these runs, and their cost per question is underestimated. The benchmark runs (steps 1 to 7) are not affected. A zero cost returned by OpenRouter usually means a call made through a user's own provider key (BYOK), billed directly by the provider.

Spend recorded for this step: about $0.17, excluding generation by Haiku.

**Maintainer's decision (2026-12-02):** the variant is adopted as measured (the three rules together), for the reduction of the length bias. Guessability remains an open problem.
