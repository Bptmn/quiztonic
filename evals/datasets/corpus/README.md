# QuizTonic test corpus

> Since 2026-12-04, this corpus forms the **reading bench**, together with the text check of the quality bench files (`make reading-bench-check`): it checks how files are read, without a model ([quality-bench.md](../../../docs/quality-bench.md), C-37). The commands are `make reading-fetch` and `make reading-check`; the old names `make corpus` and `make corpus-check` stay as aliases for one version.

| | |
|---|---|
| **Date** | 2026-12-03 |
| **Basis** | [product.md](../../../docs/product.md), [ingestion.md](../../../docs/ingestion.md), [format study](../../../docs/research/formats.md) |
| **Role** | Test documents for every format QuizTonic will read in v1 (P1) and in P2: ingestion tests, trials, evaluation (N-1), OCR benchmark (N-2, F-35) and model benchmark (F-38) |
| **Cost** | No paid call. The ingestion check calls `ingest()` locally, without an LLM. |

## 1. List of needs

It starts from the product reference (F-1, F-2, F-4, F-5, F-6, F-30, F-35, F-36, F-39, F-40, F-41, N-1, N-2, N-8, N-14, §4.1) and from the format study (§3 formats, §4 dirty documents, §6.1 signatures). Each need asks for French and English, and lengths from 2 to 100 pages. The caps tested are the product reference's: 20 MB, 100 pages, 250,000 characters at most, 500 at least, 30 pages to OCR.

"Today" means the code of the base commit: text and Markdown in JSON, PDF with a text layer in upload, any other file a 415. "Target" means the behaviour expected of the final version, with the requirement's phase.

### 1.1 Text and Markdown (F-1 in JSON, F-40 in upload)

| Case | Why | Today | Target |
|---|---|---|---|
| Markdown with headings, lists, tables and code blocks, FR and EN | ATX headings become sections (F-1); tables and code must stay readable | accepted in JSON | P0 unchanged; `.md` upload in P1 |
| Long plain text, FR and EN, no heading | A single section, split into passages | accepted in JSON | P0 unchanged; `.txt` upload in P1 |
| Long Markdown, close to the 250,000-character cap | F-4 cap and N-8 deadline | accepted | accepted |
| `.md` or `.txt` file sent in upload | F-40 | 415 (no PDF signature) | P1 accepted |
| UTF-16 with BOM (LE and BE) in upload | F-40: detection by content | 415 | P1 accepted |
| Latin-1, null byte, binary disguised as `.txt` | F-40: only UTF-8 and UTF-16 with BOM | 415 | P1 415 that lists the formats |
| Empty text, under 500 characters, over 250,000 | F-1, F-4 | 422 `document_too_short`, 413 `document_too_long` | unchanged |
| HTML pasted into the text field | The tags stay in the citations (study §1.4) | accepted with the tags | P1 converted by the HTML adapter, `html_converted` warning |

### 1.2 Native PDFs (F-2, F-3, F-4)

| Case | Why | Today | Target |
|---|---|---|---|
| One column, FR and EN | Nominal case, passages located by page | accepted | unchanged |
| Two columns (scientific paper) | The reading order can mix the columns (study §4.3) | accepted; columns mixed if the stream draws line by line | P1: gutter detected, page in vision |
| Slides exported from PowerPoint | Short pages kept (QW3), slides made of one image | accepted, image slides ignored | P1: image slides in vision |
| Tables | Flattened line by line, structure out of scope (§4.1) | accepted | unchanged |
| AcroForm form | Field values missing from the text layer | accepted, values lost | P1: `flatten()` |
| Headers, footers, footnotes | Repeated noise interleaved ([ingestion.md](../../../docs/ingestion.md)) | accepted with the noise | P1: repeated lines removed |
| Formulas | Text extracted as well as possible (§4.1) | accepted | unchanged |
| Rotated page (`/Rotate 90`) | Lines reversed before QW5 | accepted, lines upright | unchanged |
| Long document (~100 pages, close to 250,000 characters) | F-4 caps and N-8 deadline | accepted under the cap, 413 above | unchanged |

### 1.3 Dirty PDFs (F-2, F-35)

