# Where a quiz's time goes, and how to lower the slowest time

> **Status as of 2026-12-07:** the cap on questions processed in parallel goes from 10 to 20, and hedging of stuck verifications is **on by default** (20 s). Over three paid `dev` runs, the average slowest time is 81 s, under the 90 s of N-7, against 97 and 107 s without hedging. One run in three still goes over 90 s (95 s), because of questions refused several times in a row (§6).

| | |
|---|---|
| **Date** | 2026-12-07 |
| **Requirement** | N-7: at most 90 s per document; measured by the quality bench's slowest time (p95 per document, `dev` split, mixed profile) |
| **Reference** | `2026-12-07_dev_47c6db2c_nojudge`: p50 44 s, p95 97 s (previous references 106 s and 120 s; run-to-run noise about ±20 s) |
| **Base** | DESIGN 0.44, benchmark `bench-v1` 1.2.0, `dev` tier (16 documents, 182 questions) |
| **Spend** | $1.61 in two steps: $0.78 for the diagnosis and the two levers (one quick test, two `dev` runs), then $0.83 to confirm hedging (two `dev` runs and an answer check); the replays cost less than a cent |

## 1. In brief

- **Where the time goes.** Reading the document, the index and the checks account for a few seconds. The rest is writing (two thirds of an attempt) and verification (one third). A document goes over 90 s for one of three reasons:
  - **the queue**: with 10 questions at a time, the last ten of a 20-question quiz wait about 26 s;
  - **stuck verifications**: about 1% of verification calls never answer; the question waits for the 60 s timeout, then it is thrown away and rewritten;
  - **chained refusals**: a question refused three times, then its replacement refused in turn.
- **The bench's slowest time is the second slowest document.** With 16 documents, it only takes two of them to hit one of these cases.
- **Adopted: 20 questions at a time instead of 10.** A 20-question quiz starts all at once. On an exact, free replay of the reference, the slowest time goes from 80 to 72 s, with no other change: same questions, same cost.
- **Adopted after confirmation: hedge a verification that has not answered after 20 s.** This is the reference practice against stuck calls. A first paid run gained only 1 s (95 s): its two slowest documents had been slowed by chained refusals. Two more runs, set in advance with their rule, give 79 and 69 s. **Average of the three: 81 s**, against 97 s (reference) and 107 s (20 at a time, without hedging). Hedging fired 15 times in three runs; the copy answered before the original 12 times. The simulation over the 16 recorded runs predicted 81 s.
- **Quality and cost held.** 544 questions delivered out of 545 (99.8%). Questions refused at the first attempt: 16.5% on average, against 17.6 and 19.2% without hedging. Correct answers found with the cited sentence alone: 97.9%, against 97.5%. Cost per question: $0.0020, 7% less than the reference.
- **What remains.** The slowest time now depends mostly on chained refusals, so on the quality of the first draft of hard questions. One run in three still goes over 90 s for this reason.
- **To do on the maintainer's machine.** The local `.env` file still sets `QUIZTONIC_GENERATION__MAX_CONCURRENCY=10`, copied from the old `.env.example`. As long as this line stays there, the new default applies neither to `make run`, nor to bench runs, nor to Docker. It must be set to 20 or removed.

## 2. Method: replay a run, for free, with a stopwatch

