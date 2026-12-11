# Undeterminable options: what to do when the verifier cannot decide? (2026-12-03)

> **Status as of 2026-12-04:** historical. This study led to rule (b), in production since DESIGN 0.18 ([C-26](../../docs/decisions.md)); its measurement on the quality bench is in [`bench-v1/RULE_B.md`](bench-v1/RULE_B.md). The figures here concern the `mini`, `fiction` and `long` suites, since retired.

> **Decision (2026-12-04).** The maintainer chose rule (b) on 2026-12-03. It has been in production since DESIGN 0.18 and PRD 0.17 (C-26, F-13(b)), with its own 60 s timeout for the solver. The measurement on the bench-v1 `dev` split is in `evals/results/bench-v1/RULE_B.md`: first-pass rejection drops from 34 % to 21 % and the cost per delivered question from $0.0028 to $0.0022. The "Proposed text" section below is the state before it was applied: the adopted text is the one in the PRD and DESIGN. The report is not rewritten.

The verifier judges each option `correct`, `incorrect` or `not_determinable` ([verification.md](../../docs/verification.md)). Today, the code rejects the question with reason `key_exact` as soon as one option is `not_determinable`, even when the key is exact ([verification.md](../../docs/verification.md)). This report measures what this rule costs, what these options hide, and what three other rules would give. It also compares them with the escalation that [`RETRIEVAL.md`](RETRIEVAL.md) recommends: re-verify with the whole document when an option stays undeterminable.

