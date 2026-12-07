# Version history of benchmark v1

Each version has an entry here, and the digest of its `SHA256SUMS` in `tests/unit/test_bench_freeze.py`. Versioning rules: `README.md`, §9.

## 1.2.1 (2026-12-07)

Documentation only (patch): nothing a run measures changed. The core does not change; runs of 1.0.0, 1.1.0 and 1.2.0 stay comparable.

- **`README.md`, `CHANGELOG.md`, `LICENSE.md` and `components/verifier/GUIDE.md` translated to English**, with no person named as a decision maker ("the maintainer"). The annotator id `baptiste` in `components/verifier/selection.yaml` is unchanged.
- **`README.md`**: commands under their current names (`quiztonic quality …`, `make quality-fetch`, `make quality-verify`, `make reading-bench-check`); links to the English documentation pages.
- **`manifest.yaml`**: `version` only. Documents, splits, options, tiers, gates and every file a run reads are unchanged.

## 1.2.0 (2026-12-03)

Additions, without touching the documents, tiers or gates: the core does not change, runs of 1.0.0 and 1.1.0 stay comparable.

- **Verifier annotation reference, made by models, with no human check** (decision of 2026-12-03: no annotation by hand, not even 40 questions). Guide, §10.
  - `components/verifier/labels-claude-high.json`: Claude (Opus 5.5, high reasoning effort), blind, all 220 questions, one rationale per question.
  - `components/verifier/labels-mistral-large.json`: `mistralai/mistral-large-2512`, second opinion from another family, one call per document ($0.30).
  - `components/verifier/labels-arbitration.json`: the 14 questions where the defect verdicts differ, settled by Claude at maximum reasoning effort, with the two rationales presented as A and B in a random order. Each label says which side it leans to (`sided_with`): Claude 14 times out of 14.
  - `components/verifier/labels-final.json`: the reference, by the rule fixed before reading the labels (`evals.bench.annotate.reference_labels`); each label keeps its source and confidence. 204 questions at high confidence, 2 medium, 14 low; 12 defects.
- **Annotation guide**: §10 (plan, reference rule, biases to state); the annotation prompt asks for a rationale before the labels.
- **Reliability of the primary annotator**: `quiztonic bench belebele-labels` compares its labels of the 200 Belebele questions with the answer checked by people. Claude: 97.5 % correct (report in `evals/results/bench-v1/components/`).
- `labels-claude.json` (1.1.0) stays, to measure Claude's stability from one pass to the next.
- **`LICENSE.md`**: licence of the verifier component's questions and labels, which quote the documents (omitted in 1.1.0).

## 1.1.0 (2026-12-03)

Additions, without touching the documents, tiers or gates: the core does not change, runs of 1.0.0 stay comparable.

- **Verifier candidate questions**: `components/verifier/items-human.jsonl` and `items-llm.jsonl`, 110 questions each, drawn from the reference run `2026-12-03_full_4627ea8a_nojudge` according to `selection.yaml`. Each question keeps its key, the verifier's verdict and, for a rejection on the key, the options it left undeterminable or disputed (for computation, never shown to annotators).
- **Annotation plan revised** (decision of 2026-12-03):
  - The maintainer annotates 40 of the 110 questions of the human subset, about 45 minutes (`focus` in `selection.yaml`): 28 rejections where only an undeterminable option caused the rejection, 2 other rejections, 10 delivered questions for the base rates; 15 documents, 25 in French.
  - The models annotate the 220 questions: Claude blind (`labels-claude.json`) and a model from another family. The maintainer's labels will say how far to trust them.
  - Guide updated (§9).
- **`belebele` component**: `components/belebele/items.jsonl`, 100 public reading questions corrected by humans, each in French and in English (200 lines), one per passage, drawn with seed 0 from `facebook/belebele` (revision `c8e56b6f`, CC BY-SA 4.0). It measures the verifier's false rejections on correct keys, and its detection of a deliberately planted wrong key (`quiztonic bench belebele`).

## 1.0.0 (2026-12-03)

First frozen version.

- **33 documents, 364 questions requested**: 16 in `dev` (182 questions), 17 in `test` (182 questions); 25 in French, 8 in English; 2 to 86 pages.
- **Taken from the existing suites, in `dev`** (seen while tuning the prompts): the 4 documents of `mini`, the 2 of `fiction`, the 3 of `long`, copied identically.
- **Taken from the corpus**: `hal-fr-magnetostatique`, `mdn-fr-redirections`, `zenodo-en-metadata-guide` in `dev`; `dumas-fr-lambert-memoire`, `hal-fr-taln-amr`, `datagouv-fr-si-vaccin`, `datagouv-fr-programme-maternelle`, `zenodo-en-model-cards`, `acl-en-bert`, `nist-en-sp1270` in `test`.
- **Added** (HAL and DUMAS, deposited mostly in 2025-2026): `hal-fr-pensee-economique`, `halshs-fr-sociologie-recherche` in `dev`; `hal-fr-droit-notarial`, `dumas-fr-grossesse-troubles`, `hal-fr-cinetique-chimique`, `hal-fr-financement-organisations`, `halshs-fr-belle-epoque`, `hal-fr-graphes-connaissances`, `hal-fr-optimisation` in `test`.
- **Added for human annotation** (readable documents, fields known to the annotator, published in 2026): `anssi-fr-cybersecurite-startups` (ANSSI), `dinum-fr-guide-ia-agents` (DINUM) in `dev`; `ec-fr-etat-union-2026` (European Commission), `insee-fr-micro-entrepreneurs` (Insee) in `test`.
- **Written for the benchmark**: `fiction-fr-glaciers-valdessie` (law course with invented facts), in `test`, to measure guessability outside the tuning split.
- **Format variants**: DOCX, PPTX, HTML and scanned PDF generated for 4 documents; original exports (DOCX, PPTX, ODT, ODP, EPUB) for 4 others.
- **Components**: verifier annotation guide and split of the documents between annotators (`selection.yaml`), questions and labels in 1.1.0; 19 OCR pages with their proofread transcription.
- **Tiers**: `smoke` (3 documents); `dev`, `test` and `full` implicit. 3 reads of the test split per version.
- **Gates**: valid citations 100 %, delivery at least 95 %, no document error; paired regression thresholds in `manifest.yaml`.
