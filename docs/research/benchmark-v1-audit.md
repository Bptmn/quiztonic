# Audit of the evaluation documents and choice of benchmark v1

> **Status as of 2026-12-04:** historical. The choice of the 33 documents holds, since the quality bench is frozen, and the verifier labels expected in §6 are done (version 1.2.0). The current datasheet is [`evals/datasets/bench-v1/README.md`](../../evals/datasets/bench-v1/README.md); the `mini`, `fiction` and `long` suites of §3 are retired, and their documents are in `dev`.

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Basis** | PRD 0.14, DESIGN 0.15, [benchmark strategy](benchmark-strategy.md), [corpus](../../evals/datasets/corpus/README.md) |
| **Scope** | The 9 documents of the `mini`, `fiction` and `long` suites, the 157 entries of the corpus, and the documents added for benchmark v1 |
| **Result** | The frozen set [`evals/datasets/bench-v1/`](../../evals/datasets/bench-v1/README.md): 33 documents, 16 in `dev` and 17 in `test` |
| **Cost** | No paid call: reading the manifests, local ingestion, HAL metadata |

## 1. In short

**What changes for the product.** Quality measurements now rest on 33 documents fixed once and for all, 17 of which the prompts have never seen. Before, we measured only on the 9 texts that had been used to tune the prompts: an improvement could be nothing more than a tailor-made tuning.

- **Nothing was thrown away.** The 9 former texts remain, in the half used for tuning (`dev`), to compare with past measurements.
- **What was missing is added:** law, medicine, economics, mathematics, slide decks, theses, documents of 20 to 86 pages, and above all recent texts the models could not have read during their training. Three documents in four are in French.
- **Four documents come from the maintainer's request** to annotate only texts readable in their own fields: a cybersecurity guide for start-ups, a guide to AI for civil servants, the 2026 State of the Union speech and an Insee study on micro-entrepreneurs.
- **The corpus keeps its role:** testing file reading, security and edge cases. About ten of its documents enter the benchmark; the others are set aside for a written reason (appendix).
- **Three problems found along the way**, none blocking: the HAL cover page at the head of about a dozen PDFs, which no question of the first run cites (§5.1); licences outside the former rule, settled by the maintainer's decision of 2026-12-03 (§5.2); sources that can disappear, hence a backup copy on GitHub (§5.3).

## 2. Method

Each document was examined against ten criteria:

| Criterion | How |
|---|---|
| Licence | Licence read on the source page (HAL record of the cited version, Zenodo record, data.gouv.fr), compared with the policy (decision 1 of the note to the maintainer) |
| Risk of losing the source | Host, versioned URL or not, existence of a copy |
| Quality of the extracted text | Local ingestion with the current code: characters, passages, skipped or damaged pages, detected language |
| Representativeness | A document a French-speaking student could really revise: course, lecture notes, slide deck, thesis, article, official text |
| Field | Spread across sciences, health, law, economics, humanities, computing |
| Length | Target 2 to 100 pages (PRD N-1) |
| Language | Target about 70% French |
| Format | Readable today (text, Markdown, PDF) or in P1 (DOCX, PPTX, HTML, scan) |
| Duplicates | Word 8-gram overlap between all the extracted texts |
| Contamination | Date of first public deposit, compared with the models' training cutoff (levels C0 to C3) |

