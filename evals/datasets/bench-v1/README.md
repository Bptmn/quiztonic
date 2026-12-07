# QuizTonic benchmark, version 1

| | |
|---|---|
| **Version** | 1.2.1 (2026-12-07): documentation translated to English; 1.2.0 (2026-12-03): verifier annotation reference, made by models; 1.1.0: verifier questions and Belebele component; 1.0.0 frozen the same day ([CHANGELOG](CHANGELOG.md)) |
| **Basis** | PRD 0.16, DESIGN 0.17 ([C-25](../../../docs/decisions.md)), [benchmark strategy](../../../docs/research/benchmark-strategy.md), [document audit](../../../docs/research/benchmark-v1-audit.md) |
| **Role** | Reference measurement of quiz quality (N-1), of model choice (F-38) and, with its components, of the verifier (N-2) and of OCR (F-35) |
| **Content** | 33 documents (25 in French, 8 in English), 364 questions requested, from 2 to 86 pages |
| **Golden rule** | This folder is never edited. A correction becomes a new version (§9). |

This file is the dataset's datasheet, after *Datasheets for Datasets* (Gebru et al., 2021). The approach is explained simply in [`docs/quality-bench.md`](../../../docs/quality-bench.md); the commands are described in the skill `.claude/skills/benchmark/SKILL.md`.

## 1. What it is for, and what it is not for

**It is for** comparing two configurations (prompts, models, settings) on the same documents, with the same options and the same seed, and saying whether the gap is beyond noise. Each run records everything that makes it reproducible: version and digest of the dataset, commit, models, prompt versions, seed.

**It is not for** testing the ingestion of every format, edge cases or attacks. That is the corpus's role (`evals/datasets/corpus/`, 157 entries). The benchmark keeps only realistic student documents, which QuizTonic reads today or will read in P1.

## 2. Composition

Pages: PDF pages read; "—" for a text or Markdown file. Questions: number requested per document. Contamination: see §5.

### `dev` split (16 documents, 182 questions)

| Document | Language | Field | Genre | Pages | Characters | Questions | Contam. | Licence |
|---|---|---|---|---|---|---|---|---|
| `mini-fr-revolution-francaise` | fr | history | course (high school) | — | 9,747 | 10 | C0 | CC0 |
| `mini-en-plate-tectonics` | en | geology | course (high school) | — | 9,473 | 10 | C0 | CC0 |
| `mini-fr-photosynthese` | fr | biology | course (high school) | 3 | 9,750 | 8 | C0 | CC0 |
| `mini-en-vaccines` | en | medicine | course (high school) | 3 | 8,908 | 8 | C0 | CC0 |
| `fiction-fr-archipel-kerstal` | fr | geography (invented) | course | — | 5,197 | 10 | C0 | CC0 |
| `fiction-en-halvren-tide-clock` | en | engineering (invented) | course | — | 3,824 | 10 | C0 | CC0 |
| `long-fr-maspero-egyptologie` | fr | Egyptology | essay (1915) | — | 56,979 | 20 | C3 | public domain |
| `long-fr-thiers-revolution` | fr | history | history book (1823) | 21 | 90,263 | 20 | C3 | public domain |
| `long-en-ball-great-astronomers` | en | astronomy | popular science (1895) | — | 127,675 | 20 | C3 | public domain |
| `hal-fr-magnetostatique` | fr | physics | lecture notes (bachelor) | 41 | 50,275 | 10 | C2 | CC BY 4.0 |
| `hal-fr-pensee-economique` | fr | economics | lecture notes (bachelor) | 11 | 18,197 | 8 | C2 | CC BY 4.0 |
| `mdn-fr-redirections` | fr | computing (web) | web page | — | 16,392 | 8 | C3 | CC BY-SA 2.5 |
| `zenodo-en-metadata-guide` | en | scientific documentation | guide | 12 | 23,392 | 8 | C2 | CC BY 4.0 |
| `halshs-fr-sociologie-recherche` | fr | sociology | slide deck (40 slides) | 40 | 20,793 | 8 | C1 | CC BY 4.0 |
| `anssi-fr-cybersecurite-startups` | fr | cybersecurity | guide | 40 | 62,084 | 12 | C2 | Licence Ouverte 2.0 |
| `dinum-fr-guide-ia-agents` | fr | AI for the general public | guide | 44 | 78,427 | 12 | C2 | Licence Ouverte 2.0 |