The response cache (C-30) keeps each model call of a run with its duration, and a replay waits for that duration before returning the response: the clock, the deadline and the concurrency behave as live. The reference run was made on code identical to commit `098ed7b` (same core fingerprint as the same day's `dev-hard-single` run, made on that clean commit). This code, plus instrumentation that records the start and end of each graph node per question ([`latency_replay_timing.patch`](scripts/latency_replay_timing.patch), never committed in `src/`), replayed the full run:

- **454 model calls out of 455 served by the cache**, $0.0008 spent;
- **15 documents out of 16 recover their original duration to within a tenth of a second**;
- the sixteenth, `long-en-ball-great-astronomers`, goes from 97.5 s to 74.9 s: its stuck call (timeout at 60 s) had no response in the cache and was sent live again, where it answered in 5 s.

The script [`latency_timeline.py`](scripts/latency_timeline.py) reads the timeline and gives, per document, the critical path: the question that finishes last, and the time spent in each step. The replay also measures, at no cost, a scheduling change: run again with another setting, it returns the same responses with the same durations; only the order of execution changes.

Call durations per model come from all the cache entries (7,600 responses since 2026-12-04), timeouts from the 26 runs recorded since 2026-12-04 (a call that fails is never cached, but it is counted in the questions' history).

## 3. Where the time goes

### 3.1 The slowest time is the second slowest document

With 16 documents, the p95 is read almost entirely from the two slowest: it is the second, plus a quarter of the gap to the first. On the reference, `long-en-ball` (97.5 s) and `mdn-fr-redirections` (96.2 s) give 97 s; the third is at 59 s. Lowering the p95 therefore means preventing **two** documents from going over 90 s, not speeding up the average.

### 3.2 What does not count

On the replay of the reference:

| Step | Time on the critical path |
|---|---|
| Reading the document (including OCR of one page of a PDF) | 0 to 1.7 s |
| Passage index (embeddings) | 0.4 to 2.1 s |
| Deterministic checks (`precheck`) | less than 0.01 s per attempt |
| Duplicate check (`accept`, one embeddings call) | 0.3 to 0.7 s |
| Blind check, when it happens | 2 to 5 s |

### 3.3 What counts: writing, and three ways to take longer

An attempt on the critical path is one writing call, then one verification. **Writing weighs two thirds** (Haiku: 9 s at the median, 19 s for the slowest 5%), verification one third (gpt-oss: 5 s and 10 s). A question that succeeds at the first attempt takes 15 to 30 s; a document of 8 to 12 questions where everything passes finishes in 20 to 45 s.

The duration of a writing call follows its response length almost exactly, at about 200 tokens per second, and most of these tokens are hidden reasoning: a question of 400 visible tokens costs 1,500 at the median. Slow writing calls are therefore not calls "stuck at the provider"; the stuck calls are verifications (§3.3.2).

Three mechanisms push a document past 90 s:

#### 3.3.1 The queue of 20-question documents

The graph processes at most `max_concurrency` questions at a time, 10 by default. This cap was set so that the first wave of the 10-question reference quiz starts at once ([architecture.md](../architecture.md#concurrency-and-retries)); a quiz can have up to 20 questions. On 20-question documents, the last ten wait for a slot to free up:

| Document (replay of the reference) | Questions | Wait of the last question before its first call | Total duration |
|---|---|---|---|
| `long-en-ball-great-astronomers` | 20 | 25.6 s | 74.9 s |
| `long-fr-maspero-egyptologie` | 20 | 27.9 s | 58.7 s |
| `long-fr-thiers-revolution` | 20 | 26.2 s | 48.4 s |
| `anssi-fr-cybersecurite-startups` | 12 | 11.5 s | 33.9 s |
| `dinum-fr-guide-ia-agents` | 12 | 9.7 s | 28.1 s |

A question that starts 26 s late and needs two hard attempts (50 s) finishes at 76 s. 20-question documents are among the two slowest in 14 of the 32 cases of the 16 recorded `dev` runs (§3.4).

#### 3.3.2 Verification calls that never answer

About 1% of verification calls (gpt-oss) never answer: they run until the 60 s timeout, then the question is thrown away and rewritten, which costs one more attempt. The verifications that do answer answer quickly:

| Successful verifications (cache, since 2026-12-04) | |
|---|---|
| Successful calls | about 2,100 |
| Duration at the median, 95%, 99% | 4.6 s, 10.2 s, 16.6 s |
| Successful beyond 20 s | 11 (0.5%) |
| **Calls cut at 60 s** (history of the 26 runs) | **51 out of 4,123 attempts (1.2%)** |

A verification that has not answered after 20 s will almost never answer before 60 s. Each one costs about 60 s lost, then a rewrite of the question. These blockages sometimes come in bursts, during a provider incident (13 in a single run on 2026-12-04, 8 in another). **Half of the documents that make the slowest time (15 out of 32) had one.**

The cut calls are not writing calls. The history does not say which call was cut, but the cache shows it: after a failure, the question is rewritten with exactly the same request, and the cache numbers identical requests. In the 103 identical rewrites found, the previous writing call had always answered (it is in the cache, and a call that fails never enters it). So it was the verification that got stuck. The duration of writing calls confirms it: it follows their length, with no second bump (0.3% beyond 30 s). A first hedging attempt on writing calls, in a paid run, never fired despite three cut calls (§5).

#### 3.3.3 Regeneration chains and the replacement wave

A question is allowed three attempts; if it fails, a replacement question starts, but only when the whole wave is over (`replan`). On `mdn-fr-redirections` (reference, 96.2 s), question `s-08` (hard) fails three times (44 s, it finishes the wave), then its replacement makes three more attempts (51.5 s): six hard attempts in a row. Here waiting for the end of the wave costs nothing, since `s-08` is the last question of the wave; the time comes from the number of refusals, so from the quality of the first draft. This is the other half of the worst documents: three attempts and often a replacement.

### 3.4 Over the 16 recorded `dev` runs

For each run, the two slowest documents (those that make the p95): 15 out of 32 had a call cut at 60 s; 14 out of 32 are 20-question documents; almost all the others have a question with three attempts, often followed by a replacement. The documents that reach 120 s hit the deadline and return an incomplete quiz.

## 4. The levers chosen

One lever per mechanism, starting with the cheapest and best proven. The third mechanism (regenerations) is a matter of first-draft quality, not scheduling: it is not addressed here (§6).

### 4.1 The whole first wave at once (adopted)

The cap on questions processed at the same time goes from 10 to 20, the size of the largest quiz (`QUIZTONIC_GENERATION__MAX_CONCURRENCY`, C-52). The questions of a 20-question quiz no longer queue. Nothing else changes: same calls, same responses, same cost. The only risk is the provider's rate limit, which gave no error over the two paid runs; the setting stays adjustable.

### 4.2 Hedge a verification that does not answer (adopted after confirmation)

This is the "hedged request" described by Google (Dean and Barroso, *The Tail at Scale*, 2013), the reference practice against a latency tail made of rare stuck calls: if a call has not answered after a delay chosen beyond normal calls, the same request is sent a second time, the first response is kept and the other is cancelled. Here, a verification that has not answered after 20 s (99.5% answer before) is sent again; the copy answers in about 5 s, instead of letting the question wait 60 s and then be rewritten.

- The extra cost is small by construction: the copy is sent for only 1 to 2% of verifications, which weigh 30% of a quiz's cost; at worst, less than 1% more. A cancelled copy may still be billed by the provider, as a call cut by the timeout is today.
- The overall timeout does not change: the copy gets the time left before the 60 s, and is not sent if less than 5 s remain.
- Writing calls are not hedged: they are slow because they write a lot, not because they are stuck (§3.3.2), and a copy would cost as much as the original.
- Setting: `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S`, 20 by default; 0 turns it off.
- Known limit, on the measurement side only: a replay from the cache does not reproduce a hedged call exactly. The copy is stored in the cache under a second number, and the stuck original is never there. On replay, the original is therefore sent live again, and it is paid: about 2% of verifications.

Other leads set aside for this step: lowering the 60 s timeout (a slow but healthy verification would be lost, and the question rewritten); changing the verification model (a quality decision, not a latency one); the continuous replacement planned by C-8 (the replay shows that waiting for the end of the wave costs almost nothing: the failing question is usually the last of its wave, §3.3.3).

## 5. Measurements

| Run | Settings | Median | Slowest time (p95) | Delivered | Refused at 1st attempt | Refusals for a wrong answer marked correct | Calls cut at 60 s | Cost per question |
|---|---|---|---|---|---|---|---|---|
| Reference `2026-12-07_dev_47c6db2c_nojudge` | 10 at a time | 44 s | 97 s | 182/182 | 17.6% | 6 | 1 | $0.0023 |
| Replay of the reference (free) | 10 at a time | 44 s | 80 s | identical | identical | identical | 0 (§2) | identical |
| Replay of the reference (free) | **20 at a time** | 43 s | **72 s** | identical | identical | identical | 0 | identical |
| `2026-12-07_dev_3349b5aa_nojudge` (paid, no cache) | 20 at a time | 45 s | 107 s | 181/182 | 19.2% | 6 | 4 | $0.0021 |
| `2026-12-07_dev_801e2fcf_nojudge` (paid, no cache) | 20 at a time + hedging at 20 s | 45 s | 95 s | 181/182 | 18.2% | 10 | **0** | $0.0022 |

### 5.1 Twenty questions at a time

The replay measures this change alone, without noise: same responses, same durations, only the order of execution changes. The slowest time drops by 8 s, from 80 to 72 s, under the 90 s of the rule. The median does not move: documents of 8 to 12 questions were not waiting. `long-en-ball-great-astronomers` goes from 75 to 64 s. Over the two paid runs, no 20-question document is the slowest. `long-fr-thiers-revolution` (90 s) is the second slowest of one of the two runs, slowed by a question refused three times then replaced, not by the queue.

### 5.2 Hedging verifications

The first paid run (`3349b5aa`) hedged *writing* calls after 20 s: hedging never fired, although 4 calls were cut at 60 s. Two documents suffered from it: `mini-fr-photosynthese` (103 s) and `hal-fr-magnetostatique` (120 s, the deadline, 9 questions out of 10). This run is what led to looking for, and finding, the real source of the blockages, the verifications (§3.3.2). This run therefore counts for the cap of 20 alone.

The second paid run (`801e2fcf`) hedges *verifications* after 20 s. Hedging fired once. The copy answered 6 s later, and the question was accepted at the first attempt, instead of waiting 60 s and then being rewritten. There was no cut call. The two slowest documents both come from chained refusals:

- `mdn-fr-redirections`: 111 s, 14 attempts for 8 questions, two hard questions abandoned then replaced; the deadline arrives before the last one, 7 questions out of 8;
- `long-fr-thiers-revolution`: 90 s, 26 attempts for 20 questions.

The measured slowest time, 95 s, gains only 1 s on the reference. The rule set in advance asks for 90 s or 10 s better: on this single run, **hedging stayed a setting, off**. Two more runs got it adopted (§5.4). The simulation over the 16 recorded runs ([`latency_hedge_sim.py`](scripts/latency_hedge_sim.py)) assumes that a hedged question finishes `60 − 20 − 5 = 35 s` earlier per cut call. It predicts an average slowest time of 81 s instead of 97 s, and 10 runs out of 16 under 90 s instead of 4. On the reference itself, it predicts 71 s.

### 5.3 Quality and cost guardrails

- **Delivery**: 181 out of 182 in both paid runs (99.5%), against 182 out of 182. The missing question is each time cut by the deadline, after chained refusals or blockages. It comes neither from the queue nor from hedging.
- **Refusals at the first attempt**: 18.2% against 17.6%, within the noise.
- **Refusals for a wrong answer marked correct** (verifier reasons `key_exact` and `key_invalid`): 10 against 6. These are questions refused and rewritten, not delivered questions. Neither lever touches the writing or the verification of a question: hedging fired only once, on an accepted question. The gap comes from the generator, from one run to the next: over 220 attempts, 6 and 10 remain compatible with the same rate.
- **Cost per question**: $0.0022 against $0.0023, that is −4%. Hedging adds at most one verification call in a hundred.


### 5.4 Confirming hedging: three runs

One run of each configuration was not enough to decide, with about ±20 s of noise from one run to the next. Two more paid `dev` runs were therefore made with hedging, without cache, so that the blockages were real and not replayed. The rule was set before the runs: adopt if the average of the three slowest times is at most 90 s, with at least 98% of questions delivered, refusals at the first attempt and wrong answers delivered within the noise, and at most 5% more cost.

| Run (same configuration, `801e2fcf`) | Median | Slowest time (p95) | Delivered | Refused at 1st attempt | Correct answer found with the cited sentence | Hedges (copy won) | Calls cut at 60 s | Cost per question |
|---|---|---|---|---|---|---|---|---|
| `2026-12-07_dev_801e2fcf_nojudge` | 45 s | 95 s | 181/182 | 18.2% | 179/181 | 1 (1) | 0 | $0.0022 |
| `2026-12-07_dev_801e2fcf_nojudge-2` | 41 s | 79 s | 182/182 | 17.3% | 176/182 | 11 (8) | 1 | $0.0020 |
| `2026-12-07_dev_801e2fcf_nojudge-3` | 42 s | 69 s | 182/182 | 14.1% | 177/182 | 3 (3) | 0 | $0.0019 |
| **Average, hedging on** | 43 s | **81 s** | 99.8% | 16.5% | 97.9% | 5 | 0.3 | $0.0020 |
| Reference `47c6db2c` (10 at a time) | 44 s | 97 s | 182/182 | 17.6% | 177/182 | — | 1 | $0.0023 |
| `3349b5aa` (20 at a time, without hedging) | 45 s | 107 s | 181/182 | 19.2% | 177/181 | — | 4 | $0.0021 |

- **Slowest time**: 81 s on average, under the 90 s. Hedging is adopted by default. Two runs out of three are under 90 s. The third (95 s) owes its slowest time to chained refusals, not to a blockage.
- **What happened during the blockages**: run 2 hit a burst, with 11 verifications unanswered after 20 s. The copy answered first 8 times, between 23 and 30 s after the start of the call; the original eventually answered 2 times. Only once did both requests stay stuck until 60 s, and the question was rewritten. Without hedging, these 10 questions would each have waited 60 s, then been rewritten.
- **Wrong answers delivered**: the bench does not count them without a judge. Instead we measured, for a few cents ([`answer-check` report](../../evals/results/bench-v1/components/2026-12-07_answer_openai-gpt-oss-120b_95b87a92_cited-sentence.md), condition "Cited sentence alone"), whether a model finds the correct answer by reading only the cited sentence: 97.9% with hedging, 97.5% without, so no gap. This is expected: the copy is the same request to the same verifier, at temperature 0, and it changes only the moment of the response. The verifier's refusals for a wrong answer marked correct (10, 7 and 4, against 6 and 6) are rewritten questions, not delivered ones.
- **Cost**: $0.0020 per question, against $0.0023 (reference) and $0.0021. The 15 copies represent about 2% of verifications. The cost still drops, because a question that is not rewritten after a blockage saves a writing call.
- **Paired comparison by document** (`quiztonic quality compare`, three runs with hedging against the reference and `3349b5aa`, free): no blocking failure. Delivery stable (+0.1 point); refusals at the first attempt −1.9 points (95% interval from −7.9 to +4.2); cost per question −$0.0002 (from −$0.0003 to −$0.0001); average time of a document −3.8 s (from −13 to +5.5 s). Hedging acts on the rare stuck documents, so on the slowest time, not on the average.
- **To read with caution**: the gap with the runs without hedging mixes hedging, the cap of 20 and the noise. There is only one run at 20 without hedging (107 s, with 4 blockages). The rule was on the average of the runs with hedging, which passes it clearly.

## 6. What remains

- **Chained refusals** now make the slowest time. In the only one of the three runs with hedging that goes over 90 s, the two slowest documents both had a hard question refused three times. This mechanism depends on the quality of the first draft of hard questions; the distractor grid tried in another session stayed off (C-53). Every refusal avoided at the first attempt brings the time closer to 90 s.
- **Hedging by default**: done (§5.4). To follow in the next runs: the number of hedges and their outcome are in the logs (`hedge_fired`, `hedge_settled`), not yet in the run report.
- **Continuous replacement** (C-8) is not useful for now: the failing question is usually the last of its wave, and waiting for the end of the wave costs almost nothing (§3.3.3).
- **The maintainer's local `.env`** still sets 10 (§1).


## Appendix: reproduce

- Timed replay: create a worktree at the run's commit, apply [`latency_replay_timing.patch`](scripts/latency_replay_timing.patch) there (it also lifts the cost-estimate check, so that spending can be capped at a few cents), copy `evals/datasets/bench-v1/downloads/` from the main checkout, then `QT_TIMING=timing.jsonl uv run --env-file <.env of the main checkout> quiztonic quality run --tier dev --budget-usd 0.05`. A setting is changed through an environment variable (`QUIZTONIC_GENERATION__MAX_CONCURRENCY=20`).
- Critical path: `python docs/research/scripts/latency_timeline.py timing.jsonl`.
- Hedging simulation over the recorded runs: `python docs/research/scripts/latency_hedge_sim.py`.