Measured configuration `4627ea8a`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b` (default effort), dense top-3 evidence.

## Summary

- **The strict rule is expensive.** An undeterminable option explains 36 % of first-pass rejections: 36 out of 99 across the three suites. The share is stable from one suite to another (37 % on `mini`, 35 % on `fiction`, 37 % on `long`), but the rejection rate itself rises with document size.
- **Undeterminable options are false.** Of 48 undeterminable distractors classified by hand (35 questions from the three suites):
  - 39 are false and contradicted by the document;
  - 9 are false and absent from the document;
  - none is true without retrieval having found it, and none is ambiguous.

  The same verifier, when it sees the whole document, decides 59 of the 97 undeterminable distractors of the top-3 replays of the three suites. It judges them all `incorrect`, none `correct`: the share of true distractors is at most about 3 % (95 % interval).
- **Accepting an undeterminable option (a) lowers first-pass rejection and the cost per delivered question:**

  | Suite | First-pass rejection | Cost per delivered question |
  |---|---|---|
  | `mini` | from 25.0 % to 15.7 % | −9 % |
  | `fiction` | from 33.3 % to 21.7 % | −15 % |
  | `long` | from 43.3 % to 27.5 % | −19 % |

  It also delivers 7 more questions out of 288 slots.
- **No rule lets a wrong key or a cited true distractor through.** The planted wrong keys (160) and planted true distractors (99) stay detected at the same rate under every rule: 100 % and 99 %. The only true distractor missed is missed by the strict rule too.
- **The case that (a) lets through, measured by a new planted defect.** `uncited_true_distractor` is a true option presented as a distractor, with no citation supporting it. Out of 178 items (top-3 and whole document), 6 get through under (a) (3.4 %) against 1 under the strict rule.
- **A blind solver from another family (b) closes this gap.**
  - `deepseek/deepseek-v4-flash-0731`, effort `low`, is called only when an option stays undeterminable.
  - It brings the `uncited_true_distractor` defects that get through down to 1 out of 178, like the strict rule.
  - It accepts all 87 real candidates it judged.
  - It costs $0.00044 per call, 3 to 10 % of the cost per delivered question.
  - It keeps most of the cost reduction: −3 % on `mini`, −5 % on `fiction`, −17 % on `long`.
- **The per-type rule (c) brings nothing:** it is identical to (a) on `single` questions, slightly more expensive on `long` (−17 % instead of −19 %), and it does not protect against the planted defect, which is a `single` question.
- **Escalation (RETRIEVAL.md) stops the planted defect just as well, but costs more than the current rule.**
  - On the same 88 `uncited_true_distractor` items verified in both modes, 1 gets through under escalation, as under the current rule and under (b). 3 get through under (a).
  - Simulated on the runs, escalation costs +8 % (`mini`), +12 % (`fiction`) and +11 % (`long`) per delivered question compared with the current rule. Escalation costs 11 to 33 % more than (b).
  - Escalation lowers first-pass rejection less: 27.4 %, against 22.2 % for (b).
  - Combined with (a), it comes back to the current cost (−1 to +3 %), with the lowest first-pass rejection (20.8 %); 2 planted defects out of 88 get through.
- **Recommendation:** (b), with two conditions:
  - a solver error or timeout rejects the question;
  - the solver's latency is measured before changing the default.

  Two defensible alternatives:
  - escalation, if the maintainer does not want a fourth model and wants the text of F-13(b) to stay literally true (each option checked against the whole document). It costs 11 to 33 % more than (b) per delivered question;
  - (a) alone, the cheapest. On real data it was never wrong. Its risk is bounded at about 0.7 % of delivered questions on long documents.
- **The decision is the maintainer's.** No product default has changed. The proposed text for F-13(b) and [verification](../../docs/verification.md#aggregation-in-code) is at the end of the report.

## Protocol

### Data

| Source | Content | Reports |
|---|---|---|
| Runs | 3 `mini` runs, 3 `fiction` runs, 2 `long` runs without judge, configuration `4627ea8a`: 288 initial slots, 430 attempts | `evals/results/{,fiction/,long/}2026-12-02_4627ea8a_nojudge_r*` |
| Replays of 2026-12-02 (RETRIEVAL.md) | 175 `long` candidates in top-3, top-8 and whole document, `long` planted defects, `mini` and `fiction` replays | `evals/benchmark/2026-12-02_replay_*` |
| Replays of 2026-12-03 (this report) | Planted defects `wrong_key`, `true_distractor` and `uncited_true_distractor` on `mini` and `fiction`, `uncited_true_distractor` on `long`, in top-3 and whole document | `evals/benchmark/2026-12-03_replay_*` |
| Blind solver | 2 models on the same 94 candidates; recall of the better one on 90 planted defects | `evals/benchmark/2026-12-03_blind_*` |
| Recomputation | Every rule and escalation, on every source | `evals/benchmark/2026-12-03_key_rules_082e2199.md` (`5bbbad9e`: the same, without escalation) |

### Offline recomputation (`quiztonic key-rules`)

The verifier's per-option verdicts do not depend on the aggregation rule. Each rule can therefore be recomputed without a model call from the recorded verdicts.

- **Replays:** verdicts are read from `option_verdicts`. The other criteria ((a), (c), (d), (e)) keep their recorded result.
- **Runs:** the detail of the `key_exact` reason gives the disagreeing options and the undeterminable options, which is enough to rebuild the verdicts (round-trip test with `aggregate`). Each slot's history is truncated at the first attempt the rule accepts. A slot delivered earlier no longer needs its replacements, which the simulation removes.
- **Cost of a rule** = attempts × measured average cost of an attempt (generation + verification) + embeddings + solver calls × measured cost of a call.
- **Check:** the strict rule finds exactly the attempts and delivered questions recorded in the reports.

The simulation assumes the kept attempts would have received the same verdicts. A regeneration triggered by another rule would have received different feedback: it is an approximation, the same for every rule.

### Rules compared

| Rule | Key exact if… |
|---|---|
| strict (product) | the `correct` options are exactly the key, **and** no option is `not_determinable` |
| (a) undeterminable accepted (medquiz's rule) | the `correct` options are exactly the key; an undeterminable option counts as false |
| (b) (a) + blind solver | (a), then, if an option is undeterminable and nothing else failed, no option outside the key is judged defensible by the solver |
| (c) per type | (a) for `single` (the undeterminable distractor is false by exclusion), strict for `multiple` |

A right answer judged `not_determinable` makes the key fail under every rule, since the set of `correct` options no longer contains the whole key.

### Blind solver (`quiztonic blind-solve`)

- A model from a different family than the generator (Anthropic) and the verifier (OpenAI). The command refuses both families.
- It receives the stem, the type, the shuffled options (`random.Random(f"{seed}:{clé de la candidate}")`) and the cited and top-3 evidence passages, merged in document order. It never receives the key or the explanation.
- It marks each option `defensible` (true or false) with a one-sentence justification. The prompt (`src/quiztonic/llm/prompts/blind.md`) asks it not to force a single defensible option.
- The candidate passes if no option outside the key is defensible. Not finding the key defensible does not reject it: that is the verifier's role.
- It is called only if the verifier left an option undeterminable and nothing else failed. An error or timeout counts as a rejection.

### New planted defect: `uncited_true_distractor`

The existing planted defects do not test the case that rule (a) risks letting through: a true distractor that the verifier does not find in its evidence. `true_distractor` keeps the true option's citation, which stays in front of the verifier.

`uncited_true_distractor` starts from an accepted `multiple` question with at least two right answers. It keeps one right answer as the only key and turns it into a `single` question. The other right answer becomes a distractor. It keeps only the key's citations (at least one citation must disappear), and the explanation becomes the text of the kept excerpts. The true option is then no longer cited: the verifier only sees it if top-3 retrieval, or the whole document, brings it. Expected result: `key_exact`.

### Hand classification

48 undeterminable distractors drawn from the 2026-12-02 replays:
- 12 from `mini`;
- 12 from `fiction`;
- 24 from `long`.

The 48 distractors come from 35 questions: 45 distractors from `single` questions, 3 from `multiple` questions. For each, the cited passages, the evidence and, when needed, the document were read. Each distractor is classified into one of four categories: false and contradicted by the document; false and not mentioned; true but not found by retrieval; ambiguous.

The annotations are in `evals/results/UNDETERMINED_sample.csv`. This classification was done by Claude, not by a human annotator. The human annotation planned by N-2 will replace it.

## Results

### 1. What undeterminable options hide

| Class | Distractors | Verifier verdict with the whole document |
|---|---|---|
| False, contradicted by the document | 39 | 30 `incorrect`, 9 `not_determinable` |
| False, not mentioned | 9 | 9 `not_determinable` |
| True, not found by retrieval | 0 | — |
| Ambiguous | 0 | — |

- The borderline case is no. 9 (`photosynthese`). To the question of why burning fossil fuels warms the climate, the distractor answers that it reduces phytoplankton photosynthesis. This mechanism is mentioned outside the document, but it does not answer the question.
- The 9 unmentioned distractors are mostly plausible inventions on the `fiction` suite, where no general knowledge can decide. This is the case the verifier is right to leave undeterminable.
- The top-3 replays of 2026-12-02 count 97 undeterminable distractors that also have a whole-document verdict: 73 on `long`, 12 on `mini`, 12 on `fiction`. With the whole document, 59 become `incorrect`, 38 stay undeterminable and none becomes `correct`. With 0 out of 97, the rule of three bounds the share of true distractors at about 3.1 % (95 % interval).
- The hand classification gives 0 out of 48, a bound of about 6 %. These two views are not independent: it is the same verifier.
- The blind solver, from another family, gives a third view: it found no undeterminable distractor defensible among the 87 real candidates it judged.

### 2. First-pass rejection, attempts and cost (runs)

| Suite | Rule | First-pass rejection | Attempts | Delivered | Delivered with an undeterminable option | Solver calls | Cost / delivered question |
|---|---|---|---|---|---|---|---|
| `mini` (108 slots) | strict | 27 (25.0 %) | 147 | 108 | 0 | 0 | $0.00075 |
| | (a) | 17 (15.7 %) | 133 | 108 | 12 | 0 | $0.00068 (−9 %) |
| | (c) | 17 (15.7 %) | 133 | 108 | 12 | 0 | $0.00068 (−9 %) |
| | (b) | 17 (15.7 %) | 133 | 108 | 12 | 12 | $0.00073 (−3 %) |
| `fiction` (60) | strict | 20 (33.3 %) | 92 | 59 | 0 | 0 | $0.00078 |
| | (a) | 13 (21.7 %) | 79 | 60 | 10 | 0 | $0.00066 (−15 %) |
| | (c) | 13 (21.7 %) | 79 | 60 | 10 | 0 | $0.00066 (−15 %) |
| | (b) | 14 (23.3 %) | 80 | 60 | 9 | 10 (1 timeout) | $0.00074 (−5 %) |
| `long` (120) | strict | 52 (43.3 %) | 191 | 110 | 0 | 0 | $0.00347 |
| | (a) | 33 (27.5 %) | 162 | 116 | 26 | 0 | $0.00279 (−19 %) |
| | (c) | 34 (28.3 %) | 166 | 116 | 23 | 0 | $0.00286 (−17 %) |
| | (b) | 33 (27.5 %) | 162 | 116 | 26 | 26 | $0.00289 (−17 %) |

- Across the three suites, first-pass rejection goes from 99 out of 288 (34.4 %) to 63 (21.9 %) with (a), and to 64 with (b). Attempts go from 430 to 374 (−13 %).
- With (b) on `fiction`, a solver timeout (180 s) cost one rejection and one attempt. This is the "error = rejection" policy.
- The solver costs $0.00044 per call, almost a whole attempt on `mini` ($0.00054) but a quarter of an attempt on `long` ($0.00197). This is why (b) keeps most of the reduction on long documents, but little on small ones.
- With the "whole document under 20,000 characters" rule recommended by RETRIEVAL.md, there would be fewer undeterminable options on small documents, hence fewer solver calls.
- 11 % (`mini`) to 22 % (`long`) of questions delivered under (a) carry an undeterminable option: this is the share exposed to the risk. With a share of true distractors of at most 3.1 %, at most 0.7 % of delivered questions on `long` would have a true distractor (22 % × 3.1 %). The point estimate is zero.

### 3. Replayed candidates

Candidates accepted by each rule (verifier replayed on the recorded candidates):

| Replay | Candidates | strict | (a) | (c) | (b) | Solver calls |
|---|---|---|---|---|---|---|
| `long` top-3 | 175 | 109 | 142 | 140 | 142 | 33 |
| `long` top-8 | 174 | 115 | 143 | 140 | 143 | 28 |
| `long` whole document | 169 | 127 | 142 | 138 | 142 | 15 |
| `mini` top-3 | 48 | 37 | 42 | 42 | 42 | 5 |
| `mini` whole document | 48 | 40 | 41 | 41 | 41 | 1 |
| `fiction` top-3 | 33 | 21 | 25 | 25 | 25 | 4 |
| `fiction` whole document | 33 | 19 | 24 | 24 | 24 | 5 |

- With the whole document, the gap between the strict rule and (a) narrows: 15 candidates on `long` instead of 33 in top-3. The verifier decides more options. The gap does not disappear.
- On every replay of real candidates, (b) accepts exactly the same candidates as (a).

### 4. Planted defects

Planted defects that pass verification (the fewer, the better):

| Defect | Evidence | Items | strict | (a) | (c) | (b) |
|---|---|---|---|---|---|---|
| `wrong_key` | top-3 and whole document | 160 | 0 | 0 | 0 | 0 |
| `true_distractor` | top-3 and whole document | 99 | 1 | 1 | 1 | 1 |
| `uncited_true_distractor` | top-3 | 89 | 1 | 3 | 3 | 1 |
| `uncited_true_distractor` | whole document | 89 | 0 | 3 | 3 | 0 |
| `wrong_passage` (`long`) | top-3 | 30 | 23 | 25 | 25 | 25 |
| `wrong_passage` (`long`) | whole document | 29 | 29 | 29 | 29 | 29 |

Sources in detail:
- `wrong_key`: 30 + 30 on `long`, 50 on `mini`, 50 on `fiction`.
- `true_distractor`: 30 + 30 on `long`, 21 on `mini`, 18 on `fiction`.
- `uncited_true_distractor`, per mode: 26 on `long`, 51 on `mini`, 12 on `fiction`.

- **Wrong keys and cited true distractors:** no rule changes anything. True distractors stay detected, whether the verifier judges them `correct` or undeterminable. The only `true_distractor` that gets through, in top-3, gets through under every rule: the verifier judged it `incorrect`.
- **`uncited_true_distractor`:** the strict rule stops 177 out of 178; the only one it lets through was judged `incorrect` by the verifier. (a) and (c) let 5 more items through: the verifier did not find the option's truth and left it undeterminable. (b) stops all 5: the solver judges the true option defensible. It is not called when the verifier judges the true option `incorrect`, and no rule helps in that case.
- **(c) does not protect against this defect:** every planted item is a `single` question, which is exactly where (c) relaxes the rule. Its justification, "false by exclusion", assumes the question is well formed, which is precisely what is being checked.
- **`wrong_passage`:** in top-3, (a) loses 2 detections out of 7, because a badly chosen cited passage sometimes makes an option undeterminable. This defect keeps the excerpts but moves them to a passage that does not contain them: in production, the deterministic precheck `citation_not_found` stops it before the verifier. The loss therefore has no effect in production.

### 5. Blind solver

Same batch of 94 candidates for both models:
- 88 real candidates with an undeterminable option, from the runs and replays;
- 4 undeterminable `uncited_true_distractor`;
- 2 `wrong_passage`.

| Solver | Cost / call | Input / output tokens | Planted defects rejected | Real candidates accepted | Errors |
|---|---|---|---|---|---|
| `mistralai/mistral-small-3.2-24b-instruct` | $0.00020 | 1,706 / 238 | 4 / 4 | 71 / 88 | 0 |
| `deepseek/deepseek-v4-flash-0731`, effort `low` | $0.00044 | 1,839 / 945 | 4 / 4 | 87 / 88, the 88th without a verdict | 1 timeout at 180 s |

- **mistral-small is too weak.** It rejects 17 real candidates out of 88. The justifications, once reread, mostly show reading errors: for example, it judges "le baron de Besenval" (the Baron de Besenval) defensible as general commander of the troops, while it itself cites a passage giving him the particular command of the troops around Paris. No. 9 above is one of these rejections, and it is a borderline case. With it, (b) costs more first-pass rejections: 20 instead of 17 on `mini`, 35 instead of 33 on `long`, and one fewer delivered question on `long`.
- **deepseek-v4-flash@low** points to the right option on all 4 planted defects, and rejects no real one.
- To measure its recall, it judged the 90 planted `uncited_true_distractor`, whatever the verifier's verdict (`--all-planted`). It rejects 83 of the 85 judged (97.6 %), with 5 timeouts at 180 s. The 2 it misses (`halvren-tide-clock` in `fiction`, a question about Tycho Brahe in `long`) were rejected by the verifier anyway.
- Cheaper models were tried without success:
  - `qwen/qwen3.7-flash` does not handle structured output on OpenRouter;
  - `qwen/qwen3.5-flash-02-23` answered 404 to every call under our data policy.
- **Timeouts.** 6 deepseek calls out of 184 exceeded 180 s. Latency was not measured call by call. This is a risk for the 120 s deadline (F-16), to be measured before enabling (b).

### 6. Comparison with escalation (RETRIEVAL.md, section 7)

Escalation keeps the strict rule. It verifies with the top-3, then re-verifies once with the whole document a candidate where an option stays undeterminable, and keeps that second verdict.

It is simulated as in RETRIEVAL.md (`quiztonic key-rules --escalate`). The top-3 replay and the whole-document replay of the same candidates are paired. The verdict kept is the whole-document one if the top-3 verdict has an undeterminable option, otherwise the top-3 one.

On the runs, each escalated attempt is judged on its whole-document verdict, and the history is truncated as for the other rules. This required whole-document verdicts for every candidate of the runs. Two replays were added for runs r2 and r3 of `mini` and `fiction` (`--whole`, $0.073). Those of the `long` runs and of the r1 runs already existed.

Cost of a re-verification, measured on these replays: $0.00057 on `mini`, $0.00050 on `fiction`, $0.00251 on `long`. On `long`, that is more than a whole attempt ($0.00197).

The combinations apply (a) or (b) to the verdict that escalation keeps:
- "escalation + (a)" accepts an option still undeterminable with the whole document;
- "escalation + (b)" submits that option to the solver.

**Runs** (288 slots, same runs as section 2):

| Strategy | First-pass rejection | Delivered | Re-verifications | Cost / delivered question `mini` | `fiction` | `long` |
|---|---|---|---|---|---|---|
| current (strict) | 99 (34.4 %) | 277 | 0 | $0.00075 | $0.00078 | $0.00347 |
| (a) | 63 (21.9 %) | 284 | 0 | −9 % | −15 % | −19 % |
| (b) | 64 (22.2 %) | 284 | 0 | −3 % | −5 % | −17 % |
| escalation (strict) | 79 (27.4 %) | 281 | 77 | +8 % | +12 % | +11 % |
| escalation + (a) | 60 (20.8 %) | 285 | 72 | +3 % | −1 % | 0 % |
| escalation + (b) | 64 (22.2 %) | 285 | 72 | +8 % | +10 % | +1 % |

- 3 re-verifications out of 77 have no recorded whole-document verdict: they keep their top-3 verdict.
- Escalation triggers here, as in RETRIEVAL.md, as soon as an option is undeterminable, even if another criterion fails.
- If it triggers only when the undeterminable option is the only failure, it re-verifies less and costs less:
  - escalation alone: +6 % (`mini`), +8 % (`fiction`), +7 % (`long`);
  - escalation + (a): +2 %, −3.5 %, −1 %.

  It stays more expensive than (b) in both cases.
- These figures confirm RETRIEVAL.md's estimate (about +11 % around 40 pages) on long documents, but not on small ones. RETRIEVAL.md expected a near-zero extra cost there; the simulation on the runs gives +8 % on `mini`.

**Replayed candidates, `long`** (169 candidates verified in both modes, 43 escalated, i.e. 25 %):

| Strategy | Accepted | Cost / verification |
|---|---|---|
| current (strict) | 108 (63.9 %) | $0.00062 |
| (a) and (b) | 137 (81.1 %) | $0.00062, plus the solver for (b) |
| whole document everywhere (strict) | 127 (75.1 %) | $0.00251 |
| escalation (strict) | 128 (75.7 %) | $0.00125 |
| escalation + (a) or + (b) | 140 (82.8 %) | $0.00125 |

These figures match those of RETRIEVAL.md (63.9 %, 75.1 %, 75.7 %). The gap between (a) and escalation comes from options that stay undeterminable even with the whole document: escalation rejects them, (a) accepts them. According to the hand classification (section 1), these options are false.

**Planted defects**, on the items verified in both modes. Each cell counts the defects that pass verification:

| Defect | Items | current | (a) | (b) | whole document everywhere | escalation | escalation + (a) | escalation + (b) |
|---|---|---|---|---|---|---|---|---|
| `wrong_key` (`long`) | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `true_distractor` (`long`) | 30 | 1 | 1 | 1 | 0 | 1 | 1 | 1 |
| `uncited_true_distractor`, all suites | 88 | 1 | 3 | 1 | 0 | 1 | 2 | 1 |
| of which `long` | 26 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| `wrong_passage` (`long`) | 29 | 22 | 24 | 24 | 29 | 29 | 29 | 29 |

- **On the key test, escalation does as well as (b), not better.**
  - On `long`, it re-verifies 7 of the 26 planted defects, and the whole document rejects them all. It thus stops the defect that (a) lets through.
  - The only defect that gets through escalation, the current rule and (b) is a `mini` question whose true option the top-3 verifier judged `incorrect`. It is therefore not escalated. Only the whole document everywhere stops it.
- **`wrong_passage`:** escalation, like the whole document everywhere, no longer spots moved citations. In production, the `citation_not_found` precheck stops them before the verifier (section 4).
- One of the 6 `mini` defects of replay `ada56fef` has no twin in the whole-document replay, hence 88 items and not 89.

**What distinguishes (b) and escalation, at equal safety on planted defects:**

| | (b) blind solver | escalation |
|---|---|---|
| Cost / delivered question compared with today | −3 to −17 % | +8 to +12 % |
| First-pass rejection | 22.2 % | 27.4 % |
| Models in production | one more (third family, its own prompt and schema) | none more |
| What is checked | an undecided option passes if an independent reader cannot defend it | each undecided option is reviewed against the whole document: F-13(b) to the letter |
| Cost by document size | constant: the solver sees only the passages | growing; RETRIEVAL.md estimates it at about 1.4 × at the 250,000-character cap |
| Timeouts | 6 calls out of 184 at 180 s | 2.6 % of whole-document calls on `long` (RETRIEVAL.md) |

## Recommendation

1. **Adopt (b):**
   - a `not_determinable` option no longer rejects the question on its own;
   - a blind solver from a third family is called, only in that case;
   - the question is rejected if it finds an option outside the key defensible, or if it fails.
   - Model: `deepseek/deepseek-v4-flash-0731`, effort `low`.
   - Gain: −17 % cost per delivered question on long documents, −3 to −5 % on small ones, and 7 more delivered questions out of 288 slots.
   - The only measured gap of (a) is closed.
2. **Conditions before changing the default:**
   - measure the solver's latency on a `long` run with 3 repetitions;
   - set its own timeout (short, for example 30 to 60 s) based on that measurement;
   - check that the timeout rate stays under 2 %.
3. **If the maintainer prefers not to add a model:**
   - **escalation** (RETRIEVAL.md) stops planted defects as well as (b) and applies F-13(b) to the letter. It costs +8 to +12 % per delivered question compared with today, and 11 to 33 % more than (b);
   - **(a) alone** gives the largest cost reduction (−9 to −19 %) with the simplest code, and it was never wrong on real data. Its measured risk: 3 planted defects out of 88 get through, at most about 0.7 % of delivered questions on long documents;
   - **escalation + (a)** is a compromise: today's cost, the lowest first-pass rejection (20.8 %), 2 planted defects out of 88.
4. **Do not combine escalation and (b):** this combination costs more than (b) alone (+1 to +10 % compared with today), with no measured gain on planted defects.
5. **Drop (c):** no measurable gain, and its justification is circular.
6. Possible follow-ups, outside this report:
   - try deepseek without reasoning, or another cheaper solver, to cut the 945 output tokens per call;
   - replace the hand classification with the human annotation of N-2.

## Proposed text (applied on 2026-12-04, in a revised form: see PRD 0.17 and DESIGN 0.18)

### F-13, criterion (b) (now in [product.md](../../docs/product.md))

> (b) **exact key**: the truth of **each option** is checked against the **whole** document, not only against the cited passage. For `single`, exactly one option is true; for `multiple`, the set of true options is exactly the declared set. An option the verifier cannot decide does not reject the question on its own: a second model, from another family and that does not know the key, then judges whether an option outside the key is defensible. The question is rejected if it finds one, or if it does not answer.

If the maintainer chooses escalation, the text to use is RETRIEVAL.md's ("Proposed changes").

Acceptance criterion, to complete:

> … and for (b) the option-by-option verdict, as well as the verdict of the blind check when it takes place.

### Aggregation in code (now in [verification.md](../../docs/verification.md))

> - **Exact key (b)** = the set of `correct` options equals `correct_indices`. A `not_determinable` option outside the key does not make the key fail on its own; a `not_determinable` right answer does. This is computed by the code from the per-option verdicts, not asked of the model.
> - **Blind check (v0.15)**: if the key is exact, at least one option is `not_determinable` and (a), (c), (d) and (e) pass, the code calls the `blind` task, a model from a different family than the generator and the verifier. It receives the stem, the type, the options shuffled by `random.Random(f"{seed}:blind:{slot.id}")` and the same passages as the verifier, never the key or the explanation. It marks each option `defensible`. The question passes if no option outside the key is defensible. Otherwise it fails with reason `key_exact` and detail `blind check: options [i] defensible`, along with the solver's justification, which feeds regeneration. An error, an invalid output or a timeout makes the question fail with the same reason (detail `blind check failed`).
> - **Accepted** = exact key ∧ blind check (when it takes place) ∧ (a) ∧ (c) ∧ (d) ∧ (e). Criterion (f) is covered by the prechecks.
> - The failure reasons (criterion, justification, disagreeing options) feed regeneration (F-14) and the report (F-17). The trace marks a question delivered with an undeterminable option.

### Model routing, new row (now in [models-and-costs.md](../../docs/models-and-costs.md))

> | `blind` | blind check of undeterminable options (§9.3) | `deepseek/deepseek-v4-flash-0731` (effort `low`) | measured cost: $0.00044 per call (`evals/results/UNDETERMINED.md`) |

### Benchmark commands (now in [quality-bench.md](../../docs/quality-bench.md))

> - `quiztonic key-rules --runs <rapport.json> --replay <rejeu.json> --blind <solveur.json>` recomputes offline, with no model call, first-pass rejection, attempts, delivered questions and cost per delivered question under several key rules, from the recorded verdicts. `--escalate <top3.json>=<entier.json>` and `--whole <entier.json>` add escalation to the whole document, simulated on the paired replays and on the runs.
> - `quiztonic blind-solve --model <modèle> --budget-usd <plafond>` asks a model from another family, which sees neither the key nor the explanation, which options are defensible; `--all-planted <défaut>` measures its recall on planted defects.
> - `--plant uncited_true_distractor` plants a true distractor without a citation.

### Design decisions, new decision (now in [decisions.md](../../docs/decisions.md))

The number below is the one proposed at the time; the decision was adopted as C-26, since C-25 went to the frozen benchmark.

> | C-25 | An undeterminable option does not reject on its own; blind check by a model from a third family | Strict rule; undeterminable option accepted without check; per-type rule; escalation to the whole document (RETRIEVAL.md) | Study of 2026-12-03 (`evals/results/UNDETERMINED.md`): the strict rule explains 36 % of first-pass rejections; 0 true undeterminable distractor out of 48 classified and 97 replayed; the blind check stops the uncited true distractors that acceptance alone lets through, like escalation, for 3 to 10 % of the cost per delivered question, against +8 to +12 % for escalation |

## Limits

- **Sample size.** The hand classification covers 48 distractors. The gap between (a) and (c) rests on 3 deliveries on `long`, and the gap between (a) and (b) on 5 planted defects. A single run varies by about 10 points on first-pass rejection ([quality-bench.md](../../docs/quality-bench.md)); the trends are clear, but the small gaps are not.
- **Synthetic defect.** `uncited_true_distractor` is built from `multiple` questions: the true option comes from the same document, often from a neighbouring passage. A distractor true by general knowledge alone is not tested. The solver, which accepts well-established facts, should spot it better than the verifier, but this is not measured.
- **Run simulation.** It assumes the kept attempts would have received the same verdicts and that regenerations would not have changed (see the protocol).
- **Solver.** It was not replayed several times: its call-to-call noise is not measured. Nor is its latency. Its cost is measured on evaluation candidates, with about 1,800 input tokens per call; in production, with the whole document for small documents, the input would be longer.
- **Escalation simulated**, not executed. It combines two independent verifications: it captures neither the effect of a second call on the same question nor the real latency. Re-verifying a rejected question also gives it a second chance, and part of the gain may come from the verifier's noise (RETRIEVAL.md, section 7).
- **Classification done by Claude**, not by a human.

## Spend

| Item | Cost |
|---|---|
| Verifier replays with planted defects (7 runs, 317 items) | $0.241 |
| Whole-document replays of runs r2 and r3 of `mini` and `fiction`, for escalation (156 items) | $0.073 |
| Blind solver (mistral-small, 2 deepseek runs, 1 failed qwen trial) | $0.110 |
| `key-rules` recomputations | $0 |
| **Total** | **$0.42** |

No run exceeded $0.10.

## Reproduce

The commands run from the repository root, in zsh. Per-call timeout raised to 180 s:

```bash
export QUIZTONIC_GENERATION__LLM_TIMEOUT_S=180
```

Planted defects on `mini` and `fiction` (top-3), and `uncited_true_distractor` on `long`:

```bash
uv run --env-file .env quiztonic replay-verifier --model openai/gpt-oss-120b --budget-usd 0.10 --from evals/results/mini/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/mini/2026-12-02_4627ea8a_nojudge_r2.json --from evals/results/mini/2026-12-02_4627ea8a_nojudge_r3.json --plant wrong_key --plant true_distractor --plant uncited_true_distractor --per-kind 50
```

```bash
uv run --env-file .env quiztonic replay-verifier --suite fiction --model openai/gpt-oss-120b --budget-usd 0.10 --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r2.json --from evals/results/fiction/2026-12-02_4627ea8a_nojudge_r3.json --plant wrong_key --plant true_distractor --plant uncited_true_distractor --per-kind 50
```

```bash
uv run --env-file .env quiztonic replay-verifier --suite long --model openai/gpt-oss-120b --budget-usd 0.05 --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --plant uncited_true_distractor --per-kind 30
```

The same with `--full-document` give the whole-document replays. On `mini`, there are two differences:
- the whole-document replay covers the 6 older runs and the 3 `4627ea8a` runs, with `--per-kind 60`;
- replay `ae17f0ae` covers only the older runs (`evals/results/mini/2026-12-0[12]_*_nojudge_r[123].json`, excluding `4627ea8a`).

Blind solver (the `RUNS` and `REPS` variables list the 8 runs and the replays of the "Data" table):

```bash
uv run --env-file .env quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.10 ${=RUNS} ${=REPS}
```

```bash
uv run --env-file .env quiztonic blind-solve --model deepseek/deepseek-v4-flash-0731 --reasoning low --budget-usd 0.08 $(for f in evals/benchmark/2026-12-03_replay_*uncited*.json; do echo --replay $f; done) --all-planted uncited_true_distractor
```

Whole-document replays of runs r2 and r3, for escalation on the runs (likewise on `fiction` with `--suite fiction`):

```bash
uv run --env-file .env quiztonic replay-verifier --model openai/gpt-oss-120b --budget-usd 0.10 --from evals/results/mini/2026-12-02_4627ea8a_nojudge_r2.json --from evals/results/mini/2026-12-02_4627ea8a_nojudge_r3.json --full-document
```

Recomputation of every rule and of escalation, offline:
- `ESC` pairs each top-3 replay with its whole-document replay (`--escalate TOP3.json=FULL.json`, 8 pairs);
- `ESC` also adds the two r2 and r3 replays (`--whole`);
- the 8 pairs are the titles of the escalation tables of report `evals/benchmark/2026-12-03_key_rules_082e2199.md`.

```bash
uv run quiztonic key-rules ${=RUNS} ${=REPS} ${=ESC} --blind evals/benchmark/2026-12-03_blind_deepseek-deepseek-v4-flash-0731@low_c07361bb.json
```

`--dry-run` on `blind-solve` counts the items without calling a model.

## Decision expected from the maintainer

1. **Key rule:**
   - (b), the blind check (recommended);
   - RETRIEVAL.md's escalation, or escalation combined with (a);
   - (a), the undeterminable option accepted without check;
   - or the current strict rule.
2. **If (b):**
   - agreement to a fourth model task in production (`blind`, deepseek, effort `low`);
   - agreement to a latency measurement on `long` before making it the default.
3. **Link with RETRIEVAL.md:** (b) and escalation answer the same problem. Choosing one makes the other unnecessary, except "escalation + (a)".
