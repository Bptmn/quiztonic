# Levers to lower the cost per question

> **Status as of 2026-12-04:** current. The instruction cache is on by default (C-38); batched generation remains an option (`QUIZTONIC_GENERATION__BATCH_SIZE=1`); the definition of a "hard" question is still to be settled. Since then (2026-12-07): a "hard" question is defined (two distinct passages, [difficulty-levels.md](difficulty-levels.md), C-55), and the cost per question rose to about $0.002 with the new levels ([status.md](../status.md)).

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Basis** | DESIGN 0.29 (C-38), benchmark `bench-v1` 1.2.0, `dev` tier (16 documents, 182 questions), [QuizTonic against a plain model](../../evals/results/bench-v1/PLAIN_LLM.md) |
| **Reference** | the three runs `2026-12-04_dev_243cce92_nojudge` (`-2`, `-3`), same code apart from the levers |
| **Spending** | $1.55: four `dev` runs (two of them confirmations), two `smoke` runs, two "guessable" tests; judge off |

## 1. In short

**What changes for the product.** A question now costs **$0.0021** instead of $0.0025 (a 10-question quiz: $0.021 instead of $0.025), with no measured loss. It is on by default, and a second run confirmed it. An option already coded goes down to **$0.0019** per question ($0.019 per quiz), but its gain over the cache alone is not confirmed: it stays an option.

- **Where the money goes.** Writing the questions (Haiku) accounts for three quarters of the cost, verification (gpt-oss) one quarter, the rest is negligible. A quarter of the spending goes on questions that are then refused. Nearly half of these refusals hit "hard" questions judged not hard enough.
- **Lever 1, on: caching the instructions.** The writing instructions, which are long, were sent again to Haiku for every question. They are now identical for every question of a document, and Anthropic bills them ten times cheaper when it has already seen them. Gain measured over two runs: about −15% on the cost per question, with no visible effect on quality.
- **Lever 2, optional: writing the questions two at a time.** The first draft of two neighbouring questions comes out of a single call, then each question goes through its checks and its verification as before. Over two runs: about −20% against the former setting, but only −6% more than the cache alone, a gap that stays within the noise (the second run cost as much as the cache alone). Time and quality unchanged. In groups of 4, it is too slow: one quiz went over the 120-second limit.
- **What is not worth it.** Free style checks before verification would catch almost nothing. Lowering the verifier's effort has already been measured as harmful. A cheap first verifier or fewer regenerations bring little and take away quality.
- **The gap with a plain model remains real.** Haiku alone costs $0.0007 per question. What the remaining gap pays for is mainly the verification of each question by a second model, plus coverage of the document and the absence of cues (plain-model study).

**To decide (maintainer).**
1. **Turn on two-at-a-time writing by default?** After the confirmation run, the recommendation is to **leave it as an option**: the gain on top of the cache (about $0.0001 per question) is not clear, and coverage of the document drops a little (−3 points, at the edge of the noise). It remains useful if volume makes every tenth of a cent matter.
2. **Hard questions refused as too simple (open point).** They cost 11 to 13% of the total. Before any tuning, what a "hard" question is must be defined; nothing is changed here.

## 2. Where the money goes (free, recorded runs)

Script: `docs/research/scripts/cost_breakdown.py`.


Average of the three reference runs, per delivered question ($0.0025):

| Item | Share | Per question | Detail |
|---|---|---|---|
| Writing (Haiku 5.5, `generation`) | 73% | $0.0019 | 1.34 calls per delivered question; ~4,800 tokens read and ~1,800 written per call; writing, reasoning included, accounts for 65% of this item |
| Verification (gpt-oss-120b) | 23% | $0.0006 | ~2,400 tokens read and ~1,100 written per call, almost all of it reasoning |
| Blind check (DeepSeek) | 3% | $0.00007 | ~40 calls per run, only for undetermined options |
| Embeddings | 1% | $0.00002 | |

- **Haiku goes through the owner's Anthropic key (BYOK).** OpenRouter then bills little, and Anthropic bills the rest directly (`cost.provider_billed_usd`). The costs above add the two: it is real money.
- **Refused questions.** About 24% of the spending goes on refused attempts: $0.09 to $0.12 per run, writing and verification included.
- **Hard questions.** It takes 1.8 attempts per delivered hard question, against 1.2 for the others. Refusals for the sole reason "not hard enough" number 27 to 32 per run (25 to 30 on hard questions) and cost 11 to 13% of the run.
- **Regenerations.** Third attempts cost about 4% of the run and save 5 to 7 questions out of 182.

## 3. The levers, ranked

Expected gain per question, before measurement, and risk to what matters: recall of planted defects (98/98), defect rate of the reference (~2% out of 220), guessability, coverage, delivery, time.