| Case | Why | Today | Target |
|---|---|---|---|
| Photocopier scan (grey, noise, dust) | No text layer | 422 `pdf_no_text_layer` | P1 OCR (`origin: ocr`) |
| Skewed scan, page lying sideways | Two vision models out of five miss the sideways page (study §5.3) | 422 | P1 OCR, benchmark criterion |
| Photo of a page (perspective, uneven lighting) | Students on mobile | 422 | P1 OCR |
| Existing OCR layer of poor quality ("sandwich" PDF) | The faulty OCR is taken as is | accepted with the faulty text | P1: OCR redone if quality is poor |
| Vectorized text (print to PDF) | Real case from the study | 422 `pdf_no_text_layer` naming the pages | P1 OCR |
| Font without ToUnicode | Accents lost without a signal before QW6 | accepted with `text_layer_damaged` | P1 OCR of the damaged pages |
| Mixed pages (text, scan, vectorized, blank) | Page-by-page routing | accepted, `pages_skipped` with the numbers | P1 OCR of the pages without text only |
| More than 30 pages to OCR | F-35 cap | 422 | P1 413 before any spending |

### 1.4 Images (F-36)

| Case | Why | Today | Target |
|---|---|---|---|
| PNG, JPEG, WebP: photo of a lesson, screenshot, single scanned page | F-36, one image counts as one page | 422 `no_text_detected` without OCR (reading bench); read by OCR in the service | P1 OCR |
| Image without text | F-36 | 422 `no_text_detected` | P1 422 `no_text_detected` |
| HEIC (iPhone photo) | F-36 | 415 asking for a JPEG | P1 415 asking for a JPEG |
| GIF, TIFF, BMP | Outside the allow-list ([ingestion.md](../../../docs/ingestion.md)) | 415 asking for a PNG or a JPEG | 415 |
| Image over 50 Mpx | N-14, pixel cap | 413 `payload_too_large` | P1 413 `payload_too_large` |
| Truncated PNG | N-14, damaged file | 422 `document_unreadable` | P1 refusal |

### 1.5 DOCX and PPTX (F-39)

| Case | Why | Today | Target |
|---|---|---|---|
| DOCX with headings in translated styles (`Titre1`, internal name `heading 1`, `outlineLvl`) | Headings are read by style name or outline level, never by identifier (study §2.2) | 415 | P1 sections taken from the headings |
| DOCX with tables, text boxes, footnotes | A real DOCX carried 18 % of its text in tables | 415 | P1 tables in Markdown, text boxes included |
| PPTX with slides, speaker notes, tables | Slide number as location | 415 | P1 |
| Same content in DOCX, PDF and ODT | Compare the adapters | — | P1 and P2 |

### 1.6 Web pages (F-6)

| Case | Why | Today | Target |
|---|---|---|---|
| Saved HTML snapshots (article, blog post, page with navigation, cookie banner, footer) | Offline tests of main-content extraction | not supported | P1 |
| List of real URLs (HTML, PDF, redirect, JavaScript-rendered page) | Manual trials of F-6 | not supported | P1; non-HTML types refused |
| SSRF URL strings (private, local, metadata IPs, IPv6, encodings) | F-6 SSRF protection, including after a redirect | — | P1 refused; **never visited** |

### 1.7 P2 formats (F-41)

SRT and VTT (timestamp as location), EPUB (chapter), ODT and ODP (same archive checks as F-39). Today: accepted since F-41. Target: P2.

### 1.8 Negatives and security (N-14, F-2, F-4)

All generated locally, without download: XLSX (415), truncated files (PDF, DOCX, PNG), encrypted PDF (422 `pdf_unreadable`), `.docm` and `.pptm` with a harmless `vbaProject.bin` (415), archives above the caps (2,000 entries, 100 MB uncompressed, ratio of 100 per entry), nested archive, `..` or absolute paths, external relationship, OLE object, external XML entity and bounded entity expansion, file over 20 MB (413), PDF over 100 pages (413), empty file, old OLE format (`.doc`), RTF, SVG and HTML in upload. Large files are not committed: `make reading-fetch` produces them on demand.

### 1.9 Languages (F-5)

One German and one Spanish document: accepted with the `language_unsupported` warning. One document mixing French and English: the majority language wins.

### 1.10 Robustness and measurement

