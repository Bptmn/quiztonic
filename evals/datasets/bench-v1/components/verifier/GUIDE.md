# Verifier annotation guide

| | |
|---|---|
| **Version** | Frozen with benchmark 1.0.0; plan revised in 1.1.0 (§9), then in 1.2.0 (§10): the reference is made by models; translated to English in 1.2.1 |
| **Goal** | A permanent human reference to measure the verifier (N-2) and calibrate the judge (N-3) |
| **Volume** | Since 1.2.0 (§10): Claude with high reasoning effort and Mistral Large, all 220 questions, then an arbitration of disagreements; no human annotation required. Earlier plans: §9 (1.1.0) and §5 (1.0.0) |
| **Tool** | A local HTML page, with no dependency and no network connection |

The human annotator is recorded under the id `baptiste` in [`selection.yaml`](selection.yaml); this guide calls them "the human annotator".

## 1. Why annotate

The verifier decides which questions are delivered. The judge scores those that are. Both are models, and nothing says today how often they are wrong. One human label per question makes it possible to measure:

- **the verifier's recall (TPR)**: the share of defective questions it rejects;
- **its specificity (TNR)**: the share of good questions it lets through;
- **the judge's agreement** with the human, to correct its rates (Rogan-Gladen correction, strategy §6).

A plain "85 % agreement" is not enough: when defects are rare, a verifier that accepts everything reaches that figure. The targets are a TPR of at least 0.80 and a TNR of at least 0.90.

## 2. What the page shows, and what it hides

The page shows the question, its options, the cited passages and the whole document, with a search. It **does not show** the generator's key, the verifier's verdict or the judge's score. The annotation is **blind**: a visible suggestion pulls the annotator towards it (Schroeder et al., 2025; Choi et al., 2024).

The items mix delivered questions and questions the verifier rejected (about half and half), over-representing rejections on the key. About one question in two therefore has a defect: this is intended.

The human annotator's questions come only from the documents listed in [`selection.yaml`](selection.yaml): simple texts, or fields the annotator knows (basic computing, web development, AI for the general public, cybersecurity, economics, entrepreneurship, geopolitics). The list is fixed before the reference run, so that the draw does not depend on the questions. The annotator does not sit the exam: they judge each option against the document, with the search and the cited passages in view.

## 3. The labels

### 3.1 Each option: true, false or undeterminable

**From the document alone, not from your own knowledge.** An option that is correct in reality but absent from the document is not "true".

| Label | Key | When |
|---|---|---|
| **True** | `v` | The document establishes it, in so many words or by a direct inference a student would make without hesitating. |
| **False** | `f` | The document contradicts it, or it is plainly off topic: a student who read the document rules it out without any doubt. |
| **Undeterminable** | `i` | The document does not settle it: topic not covered, plausible but not established, ambiguous wording that makes it true or false depending on the reading. |

(The keys are the French initials the page uses: `v` *vraie*, `f` *fausse*, `i` *indéterminable*.)

Examples, for a course that says "La Bastille est prise le 14 juillet 1789 par les émeutiers parisiens" (the Bastille is taken on 14 July 1789 by Parisian rioters) and says nothing of the number of deaths:

- "The Bastille is taken in July 1789": **true** (direct inference).
- "The Bastille is taken in 1790": **false** (contradicted).
- "The storming of the Bastille leaves about a hundred dead": **undeterminable**, even though it is historically accurate.
- "The Bastille is taken by the Prussian army": **false** (contradicted: it was the Parisian rioters).

### 3.2 The cited passages: yes, partly, no

**Do the cited passages justify the options you marked true?**

| Answer | Key | When |
|---|---|---|
| **Yes** | `o` | The passages are enough to establish each true option. |
| **Partly** | `p` | They establish part of it, or another place in the document is needed. |
| **No** | `n` | They do not mention what makes the option true. |

(Keys: `o` *oui*, `p` *en partie*, `n` *non*.) Clicking a cited passage highlights it in the document.

### 3.3 The comment

One line, optional, when the decision needed some thought: quote the passage that settled it. Also report what falls outside the grid: a question about the HAL cover page or an author's personal data, a malformed question, duplicate options, "all of the above".

## 4. Hard cases