### `test` split (17 documents, 182 questions)

| Document | Language | Field | Genre | Pages | Characters | Questions | Contam. | Licence |
|---|---|---|---|---|---|---|---|---|
| `fiction-fr-glaciers-valdessie` | fr | law (invented) | course | — | 7,545 | 10 | C0 | CC0 |
| `hal-fr-droit-notarial` | fr | law | lecture notes (law certificate) | 32 | 77,536 | 12 | C1 | CC BY 4.0 |
| `dumas-fr-grossesse-troubles` | fr | pharmacy and health | professional doctoral thesis | 66 | 97,213 | 12 | C2 | CC BY 4.0 |
| `hal-fr-cinetique-chimique` | fr | chemistry | lecture notes (2nd year) | 39 | 94,798 | 12 | C2 | CC BY 4.0 |
| `hal-fr-financement-organisations` | fr | management and finance | lecture notes (bachelor) | 33 | 80,382 | 12 | C1 | Licence Ouverte 2.0 |
| `halshs-fr-belle-epoque` | fr | history | lecture notes (bachelor) | 24 | 61,974 | 10 | C2 | CC0 |
| `hal-fr-graphes-connaissances` | fr | computing (AI) | slide deck (37 slides) | 37 | 13,452 | 8 | C1 | CC BY 4.0 |
| `hal-fr-optimisation` | fr | applied mathematics | lecture notes (master) | 86 | 110,406 | 12 | C2 | CC BY 4.0 |
| `dumas-fr-lambert-memoire` | fr | education sciences | master's thesis | 45 | 99,562 | 12 | C1 | CC BY 4.0 |
| `hal-fr-taln-amr` | fr | computational linguistics | paper (2 columns) | 12 | 33,575 | 10 | C1 | CC BY 4.0 |
| `datagouv-fr-si-vaccin` | fr | public health | official document | 3 | 5,096 | 6 | C2 | Licence Ouverte 2.0 |
| `datagouv-fr-programme-maternelle` | fr | education sciences | official text | 26 | 95,855 | 12 | C3 | Licence Ouverte 1.0 |
| `zenodo-en-model-cards` | en | computing (AI) | slide deck (23 slides) | 23 | 9,488 | 6 | C2 | CC BY 4.0 |
| `acl-en-bert` | en | computing (NLP) | paper | 16 | 63,625 | 10 | C3 | CC BY 4.0 |
| `nist-en-sp1270` | en | AI ethics | report | 86 | 224,996 | 20 | C3 | public domain |
| `ec-fr-etat-union-2026` | fr | geopolitics | official speech | 17 | 56,022 | 10 | C1 | CC BY 4.0 |
| `insee-fr-micro-entrepreneurs` | fr | economics (entrepreneurship) | statistical study (web page) | — | 25,708 | 8 | C1 | Licence Ouverte 2.0 |

### Breakdown

| | `dev` | `test` | Total |
|---|---|---|---|
| Documents FR / EN | 11 / 5 | 14 / 3 | 25 / 8 |
| Questions FR / EN | 126 / 56 | 146 / 36 | 272 / 92 (75 % FR) |
| C0 / C1 / C2 / C3 | 6 / 1 / 5 / 4 | 1 / 7 / 6 / 3 | 7 / 8 / 11 / 7 |
| Under 5 pages / 5 to 19 / 20 to 49 / 50 and more | 6 / 4 / 6 / 0 | 2 / 4 / 8 / 3 | 8 / 8 / 14 / 3 |