- **Prompt injection (F-30):** at least 2 trapped documents (FR and EN), in the text, in a PDF (white text), in an image (OCR path), in a DOCX (hidden text) and in an HTML page (hidden block).
- **OCR ground truth (N-2):** about twenty scanned pages with their proofread transcription, to compute the CER without manual annotation.
- **Synthetic degradations:** pages with known text, degraded (photocopier, skewed page, perspective photo, sideways page, low resolution), to isolate the effect of each defect on the CER.
- **Model benchmark (F-38)** and evaluation (N-1): about a dozen FR and EN documents under a free licence, from 2 to 100 pages, in varied formats.

## 2. Layout

```text
evals/datasets/corpus/
├── README.md          this document
├── LICENSE.md         licences and attributions of the committed files
├── manifest.yaml      157 entries: file, licence, source, cases covered, expected result
├── files/             texts, injections, HTML snapshots, SSRF list (committed, 0.4 MB)
├── ocr_truth/         19 proofread Wikisource transcriptions (OCR ground truth)
├── results/           ingestion_check.md, written by make reading-check
├── downloads/<id>/    ignored by git: 62 files, 39 MB, filled by make reading-fetch
└── generated/         ignored by git: 61 files and their truths, 45 MB, filled by make reading-fetch

evals/corpus/          scripts, no new dependency
├── manifest.py        Pydantic model of the manifest (unknown keys refused), shared paths
├── fetch.py           verified download: allowed host, size, signature, SHA-256
├── generate.py        generated files, byte-for-byte identical on every run
├── ooxml.py           DOCX, PPTX, XLSX and archives written by hand with zipfile
├── ocr_truth.py       OCR ground truth taken from Wikisource
└── check.py           ingestion check
```

| Origin | Entries | In git | Content |
|---|---|---|---|
| `committed` | 28 | yes | 13 files from `files/`, and 15 fixtures already committed (`docs/research/fixtures/`, `tests/fixtures/pdf/`), referenced in place |
| `download` | 62 | no | Pinned URL, SHA-256 fingerprint and size checked by `fetch.py` |
| `generated` | 61 | no | produced by `generate.py` from the committed texts, the downloads and `docs/research/scripts/make_dirty_pdfs.py` |
| `listed` | 6 | — | Real URLs for the manual trials of F-6, never visited by the scripts |

The downloads are not committed: their licences allow it, but 39 MB of binaries would stay in the history forever. The script and the fingerprint meet the N-1 criterion ("downloadable by script with a checksum").

**The manifest.** Its header describes each field. `expected.today` is the result of the current ingestion, checked by `make reading-check`. `expected.target` gives the phase (P0, P1, P2) and the behaviour expected of the final version; no code checks it yet. `categories` holds the cases covered (`scan`, `tables`, `injection`…).

**The ground truths** (43 entries):

- `ocr_truth/<id>.txt`: Wikisource transcription of a page (conventions in §6);
- `generated/<id>.truth.txt`: expected text of the whole document; for a DOCX, Markdown (`#` headings, Markdown tables, text boxes and notes included);
- `files/subtitles/<id>.truth.txt`: text of a subtitle's lines, one per line, without numbers or timings (the check ignores layout);
- `generated/<id>.truth.json`: one text per page or per slide, `{"1": "...", "2": "..."}`;
- `docs/research/fixtures/ground_truth.json`: truth of the study's fixtures, a list of lines per page.

## 3. Commands

Download then generate the whole corpus (idempotent: a file already present and intact is not downloaded again):

```bash
make reading-fetch
```

Run the whole corpus through the current ingestion, compare with the manifest and rewrite `results/ingestion_check.md` (no network, no LLM):

```bash
make reading-check
```

A single entry, without the page audit:

```bash
uv run python -I evals/corpus/check.py --only <id> --no-audit
```

Other options: `fetch.py --only <id>` (one entry), `--force` (download again), `--record` (write the fingerprint and size of an entry whose `sha256` is `null`); `generate.py --only <id>`; `ocr_truth.py --discover` (revision, proofreading level and scan URL of each Wikisource page; with no option, the script rewrites `ocr_truth/`). All run with `uv run python -I`.

`make test` checks the manifest without downloading anything (`tests/unit/test_corpus.py`): allow-listed licences, allowed hosts, fingerprints, size budget, generators, clean truths, SSRF list, archive cases, and the committed texts passed through `ingest()`.