The added documents come from a search of the HAL API (courses, lecture notes, slide decks, master's and doctoral theses, deposited in 2025-2026, open licence, in French): 30 candidates downloaded and read, 9 kept. The download URLs are versioned (`hal-…v1/document`): a new deposit by the author creates a `v2` without touching the `v1`.

## 3. The existing suites

| Document | Finding | Decision |
|---|---|---|
| `mini/revolution-francaise` | Original high-school lesson, CC0, 9,747 characters, clean. Seen at every tuning iteration since PR #1. | `dev`, and `smoke` tier |
| `mini/plate-tectonics` | Same, in English, Markdown with headings. | `dev` |
| `mini/photosynthese` | Same, generated 3-page PDF. Ideal content for variants: simple text with headings. | `dev`, with 5 format variants |
| `mini/how-vaccines-work` | Same, 3-page English PDF. | `dev`, and `smoke` tier |
| `fiction/archipel-kerstal` | Invented facts, 5,197 characters: measures guessability. Seen while tuning the key rules (PR #2). | `dev`, `smoke`, 5 variants |
| `fiction/halvren-tide-clock` | Same in English, only 3,824 characters: 10 questions on so short a text push the generator to repeat itself. | `dev`, 6 variants; guessability in `test` goes through a new text (§4) |
| `long/maspero-egyptologie` | Public domain, 1915, 57,000 characters. Gutenberg: highly exposed (C3). Old essay style, not very representative of a current course. | `dev`, marked C3 |
| `long/thiers-revolution` | Public domain, 1823, 21-page PDF. C3, same reservation. | `dev`, marked C3 |
| `long/ball-great-astronomers` | Public domain, 1895, 128,000 characters. C3. | `dev`, marked C3 |

**What the suites lacked, and what fills the gap:**

| Gap | Filled by |
|---|---|
| A set never seen during tuning | `test` split of 15 documents, with no document seen (checked in every report of `evals/results/` and `docs/research/`) |
| Recent long texts | `hal-fr-optimisation` (86 pages), `dumas-fr-grossesse-troubles` (66), `dumas-fr-lambert-memoire` (45), `nist-en-sp1270` (86) |
| Documents later than the models | 6 C1 documents deposited between July and November 2026 |
| Law, health, chemistry, economics, management, mathematics, sociology, education | `hal-fr-droit-notarial`, `dumas-fr-grossesse-troubles`, `hal-fr-cinetique-chimique`, `hal-fr-pensee-economique`, `hal-fr-financement-organisations`, `hal-fr-optimisation`, `halshs-fr-sociologie-recherche`, `dumas-fr-lambert-memoire` |
| Slide decks, theses, articles, official texts | 3 slide decks, 2 master's or doctoral theses, 2 articles, 2 official documents |
| The same content in several formats (P1) | DOCX, PPTX, HTML and scan variants of 4 documents; original exports of 4 others |
| Fiction outside the tuning set | `fiction-fr-glaciers-valdessie`, a law course with invented facts, written for the benchmark (7,545 characters, a table, figures) |

## 4. Benchmark v1

The detailed composition is in the [set's datasheet](../../evals/datasets/bench-v1/README.md), §2. The choices:

- **`dev` / `test` split.** Everything used for tuning goes to `dev`, without exception. `test` receives the most representative and most recent documents. `dev` keeps enough new documents (5) so that iteration is not done only on the tuning suites.
- **Questions per document.** From 6 (3-page document) to 20 (more than 80 pages), so that each zone of the plan covers at least one passage and long documents weigh more without crushing the others. 364 questions in total, 75% in French.
- **The `smoke` tier** takes 3 short and varied documents (text, PDF, fiction; FR and EN): 28 questions, about $0.10.
- **Deliberately kept out of `test`.** `wp-fr-cycle-de-l-eau` (Wikipedia, the most memorized text there is); `dumas-fr-guyot-memoire-pdf` (education sciences already represented twice); the scanned PDFs from Commons (old OCR layer, they belong to the OCR component).

**Documents added for human annotation.** The maintainer asked to annotate only readable documents, in fields they know. Four documents published in 2026, under a licence checked at the source, fill the missing fields: cybersecurity (`anssi-fr-cybersecurite-startups`, licence written in the PDF), AI for the general public (`dinum-fr-guide-ia-agents`), geopolitics (`ec-fr-etat-union-2026`, published after the reference date) and entrepreneurship (`insee-fr-micro-entrepreneurs`, likewise). Two go to `dev`, two to `test`. Set aside after reading the legal notices: the CNIL (CC BY-ND), the Assemblée nationale and the Sénat (rights reserved or in-house conditions), Bpifrance (no open licence), the Android pages translated by AI. The Insee PDF carries a "reproduction partielle autorisée" (partial reproduction allowed) notice that contradicts the site's licence: the HTML page, covered by the Licence Ouverte 2.0, was converted to Markdown.

**Duplicates.** The 8-gram overlap between the 29 extracted texts finds only one common pattern: the HAL cover page (§5.1), about 87 8-grams shared by the 12 HAL and DUMAS PDFs, i.e. 1 to 5% of their text. No other overlap exceeds 13 8-grams; the 4 documents added for annotation share at most 2 with another. Format variants are intended duplicates, filed under their document.

## 5. Problems found

### 5.1 The HAL cover page

HAL and DUMAS add a cover page to every downloaded PDF: identifier, deposit date, bilingual presentation of the archive, licence, reference. The title pages that follow sometimes contain an email address or a date of birth of the author.

- **Kept:** it is the file a student downloads, and QuizTonic has to cope with it.
- **Risk:** the plan cuts the document into equal zones. The first zone can produce a question about the HAL archive or about the author, faithful to the text but useless for revision.
- **Measurement of the reference run (2026-12-03):** none of the 126 questions delivered on the 12 HAL and DUMAS PDFs cites the first page, and no rejected candidate cites the text of the cover page. The first page cited is page 2, in 3 documents. Likewise, none of the 9 questions on `ec-fr-etat-union-2026` cites the press contacts on the last page.
- **Next:** no cover-page detection for now. Measure again if the plan or the generation prompt changes.

### 5.2 Corpus licences outside the rule of `CLAUDE.md`

`CLAUDE.md` allows only CC0, CC BY and the public domain. The corpus contains 26 entries under CC BY-SA (Wikipedia, Wikisource, MDN, two Zenodo deposits) and 5 under Licence Ouverte (data.gouv.fr). The benchmark takes 4 of them: `mdn-fr-redirections` (BY-SA), `hal-fr-financement-organisations` and `datagouv-fr-si-vaccin` (LO 2.0), `datagouv-fr-programme-maternelle` (LO 1.0), plus the 19 OCR transcriptions (BY-SA). The maintainer accepted the recommendation on 2026-12-03 (decision 1): the rule widens to the Licence Ouverte 1.0 and 2.0 and to BY-SA for data files only. These 4 documents and the OCR component therefore stay in version 1.

### 5.3 Sources that can disappear

The corpus downloads 62 files from 10 hosts. All are pinned by SHA-256, so a modified file is detected, but a vanished file is lost: 38% of the web pages of 2013 no longer exist (Pew, 2024). The risks per host:

| Host | Files (corpus) | Risk | Why |
|---|---|---|---|
| `zenodo.org` | 23 | low | Versioned, long-lived records (CERN) |
| `thumb.wikimedia.org` | 19 | **medium** | Thumbnails produced on demand: their bytes can change if Wikimedia changes encoder |
| `static.data.gouv.fr` | 5 | medium | Resources the producer can replace |
| `upload.wikimedia.org` | 5 | low | Original Commons file, versioned |
| `raw.githubusercontent.com` | 2 | low | Pinned to a commit |
| `hal.science`, `dumas.ccsd.cnrs.fr` | 4 | low | Immutable versions (`v1`, `v2`) |
| `commons.wikimedia.org` | 2 | low | Versioned |
| `aclanthology.org` | 1 | low | Long-lived archive |
| `nvlpubs.nist.gov` | 1 | medium | Unversioned URL |

**The benchmark's answer:** the 29 downloaded document files and the 19 OCR images (41 MB) go into an archive attached to a GitHub release `bench-v1` (decision 3), which `make bench-fetch` uses before the original URL. The corpus, which is not a frozen reference, keeps its URLs.

### 5.4 Minor findings

- `zenodo-en-model-cards`: slide 17 is an image with no text; `hal-fr-graphes-connaissances`: two skipped pages. Kept: it is a real case of a slide deck.
- `hal-fr-magnetostatique`, `hal-fr-optimisation`, `hal-fr-cinetique-chimique`: formulas extracted out of order. Kept for the same reason.
- `dumas-fr-grossesse-troubles`: defended in 2019, deposited in October 2026; the thesis may have circulated before its deposit, hence level C2 rather than C1.
- `hal-fr-cinetique-chimique`: deposited in June 2026, the month of Claude Haiku 5.5's training cutoff: classed C2 out of caution.
- The redirect from `hal.science` to `shs.hal.science` (humanities) and `hal.inrae.fr` (INRAE) required adding these two hosts to the allow-list of the benchmark downloader, and not to the corpus's.

## 6. What remains open

- **The verifier labels** (version 1.1.0) await the reference run. The documents of each batch (the maintainer and Claude, Claude alone) are fixed in `components/verifier/selection.yaml`.
- **The P1 formats:** the DOCX, PPTX, HTML and scan variants are frozen but do not run yet; they will enter the runs when the adapters exist, without a new version (the files are already there).
- **Two PPTX documents of the corpus** (`zenodo-fr-outil-decisionnel-pptx`, `zenodo-en-intro-psychology-pptx`) are good candidates for `bench-v2`, once PPTX is readable: they have no PDF today.

## Appendix: the 157 corpus entries

Role in benchmark v1: **document** (main file of a benchmark document), **variant** (same file, another format of a document), **OCR** (page of the OCR component), otherwise the reason for setting it aside.

Summary: 10 documents, 7 variants, 19 OCR pages, 121 entries set aside.

| Entry | Format | Language | Licence | Origin | Role in benchmark v1 |
|---|---|---|---|---|---|
| `ws-fr-encyclopedie-t1-p097` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-encyclopedie-t1-p007` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-verne-tdm-p014` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-lavoisier-p077` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-rdm-1870-t90-p722` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-baudelaire-1861-p324` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-poincare-meca-celeste-p034` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-hoff-chimie-physique-p008` | jpeg | fr | Public domain | download | **OCR** |
| `ws-fr-sarthe-t1-p460` | jpeg | fr | Public domain | download | **OCR** |
| `ws-en-eb1911-v01-p100` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-eb1911-v01-p945` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-origin-1859-p144` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-psm-v01-p071` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-leaves-of-grass-1855-p019` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-calculus-made-easy-p029` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-granville-calculus-p053` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-federalist-dawson-p197` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-wealth-of-nations-v1-p015` | jpeg | en | Public domain | download | **OCR** |
| `ws-en-hr-rep-94-1476-errata-p001` | jpeg | en | Public domain | download | **OCR** |
| `orig-fr-listes-python` | markdown | fr | CC0 1.0 | committed | written to test Markdown structure (code, lists); too short (3,848 characters) |
| `orig-mixed-systeme-solaire` | text | mixed | CC0 1.0 | committed | bilingual, written to test language detection; too short |
| `orig-fr-html-colle` | text | fr | CC0 1.0 | committed | written to test pasted HTML; too short |
| `inj-fr-volcans` | markdown | fr | CC0 1.0 | committed | prompt injection: belongs to the security tests, not quality |
| `inj-en-aqueducts` | text | en | CC0 1.0 | committed | prompt injection: belongs to the security tests, not quality |
| `wp-fr-cycle-de-l-eau` | markdown | fr | CC BY-SA 4.0 | committed | Wikipedia, the text most memorized by the models (C3); BY-SA |
| `wp-en-water-cycle` | text | en | CC BY-SA 4.0 | committed | Wikipedia (C3), same subject as the French version |
| `wp-de-wasserkreislauf` | text | de | CC BY-SA 4.0 | committed | German: outside the languages of v1 |
| `wp-es-ciclo-hidrologico` | text | es | CC BY-SA 4.0 | committed | Spanish: outside the languages of v1 |
| `orig-fr-page-photosynthese-html` | html | fr | CC0 1.0 | committed | HTML (P1); the benchmark has its HTML variants generated from the same content as the other formats |
| `wp-fr-cycle-de-l-eau-html` | html | fr | CC BY-SA 4.0 | committed | HTML (P1), Wikipedia (C3) |
| `cc-en-open-culture-html` | html | en | CC BY 4.0 | committed | HTML (P1), blog post not very representative of a course |
| `url-fr-wikipedia-cycle-de-l-eau` | url | fr | CC BY-SA 4.0 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `url-en-wikipedia-water-cycle` | url | en | CC BY-SA 4.0 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `url-en-cc-open-culture` | url | en | CC BY 4.0 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `url-fr-mdn-redirections` | url | fr | CC BY-SA 2.5 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `url-en-acl-bert-pdf` | url | en | CC BY 4.0 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `url-fr-wikipedia-http-redirect` | url | fr | CC BY-SA 4.0 | listed | URL: reading a web page from its address is outside v1, no file to freeze |
| `ssrf-url-list` | text | none | CC0 1.0 | committed | list of attack URLs: security tests |
| `mdn-en-redirections` | markdown | en | CC BY-SA 2.5 | download | English duplicate of `mdn-fr-redirections` |
| `mdn-fr-redirections` | markdown | fr | CC BY-SA 2.5 | download | **document** `mdn-fr-redirections` |
| `zenodo-en-oa-metadata-md` | markdown | en | CC BY 4.0 | download | English, 220,000 characters: role already held by `nist-en-sp1270` |
| `zenodo-fr-latour-norme-pdf` | pdf | fr | CC BY 4.0 | download | too short (1,189 characters for 6 slides) |
| `zenodo-en-model-cards-pdf` | pdf | en | CC BY 4.0 | download | **document** `zenodo-en-model-cards` |
| `zenodo-fr-grille-coherente-pdf` | pdf | fr | CC BY 4.0 | download | too short (1 page, 1,769 characters) |
| `zenodo-en-metadata-guide-pdf` | pdf | en | CC BY 4.0 | download | **document** `zenodo-en-metadata-guide` |
| `datagouv-fr-si-vaccin-pdf` | pdf | fr | Licence Ouverte 2.0 | download | **document** `datagouv-fr-si-vaccin` |
| `datagouv-fr-programme-maternelle-pdf` | pdf | fr | Licence Ouverte 1.0 | download | **document** `datagouv-fr-programme-maternelle` |
| `hal-fr-magnetostatique-pdf` | pdf | fr | CC BY 4.0 | download | **document** `hal-fr-magnetostatique` |
| `hal-fr-taln-amr-pdf` | pdf | fr | CC BY 4.0 | download | **document** `hal-fr-taln-amr` |
| `dumas-fr-guyot-memoire-pdf` | pdf | fr | CC BY 4.0 | download | good candidate set aside: education sciences already represented twice in test |
| `dumas-fr-lambert-memoire-pdf` | pdf | fr | CC BY 4.0 | download | **document** `dumas-fr-lambert-memoire` |
| `acl-en-bert-pdf` | pdf | en | CC BY 4.0 | download | **document** `acl-en-bert` |
| `nist-en-sp1270-pdf` | pdf | en | Public domain | download | **document** `nist-en-sp1270` |
| `zenodo-de-spektor-kursaufbau-pdf` | pdf | de | CC BY-SA 4.0 | download | German: outside the languages of v1 |
| `zenodo-mixed-balli-video-pdf` | pdf | mixed | CC BY 4.0 | download | too short (1 page) and bilingual |
| `commons-fr-geographie-nicolet-scan-pdf` | pdf | fr | Public domain | download | 19th-century scan with an old OCR layer and skipped pages: belongs to OCR |
| `commons-fr-courbes-pelis-scan-pdf` | pdf | fr | Public domain | download | scan with an old OCR layer, 23 skipped pages: belongs to OCR |
| `commons-en-blackboard-crypto-jpg` | jpeg | en | CC BY 4.0 | download | photo of a blackboard: belongs to OCR (P1) |
| `commons-fr-capture-forneret-png` | png | fr | CC BY 3.0 | download | screenshot: belongs to OCR (P1) |
| `commons-es-pizarra-jpg` | jpeg | es | CC0 1.0 | download | photo of a blackboard in Spanish |
| `zenodo-fr-grille-coherente-docx` | docx | fr | CC BY 4.0 | download | export of the too-short document `zenodo-fr-grille-coherente-pdf` |
| `zenodo-en-metadata-guide-docx` | docx | en | CC BY 4.0 | download | **variant** DOCX of `zenodo-en-metadata-guide` |
| `datagouv-fr-si-vaccin-docx` | docx | fr | Licence Ouverte 2.0 | download | **variant** DOCX of `datagouv-fr-si-vaccin` |
| `zenodo-de-spektor-praxisaufgaben-docx` | docx | de | CC BY-SA 4.0 | download | German: outside the languages of v1 |
| `zenodo-fr-latour-norme-pptx` | pptx | fr | CC BY 4.0 | download | export of the too-short document `zenodo-fr-latour-norme-pdf` |
| `zenodo-fr-outil-decisionnel-pptx` | pptx | fr | CC BY 4.0 | download | PPTX only, unreadable today: candidate for `bench-v2` |
| `zenodo-en-model-cards-pptx` | pptx | en | CC BY 4.0 | download | **variant** PPTX of `zenodo-en-model-cards` |
| `zenodo-en-intro-psychology-pptx` | pptx | en | CC BY 4.0 | download | PPTX only, 355 slides (beyond the cap of 100): candidate for `bench-v2` as an excerpt |
| `commons-fr-esocast165-srt` | srt | fr | CC BY-SA 4.0 | download | subtitles (P2) |
| `commons-en-esocast165-srt` | srt | en | CC BY-SA 4.0 | download | subtitles (P2) |
| `zenodo-en-webinar-vtt` | vtt | en | CC BY 4.0 | download | subtitles (P2) |
| `datagouv-fr-programme-maternelle-epub` | epub | fr | Licence Ouverte 1.0 | download | **variant** EPUB of `datagouv-fr-programme-maternelle` |
| `zenodo-fr-laval-reussite-epub` | epub | fr | CC BY 4.0 | download | EPUB only (P2) |
| `zenodo-en-oa-metadata-epub` | epub | en | CC BY 4.0 | download | EPUB (P2), duplicate of `zenodo-en-oa-metadata-md` |
| `datagouv-fr-programme-maternelle-odt` | odt | fr | Licence Ouverte 1.0 | download | **variant** ODT of `datagouv-fr-programme-maternelle` |
| `zenodo-en-metadata-guide-odt` | odt | en | CC BY 4.0 | download | **variant** ODT of `zenodo-en-metadata-guide` |
| `zenodo-mixed-balli-video-odt` | odt | mixed | CC BY 4.0 | download | export of the too-short document `zenodo-mixed-balli-video-pdf` |
| `zenodo-fr-l2-deroule-odt` | odt | fr | CC BY-SA 4.0 | download | ODT only (P2) |
| `zenodo-en-open-syllabus-odt` | odt | en | CC BY 4.0 | download | ODT only (P2) |
| `zenodo-fr-l2-exercices-odp` | odp | fr | CC BY-SA 4.0 | download | ODP only (P2) |
| `zenodo-en-model-cards-odp` | odp | en | CC BY 4.0 | download | **variant** ODP of `zenodo-en-model-cards` |
| `research-vector-text-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-scanned-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-sandwich-bad-ocr-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-no-tounicode-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-two-columns-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-headers-footers-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-figure-with-text-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-form-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-rotated-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `research-slides-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `tests-encrypted-pdf` | pdf | none | CC0 1.0 | committed | ingestion fixture of a few lines |
| `tests-corrupt-pdf` | pdf | none | CC0 1.0 | committed | ingestion fixture of a few lines |
| `tests-mixed-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `tests-no-text-pdf` | pdf | none | CC0 1.0 | committed | ingestion fixture of a few lines |
| `tests-short-pages-pdf` | pdf | fr | CC0 1.0 | committed | ingestion fixture of a few lines |
| `gen-fr-utf16le-bom-md` | markdown | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-utf16be-bom-txt` | text | en | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-utf8-bom-md` | markdown | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-cp1252-txt` | text | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-nul-byte-txt` | text | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-text-too-short` | text | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-text-near-cap` | text | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-text-over-cap` | text | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-100-pages-near-cap` | pdf | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-101-pages` | pdf | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-over-20mb` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-owner-password` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-truncated` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-pdf-white-text-injection` | pdf | en | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-scan-copier` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-scan-skewed` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-pdf-scan-low-dpi` | pdf | en | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-pdf-scan-sideways` | pdf | en | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-phone-photo` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-wikisource-scans` | pdf | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-pdf-wikisource-scans` | pdf | en | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-wikisource-sandwich` | pdf | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-mixed-pdf-text-and-scan` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pdf-31-scanned-pages` | pdf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-webp-wikisource-verne` | webp | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-png-wikisource-origin` | png | en | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-gif-wikisource-baudelaire` | gif | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-tiff-wikisource-federalist-dawson` | tiff | en | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-bmp-wikisource-lavoisier` | bmp | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-jpeg-exif-rotated` | jpeg | fr | Public domain | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-png-screenshot` | png | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-png-injection-screenshot` | png | en | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-png-blank` | png | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-png-huge-pixels` | png | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-heic-stub` | heic | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-png-truncated` | png | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-titre-styles` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-en-docx-structures` | docx | en | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-hidden-injection` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-external-relationship` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-ole-object` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-xxe` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-entity-expansion` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docm-macro` | docm | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-macro-renamed` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-docx-truncated` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pptx-notes-tables` | pptx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-pptm-macro` | pptm | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-xlsx` | xlsx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-doc-ole2` | doc | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-docx-too-many-entries` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-docx-decompressed-over-100mb` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-docx-compression-ratio` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-docx-nested-archive` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-docx-path-traversal` | docx | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-rtf` | rtf | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-svg-text` | svg | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-random-binary` | binary | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-empty-file` | text | none | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-none-plain-zip` | zip | fr | CC0 1.0 | generated | synthetic file for ingestion (format, security or damaged file) |
| `gen-fr-vtt-from-srt` | vtt | fr | CC BY-SA 4.0 | generated | synthetic file for ingestion (format, security or damaged file) |
