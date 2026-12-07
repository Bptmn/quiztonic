# Verifier evidence: top-k or whole document? (2026-12-02)

> **Status as of 2026-12-04:** superseded — the escalation to the whole document recommended here was not adopted: rule (b) handles undeterminable options ([C-26](../../docs/decisions.md), [`bench-v1/RULE_B.md`](bench-v1/RULE_B.md)). The measurements on top-3 evidence remain a landmark; they cover the `mini`, `fiction` and `long` suites, since retired.

The verifier receives the question, its cited passages and, as evidence, the k best passages of the whole document for each "stem + option" query, deduplicated ([retrieval.md](../../docs/retrieval.md), `EVIDENCE_K = 3`). No eval had measured this retrieval, and the risk named by the retrieval design (evidence missed on names, dates or numbers) had not been quantified.

Three questions:

1. From what size should the verifier get the whole document rather than top-k evidence?
2. Which k to keep beyond that?
3. Is hybrid retrieval (BM25 + dense, RRF fusion) worth its code?

Configuration measured `4627ea8a`: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-oss-120b` (default effort), embeddings `openai/text-embedding-3-small`.

## Summary

- **Top-3 evidence is smaller than expected.** It averages 4.8 passages and 5,200 characters per question, not 12 passages and 13,000 characters: the queries of the 4 options mostly bring back the same passages. Even on a `mini` document of about 10,000 characters, the verifier sees only about 40 % of it (1,976 input tokens at top-3, 3,498 with the whole document).
- **Retrieval misses a notable share of useful evidence.** When the verifier sees the whole document, 16 % of its option verdicts rely on a passage the question does not cite. Dense top-3 contains only 65 % of them (63 % for distractors), dense top-8 83 %, hybrid top-8 89 %.
- **Adding passages does not change the verdicts; showing the whole document does.** On 175 candidates from long documents, the options judged "not determinable" number 82 at top-3, 80 at top-8 and 42 with the whole document. With excerpts, the verifier cannot tell "the document does not say it" from "retrieval did not find it". With the whole document, it can conclude that a distractor is false because the document says something else.
- **The whole document does not loosen the key.** It detects the defects planted on the key (30 out of 30) and true distractors (30 out of 30, against 29 out of 30 at top-3). On 7 cases checked by hand where it settles an option that top-3 judged undeterminable, it is right in 6 clear cases.
- **What the whole document costs:**
  - a verification call goes from $0.00062 to $0.0025 on a 100,000-character document;
  - the verifier no longer spots a citation moved to the neighbouring passage (0 out of 29, against 7 out of 30 at top-3). The deterministic precheck `citation_not_found` covers most of this case in production;
  - on long documents, 2.6 % of calls stay stuck until the timeout, against 0.2 % with excerpts.
- **The best compromise is escalation.** Verify with top-3, then reverify with the whole document only the questions where an option remains "not determinable". Simulated on the same replays, this strategy reverifies 25 % of the questions of long documents. It gets the same acceptance as the whole document everywhere (75.7 % against 75.1 %), for half the cost per verification ($0.00125 against $0.0025). It is the Self-Route pattern from the literature (Li et al., 2024).
- **What others do.** No open-source MCQ project chooses between whole document and excerpts by size: they all read bounded windows. None requires the document to prove that a distractor is false either. QuizTonic is the strictest on this point.
- **Recommendation:**
  - escalation for all documents, which makes the size threshold unnecessary (about +11 % cost per delivered question around 40 pages, against +65 % for the whole document everywhere);
  - no larger k and no hybrid retrieval for the verifier.
  - The decision that falls to the maintainer: escalation, size threshold (20,000 characters, top-3 beyond) or whole document everywhere. The session on the "undeterminable = rejection" rule may make escalation unnecessary.

## Protocol

### `long` suite

Three public-domain documents, cut and cleaned as described in `evals/datasets/long/manifest.yaml`:

| Document | Language, format | Passages | Characters | Pages (2,500 char./p.) |
|---|---|---|---|---|
| `maspero-egyptologie`: Maspero, *L'égyptologie* (1915), the essay without the bibliography | fr, text | 63 | 56,979 | 23 |
| `thiers-revolution`: Thiers, *Histoire de la Révolution française*, vol. 1, chap. II | fr, PDF (21 real pages) | 97 | 90,263 | 36 |
| `ball-great-astronomers`: Ball, *Great Astronomers* (1895), from the introduction to Galileo | en, Markdown (5 sections) | 152 | 127,675 | 51 |

The choice favours the hard case of the retrieval design: names and dates that recur in neighbouring contexts (Egyptologists and their works, deputies of 1789, one astronomer per chapter). OpenStax was ruled out: its repositories are now under CC BY-NC-SA.

### Measurements

1. **Questions**: 2 judge-free runs of the suite (`quiztonic eval --suite long --no-judge --no-langsmith`), reports `evals/results/long/2026-12-02_4627ea8a_nojudge_r1`, `_r2` and the summary `_x2`. This yields 110 accepted questions and 65 candidates rejected by the verifier, that is 175 replayable items.
2. **Offline recall** (`quiztonic retrieval-check`, embeddings only): for each question, check whether the union of the top k passages of the 4 queries contains its cited passages. The method is dense (the product), BM25 Okapi (k1 = 1.5, b = 0.75) or the RRF fusion of both (constant 60, that of the hybrid example in the LangChain docs). Windows of 12 to 100 passages cut around the cited passages, which simulate shorter documents, are measured too. Report: `evals/benchmark/2026-12-02_retrieval_long_5c400405.md`.
3. **Oracle**: the same tool reads the passages that the verifier in whole-document mode cites as evidence for each option (`evidence_passage_ids`). It measures the share of these passages, excluding cited passages, that top-k retrieval would have sent.
4. **Verdicts**: `quiztonic replay-verifier` on the 175 items, at top-3 (the product), at top-8 (`--evidence-k 8`) and with the whole document (`--full-document`, same prompt, all passages in order). The timeout per call is raised to 180 s so as to lose no verdict, and the latency of each call is recorded. The reference (the runs' verdicts) was produced by the same verifier at top-3: the top-3 replay against the reference therefore gives the noise floor.
5. **Planted defects**: `--plant wrong_key --plant true_distractor --plant wrong_passage --per-kind 30`, at top-3 and with the whole document.
6. **Small documents**: top-3 and whole-document replay of the `r1` runs of `mini` (49 items) and `fiction` (34 items) of the same configuration.
7. **Escalation**: simulated without any extra call by combining, item by item, the top-3 and whole-document replays (section 7).
8. **Survey**: papers, documentation of grounding-check tools, and code of 9 GitHub MCQ projects read through `gh api`, without cloning or running.

## Results

### 1. Recall of cited passages

Accepted questions (110), union of the 4 queries:

| Method | k | Citations found | Questions fully covered | Passages sent | Characters sent |
|---|---|---|---|---|---|
| dense (product) | 3 | 88.4 % | 84.5 % | 4.8 | 5,213 |
| dense | 5 | 93.7 % | 90.9 % | 7.7 | 8,410 |
| dense | 8 | 96.8 % | 95.5 % | 12.1 | 13,128 |
| BM25 | 3 | 93.1 % | 90.0 % | 5.2 | 5,565 |
| BM25 | 5 | 96.8 % | 95.5 % | 8.3 | 8,941 |
| BM25 | 8 | 99.5 % | 99.1 % | 13.1 | 14,132 |
| hybrid RRF | 3 | 94.2 % | 91.8 % | 5.1 | 5,513 |
| hybrid RRF | 5 | 97.4 % | 95.5 % | 7.9 | 8,594 |
| hybrid RRF | 8 | 99.5 % | 99.1 % | 12.2 | 13,323 |

Per document, at top-3 (dense / BM25 / hybrid):
- Maspero: 85.7 / 94.6 / 96.4 %;
- Thiers: 89.4 / 97.0 / 95.5 %;
- Ball: 89.6 / 88.1 / 91.0 %.

BM25 adds a lot on the two French texts, saturated with proper names and years, and nothing on the English text. Hybrid is the only one that loses nowhere.

The 65 rejected candidates have the same dense recall as the accepted ones (89.5 % at top-3). The cited passages are given to the verifier separately anyway: it is not their absence from the evidence that causes rejection.

Windows (simulated shorter documents), dense top-3:

| Window | 12 passages | 25 | 50 | 100 | whole documents (63 to 152) |
|---|---|---|---|---|---|
| Citations found | 95.4 % | 93.0 % | 89.4 % | 89.6 % (37 questions) | 88.4 % |
| Characters in the window | 11,776 | 24,439 | 48,588 | 85,585 | 99,087 |

Recall drops fast up to 50 passages, then levels off. Even on a window the size of `mini`, dense top-3 misses 4.6 % of citations.

### 2. The evidence the verifier uses

In whole-document mode, the verifier returns 676 option verdicts. In 111 of them (16 %), it cites at least one passage the question does not cite (117 passages in all), mostly to refute a distractor (85 "incorrect" verdicts).

| Method | k = 3 | k = 5 | k = 8 |
|---|---|---|---|
| dense (product) | 65.0 % | 73.5 % | 82.9 % |
| BM25 | 72.6 % | 82.9 % | 88.9 % |
| hybrid RRF | 70.1 % | 79.5 % | 88.9 % |

This table gives the share of these 117 passages present in the top k. For "incorrect" verdicts alone, dense top-3 has 62.6 % of them.

It is a lower bound: a neighbouring passage can carry the same fact, since passages overlap by 150 characters.

### 3. Verdicts on long documents

175 items, same candidates in all three modes:

| | top-3 (product) | top-8 | whole document |
|---|---|---|---|
| Agreement with the reference (original top-3) | 82.3 % | 80.5 % | 79.3 % |
| Accepted / judged | 109 / 175 | 115 / 174 | 127 / 169 |
| "Not determinable" options | 82 | 80 | 42 |
| Reference `key_exact` rejections accepted | 12 / 50 | 14 / 50 | 22 / 46 |
| Input / output tokens per call | 2,702 / 1,113 | 4,633 / 1,230 | 27,138 / 1,154 |
| Cost per verification | $0.00062 | $0.00090 | $0.0025 |
| p50 / p95 latency | 5.2 s / 8.4 s | 4.9 s / 7.0 s | 5.3 s / 11.1 s |
| Calls stuck until the timeout (180 s) | 0 | 1 | 6 |

On the same items, the whole document changes the top-3 verdict on 33 candidates out of 169 (19.5 %), barely more than the noise of top-3 against itself (17.7 %). But the change has a direction: 26 rejections become acceptances, against 7 acceptances that become rejections. Top-8 does almost nothing more than top-3.

Direction of these changes, checked by hand:
- **Top-3 rejection → whole-document acceptance.** Of the 7 cases where the whole document settles an undeterminable option by citing a passage that top-3 did not send, the verdict is right in 6 clear cases. They include distractors that attribute to someone what someone else did: a work by Lefébure credited to Maspero, works by Pierret credited to Champollion or Mariette. They also include a shifted date: the Augsburg quadrant, built after 1572 according to another passage of the chapter on Tycho. This is the risk named by the retrieval design, and top-3 answers "undeterminable", which costs a regeneration.
- **Top-3 acceptance → whole-document rejection.** The 7 cases are difficulty or distractor verdicts, or distractors absent from the document (the penalties imposed on Galileo), which vary from one replay to the next. None reveals a key error that top-3 would have let through.

### 4. Planted defects

| Planted defect (30 per type) | top-3: detected (expected reason) | whole document: detected (expected reason) |
|---|---|---|
| `wrong_key` | 30 (30) | 30 (30) |
| `true_distractor` | 29 (29) | 30 (30) |
| `wrong_passage` | 7 (1) | 0 (0), out of 29 judged |

The whole document loosens nothing on the key.

On the other hand, it no longer sees that a citation points to the neighbour of the right passage: the right passage is in the document, and the verifier judges faithfulness on the whole. The top-3 rate was already a lower bound (7 out of 30; 12 out of 50 on `mini`, `BENCHMARK.md`). In production, the cited excerpt must appear verbatim in its passage (`citation_not_found`), which covers this planted defect; the residual case, an excerpt present but insufficient, is not measured.

### 5. Small documents

| | `mini` top-3 | `mini` whole document | `fiction` top-3 | `fiction` whole document |
|---|---|---|---|---|
| Input tokens per call | 1,976 | 3,498 | 2,019 | 2,314 |
| Cost per verification | $0.00060 | $0.00073 | $0.00059 | $0.00062 |
| Agreement with the reference | 83.3 % | 87.5 % | 75.8 % | 87.9 % |
| "Not determinable" options | 12 | 3 | 12 | 9 |
| Accepted (on the items judged in both modes) | 36 / 47 | 39 / 47 | 21 / 32 | 19 / 32 |

Under 10,000 characters, the whole document costs 5 to 21 % more per verification. It brings the undeterminable options down from 24 to 12, without degrading agreement. The samples are small: the acceptance gaps are within the noise.

### 6. Cost as a function of size

Measured cost of a verification with the whole document: $0.00062 (`fiction`, about 4,500 characters), $0.00073 (`mini`, about 10,000) and $0.0025 (`long`, about 101,000). These three points line up on the following line (D in passage characters, plus about 1,500 characters of cited passages):

> cost ≈ $0.00049 + $1.97 × 10⁻⁸ × (D + 1,500)

This corresponds to about $0.078 per million input tokens at the providers OpenRouter picked, above the floor price of $0.03. The prompt cache does not help here: most providers of `gpt-oss-120b` bill cached reads at the normal price.

Top-3 costs about $0.00061 whatever the size. With generation ($0.00138 per attempt on `long`) and the attempts avoided, this gives the cost per delivered question of the whole document relative to top-3:

| Passage size | Cost of one verification | Attempts per question (assumed ratio) | Cost per delivered question |
|---|---|---|---|
| 10,000 char. (4 p.) | $0.00072 | × 0.95 | ≈ 1.00 × |
| 20,000 char. (8 p.) | $0.00091 | × 0.92 | ≈ 1.06 × |
| 50,000 char. (20 p.) | $0.00151 | × 0.88 | ≈ 1.27 × |
| 100,000 char. (40 p.) | $0.00249 | × 0.85 (measured) | ≈ 1.65 × |
| 250,000 char. (F-4 cap) | $0.00545 | × 0.85 | ≈ 2.9 × |

The attempts ratio is measured only on `long`: it goes from 64 % to 75 % acceptance per verification on the same candidates. The other rows interpolate it towards 1 as top-3 sees a larger share of the document. It is an estimate to be confirmed by a full run.

On the `long` suite, the cost per delivered question is currently $0.0035. At 40 pages, the whole document would cost about $0.0023 more per question, that is about $0.02 per 10-question quiz.

### 7. Escalation to the whole document (simulation)

Strategy: verify with top-3. If the verifier judges at least one option `not_determinable`, reverify the question once with the whole document, and keep that second verdict.

Simulation without any extra call, on the top-3 and whole-document replays already done, for each item judged in both modes. The verdict is the whole document's if the top-3 outcome has an undeterminable option, otherwise top-3's. The cost is the top-3 cost plus the escalated share times the whole-document cost.

| Suite | Items | Escalated | Accepted: top-3 / whole document / escalation | Cost per verification: top-3 / whole document / escalation |
|---|---|---|---|---|
| `long` | 169 | 43 (25 %) | 63.9 % / 75.1 % / 75.7 % | $0.00062 / $0.0025 / $0.00125 |
| `mini` | 47 | 7 (15 %) | 76.6 % / 83.0 % / 87.2 % | $0.00060 / $0.00073 / $0.00071 |
| `fiction` | 32 | 6 (19 %) | 65.6 % / 59.4 % / 75.0 % | $0.00059 / $0.00062 / $0.00071 |

On long documents, escalation gives the whole document's verdicts: same acceptance, and the same verdict on 156 items out of 169. It costs half as much.

It cannot let through a key error that top-3 catches. A planted `wrong_key` or `true_distractor` defect is rejected by disagreement on an option, not by an undeterminable option: it is therefore not escalated. And the whole-document verifier catches these defects 100 % of the time anyway.

The loss of faithfulness control of the whole document (section 4) only affects escalated questions.

Caveat: reverifying a rejected question gives it a second chance. Part of the gain may therefore come from verifier noise alone. On `mini` and `fiction`, escalation accepts more than the whole document itself, a sign of this effect; on `long`, the two coincide.

Cost per delivered question relative to top-3, with the model of section 6. Escalation reverifies 17 to 25 % of questions depending on size; the attempts ratio is measured on `long` and interpolated elsewhere.

| Passage size | Whole document everywhere | Escalation |
|---|---|---|
| 10,000 char. (4 p.) | ≈ 1.00 × | ≈ 1.01 × |
| 20,000 char. (8 p.) | ≈ 1.06 × | ≈ 1.00 × |
| 50,000 char. (20 p.) | ≈ 1.28 × | ≈ 1.05 × |
| 100,000 char. (40 p.) | ≈ 1.65 × | ≈ 1.11 × |
| 250,000 char. (F-4 cap) | ≈ 2.9 × | ≈ 1.4 × |

Latency: one more verification call (about 5 s at the median) for 15 to 25 % of attempts, but fewer regenerations, which each cost a generation and a verification.

## State of the art (survey of 2026-12-02)

### Whole document or excerpts

- **Anthropic** advises putting the whole document in the prompt under 200,000 tokens, with the prompt cache to reduce the cost ([Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval)). The cache does not apply here: most providers of `gpt-oss-120b` bill cached reads at the normal price (section 6).
- **Li et al., EMNLP 2024** ([Retrieval Augmented Generation or Long-Context LLMs?](https://aclanthology.org/2024.emnlp-industry.66)): long context does better than retrieval when resourced enough, retrieval costs much less. Their **Self-Route** first answers with the excerpts, and moves to the whole document only if the model declares itself unable to answer. Quality comparable to long context for 39 to 65 % less cost. The escalation of section 7 transposes this pattern, with the undeterminable option as signal.
- **LaRA, ICML 2025** ([No Silver Bullet for LC or RAG Routing](https://proceedings.mlr.press/v267/li25dv.html)): no method wins everywhere. Long context wins at 32,000 tokens, retrieval at 128,000; routing by case is needed.
- **Verification over long context** ([Context Shapes LLMs' Retrieval-Augmented Fact-Checking, 2026](https://arxiv.org/html/2602.14044v2)): accuracy drops as context grows, and evidence placed in the middle of the prompt is used less well. An argument for giving the whole document only to the questions that need it.
- **Industrial grounding-check tools**: the checked source is capped at 55,000 characters at Azure ([groundedness detection](https://learn.microsoft.com/en-gb/azure/ai-services/content-safety/concepts/groundedness)) and at 100,000 at AWS ([contextual grounding check](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html)). DeepMind's FACTS Grounding benchmark judges with the whole document, up to 32,000 tokens ([Jacovi et al., 2025](https://arxiv.org/abs/2501.03200)).

### "Not enough information"

- **In fact-checking**, three verdicts are always distinguished: supported, refuted, not enough information ([FEVER](https://ar5iv.arxiv.org/html/1803.05355)). The third is not a "false".
- **Open-source MCQ projects, code read on 2026-12-02**:
  - [medquiz-studio](https://github.com/Sarthak261-rgb/medquiz-studio) (MIT) has the same three verdicts as QuizTonic (`supported`, `contradicted`, `not_in_passage`). The correct answer must be supported; the question fails only if a distractor is supported too ([`judge.py`](https://github.com/Sarthak261-rgb/medquiz-studio/blob/main/src/medquiz/checks/judge.py#L129-L158)). A distractor "not in the passage" is accepted.
  - [EthioLearn](https://github.com/Solomonaz/EthioLearn) (MIT) tells its verifier that the absence of a fact from the excerpts is weak evidence, and cross-checks "absent from the source" against the full text ([`quality-pipeline.ts`](https://github.com/Solomonaz/EthioLearn/blob/main/src/lib/quality-pipeline.ts#L496)). A blind solver, from another model family, counts the defensible options: if there is not exactly one, the question is rejected.
  - [aula](https://github.com/luumlabs/aula) (AGPL, ideas only) keeps an undecidable question by flagging it to the learner, or repairs it.
  - Skill-Anything, knight-mcq, autoquizzer, BenchMarker, MDCB_Study and Ed4All do not check distractors against the source.
- **No project requires the evidence to show that a distractor is false.** Only a scientific abstention benchmark, ArcticQA ([Wilcox et al., 2026](https://arxiv.org/pdf/2610.09446)), requires a source to contradict each distractor, because the absence of a correct answer must be unambiguous there.
- **No project chooses between whole document and excerpts by size**: they all read bounded windows, from 220 words (medquiz) to 12,000 characters (aula). The size threshold of this study would be a first: only the measurements above support it.

## Recommendation

1. **Escalation, for all documents.** Verify with the current top-3; if an option remains `not_determinable`, reverify the question once with the whole document, and keep that second verdict.
   - On long documents, it gives the whole document's acceptance (75.7 % against 75.1 %) for half its cost per verification. It comes to about +11 % per delivered question around 40 pages, against +65 % for the whole document everywhere.
   - On short documents, it costs as much as the whole document ($0.00071 against $0.00073 on `mini`). The size threshold therefore becomes unnecessary: a single mechanism, measured on all three suites.
   - It is the recognized pattern (Self-Route) and the one EthioLearn applies to "absent from the source".
2. **Keep dense top-3 (`EVIDENCE_K = 3`).** Top-8 costs 45 % more per verification without changing the verdicts: 80 undeterminable options instead of 82, and acceptance within the noise. More passages do not give the closed view that makes the difference.
3. **Hybrid retrieval: no for the verifier.** It finds citations better (94.2 % against 88.4 % at top-3, up to +10 points on the French texts) and the oracle's evidence (70 % against 65 %). But dense top-8 does better on the oracle (83 %) and did not move the verdicts. The prototype stays in `evals/retrieval.py` in case another use of retrieval needs it one day.
4. **Accompany the move to the whole document with two adjustments of the verification prompt**, to be measured with the change (they change the prompt version):
   - name the block "whole document" instead of "evidence retrieved per option";
   - recall that faithfulness (a) is judged on the cited-passages block alone, even if the document supports the option elsewhere. It is the countermeasure to the lost detection of `wrong_passage`.
5. **To validate before changing the default**: a run of `mini`, `fiction` and `long` with escalation in place. It will measure end to end the cost per delivered question, the first-pass rejection and the share due to the second chance, rather than by simulation.

### Link with the "undeterminable = rejection" rule

Escalation and relaxing this rule answer the same problem: rejections for an undeterminable distractor.
- Escalation keeps the rule strict and makes it fair, by giving the verifier the closed view it needs. It costs about +11 % per question on long documents.
- Relaxing (medquiz-style: a distractor blocks only if it is supported) costs nothing. It needs another safety net against true distractors, for example a blind solve.

A dedicated session measures the relaxation. If it recommends it, escalation loses most of its interest: decide both together.

### Decision expected from the maintainer

- **(a) Escalation for all documents** (recommended): about +11 % per delivered question around 40 pages, nothing on short documents; half as many undeterminable rejections.
- **(b) 20,000-character threshold, top-3 beyond**: the previous recommendation. Cost unchanged, but long documents keep 25 % undeterminable rejections.
- **(c) Whole document everywhere** up to the 250,000-character cap: the literal application of F-13(b). About +65 % per question around 40 pages and ×2.9 at the cap, with no measured gain over (a). A few stuck calls on large documents (2.6 %) and faithfulness less well controlled without the prompt adjustment.

In every case, the delivered questions are not better on the key (planted defects detected 100 % at top-3 as with the whole document). What changes are the false rejections and hence the regenerations, the latency and the coverage.

## Out-of-scope finding: the "undeterminable = rejection" rule

A `not_determinable` option gets the question rejected ([verification.md](../../docs/verification.md)). In the runs of configuration `4627ea8a`, it is the first rejection reason:
- 25.7 % of attempts on `long` (49 out of 191);
- 15.0 % on `mini`;
- 18.5 % on `fiction`.

The undeterminable option is a distractor in 159 cases out of 160. The whole document removes about half of them. The rest come from distractors the document says nothing at all about: the current rule rejects them, whereas a distractor need not be refuted word for word. It is a separate cost lever (the semantics of F-13b for distractors), measured in a dedicated session.

## Limits

- Two generation runs, 175 items and a single replay per mode: agreement gaps of a few points are within the noise, only clear trends count (undeterminable options, direction of the flips, planted defects).
- The replay does not measure the effect on a real quiz (regenerations, replacements, coverage): hence step 5 of the recommendation.
- Escalation is simulated by combining two replays, not executed: it captures neither the effect of a second call on the same verifier nor the real latency.
- The `evidence_passage_ids` are declared by the verifier, unchecked.
- A single family of documents: old historical and scientific prose. No modern Markdown course with many sections, no real PDF with a complex layout.
- Timeout raised to 180 s for the replays. The 7 stuck calls of whole-document mode would have been stuck at 60 s too.

## Proposed changes (text, not applied)

Texts for option (a), escalation. For option (b), replace escalation with "the whole document when its passages are at most 20,000 characters".

These proposals were written against the French `DESIGN.md` and `PRD.md` of the time; the sections they target now live on the pages named in each heading.

### Retrieval ([retrieval.md](../../docs/retrieval.md)), "Evidence" row

> | Evidence for the verification of each option | stem + option | whole document | 3 per option, deduplicated; **if an option remains undeterminable, reverification with the whole document (verification)** |

Replace the paragraph under the table with:

> Dense retrieval only. Measured on 2026-12-02 (`evals/results/RETRIEVAL.md`): dense top-3 contains only 65 % of the passages, excluding citations, that a verifier seeing the whole document uses; top-8 (83 %) does not change the verdicts. What reduces undeterminable options is the view of the whole document. Hence escalation (Self-Route pattern), reserved for the questions where top-3 is not enough. Hybrid retrieval (BM25 + dense, RRF) finds citations better, especially in French, but not enough to change the verdicts: it is not adopted for the verifier.

### Verification ([verification.md](../../docs/verification.md)), first sentence of the verifier input

> Input: the question, the cited passages and the evidence per option (retrieval). If the verifier judges an option `not_determinable`, the question is reverified once with all the passages of the document in place of the evidence, and only that second verdict is kept (a single extra call, counted in the cost of the attempt). Faithfulness (a) is judged on the cited passages only, even when the whole document is provided.

### Costs ([models-and-costs.md](../../docs/models-and-costs.md))

Add a line under the table:

> Escalation to the whole document: 15 to 25 % of verifications are redone with the whole document. The cost per verification goes from about $0.0006 to $0.0007 on a 10,000-character document and to $0.00125 on a 100,000-character document. With the regenerations avoided, this makes about +11 % per delivered question at 40 pages (`evals/results/RETRIEVAL.md`).

### Design decisions ([decisions.md](../../docs/decisions.md)), new decision

The number below is the one proposed at the time; C-22 was later given to format detection.

> | C-22 | Top-3 verification, reverified on the whole document when an option remains undeterminable (escalation) | Top-3 only; top-8; hybrid retrieval; size threshold; whole document everywhere | Measured (RETRIEVAL.md): the view of the whole document halves the undeterminable options, which neither top-8 nor hybrid does; escalation gets the whole document's acceptance for half its cost per verification (+11 % per question at 40 pages, against +65 %) |

### Verification ([verification.md](../../docs/verification.md)), aggregation

Add before the "Exact key" rule:

> A `not_determinable` option first triggers escalation (verification). The question fails on `key_exact` for undeterminability only if an option remains `not_determinable` with the whole document.

### Measurement tooling ([quality-bench.md](../../docs/quality-bench.md)), added by this study (independent of the decision)

Add to the list of commands:

> - `quiztonic replay-verifier … --full-document` gives the verifier all the passages of the document instead of the retrieved evidence (same prompt); `--evidence-k N` changes the number of passages per option (3 by default, like the product). The report records the evidence mode, the input and output tokens per call, the latency of each call (p50 and p95, failed calls included) and the timeout; each outcome keeps the passages sent in top-k mode and, per option, the verdict and the passages the verifier cites. Files carry `_full` or `_top<N>` outside the default mode, and the suite name when it is not `mini`.
> - `quiztonic retrieval-check --from <report.json> [--oracle <replay --full-document>] [--k N]` measures, with embeddings only, the share of cited passages that the top k passages of the "stem + option" queries contain, for dense retrieval, BM25 and their RRF fusion, on the real documents and on windows of 12 to 100 passages. With `--oracle`, it also measures the share of the passages cited by a verifier that saw the whole document, excluding citations, that retrieval would have sent. It writes `evals/benchmark/<date>_retrieval_<suite>_<fingerprint>.json` and `.md`.
> - **`long` suite**: three public-domain texts of 23 to 51 pages (63 to 152 passages), FR and EN, text, PDF and Markdown, to measure retrieval; the `mini` and `fiction` suites fit almost entirely in the evidence.

### Product ([product.md](../../docs/product.md)), F-13 (b)

Add to the acceptance criterion:

> The verifier reads the cited passages and the passages closest to each option. When they do not let it settle an option, it rereads the question with the whole document.

### Decisions ([decisions.md](../../docs/decisions.md)), D3

Complete the "Consequences" column:

> When the retrieved passages are not enough, verification rereads the whole document, because top-k retrieval cannot conclude that a fact is absent from the document (`evals/results/RETRIEVAL.md`).

## Reproduce

```bash
uv run --env-file .env quiztonic eval --suite long --no-judge --no-langsmith --out evals/results/long
uv run --env-file .env quiztonic retrieval-check --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --oracle evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405.json
QUIZTONIC_GENERATION__LLM_TIMEOUT_S=180 uv run --env-file .env quiztonic replay-verifier --suite long --model openai/gpt-oss-120b --budget-usd 0.55 --from evals/results/long/2026-12-02_4627ea8a_nojudge_r1.json --from evals/results/long/2026-12-02_4627ea8a_nojudge_r2.json --full-document
```

The other replays change `--full-document` to `--evidence-k 8`, or add `--plant … --per-kind 30`.

Escalation simulation (section 7), from two replay reports of the same suite:

```python
import json