**Adding a document.** Read the licence on the source page and note the attribution and the URL. Add the entry with `sha256: null`, then run `fetch.py --only <id> --record`. Fill `expected.today` from `check.py --only <id>`, and `expected.target` from the [product reference](../../../docs/product.md) and the [ingestion reference](../../../docs/ingestion.md). Finish with `make reading-check` and `make test`.

## 4. Coverage

| Group | Total | fr | en | other | no language | downloaded | generated | committed | listed | with truth | target accepted / refused / undecided |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PDF | 47 | 34 | 8 | 2 | 3 | 16 | 16 | 15 | 0 | 16 | 38 / 6 / 3 |
| Images | 34 | 15 | 14 | 1 | 4 | 22 | 12 | 0 | 0 | 24 | 26 / 7 / 1 |
| Text and Markdown | 22 | 12 | 5 | 3 | 2 | 3 | 9 | 10 | 0 | 0 | 16 / 5 / 1 |
| DOCX and DOCM | 19 | 16 | 2 | 1 | 0 | 4 | 15 | 0 | 0 | 2 | 8 / 8 / 3 |
| Web pages | 9 | 5 | 4 | 0 | 0 | 0 | 0 | 3 | 6 | 0 | 8 / 1 / 0 |
| ODT and ODP | 7 | 3 | 3 | 1 | 0 | 7 | 0 | 0 | 0 | 0 | 7 / 0 / 0 |
| PPTX and PPTM | 6 | 4 | 2 | 0 | 0 | 4 | 2 | 0 | 0 | 1 | 4 / 2 / 0 |
| Other refused formats | 6 | 4 | 0 | 0 | 2 | 0 | 6 | 0 | 0 | 0 | 0 / 6 / 0 |
| SRT and VTT | 4 | 2 | 2 | 0 | 0 | 3 | 1 | 0 | 0 | 3 | 4 / 0 / 0 |
| EPUB | 3 | 2 | 1 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 3 / 0 / 0 |
| **Total** | **157** | 97 | 41 | 8 | 11 | 62 | 61 | 28 | 6 | 46 | 114 / 35 / 8 |

"Other": German (3), Spanish (2), French-English mix (3). "Other refused formats": XLSX, DOC, RTF, SVG, ZIP, binary. The SSRF list is counted in "Text and Markdown". The corpus leans towards French (97 against 41): it is the language of the target users, and the 10 English Wikisource pages balance the OCR measurement.

Each need of §1, with the entries that cover it (manifest identifiers):