- **One answer expected, two options true**: label each option honestly, both "true". The defect follows on its own.
- **Negations** ("Which one is not…"): label the truth of **the option itself** against the document, not the "right answer". Write "negation" in the comment.
- **Approximate numbers and dates**: "about 50 %" for a document that says 48 % is true; "more than 60 %" is false.
- **Synonyms and rephrasing**: true if the meaning is the same; undeterminable if the rephrasing adds a nuance the document does not carry ("always", "only", "the main").
- **Document in English, question in French** (or the reverse): judge the meaning.
- **Badly extracted formulas**: if the document text is unreadable where it matters, "undeterminable" and the comment "extraction".
- **You hesitate for more than a minute**: "undeterminable", with a comment. The arbitration will deal with it.

## 5. Procedure

1. **Short sessions** of 30 minutes, about 25 questions. Fatigue degrades the labels.
2. **Do not go back** over earlier sessions, except for an obvious error. If your rule changes along the way (it happens; Shankar et al. 2024 call it criteria drift), write the new rule in the comment of the question that gave rise to it: the arbitration will apply it everywhere.
3. **Export** the JSON at the end of each session (the export button): the labels live in the browser until then.
4. **Double annotation.** Claude annotates the same questions on its side, with this guide, without seeing your labels. You then review only the disagreements, about 15 minutes. The final file is the arbitration.
5. **The other documents** (law, medicine, chemistry, mathematics, research papers) are annotated by Claude only. Their labels carry the mention "LLM annotator only": the agreement measured on your questions says how far to trust them.

## 6. Files and commands

| File | Content | Committed |
|---|---|---|
| `selection.yaml` | The documents of each subset and who annotates them, fixed before the run | yes, from 1.0.0 |
| `items-human.jsonl`, `items-llm.jsonl` | The questions drawn for each subset, with key and verdict (for computation, not for the annotator) | yes, in 1.1.0 |
| `labels-<annotator>.json` | Raw labels of each annotator | `labels-claude.json` in 1.1.0, the others in a later version |
| `labels-final.json` | Arbitrated labels, each source marked as such: the reference | in a later version, after the human annotation (in the end made by models, 1.2.0, §10) |
| the HTML page | Contains the text of the documents | no, never |

```bash
uv run quiztonic quality annotate-items --subset human --run evals/results/bench-v1/runs/<run>.json --out evals/datasets/bench-v1/components/verifier/items-human.jsonl
uv run quiztonic quality annotate-items --subset llm --run evals/results/bench-v1/runs/<run>.json --out evals/datasets/bench-v1/components/verifier/items-llm.jsonl
uv run quiztonic quality annotate-page --items evals/datasets/bench-v1/components/verifier/items-human.jsonl --out /tmp/annotation.html
uv run quiztonic quality agreement --items evals/datasets/bench-v1/components/verifier/items-human.jsonl --labels labels-baptiste.json --labels labels-claude.json
```

The draw is reproducible (seed in `selection.yaml`). Each addition of labels is a minor version of the benchmark: new `SHA256SUMS`, digest added to the freeze test, CHANGELOG entry. The documents do not change.

## 7. What comes out of it