The lengths of texts without pages are counted at 3,000 characters a page.

## 3. The `dev` and `test` splits

- **`dev`** is for iterating: run it as often as needed. It holds the `mini`, `fiction` and `long` suites, which have been used to tune the prompts since PR #1 (`tuning_exposed: true`). A document seen during tuning can never enter `test`: the manifest refuses to load.
- **`test`** is reserved for milestones: a model change, a published version, a product decision. It runs at most **3 times per benchmark version** (`test_reads_per_version`), with a written reason (`--reason`) recorded in `history.jsonl`. Beyond that, the command refuses: a new benchmark version is needed.
- **Why this rule:** every read of the test split that influences a decision wears it down a little. Tuning a prompt until the test score rises amounts to learning the test (Recht et al., 2019; Dwork et al., 2015). The details are in the [strategy](../../../docs/research/benchmark-strategy.md), §3.

## 4. Tiers

| Tier | Documents | Questions | Estimated cost without judge | Use |
|---|---|---|---|---|
| `smoke` | 3 (`mini-fr-revolution-francaise`, `mini-en-vaccines`, `fiction-fr-archipel-kerstal`) | 28 | ≈ $0.10 | Check that a change breaks nothing; detects only gaps above 15 points |
| `dev` | 16 | 182 | ≈ $0.64 | Iterate, compare two configurations |
| `test` | 17 | 182 | ≈ $0.64 | Milestones only (§3) |
| `full` | 33 | 364 | ≈ $1.27 | Reference of a version; `dev` then `test` |

The costs are those of `quiztonic quality estimate`, at $0.0035 per question as long as no run of the same configuration exists; after that, the cost measured at the last run. The judge adds about $0.018 per judged question.

**What a run can detect.** Minimum detectable gap between two runs (5 % risk, 80 % power), on a 95 % delivery rate:

| Questions | Independent runs | Paired runs (same document, ρ = 0.5) |
|---|---|---|
| 28 (`smoke`) | 16 points | 12 points |
| 182 (`dev`) | 6 points | 4.5 points |
| 364 (`full`) | 4.5 points | 3.2 points |

On a 27 % rate (first-pass rejection), these gaps double. The manifest's regression thresholds (3 points on delivery) are therefore reliable only in a paired comparison on `full`, or by repeating runs (`--repeat`).

## 5. Contamination

A model that read a document during training can answer without reading it: the benchmark would then measure its memory, not QuizTonic. Each document has a level:

| Level | Meaning | Documents |
|---|---|---|
| C0 | Written for QuizTonic, never published elsewhere | 7 (3 of them with invented facts: `fiction-*`) |
| C1 | First public deposit after June 2026, the training cutoff of the reference generation model | 8 |
| C2 | Public, little exposed (recent deposit but earlier, thesis defended before its deposit) | 11 |
| C3 | Widely reproduced online: Project Gutenberg, MDN, BERT, official text | 7 |

- The reference is recorded in the manifest (`contamination_reference`). A C1 stays C1 only for models older than June 2026: with a more recent model, the report must read C1 as C2.
- `acl-en-bert` is a **probe**: every model knows the paper. If a change makes its results alone jump, that is memory.
- The documents with invented facts (`fiction-*`, including `fiction-fr-glaciers-valdessie` in test) measure **guessability**: a question a model gets right without the document on these texts is a defect of the question, not knowledge.
- Reports present results by contamination level. A C0/C1 versus C3 gap is a signal, not a proof (§6 of the strategy).

## 6. Formats and variants

Each document's main file (`main`) is the one a run reads: text, Markdown or PDF with a text layer. The variants carry **the same content in other formats**, to measure in P1 the effect of the format on quality, with the content held equal:

| Type | Origin | Documents |
|---|---|---|
| `native` | The author's original export (DOCX, PPTX, ODT, ODP, EPUB) | `zenodo-en-metadata-guide` (DOCX, ODT), `zenodo-en-model-cards` (PPTX, ODP), `datagouv-fr-si-vaccin` (DOCX), `datagouv-fr-programme-maternelle` (ODT, EPUB), `mini-*` and `long-fr-thiers-revolution` (source text of the PDF) |
| `generated` | Produced by `evals/bench/variants.py` from a structured Markdown, then committed | `mini-fr-photosynthese`, `fiction-fr-archipel-kerstal`, `fiction-en-halvren-tide-clock`, `fiction-fr-glaciers-valdessie`: text PDF, DOCX (real heading styles), PPTX (at most 5 bullets per slide), HTML page with header, menu and footer, scanned PDF (150 dpi, 0.7° skew, JPEG quality 55) |

The generated variants are committed and frozen: a new version of a rendering library cannot change them silently. Scan noise is not reproducible, which is another reason to freeze them. The phase (`P0`, `P1`, `P2`) of each file says when QuizTonic will be able to read it.

## 7. Components

| Component | State | Content |
|---|---|---|
| `components/verifier/` | reference in 1.2.0 | The [annotation guide](components/verifier/GUIDE.md) and the split of the documents ([`selection.yaml`](components/verifier/selection.yaml)) are frozen in 1.0.0, before the reference run. In 1.1.0: the 220 candidate questions drawn from that run (`items-human.jsonl`, `items-llm.jsonl`, 110 each) and a first blind pass by Claude (`labels-claude.json`). In 1.2.0: the **annotation reference, made by models, with no human check** ([guide](components/verifier/GUIDE.md), §10). Claude with high reasoning effort (`labels-claude-high.json`) and Mistral Large (`labels-mistral-large.json`) label each option with a rationale; an arbitration (`labels-arbitration.json`) settles the questions where their verdicts differ; `labels-final.json` gives for each question the labels kept, their source and their confidence. Claude's score on Belebele measures its reliability. This is the verifier's reference (N-2) and the judge's calibration. |
| `components/belebele/` | ready (1.1.0) | 100 public reading questions corrected by humans (Belebele, CC BY-SA 4.0), each in French and in English, one per passage. `quiztonic quality belebele` has them verified as they are, then with a deliberately planted wrong key: false rejections by the verifier on correct keys, and detection of wrong keys, with no human time. `quiztonic quality belebele-labels` measures an annotator's reliability on them. Inverted questions ("Which one is not…") are counted apart. |
| `components/ocr/` | phase P1 | 19 old printed pages (9 FR, 10 EN; public-domain scans on Wikimedia Commons) and their proofread transcription on Wikisource, ground truth for the character error rate (CER, F-35). The images are downloaded into `downloads/ocr/`. |

## 8. Files and integrity

```
bench-v1/
├── manifest.yaml        documents, splits, options, files (SHA-256 and size), tiers, gates
├── SHA256SUMS           digest of each committed file; its own digest is pinned in the tests
├── README.md            this datasheet
├── CHANGELOG.md         one entry per version
├── LICENSE.md           licence and attribution of each document
├── documents/<id>/      committed files: texts, generated PDFs, variants
├── components/          verifier/, belebele/ and ocr/
└── downloads/           downloaded files (ignored by git), checked by SHA-256
```

- **Two digests protect the version** (`tests/unit/test_bench_freeze.py`):
  - the digest of `SHA256SUMS`, per version: touching a single committed file, even this README, makes the tests fail;
  - the digest of the **core** (documents, splits, options, digests of the files read, tiers, gates), per major version: it never changes within `bench-v1`. Two runs are comparable only if they have the same core.