| Need | Real entries | Generated entries or fixtures |
|---|---|---|
| 1.1 Structured Markdown, plain text | `wp-fr-cycle-de-l-eau`, `wp-en-water-cycle`, `mdn-fr-redirections`, `mdn-en-redirections` | `orig-fr-listes-python`, `orig-mixed-systeme-solaire` |
| 1.1 Text caps | `zenodo-en-oa-metadata-md` (220,257 chars) | `gen-fr-text-near-cap`, `gen-fr-text-over-cap`, `gen-fr-text-too-short` |
| 1.1 Encodings in upload (F-40) | — | UTF-16 LE and BE with BOM, UTF-8 with BOM, Windows-1252, null byte, empty file |
| 1.1 Pasted HTML | — | `orig-fr-html-colle` |
| 1.2 Native PDF, one column | nursery school curriculum (26 p.), metadata guide (12 p.), DUMAS theses (43 and 45 p.) | `research-rotated-pdf`, `tests-short-pages-pdf` |
| 1.2 Two columns | `acl-en-bert-pdf`, `hal-fr-taln-amr-pdf` | `research-two-columns-pdf` |
| 1.2 Exported slides | `zenodo-en-model-cards-pdf` (23 p.), `zenodo-fr-latour-norme-pdf` (6 p.) | `research-slides-pdf` |
| 1.2 Tables, headers and footers, formulas | `datagouv-fr-si-vaccin-pdf`, `nist-en-sp1270-pdf`, `hal-fr-magnetostatique-pdf` | `research-headers-footers-pdf`, `research-form-pdf` |
| 1.2 PDF caps | `nist-en-sp1270-pdf` (86 p., 225 k chars) | 100 and 101 pages, over 20 MB, owner password, encrypted, corrupted, truncated |
| 1.3 Real scans | `commons-fr-geographie-nicolet-scan-pdf` (55 p.), `commons-fr-courbes-pelis-scan-pdf` (77 p.), both with an Internet Archive OCR layer | `gen-fr-pdf-wikisource-scans`, `gen-en-pdf-wikisource-scans` (with truth) |
| 1.3 Degradations | — | photocopier, skewed, low resolution, sideways and upside down, perspective photo (with truth) |
| 1.3 Faulty OCR layer, vectorized, no ToUnicode | — | `gen-fr-pdf-wikisource-sandwich`, `research-sandwich-bad-ocr-pdf`, `research-vector-text-pdf`, `research-no-tounicode-pdf` |
| 1.3 Mixed pages, OCR cap | `dumas-fr-guyot-memoire-pdf` (one scanned page) | `gen-mixed-pdf-text-and-scan`, `tests-mixed-pdf`, `gen-fr-pdf-31-scanned-pages` |
| 1.4 Images | 19 Wikisource pages (JPEG), blackboard (EN), screenshot (FR), handwritten blackboard (ES) | WebP, PNG, EXIF rotation, code screenshot, blank image, 67 Mpx, truncated |
| 1.4 Refused image formats | — | GIF, TIFF, BMP, HEIC (header only) |
| 1.5 DOCX | SI Vaccin (FR, `Titre1` styles, table, notes), metadata guide and Spektor (German `Überschrift` styles), grid (FR, no heading style, 2 tables) | `gen-fr-docx-titre-styles` (every trap from the study), `gen-en-docx-structures` |
| 1.5 PPTX | Latour (6 slides), decision tool (2), model cards (23), introduction to psychology (355, 8 tables) | `gen-fr-pptx-notes-tables` (filled notes, table, text box) |
| 1.5 Same content in several formats | metadata guide (PDF, DOCX, ODT), model cards (PDF, PPTX, ODP), nursery school curriculum (PDF, EPUB, ODT), SI Vaccin and grid (PDF, DOCX), Latour (PDF, PPTX), Balli (PDF, ODT) | — |
| 1.6 Web pages | 2 snapshots (Wikipedia, Creative Commons blog), 6 URLs including a PDF and an `http` redirect | original page (navigation, cookie banner, hidden block), 33 SSRF URLs |
| 1.7 P2 formats | 2 SRT, 1 VTT, 3 EPUB, 5 ODT, 2 ODP | VTT derived from an SRT |
| 1.8 Negatives and security | — | 20 files: macros, OLE, XXE, entity expansion, external relationships, 4 archive overflows, nested archive, `..` paths |
| 1.9 Languages | Wikipedia DE and ES, Spektor (DE), blackboard (ES), Balli (FR and EN) | `orig-mixed-systeme-solaire` |
| 1.10 Injection (F-30) | — | FR and EN text, PDF in white text, screenshot, hidden DOCX, hidden HTML block |

## 5. Sources and licences

The licence, attribution and URL of each document are in `manifest.yaml`; those of the committed files are repeated in [LICENSE.md](LICENSE.md). No NC or ND licence; the tests check it.