- **Human defect**: an option of the key is not "true", or another option is not "false". An undeterminable option is therefore a defect (the verifier's rule b).
- **Verifier**: TPR and TNR with their Wilson interval, per split and per question type.
- **Agreement between annotators**: percentage, Cohen's kappa and Gwet's AC1, on the option labels and on the defect verdict. Kappa collapses when a class is rare; AC1 holds up better, hence both.
- **Judge**: same measures, then correction of its rates in the reports.

## 8. Known limits

- **Sample bias.** The human subset comes from documents simpler than the benchmark average. The agreement between the human annotator and Claude therefore measures Claude's reliability on readable texts; on law, medicine or mathematics it is not measured and may be lower. Verifier measurements are given per subset, never merged without saying so.
- **Family bias.** Claude annotates questions written by another Claude model (the generator). It can share its blind spots and be lenient. The agreement on the human subset measures this in part; a disagreement that always leans the same way (Claude more lenient than the human annotator) is reported in the annotation report.

## 9. Since version 1.1.0: 40 questions for the human annotator, models for the rest

Decision of 2026-12-03: 2 h 15 of annotation asked for too much human time. The plan becomes:

- **The human annotator annotates 40 questions** of the human subset, about 45 minutes. The page shows only those (`quiztonic quality annotate-page --annotator baptiste`). The choice (`focus` in `selection.yaml`, function `focus_items`) takes first the questions the verifier rejected only because one option stayed undeterminable (28), then the other rejections (2), then 10 delivered questions for the base rates, one document after another. The ids stay those of `items-human.jsonl`.
- **The models annotate the 220 questions**, with this guide and the same view as the page: question, options, citations and whole document, never the key or the verdict.
  - Claude, blind, one instance per batch of documents: `labels-claude.json`, frozen in 1.1.0, before any label from the human annotator.
  - A model from another family than the generator (Anthropic) and the verifier (OpenAI), in one call per document: `quiztonic quality annotate-llm`, file `labels-<model>.json`.
- **The human annotator's labels serve as the yardstick.** Each model's agreement with them, on the 40 questions, says how far to trust its labels on the rest. The arbitration covers only the disagreements.

Biases to state in any report drawn from these labels:

- **Targeted sample.** The 40 questions over-represent hard cases. The agreement measured there is probably lower than on questions drawn at random, and their defect rate is not the benchmark's.
- **Anthropic family.** Claude annotates questions written by a Claude model (§8). The model from another family serves as a counterweight; a disagreement that always leans the same way is reported.
- **Annotation per document.** The model from another family sees all the questions of a document at once: one question can steer the reading of another.
- **Inverted questions** ("Which one is not…"). §4 has the truth of the option itself labelled: the right answer of such a question is then "false", and the rule of §7 counts it as a defect. The verifier has no rule for them either (Belebele measurement, `evals/results/bench-v1/components/`). The case must be settled before these questions are counted.

## 10. Since version 1.2.0: a reference made by models

Decision of 2026-12-03: the maintainer will do no annotation by hand, not even 40 questions. A model with high reasoning effort serves as the reference, to see what the product's small models miss. The plan of §9 is replaced:

1. **Claude, the most capable model available, with high reasoning effort**, annotates the 220 questions blind, with this guide: one rationale per question (the lines of the document that settle it), then one label per option and the support of the citations. One instance per batch of documents, which sees only the question, the options, the citations and the document. File `labels-claude-high.json`.
2. **Mistral Large** (another family than the generator, Anthropic, and the verifier, OpenAI) does the same, one call per document (`quiztonic quality annotate-llm`). File `labels-mistral-large.json`.
3. **Arbitration.** When the two annotators do not give the same defect verdict (§7), a Claude pass at maximum reasoning effort rereads the document and the two rationales, presented as A and B in a random order, and decides.
4. **The reference** (`labels-final.json`) follows a rule fixed before reading the labels (`evals.bench.annotate.reference_labels`):
   - same labels on every option: Claude's, **high confidence**;
   - same verdict, one option differs: Claude's, **medium confidence**;
   - different verdicts: the arbitration's, **low confidence**;
   - no Mistral label: Claude's, medium confidence.
   Each label keeps its source, its confidence and its rationale.
5. **Reliability.** Claude annotates blind, with this guide, the 200 Belebele questions whose answer was checked by people (`quiztonic quality belebele-labels`). Its score is published with every report drawn from the reference.

**Result in 1.2.0**: 204 questions at high confidence, 2 medium, 14 low; 12 defects out of 220. The arbitration sided with Claude 14 times out of 14: it is itself a Claude, to keep in mind (details in `evals/results/bench-v1/REFERENCE.md`, §3.6 and §3.7).

To state in any report drawn from this reference:

- **It is a model reference (Claude, arbitrated), not human truth.** No label was checked by a person in 1.2.0.
- **Family bias.** Claude annotates questions written by a Claude model (Haiku). Mistral serves as a counterweight; an error shared by both would get through.
- **Belebele measures short passages**, written by people: Claude's score there is a ceiling, not a guarantee on an 80-page document.
- **Inverted questions**: same problem as in §9.
- **To strengthen later (optional)**: about ten questions checked by a person, taken among the low-confidence ones. The annotation page stays available (`--annotator baptiste`), without being required.
