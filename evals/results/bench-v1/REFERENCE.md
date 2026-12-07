# Benchmark v1 reference (2026-12-03)

> **Status as of 2026-12-04:** superseded. These figures are no longer a comparison baseline: PDF reading has changed twice since (line structure, then OCR). The current `dev` reference is [`runs/2026-12-04_dev_f6d0da0a_nojudge-3.md`](runs/2026-12-04_dev_f6d0da0a_nojudge-3.md), marked `Ref.` in [`HISTORY.md`](HISTORY.md) (box below). The description of the annotation reference and the orders of magnitude of the noise (§2) remain valid.

First measurement on the frozen benchmark `bench-v1` 1.0.0 (33 documents, 364 questions requested), with the default configuration `4627ea8a`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b`, embeddings `openai/text-embedding-3-small`. The judge did not run: it is not calibrated yet.

> **Current `dev` reference (2026-12-04):** `2026-12-04_dev_f6d0da0a_nojudge-3`, configuration `f6d0da0a` (OCR of pages without text, generation prompt cache on by default). For `dev` comparisons, it replaces every run made before OCR, including those on this page and `243cce92`, because the text read from `dinum-fr-guide-ia-agents` changed. `quality compare` refuses the first `f6d0da0a` run; for older runs, which do not pin their text, it only warns: do not compare them anyway. Summary and comparison with the prompt-cache run: at the top of `runs/2026-12-04_dev_f6d0da0a_nojudge-3.md`. The `full` run on this page stays in the history, but is no longer a baseline for the current code.

> **Ingestion changed on 2026-12-04:** PDFs now keep their line breaks (lists, headings, paragraphs; design version 0.23, `docs/ingestion.md`). The runs on this page read the old, flattened text: a run made after this change does not compare with them. Make a new reference first. First `dev` run on the new text: `2026-12-04_dev_243cce92_nojudge-3` (configuration `243cce92`), baseline for the next `dev` comparisons of that configuration.

## In brief

- **What it changes for the product:** QuizTonic now has a fixed baseline. A change of prompt, model or setting is measured against these figures, on the same documents. And we know what size of gap is only chance.
- **The result:**
  - 359 questions delivered out of 364 requested (99 %), each with a citation found in the document;
  - one question in three is redone after a first rejection by the verifier;
  - about $0.003 per question, i.e. $1 for the whole benchmark.
- **No visible difference** between the documents used for tuning and those never seen (99 % and 98 % delivered), nor between French and English.
- **The missing questions all come from the 2-minute deadline per document.** It is hit at random on 2 to 4 documents per run, not the same ones from run to run. The usual worst time (p95) is about 115 s per document, above the product's 90 s target. But the benchmark documents request up to 20 questions, against 10 for the target's reference quiz.
- **The run-to-run noise**, measured on three identical runs of the `dev` split:
  - delivery varies from 96 to 99 %;
  - first-attempt rejection from 31 to 37 %.

  A smaller gap than that, on a single run, proves nothing.
- **Components:** the verifier catches every planted key error (38 of 38) and every true distractor (76 of 76), but almost no cited passage replaced by its neighbour (9 of 38). Without reading the document, a model finds the correct answer to 4 questions out of 5 (38 % on the courses with invented facts): questions often test common sense more than reading.
- **The verifier on human-checked questions** (Belebele, 200 public questions): with the current rule, it rejects more than one correct question in three, mostly because a wrong answer stays "undeterminable"; with rule (b), only 13 %. Wrong keys slipped in on purpose are still almost all caught (99 % then 98 %).
- **The annotation reference, made by models, with no human check:** Claude with extended reasoning and Mistral Large label the 220 questions to annotate; an arbitration settles the 14 disagreements, marked "low confidence". According to this reference, delivered questions are almost all sound (2 % defects). Rule (b) would deliver about sixty more questions at the same rate (1 in 60), with its safeguard: the blind solver, from another family, which rereads the question without the key (§3.3).
- **How far to trust it:** on 200 Belebele questions checked by people, Claude finds the correct answer 97.5 % of the time. But it is strict: it would see a defect in nearly one correct question in five (one in fifteen with rule b). The arbitration sided with Claude 14 times out of 14, and it is itself a Claude.
- **Cost:** $2.74 in all: $2.44 for the runs and components, $0.30 for Mistral Large. Claude's labels go through Claude Code, outside OpenRouter.
- **What remains to decide:** rule (b), which now has figures for it (§3.6); negated questions ("Which one is not…", §3.5); the criterion of the verifier and the judge (strategy, §6), then calibrating the judge on the reference, about $2; optionally, about ten questions checked by a person.

## 1. The runs

| Run | Tier | Delivered | First-attempt rejection | Coverage | $/question | p95 | Cost |
|---|---|---|---|---|---|---|---|
| `2026-12-03_full_4627ea8a_nojudge` (reference) | `full` (33 documents) | 359/364 (98.6 %) | 30.2 % | 91.7 % | 0.0029 | 114 s | $1.043 |
| `2026-12-03_dev_4627ea8a_nojudge_r1` | `dev` (16 documents) | 180/182 (98.9 %) | 33.8 % | 88.6 % | 0.0028 | 111 s | $0.512 |
| `2026-12-03_dev_4627ea8a_nojudge_r2` | `dev` | 174/182 (95.6 %) | 34.7 % | 88.5 % | 0.0029 | 115 s | $0.505 |

First-attempt rejection in this table is the mean per document; counted over all questions, it is 32.7 %, 34.6 % and 36.8 % (sections 2 and 3.3 use that count).

The reference run reads the `test` split once (reason: "Référence v1 : configuration par défaut (4627ea8a), avant annotation"): 2 reads remain for version 1.0.0. Detail per document and per rejection reason: the reports in `runs/`.

Rates per stratum of the reference run (Wilson intervals, optimistic because they ignore the correlation between questions of the same document):

| Stratum | Documents | Delivered | First-attempt rejection | Coverage |
|---|---|---|---|---|
| `dev` | 16 | 180/182 (99 %, 96-100 %) | 31 % | 93 % |
| `test` | 17 | 179/182 (98 %, 95-99 %) | 34 % | 91 % |
| French | 25 | 270/272 (99 %, 97-100 %) | 33 % | 93 % |
| English | 8 | 89/92 (97 %, 91-99 %) | 33 % | 88 % |
| C0 (known to models) to C3 (later) | 7 / 8 / 11 / 7 | 98 / 99 / 100 / 97 % | 20 / 35 / 31 / 41 % | 87 / 91 / 95 / 93 % |

First-attempt rejection rises with difficulty: 24 % for easy, 32 % for medium, 48 % for hard. For hard, more than half the rejections (50 of 85) are about the difficulty itself (`difficulty_matches`).

## 2. The run-to-run noise

The `dev` split ran three times with the same configuration and the same plans (seed 12): within the reference run, then twice on its own.

| Observation of the `dev` split | Delivered | First-attempt rejection (all questions) | Mean coverage | Incomplete documents (deadline) |
|---|---|---|---|---|
| reference run | 180/182 | 31.3 % | 92.8 % | 2 |
| `dev_r1` | 180/182 | 34.6 % | 88.6 % | 2 |
| `dev_r2` | 174/182 | 36.8 % | 88.5 % | 4 |

Paired per-document comparison of `dev_r1` and `dev_r2` (`quiztonic bench compare`, 16 documents):

| Metric | Gap | 95 % CI (t) | Manifest threshold | Verdict |
|---|---|---|---|---|
| Delivery | -2.0 pt | -6.1 to +2.1 pt | 3 pt | stable |
| Coverage | -0.1 pt | -6.1 to +5.9 pt | 5 pt | stable |
| First-attempt rejection | +1.0 pt | -9.1 to +11.1 pt | 5 pt | stable |
| Cost per question | $0.0000 | ±$0.0004 | $0.0003 | stable |
| Latency | +17.9 s | -3.5 to +39.4 s | 13.6 s | inconclusive |

Reading:
- **Two identical runs do not always pass the same thresholds.** `dev_r2` delivers 95.6 %, just above the 95 % hard threshold. It has 17 calls refused for an exceeded deadline, against 2 in `dev_r1`: that is provider slowness, not content.
- **First-attempt rejection is the noisiest metric:** an interval of ±10 points over 16 documents. To conclude on a 5-point gap, three runs per side are needed (strategy, §4).
- **Latency varies from run to run:** the 13.6 s threshold is crossed between two identical runs.

## 3. Components

Replays on the reference run's questions, with no new generation. Reports: `components/`.

### 3.1 Can the questions be guessed without the document?

`openai/gpt-oss-120b` answers each of the 359 delivered questions without the document, with only the stem and the shuffled options (`quiztonic answer-check`, $0.065).

| Documents | Questions | Correct answers without the document |
|---|---|---|
| Real (30 documents) | 330 | 80 % |
| With invented facts (3 `fiction` courses) | 29 | 38 % |
| `dev` split / `test` split | 180 / 179 | 77 % / 77 % |
| C0 (known to models) / C1 / C2 / C3 (later) | 65 / 79 / 108 / 107 | 66 % / 75 % / 85 % / 77 % |
| Single answer / multiple answers | 253 / 106 | 83 % / 61 % |

Chance gives 25 % for a single answer among 4 options, and less for multiple answers.

Reading:
- **Four questions out of five are solved without reading the document.** It is not only memory: documents later than the models (C3) are guessed almost as often (77 %) as the others. Common sense and how plausible the options are often suffice.
- **Invented facts give the floor:** 38 %, above chance. Even there, some questions are guessed from wording cues.
- **A lead, not a conclusion:** the verifier requires the document to prove every distractor false. It therefore pushes towards distractors that are easy to rule out. The judge, once calibrated, and the annotation will tell whether it is a quality defect or the price of reliability.
- **The longest correct answer does not help:** 78 % success when it is the longest, 88 % when it is not.
- **Hard multi-passage questions** are solved with a single passage in 60 cases out of 69, as on `mini`.

### 3.2 The evidence the verifier receives

For each option, the verifier receives the 3 passages closest to "stem + option", in addition to the cited passages (`quiztonic retrieval-check`, $0.013).

| Method | k | Cited passages retrieved | Questions with all citations retrieved |
|---|---|---|---|
| dense (production) | 3 | 87 % | 83 % |
| dense | 8 | 97 % | 94 % |
| hybrid | 3 | 93 % | 89 % |

Same finding as on the long suites on 2026-12-02 (`evals/results/RETRIEVAL.md`): retrieval alone misses one citation in eight, but the verifier always receives the cited passages separately. Citations of candidates rejected on the key are barely less well retrieved than those of delivered questions (85 % against 87 %): missed evidence does not explain most rejections.

### 3.3 The undeterminable-options rule

65 candidates were rejected only because one option was undeterminable from the evidence. A blind solver from another family (`deepseek/deepseek-v4-flash-0731`, `quiztonic blind-solve`, $0.035) rereads them without the verifier's verdict: for 60 of the 64 judged (94 %), it finds no defensible option outside the key. With rule (b) of `evals/results/UNDETERMINED.md`, these 60 questions would be delivered. This is consistent with the measurement made on the `mini` and `long` suites (same report).

On the same verdicts, offline recomputation of the rules (`quiztonic key-rules`, free):

| Rule | First-attempt rejection | Delivered | Cost per delivered question |
|---|---|---|---|
| current (strict) | 32.7 % | 359 | $0.00291 |
| (a) undeterminable accepted | 20.9 % | 363 | $0.00248 |
| (b) (a) + blind solver | 21.7 % | 363 | $0.00256 |

On the benchmark, rule (b) would therefore lower first-attempt rejection by 11 points and cost per question by 12 %, as on the `mini`, `fiction` and `long` suites. The decision belongs to the `UNDETERMINED.md` report; the benchmark confirms it on more varied documents.

### 3.4 Does the verifier catch serious defects?

Known defects are planted in 160 delivered questions, which are then re-verified by the production verifier (`quiztonic replay-verifier --plant`, $0.096, 8 calls failed on deadline).

| Planted defect | Questions judged | Rejected |
|---|---|---|
| The key points to a distractor | 38 | 38 (100 %) |
| A second true option, cited | 39 | 39 (100 %) |
| A second true option, not cited | 37 | 37 (100 %) |
| The cited passage replaced by its neighbour | 38 | 9 (24 %) |

Reading:
- **Key errors and true distractors are all caught**, on law, medicine or mathematics documents as on `mini`.
- **A cited passage replaced by its neighbour almost always passes**, as on 2026-12-02 (`evals/results/BENCHMARK.md`). This is a lower bound: the neighbour overlaps the original passage and often says the same thing. In production, an excerpt absent from its passage is rejected before the verifier (`citation_not_found`, 24 cases in the reference run). The remaining case, an excerpt present but insufficient, is measured by nothing; human annotation will cover it ("do the cited passages justify the key?").

### 3.5 The verifier on human-checked questions (Belebele)

200 public reading questions (100 in French, the same in English), whose correct answer was checked by humans. Each is verified as is, then with a wrong key slipped in on purpose (`quiztonic bench belebele`, 400 verifications, $0.16; report `components/2026-12-03_belebele_bench-v1_openai-gpt-oss-120b_c85f3220.md`). The verifier receives the whole passage: the measurement is about its reading, not about evidence retrieval.

| On affirmative questions | Current rule | Rule (b) |
|---|---|---|
| Correct key confirmed (139 questions) | 64 % [56; 72] | 87 % [80; 92] |
| Wrong key detected (141 questions) | 99 % [96; 100] | 98 % [94; 99] |

- **The current rule rejects more than one correct question in three.** The main cause: a wrong answer stays "undeterminable" (29 % of questions), because a short passage does not always say in so many words that it is false. Rule (b) recovers 23 points of correct keys and lets through only 2 more wrong keys out of 192. This confirms, on human-written questions, the measurement made on the suites (§3.3).
- **13 % of correct keys are still rejected with rule (b):** the key judged false (5 %) or undeterminable (3 %), or another option judged true (9 %).
- **French does slightly worse than English** on the same questions (78 % against 86 % with rule b; key judged false 12 % against 4 %). The intervals overlap, and Belebele's translations sometimes rephrase: to be confirmed.
- **Negated questions have no rule.** For "Which one is not…" or "the least likely" (26 questions out of 100), the correct answer is a false statement. The verifier, which judges whether each option is true, confirms only 48 % of them (68 % with rule b), and sometimes gives opposite verdicts in French and English on the same question. The annotation guide would count them as defects (§4 and §7 of the guide). The generator rarely writes them (2 of the 359 delivered questions of the reference run), but nothing forbids it. **To decide:** forbid these questions in generation, or define "correct" as "correct answer to the question" in the verifier and the guide.
- 19 verifications out of 400 (5 %) exceeded a call's deadline and are excluded from the rates.

### 3.6 The annotation reference: Claude, Mistral and an arbitration

Since version 1.2.0, the verifier's reference is made by models, with no human check (decision of 2026-12-03; annotation guide, §10). On the 220 questions of the verifier component:

1. **Claude** (Opus 5.5, extended reasoning) labels each option blind, without the key or the verdict, one instance per batch of documents, with a justification that cites the document's lines (`components/verifier/labels-claude-high.json`). It confirms its first pass from 1.1.0 (`labels-claude.json`) on 99 % of options; on the defect verdict, kappa 0.80.
2. **Mistral Large** (`mistralai/mistral-large-2512`, another family) does the same, one call per document (`labels-mistral-large.json`, `quiztonic bench annotate-llm`, $0.30).
3. **The 14 questions where their verdicts diverge** are arbitrated by Claude with maximum reasoning, which rereads the document and both justifications under the names A and B, in a random order (`labels-arbitration.json`).
4. **`labels-final.json`** applies the rule set in advance (`evals.bench.annotate.reference_labels`): 204 questions at high confidence, 2 at medium confidence, 14 at low confidence.

| Claude and Mistral, on 220 questions | Value |
|---|---|
| Identical option labels | 98 % (kappa 0.96) |
| Same defect verdict | 94 %, but kappa 0.19 |
| Defects seen | Claude 12, Mistral 6, 2 of them in common |
| Arbitration | on Claude's side 14 times out of 14 |

- **The two models read almost alike, but do not flag the same defects.** Defects are rare (5 %): one option read differently is enough to make the verdict diverge, hence a low kappa despite 94 % agreement. Claude is the stricter one.
- **The arbitration always sided with Claude.** It did not know which justification came from whom, but it is a Claude: it may have recognised its own way of reasoning. Where the arbiter noted it, the justification retained was the one citing the document's exact lines; Mistral at least once cited a passage that does not exist (`v1-h-0094`). Consequence: the second opinion changed no final verdict; it points to the 14 debatable cases, to check first if a person ever reviews.

| Verifier verdict | Questions | Defects according to the reference |
|---|---|---|
| Delivered | 115 | 2 (2 %) |
| Rejected only for an undeterminable option (rule b case) | 65 | 6 (9 %) |
| Rejected on the key, option disputed | 39 | 4 (10 %) |
| Rejected on another criterion | 1 | 0 |

- **The verifier stops 10 of the 12 defects** (83 % [55; 95]), **but keeps only 54 % of the sound questions** [48; 61] of the sample. The draw over-represents rejections (half of the questions): these rates are not the product's. Per batch: "human" batch 7 defects out of 110, 6 stopped, 57 % of sound questions kept; LLM batch 5 defects, 4 stopped, 51 %.
- **The cost of rule (b) is low.** Of the 65 cases, the blind solver lets 60 through, 1 of them defective (2 %): the same rate as questions delivered today. It stops 4 of the 6 defects, lets 1 through, and the last could not be evaluated. Claude's first pass counted 4 out of 60 (7 %).
- **35 of the 39 questions rejected for a disputed key look sound to the reference.** The verifier is probably too strict on these cases; family bias (Claude judging questions written by a Claude) may also play a part.

### 3.7 How far to trust Claude: Belebele

Claude labelled blind, with the same guide, the 200 Belebele questions whose answer was checked by people (`quiztonic bench belebele-labels`; report `components/2026-12-03_belebele-labels_bench-v1_claude-opus-5.5@high_c85f3220.md`).

- **It finds the correct answer 195 times out of 200** (97.5 % [94; 99]): 98 % on affirmative questions, 96 % on negated ones.
- **It is strict.** On the 148 affirmative questions, it sees no defect in 82 % [75; 87] of cases: the rest it would flag wrongly, mostly for a wrong answer it judges undeterminable. With rule (b): 93 % [88; 96]. It judges the human key false 7 times (5 %).
- **What it says about the reference:** Claude is rarely wrong about the correct answer, and its errors lean mostly towards strictness. The reference therefore more likely counts a few false defects than misses some. Belebele has short passages, public since 2023: it is an indication, not a guarantee for an 80-page document.
- Mistral was not measured on Belebele (about $0.3 more, outside the budget).

## 4. Other findings

- **HAL cover page:** none of the 126 questions delivered on the 12 HAL and DUMAS PDFs cites the first page. No question on `ec-fr-etat-union-2026` cites the press contacts. Detail: `docs/research/benchmark-v1-audit.md`, §5.1.
- **Position of the correct answer:** in the benchmark, the single correct answer is in B in 35 % of cases, instead of 25 %. This is an effect of the fixed seed: assembly shuffles the options with `seed:options:<slot>`, and all documents share seed 12, hence the same slots. In production, the seed is drawn at random for each request. The benchmark's "position" metric therefore does not measure the product; the "longest correct answer" metric (43 %) does.
- **LangSmith:** the account's monthly trace limit (5,371) was exceeded during the `dev` runs. The versioned reports are complete; the LangSmith experiments of these two runs are not.

## 5. Cost

| Measurement | Command | Cost |
|---|---|---|
| `full` reference run | `bench run --tier full` | $1.043 |
| Two `dev` runs | `bench run --tier dev --repeat 2` | $1.017 |
| Planted defects | `replay-verifier --plant …` | $0.096 |
| Answer test | `answer-check` | $0.065 |
| Blind solver | `blind-solve` | $0.035 |
| Evidence recall | `retrieval-check` | $0.013 |
| Key rules | `key-rules` | $0 |
| Belebele (trial of 20 verifications, then 400) | `bench belebele` | $0.168 |
| Claude's labels (two passes, arbitration, Belebele) | Claude Code subagents, outside OpenRouter | $0 |
| Mistral Large second opinion | `bench annotate-llm` | $0.298 |
| **Total** | | **$2.74** |

Approved budget: option A, about $2.2 ($2.5 at most), then about $2.85 with the annotation reference (new approval above $3). Judge calibration (about $2) awaits a new approval. The Claude subagents used about 2.4 million tokens of the owner's Claude Code plan (11 for labelling, 3 for arbitration).