| Source | Documents | Licences |
|---|---|---|
| Wikisource FR and EN, scans on Wikimedia Commons | 19 pages, and 10 files derived from them | scans in the public domain; transcriptions CC BY-SA 4.0 |
| Wikipedia FR, EN, DE, ES (pinned revision) | 4 texts, 1 HTML snapshot, 3 URLs | CC BY-SA 4.0 |
| Wikimedia Commons | 2 PDF scans, 3 images, 2 SRT subtitles | public domain, CC0, CC BY 3.0, CC BY 4.0, CC BY-SA 4.0 |
| Zenodo (licence read from each record's metadata) | 23 files: PDF, DOCX, PPTX, ODT, ODP, EPUB, VTT, Markdown | CC BY 4.0, CC BY-SA 4.0 |
| data.gouv.fr | 5 files: nursery school curriculum (PDF, EPUB, ODT), SI Vaccin (PDF, DOCX) | Licence Ouverte 1.0 and 2.0 |
| HAL and DUMAS | 4 PDFs: a course, a paper, two theses | CC BY 4.0 |
| ACL Anthology | 1 PDF (BERT) | CC BY 4.0 |
| NIST | 1 PDF (SP 1270) | public domain (United States government) |
| MDN (GitHub repositories `mdn/content` and `mdn/translated-content`) | 2 Markdown | CC BY-SA 2.5 |
| Creative Commons blog | 1 HTML snapshot | CC BY 4.0 |
| Written or generated for the corpus | 7 committed files, 61 generated | CC0, or the source's licence for derived files |

Licence policy, decided by the maintainer on 2026-12-03: CC0, CC BY, public domain, Licence Ouverte 1.0 and 2.0, and CC BY-SA for data files only, never for code. NC, ND, GPL, AGPL and any unknown licence are refused.

- **Licence Ouverte 1.0.** It is the previous version of the Licence Ouverte 2.0 (attribution only, commercial reuse allowed). It covers the 3 files of the nursery school curriculum.
- **CC BY-SA in the repository.** The Wikipedia texts and the Wikisource transcriptions stay under CC BY-SA; they are stored apart and do not change the code's licence, but any modified version must keep CC BY-SA and the attribution.

## 6. OCR ground truth (N-2)

19 scanned pages, 9 in French and 10 in English, with their **validated** Wikisource transcription (level 4: proofread by two contributors), read at a pinned revision. The CER is therefore computed without transcribing by hand. The pages vary: two-column encyclopedia with a table (Diderot), poetry (Baudelaire, Whitman), formulas (Poincaré, *Calculus Made Easy*, Granville), chemistry (Lavoisier, van 't Hoff), dictionary (Sarthe), journals (Revue des Deux Mondes, *Popular Science Monthly*), a typewritten US Congress report, and a plate with almost no text (EB1911, p. 945) that tests text invention.

The scans are the Commons thumbnails, 1,280 pixels wide, in JPEG. They also serve as input to the real-scan PDFs, the PDF with a faulty OCR layer, the WebP, PNG, GIF, TIFF and BMP conversions, and the photo rotated by EXIF.

Transcription conventions: running heads, page numbers and notes kept as printed; note calls removed; formulas in LaTeX between `$`; table cells separated by spaces; long s modernized. To compare, normalize whitespace and Unicode (NFC) on both sides. Pages with formulas are best measured apart, since no model will render the same LaTeX. The absolute CER is therefore slightly pessimistic, but the comparison between models stays fair if all go through the same normalization.

One page was set aside: Pliny, whose scan carries Latin missing from the transcription.

The 5 synthetic degraded PDFs (photocopier, skewed, low resolution, sideways and upside down, perspective photo) have known text, with one truth file per page: they isolate the effect of each defect on the CER. A sixth one, of 31 pages, serves for the F-35 cap.

## 7. Today's ingestion check

`make reading-check`: **150 entries match the manifest, no gap**, 10 not checkable today (6 URLs, 3 HTML snapshots, the SSRF list: no route reads them yet). The per-document detail is in [results/ingestion_check.md](results/ingestion_check.md).

Since F-41 (2026-12-04), subtitles, EPUB books and OpenDocument files are read: the 14 files of section 1.7 are accepted. The two SRTs and the VTT derived from one give back exactly the text of their lines (CER 0 %, cap `max_cer: 0.0`). The ODT, ODP and EPUB files have no committed ground truth (a whole book's text would make the CER computation too slow): they were compared with their twins (the same document in DOCX, PPTX, ODT or Markdown), identical word for word, except for web addresses missing from the EPUB. The last slide of the exercises ODP shows only an image: it is skipped and flagged, since OCR does not read the images of an ODP.

Since F-40 (2026-12-04), uploads go through format detection: the three text files in UTF-16 or with a BOM are accepted and read with exactly the text of their source (CER 0 %, cap `max_cer: 0.0`), the empty file gets a 422 `document_too_short`, and the other refusals keep their 415, with a message naming the format. The check also gives the CER of the text read against the ground truth of each accepted document that has one.

Since F-39 (2026-12-04), DOCX and PPTX files are read: the 7 real files under the caps and the 4 readable generated ones are accepted, and the three DOCX and PPTX ground truths are found identically (CER 0 %). The trapped files get a precise code: 422 `document_unreadable` for the external XML entity, the entity expansion, the nested archive, the `..` path and the truncated DOCX; 413 for the archives above the caps; 415 for the macros and the XLSX. The external relationship, the OLE object and the hidden text are read without following the relationship, without opening the object and without the hidden text: these three short fixtures get the 422 `document_too_short`. These targets were decided by the implementation (2026-12-04), to be confirmed by the maintainer.

Since F-36 (2026-12-04), PNG, JPEG and WebP images are read by OCR in the service. The reading bench has no model: its 28 readable images (19 Wikisource pages, 3 Commons images, 6 generated) get the 422 `no_text_detected` that a server without OCR would return, the 67 Mpx image the 413 and the truncated PNG the 422 `document_unreadable`. Their reading by the model is measured separately, by `quiztonic ocr-check --set images` (paid, about $0.04: [OCR.md](../../results/OCR.md)): running text read at 0.6 % errors, like the same pages in PDF.

Findings useful for what comes next:

1. **Real scans exceed the cap of 30 pages to OCR.** The audit would send 37 pages of Pelis (77 p.) and 26 of Nicolet (55 p.) to OCR. Both carry an Internet Archive OCR layer: keeping it page by page when it is good decides whether Pelis passes or gets a 413.
2. **Formulas pass for damaged text.** The audit classes 25 of the 41 pages of the magnetostatics course as `texte_illisible`, because the formulas come out badly linearized (an integral becomes "Z"). If F-35 OCRs these pages, the course goes almost entirely to vision: real gain or useless cost, to be measured. Isolated cases: BERT p. 15, SI Vaccin p. 2, Lambert thesis p. 3, 35 and 36, model cards p. 4 and 16.
3. **A faulty OCR layer passes without a signal.** The two "sandwich" PDFs are accepted with their wrong text and no warning: only the F-35 OCR with a quality check will catch them.
4. **Real pages are skipped today** with `pages_skipped`: model cards p. 17, Guyot thesis p. 40 to 42, Nicolet 5 pages, Pelis 23 pages. The signal works; the content comes back with F-35.
5. **The short fixtures do not test the quiz.** The study's two-column, figure, form and slides fixtures are under 500 characters: 422 `document_too_short`. The Latour slides (6 p., 1,189 characters) come close to the floor.
6. **Mixed languages give French:** the bilingual text and the Balli sheet are detected as `fr`, which follows the majority-language rule.
7. **The truncated PDF gives 422 `pdf_unreadable`**, pdfium does not repair it; the PDF with only an owner password is accepted.
8. **The F-40 rule would accept too many files.** "UTF-8 or UTF-16 with BOM" lets through as plain text an RTF, an SVG, an SRT, a VTT or an HTML page, all valid UTF-8. Decided on 2026-12-03: the known signatures (RTF, XML and SVG, HTML, WebVTT, SRT) are tested before falling back to text, which is accepted only for the `.txt` or `.md` extension (F-40, [ingestion.md](../../../docs/ingestion.md)). The RTF and SVG targets are 415 refusals.
9. **The page cap of PPTX files is not written.** Decided on 2026-12-03: one slide counts as one page, so 100 slides at most, and image slides count in the cap of 30 pages to OCR ([ingestion.md](../../../docs/ingestion.md)). The 355-slide PPTX gets 413 `too_many_pages`. Since F-39, the service reads image slides by OCR (a page made of their images); the reading bench, without a model, counts them as skipped.
10. **The real DOCX and PPTX files confirm the study.** Two Zenodo DOCX files have German styles (identifier `berschrift1`, name `heading 1`) and SI Vaccin has `Titre1` styles: the "style name, never identifier" rule is really needed. The grid has no heading style: it will give a single section. None of the 4 real PPTX files has filled notes (3 have empty notes pages): only the generated PPTX tests the notes.
11. **Two DOCX extraction traps.** `textutil` (macOS), tried to reread the truth, reads the text box twice (`mc:Choice` and `mc:Fallback`) and outputs the hidden text. The F-39 adapter reads only the `mc:Choice` branch and leaves out the hidden text (`w:vanish`), an injection vector (`gen-fr-docx-hidden-injection`); white text is still read, as Word displays it.

## 8. Gaps and reasons

| Gap | Reason | Instead |
|---|---|---|
| Project Gutenberg | automated access to the site is forbidden by its terms | Wikisource |
| OpenStax, cited by N-1 | PDFs over the 20 MB per-file cap; web pages built in JavaScript | HAL, DUMAS, Zenodo, data.gouv courses |
| Real HEIC | none on Commons; no encoder without a new package | generated `ftypheic` header, enough for the 415 refusal |
| Real PDF without ToUnicode or with vectorized text, real AcroForm form | none found under a free licence | the study's synthetic fixtures |
| Real PPTX with filled notes; PPTX on data.gouv | none in the repositories consulted | generated PPTX; Zenodo PPTX |
| JavaScript-rendered web page | no stable URL under a free licence found | to add to the URL list during the F-6 trials |
| Kovach scan | doubtful public domain status | set aside |
| Pliny page | partial truth (Latin missing) | set aside |
| ODT from the French Ministry of Culture | dead link (404) | Zenodo ODT |
| HAL electrokinetics course | 29 MB | magnetostatics course |
| User-Agent with contact | Wikimedia's policy asks for a contact, the brief forbids name and email | generic User-Agent, sequential requests 3 s apart, `Retry-After` respected |

## 9. Security

- **No paid call and no LLM.** The check calls `ingest()` locally; `make reading-fetch` and `make reading-check` do not load `.env`.
- **Bounded downloads.** HTTPS to a list of hosts checked on every redirect, 20 MB per file and 200 MB per pass, signature compared with the declared format (an executable renamed `.pdf` is refused), pinned SHA-256 fingerprint, sequential requests, User-Agent without name or email, nothing behind a login.
- **Files treated as data.** Scripts run with `python -I`, one folder per download, never opened in software that runs macros.
- **Hostile files are inert.** The `vbaProject.bin` of the `.docm` and `.pptm` files is only an empty OLE header. The XXE entity targets a file that does not exist. Entity expansion caps at 100,000 characters. Archives reach at most 104 MiB uncompressed. External relationships target private or cloud-metadata addresses: a parser must never follow them. The archive with `..` paths must not be extracted with a naive tool.
- **The SSRF list is never visited**, not by a script, not by a test, not in a browser.

## 10. Proposals for the product reference (not applied)

**Q-4, composition of the corpus.** Proposed answer: the corpus is this folder, and the N-1 evaluation set is a named subset of it. Short texts under CC0, CC BY and CC BY-SA are committed with their attribution (`LICENSE.md`); binaries are downloaded by `make reading-fetch`, with a SHA-256 fingerprint, from sources with verified licences. Nothing prevents redistributing them, but their size keeps them out of git. The Licence Ouverte 1.0 has been accepted since 2026-12-03 (§5).

**N-1, proposed adjustments:**

1. Replace OpenStax with the sources actually used (Wikipedia, Wikisource, Zenodo, HAL and DUMAS, data.gouv.fr, NIST), since OpenStax PDFs exceed the 20 MB cap.
2. Add to the criterion: one expected result per document (today and target), checked at no cost by `make reading-check`.
3. Fix the evaluation set at these 13 documents, covered by the corpus:

| Document | Format | Language | Size | Case |
|---|---|---|---|---|
| `wp-fr-cycle-de-l-eau` | Markdown | fr | 16 k chars | headings, lists |
| `wp-en-water-cycle` | text | en | 18 k chars | plain text |
| `datagouv-fr-programme-maternelle-pdf` | native PDF | fr | 26 p. | official curriculum |
| `nist-en-sp1270-pdf` | native PDF | en | 86 p., 225 k chars | long, close to the cap (N-8) |
| `acl-en-bert-pdf` | native PDF | en | 16 p. | two columns, tables |
| `hal-fr-magnetostatique-pdf` | native PDF | fr | 41 p. | formulas |
| `zenodo-en-model-cards-pdf` | slides PDF | en | 23 p. | slides, one page skipped |
| `gen-fr-pdf-wikisource-scans` | scanned PDF | fr | 5 p. | real scans, ground truth |
| `gen-fr-pdf-wikisource-sandwich` | PDF with OCR layer | fr | 3 p. | faulty OCR layer |
| `research-vector-text-pdf` | vectorized PDF | fr | 2 p. | vectorized text (synthetic) |
| `ws-en-calculus-made-easy-p029` | JPEG | en | 1 page | image, textbook, ground truth |
| `datagouv-fr-si-vaccin-docx` | DOCX | fr | 3 p. | translated styles, table, notes |
| `zenodo-fr-latour-norme-pptx` | PPTX | fr | 6 slides | short slides |

4. For N-2, count the 19 validated Wikisource pages as the "hand-transcribed OCR pages": human annotation then focuses on the 100 questions.