| Lever | Gain | Quality risk | Effort | Next |
|---|---|---|---|---|
| (f) Cache of the writing instructions | 10-15% | none in principle (same text, order changed) | low | **measured: −16%, on by default** |
| (a) Batched writing, checks and verification unchanged | 15-25% | duplicates within a group, instructions followed less, time | medium | **measured: −24% with the cache (groups of 2), optional** |
| Hard questions refused as too simple, kept as "medium" | 11-13% | fewer genuine hard questions | low | product decision, not measured |
| (a') Verify only the "at risk" questions | 15-20% | breaks the promise "every question re-checked"; recall of planted defects not guaranteed | medium | not recommended |
| (c) Cheap first verifier, full verifier on disagreement | ≤ 10% | recall of planted defects; verification weighs only 23% | medium | not recommended now |
| (d) Lower verifier effort | 5-10% | already measured in phase 1 (C3-C): delivery 88%, more attempts, cost per question up | none | set aside |
| (d) 2 evidence passages per option instead of 3 | ≤ 3% | recall of defects; the input weighs only ~30% of the verifier | low | set aside |
| (e) A single regeneration instead of two | ~4% | ~3% fewer questions delivered | none | set aside |
| (b) Free style checks before verification | ~0% | false rejections | low | set aside (below) |

**(b) Style checks.** Simple rules were run over every recorded question and attempt of the `dev` and `full` runs (script `docs/research/scripts/style_scan.py`, free):
- a stem that refers to the text ("selon le texte", "according to the passage") catches 10 attempts that the verifier refuses for that reason, but would also refuse 9 accepted questions;
- "all of the above" never appears;
- a reference to an option letter in the explanation gives only false positives.

Gain: less than one attempt per run, i.e. $0.0005. No rule was added.

**(f) Cache, how.**
- **Support.** OpenRouter passes the `cache_control` marker to Anthropic. For Haiku 5.5, Anthropic caches from 512 tokens, reads back at 0.1 times the input price and writes at 1.25 times (OpenRouter and Anthropic docs, 2026-12-04).
- **What changed.** The generation prompt carried the question's type and difficulty in its instructions: they changed from one question to the next. These two lines move to the head of the user message. The instructions, ~2,000 tokens with the output schema, become identical for a whole document.
- **Out of scope.** gpt-oss (verification) is not concerned: its prompt is below the 1,024-token minimum of OpenAI's automatic cache.

**(a) Batched writing, how.**
- **Launch.** At the plan, one call goes out per group of neighbouring questions (prompt `generation_batch.md`, the same rules word for word, checked by a test).
- **Checks unchanged.** Each question of the group then goes alone through the free checks, verification, the blind check and the duplicate filter.
- **Fallback.** If the call fails, or if a question is missing or has the wrong type, the question goes out again as an individual call, without losing an attempt.
- **Unchanged.** Regenerations and replacements remain one call per question.

## 4. Measurements (paid)

All runs: `dev` tier unless stated, judge off, no LangSmith trace. The cost shown is the product cost; the response cache (C-30) replayed a few calls at their recorded cost.

| Run | Config | Delivered | Cost / question | Coverage | 1st-attempt rejection | Time p50 / p95 | Writing calls |
|---|---|---|---|---|---|---|---|
| Reference ×3 (`243cce92`) | before | 182 / 182 / 180 | $0.0024-0.0026 | 88-92% | 22-25% | 49-55 s / 103-116 s | 235-247 |
| `2026-12-04_dev_f6d0da0a_nojudge` | cache | 182 | **$0.0021** | 93% | 29% | 62 s / 87 s | 252 |
| `2026-12-04_dev_5a5c6f66_nojudge` | cache + groups of 2 | 180 | **$0.0019** | 90% | 19% | 47 s / 98 s | 134 |
| `2026-12-04_dev_f6d0da0a_nojudge-2` (confirmation, with OCR) | cache | 182 | $0.0020 | 93% | 20% | - / 106 s | - |
| `2026-12-04_dev_5a5c6f66_nojudge-2` (confirmation, with OCR) | cache + groups of 2 | 182 | $0.0020 | 89% | 24% | - / 112 s | - |
| `2026-12-04_smoke_bfed9ed6_nojudge` (`smoke`) | cache + groups of 4 | 27 / 28 | $0.0017 | 97% | 12% | 102 s / 118 s | 12 |
| `2026-12-04_smoke_5a5c6f66_nojudge` (`smoke`) | cache + groups of 2 | 28 / 28 | $0.0013 | 97% | 8% | 32 s / 36 s | 16 |

**Paired comparisons** (`quiztonic quality compare`, 95% interval):

| Comparison | Cost / question | Delivery | Coverage | 1st-attempt rejection | Time |
|---|---|---|---|---|---|
| Cache against reference (1 run against 3) | **−$0.0004** (−0.0006 to −0.0001): improvement | stable | stable (+3 pts) | +6 pts (−3 to +15): inconclusive, not blocking | stable |
| Cache + groups of 2 against reference | **−$0.0005** (−0.0008 to −0.0003): improvement | stable (−1 pt) | stable | stable (−4 pts) | stable |
| Cache + groups of 2 against cache alone | −$0.0002 (−0.0005 to +0.0001): stable | stable | stable | −10 pts: improvement | stable |

**Confirmation (2 runs per configuration, without the DINUM guide).** The two confirmation runs ran after OCR arrived (C-36), which reads page 1 of the DINUM guide; the other runs left it out. `compare` therefore refuses to mix these runs. We compared the 15 other documents, using copies of the runs without that document (`docs/research/scripts/drop_document.py`):

| Comparison (15 documents) | Cost / question | Delivery | Coverage | 1st-attempt rejection | Time |
|---|---|---|---|---|---|
| Cache ×2 against reference ×3 | **−$0.0004** (−0.0006 to −0.0001): improvement | stable | stable (+4 pts) | stable (+3 pts, −3 to +8) | stable |
| Cache + groups of 2 ×2 against reference ×3 | **−$0.0005** (−0.0007 to −0.0004): improvement | stable | stable | stable (−2 pts) | stable |
| Cache + groups of 2 ×2 against cache ×2 | −$0.0001 (−0.0004 to +0.0001): stable | stable (−1 pt) | stable (−3 pts, −7 to +1) | stable (−4 pts) | stable |

Verdicts: the cache is **confirmed** ($0.0024 → $0.0021 per question, −15%), and the rise in first-attempt rejection seen on the first run has disappeared. Two-at-a-time writing clearly beats the reference ($0.0019, −21%), but its gain over the cache alone **is not confirmed**.

**Guessability** (`answer-check`, gpt-oss-120b with the options only, seed 0, margin ±6 pts):
- reference `-3`: 78%;
- cache: 80% (`components/2026-12-04_answer_openai-gpt-oss-120b_578fe78f`);
- cache + groups of 2: 79% (`…_d561f421`).

No gap. The correct answer is the longest option slightly more often (46-47% against 38-41%), but the answer check, which would take it into account, does not move: something to watch, not a signal.

**Where the cache gain goes.** Writing inputs cost $0.066 instead of $0.120 without cache, for the same tokens, i.e. about half of the tokens read served from the cache. Writing output also drops (1,450 tokens per call against 1,800), with no sure explanation: noise or an effect of the prompt order.

**Groups of 4.** A 4-question call writes ~4,200 tokens and often exceeds the 60 s limit of a call. The question then goes out again as an individual call, which doubles the time: one document hit the 120 s deadline (9 questions out of 10). Groups of 2 write ~2,500 tokens, stay fast, and halve the number of writing calls.

## 5. Recommendation

1. **Instruction cache: done, on by default** (`QUIZTONIC_GENERATION__PROMPT_CACHE=true`). −15% confirmed over two runs, with no measured loss.
2. **Two-at-a-time writing: leave as an option** (`QUIZTONIC_GENERATION__BATCH_SIZE=2`). −21% against the reference, but the gain over the cache alone (−$0.0001 per question) is within the noise after two runs, with slightly lower coverage (−3 pts). Do not turn it on by default without a new measurement.
3. **Hard questions (open point):** those judged too simple cost 11 to 13% of the total. First define what a "hard" question is, and only then decide how to handle them.
4. **Do not touch verification for now.** It weighs a quarter of the cost, and it is the guarantee that sets QuizTonic apart from a plain model. Any reduction must first prove that it keeps the recall of planted defects (98/98) through a replay (`replay-verifier --plant`, a few cents).

| Configuration | Cost / question | 10-question quiz | Quality |
|---|---|---|---|
| Before | $0.0025 | $0.025 | reference |
| Cache (current default) | $0.0021 | $0.021 | unchanged |
| Cache + groups of 2 (option) | $0.0019 | $0.019 | unchanged; gain over the cache not confirmed |
| Haiku alone, without verification (for the record) | $0.0007 | $0.007 | no verification, worse coverage and cues |

## 6. Caveats

- **Two runs per configuration on `dev`** (three for the reference). Gaps of a few points are within the noise (REFERENCE.md: ±4 pts on delivery, ±6 on coverage, ±10 on first-attempt rejection).
- **Text read.** The reference runs predate the pinning of the text read (C-34), and `compare` flags it. For the three plain-text documents, they read a text with slightly different line breaks (C-33). `make reading-bench-check` shows no difference between the current ingestion and `ingestion.json`.
- **OCR (C-36).** The first runs (`f6d0da0a`, `5a5c6f66`) ran before OCR arrived, like the reference: they read the same text. The confirmation runs (`-2`) also read, through OCR, page 1 of the DINUM guide (`+ocr:…:1` in `pins.ingestion`). The comparisons that include them therefore leave that document aside (15 documents out of 16). The two `test` documents affected by OCR (HAL, Zenodo) are not read here.
- **The cache depends on traffic.** It only helps if two calls for the same document, or with the same instruction text, go out less than five minutes apart. Calls sent at the same time at the start of a quiz may all write the cache (1.25 times the input price of their instructions) without reading it. On the benchmark, 4 documents run in parallel and the cache stays warm; an isolated quiz benefits less, and the worst-case extra cost is +$0.00002 per call.
- **Judge off.** Answer correctness is not measured again. The cache does not change the answers; batched writing keeps the verification of each question. A judged sample (~$0.5 for 20 questions per system) would confirm it if the option is turned on.
- **Key check and planted defects not replayed.** They depend only on the verifier, unchanged.