def outcomes(path):
    return {o["item_index"]: o for o in json.load(open(path))["outcomes"]}

top3 = outcomes("evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_5c400405.json")
full = outcomes("evals/benchmark/2026-12-02_replay_long_openai-gpt-oss-120b_full_5c400405.json")
both = [i for i in top3 if i in full and None not in (top3[i]["accepted"], full[i]["accepted"])]
undecided = {i for i in both if any(v["status"] == "not_determinable" for v in top3[i]["option_verdicts"])}
accepted = sum(full[i]["accepted"] if i in undecided else top3[i]["accepted"] for i in both)
print(len(both), len(undecided), accepted / len(both))
```

Reports in `evals/benchmark/`:
- `2026-12-02_replay_long_openai-gpt-oss-120b{,_top8,_full}_5c400405`;
- `…_plant-…_s0_n30_5c400405` and `…_full_plant-…_s0_n30_5c400405`;
- `2026-12-02_replay{,_fiction}_openai-gpt-oss-120b{,_full}_6e81b206`;
- `2026-12-02_retrieval_long_5c400405`.

## Spend

| Step | Spend |
|---|---|
| `long` generation, 2 judge-free runs | $0.381 |
| `long` replays: top-3, top-8, whole document | $0.110 + $0.158 + $0.426 = $0.694 |
| `long` planted defects: top-3, whole document | $0.058 + $0.222 = $0.280 |
| `mini` and `fiction` replays, two modes | $0.105 |
| `mini` replays overwritten by the `fiction` ones, then redone (file name fixed) | $0.063 |
| Calibration of whole-document mode (12 items, not versioned) | $0.019 |
| Embeddings (`retrieval-check`, 4 passes) | $0.009 |
| **Total** | **$1.55** |