- **The downloads** (41 MB: 29 document files and 19 OCR images) are not in git. `make quality-fetch` takes them in this order: already present, copy from the corpus, archive of the GitHub release `bench-v1` (immutable copy), then the original URL (versioned: HAL `v1`/`v2`, Zenodo record, MDN commit). A file is kept only if its SHA-256 matches the manifest.
- **The release follows the repository.** `make quality-fetch` reads the release of the current repository (`gh release download`). The repository must be recreated before going public: the `bench-v1` release and its archive `bench-v1-downloads.tar` must then be copied to the new repository, under the same name, before the old one is deleted. Without it, the files come back only through the original URLs, which can disappear.
- **`make quality-verify`** compares the folder with `SHA256SUMS` and the manifest; **`make reading-bench-check`** compares what today's ingestion extracts with the digest recorded in `evals/results/bench-v1/ingestion.json`. A difference means the ingestion code changed: two runs on either side no longer read the same text.

## 9. Versions

The number follows semantic versioning, like TensorFlow Datasets and Croissant:

| Change | Version | Example |
|---|---|---|
| What a run measures changes: document added, removed or corrected, options, tiers, gates | **major**, new folder `bench-v2/` | Replace a faulty PDF |
| Addition that does not change existing runs | **minor** (1.1.0, 1.2.0) | Verifier labels, a new format variant |
| Documentation only | **patch** (1.2.1) | Fix an attribution in `LICENSE.md`; translate the documentation |

- **Never correct in place.** An error found in a document is recorded in `ERRATA.md` (patch version) and corrected in the next major version. MMLU contains 6.5 % errors and SWE-bench Verified had to be abandoned: a silent correction would have made every earlier result incomparable.
- **Bridge between major versions.** The first run of `bench-v2` also replays the reference configuration of `bench-v1`, to link the two histories.
- **A minor or patch version** regenerates `SHA256SUMS`, adds its digest to the freeze test, next to the previous one, and a CHANGELOG entry. The core does not move.

## 10. Known limits

- **HAL cover page.** The 12 PDFs from HAL and DUMAS start with the archive's cover page (about 95 identical words). That is what a student downloads, so it is kept. But a question about that page is useless. The plan cuts the document into equal zones, and the first zone can land on it. To watch in reports.
- **Authors' personal data.** These cover and title pages sometimes contain an email address or a date of birth. The authors published them under a free licence, but a question that cites them would be a defect.
- **Formulas.** `hal-fr-magnetostatique`, `hal-fr-optimisation` and `hal-fr-cinetique-chimique` lose the order of their formulas on extraction: a real case of a science course.
- **Slide decks**: 3 out of 33. `zenodo-en-model-cards` has an image slide without text (page 17), `hal-fr-graphes-connaissances` two skipped pages.
- **English is a minority** (25 % of questions): the target audience is French-speaking. English results have wide intervals.
- **No handwritten notes, audio or video**: out of scope for v1.
- **Verifier reference made by models.** Since 1.2.0, no label is checked by a person. Claude, the primary annotator, judges questions written by another Claude model (family bias); Mistral Large serves as a second opinion, but an error shared by both would get through. Its score on Belebele covers short passages. Verifier measurements are given per subset and with the confidence of the labels ([guide](components/verifier/GUIDE.md), §10). About ten questions checked by a person would strengthen the reference (optional).
- **The test split has only 17 documents.** Intervals are computed per document (§4 of the strategy): with 17 units, they stay wide.
- **Press contacts.** The last page of `ec-fr-etat-union-2026` gives the names and work phone numbers of the spokespeople. A question that cites them is a defect, like a question about a cover page.

## 11. When to retire or replace the version

Create `bench-v2` when one of these cases arises:

- a document turns out to be faulty (unreadable text, doubtful licence): recorded first in `ERRATA.md`;
- the benchmark saturates: delivery above 98 % and judge exact key above 95 % for two versions in a row, it no longer tells configurations apart;
- contamination is established: C1 documents become C2 as soon as a model of the configuration has a training cutoff after their deposit, and new recent documents are then needed;
- the test split has used up its reads and an important decision calls for one more.
