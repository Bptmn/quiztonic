# Study of QuizTonic's input formats

> **Status as of 2026-12-04:** historical — the quick wins and decisions D-A to D-E are applied, and OCR has shipped (C-36) at a cost per page three times higher than the estimate here, measured on real pages ([`OCR.md`](../../evals/results/OCR.md)). DOCX and PPTX remain to be done ([ingestion.md](../ingestion.md#upload-formats)); sections 1 and 2 describe the product as of 2026-12-02. Since then: Word and PowerPoint files have shipped (F-39, DESIGN 0.33; see [status.md](../status.md)).

| | |
|---|---|
| **Date** | 2026-12-02 |
| **Status** | Study. Quick wins QW1 to QW7 (§7.1) have shipped (PRD 0.11, DESIGN 0.12). Decisions D-B to D-E are carried into the PRD (0.12 and 0.13) and DESIGN (0.13 and 0.14). The rest of P1 is not implemented. Sections 1 and 2 describe the state of the base commit. |
| **Base** | branch `feat/mvp`, commit `6a20603`, PRD 0.10, DESIGN 0.11 |
| **Paid measurements** | about $0.06 in all (OpenRouter, synthetic fixtures only, no personal document sent) |

## Summary

1. **Today**, QuizTonic accepts text and Markdown in JSON, and PDFs with a text layer as uploads. Any other file (DOCX, PPTX, image, `.md`) gets a 415 that talks about the PDF signature.
2. **The real case `hf-agents-course.md.pdf` is not a scan.** Its text is drawn as vector outlines: 1,300 glyph-sized paths per page, and only 193 extractable characters over 9 pages. The 50-character threshold discards 7 pages, and the API answers with a 422 `document_too_short` that says nothing about the cause.
3. **The current extraction has other blind spots**, all reproduced on fixtures. Short slide titles are thrown away. A rotated page outputs its lines in reverse order. A PDF without a ToUnicode table silently loses its accents. An existing poor-quality OCR layer is taken as is. Columns get mixed and form values disappear.
4. **A page can be diagnosed in a few milliseconds with pypdfium2**, already present: glyph-sized paths, area covered by images, invisible text, control characters, plausible words. These signals are enough to route each page to the text layer or to a vision model.
5. **Per-page vision via OpenRouter meets the deadline and costs little.** Measured on 8 synthetic pages and 5 models: $0.0004 to $0.0007 per page, 1.3 to 3.6 s median latency, and 1.7 to 4.7 s for 8 pages in parallel. The text comes out without error on readable pages. The model remains to be chosen on annotated real pages (N-2), because these fixtures are too clean to separate the models. Two models fail on a page lying sideways.
6. **Recommendation:** ship the quick wins first (§7.1, about one day, zero cost), then in P1 the page audit, vision OCR (F-35, F-36) and the DOCX and PPTX adapters. Docling, MarkItDown and local OCR are not worth their weight for a $20-a-month instance.

**Decisions (maintainer)**

- **D-A.** Error for PDFs without enough text: reuse `pdf_no_text_layer` with the list of pages, or create a new code? **Decided: reuse**, shipped with the quick wins (§7.1).
- **D-B.** Keep D13 (page-by-page vision) rather than OpenRouter's `mistral-ocr` engine? **Decided: keep D13** (PRD 0.13, C-24); the engine serves as a control in the OCR benchmark.
- **D-C.** Add DOCX and PPTX in P1, with python-docx and python-pptx (MIT) rather than MarkItDown? **Decided: yes** (F-39, [ingestion.md](../ingestion.md#upload-formats) and C-23).
- **D-D.** Exclude YouTube, audio and video, spreadsheets and asynchronous jobs from v1? **Decided: yes** ([product.md](../product.md#41-non-goals-of-v1), and Q-14).
- **D-E.** Approve the proposed PRD and DESIGN changes (§8). **Decided: yes**, applied (D13 and C-24 after D-B).

---

## 1. What QuizTonic accepts today

### 1.1 Inputs

| Input | Endpoint | Code |
|---|---|---|
| Plain text or Markdown, in a JSON `{source: {type, text}, options}` | `POST /v1/quizzes` | [routes.py](../../src/quiztonic/api/routes.py) (`create_quiz`), [schemas.py](../../src/quiztonic/api/schemas.py) (`TextSourceIn`, `type ∈ {text, markdown}`, unknown fields refused) |
| PDF in `multipart/form-data` (`file`, `options` as JSON) | `POST /v1/quizzes/from-file` | [routes.py](../../src/quiztonic/api/routes.py) (`create_quiz_from_file`, bounded read `_read_limited`) |
| Demo page | `GET /demo` | [demo.py](../../src/quiztonic/api/webapp.py) served `static/demo.html` (the page of that time, replaced by the web app of C-67). The PDF tab only accepts `application/pdf,.pdf`; the text tab **always** sends `type: "markdown"`. No field lets you load a `.md` or `.txt` file. |

The domain sources form a sum type `TextSource | PdfSource` ([sources.py](../../src/quiztonic/ingestion/sources.py)). Ingestion runs in a thread (`anyio.to_thread.run_sync`, [service.py](../../src/quiztonic/service.py)) and consumes the same 120 s budget as generation ([architecture.md](../architecture.md#request-flow)).

### 1.2 Ingestion chain

1. **Signature.** The file must start with `%PDF-`, otherwise 415 ([pdf.py](../../src/quiztonic/ingestion/pdf.py), `extract_pdf_pages`). Neither the extension nor the `Content-Type` is taken into account: this complies with [ingestion.md](../ingestion.md#pdf).
2. **Caps.** The size is bounded on read and then checked (20 MB). The number of pages is read on opening (100 at most).
3. **Extraction.** For each page, pypdfium2 calls `get_textpage().get_text_bounded()`, then removes PDFium's hyphenation markers (`\x02`, `U+FFFE`). A page with **fewer than 50 non-whitespace characters** (`MIN_PAGE_CHARS`) is `None` and counts as skipped.
4. **Assembly.** If all pages are skipped, the API returns 422 `pdf_no_text_layer`. Otherwise each kept page is normalized ([normalize.py](../../src/quiztonic/ingestion/normalize.py): NFKC, apostrophes, control characters removed, hyphenated words rejoined, single line breaks merged), then the pages are joined with `\n\n`. Each `Page` carries `origin="text_layer"`.
5. **Length.** The assembled text must be between 500 and 250,000 characters (`_check_length`).
6. **Sections and passages.** A PDF forms a single section; a Markdown file is split by ATX headings. Passages are 1,200 characters with an overlap of 150; each carries its start and end page and its `origin` ([segment.py](../../src/quiztonic/ingestion/segment.py)).
7. **Language.** py3langid votes over 5 windows; anything that is neither `fr` nor `en` becomes `other` ([language.py](../../src/quiztonic/ingestion/language.py)).
8. **Report.** A skipped page adds the `pages_skipped` warning, **without the page numbers**: `skipped_pages` only appears in the LangSmith trace ([service.py](../../src/quiztonic/service.py), `_target_language` and `_summarize_document`).

### 1.3 Limits ([config.py](../../src/quiztonic/config.py), `Limits`)

| Limit | Default | Setting | Error |
|---|---|---|---|
| File size | 20 MB | `QUIZTONIC_LIMITS__MAX_FILE_MB` | 413 `payload_too_large` |
| PDF pages | 100 | `…__MAX_PAGES` | 413 `too_many_pages` |
| Characters after extraction | 250,000 | `…__MAX_CHARS` | 413 `document_too_long` |
| Minimum characters | 500 | `…__MIN_CHARS` | 422 `document_too_short` |
| Characters per page for a page to count | 50 | constant `MIN_PAGE_CHARS` (not configurable) | page skipped, `pages_skipped` warning |

### 1.4 What works, what breaks, and how

The results below were obtained by calling `ingest()` locally on the repository fixtures, on the fixtures of this study (§2.3) and on the real documents (§2.1, §2.2). No paid call was made for this table.

| Input | Result | HTTP code and message |
|---|---|---|
| Text or Markdown of 500 characters or more | ✅ OK. Markdown is split by headings. | — |
| Empty or too short text | ❌ refused | 422 `document_too_short`: "The document has N characters, below the minimum of 500." |
| HTML pasted into the text field | ⚠️ accepted, but the tags stay in the text and therefore in the passages and citations | — |
| `source.type` other than `text`/`markdown` | ❌ refused | 422 `validation_error` |
| Native PDF (Word, LaTeX, browser…) | ✅ OK, passages located by page | — |
| PDF of PowerPoint slides | ⚠️ accepted, but slides with fewer than 50 characters are **thrown away even though their text is complete**. Real 35-slide document: 6 pages skipped, 3 of them with real text (16 to 44 characters). Fixture of 3 short slides: **422 `pdf_no_text_layer`**, even though the text was there. | — or 422 |
| Mixed PDF (scanned pages and text pages) | ⚠️ scanned pages skipped, `pages_skipped` warning without the numbers | — |
| Scanned PDF | ❌ refused | 422 `pdf_no_text_layer`: "None of the N pages of the PDF has a text layer (scanned document?)." |
| **PDF with vectorized text (real case)** | ❌ refused, **misleading message** | 422 `document_too_short`: "The document has 193 characters, below the minimum of 500." |
| Scanned PDF with an existing poor-quality OCR layer | ⚠️ accepted: the faulty OCR ("Là cellulc cst l'unítë…") is the source of the questions and citations | — |
| PDF without a ToUnicode table | ⚠️ accepted: PDFium returns `\x01` for glyphs without a Unicode value (here, all accented letters) and normalization removes them **without reporting anything** ("l'unit de base"). Depending on the font, gibberish can also result. | — |
| Two-column PDF | ⚠️ accepted, but if the content stream draws line by line, the two columns get mixed: "Les volcans se forment là où Les séismes libèrent l'énergie" | — |
| PDF with a rotated page (`/Rotate 90`) | ⚠️ accepted, but `get_text_bounded()` returns **the lines in reverse order**. Resetting the rotation to 0 before extraction fixes the order (verified). | — |
| Form PDF (AcroForm) | ⚠️ the field values are missing ("la mitochondrie", "l'ADN" lost). `init_forms()` then `page.flatten()` recovers them (verified). | — |
| Headers, footers, footnotes | ⚠️ kept and interleaved between pages ("Page 2 sur 4", repeated header). Moderate noise. The design plans their removal in P1 ([ingestion.md](../ingestion.md#normalization)). | — |
| Figure containing text (diagram, screenshot) | ⚠️ the figure's text is lost, only the caption remains. In the fixture, the facts "2 ATP et 2 NADH" exist only in the figure. | — |
| Password-encrypted or corrupt PDF | ❌ refused | 422 `pdf_unreadable`: "The PDF could not be opened (it may be encrypted, password-protected or corrupt)." |
| PDF of more than 100 pages | ❌ refused | 413 `too_many_pages` |
| File over 20 MB | ❌ refused | 413 `payload_too_large` (middleware or bounded read) |
| DOCX, PPTX, ODT, EPUB, image, `.md`, `.txt` sent as a file | ❌ refused | 415 `unsupported_media_type`: "The file does not start with the PDF signature '%PDF-'." The message does not say which formats are accepted. |

All these refusals happen before the embeddings, so with no LLM cost.

### 1.5 What the PRD and DESIGN plan

The PRD requirements are now in [product.md](../product.md); the DESIGN sections cited are now in [ingestion.md](../ingestion.md) (§4), [development.md](../development.md) (§19) and [decisions.md](../decisions.md) (C-n).

- **F-1, F-2 and F-3 (P0)**: text, Markdown and PDF with a text layer. Pages without text in a mixed PDF are skipped "with a warning in the report". Each passage carries its `origin` (`text_layer` or `ocr`).
- **F-4 (P0)**: the caps in the table above, plus a cap on OCR'd pages (F-35).
- **F-6 (P1)**: web URL with SSRF protection.
- **F-35 (P1)**: OCR of pages without a text layer by a **vision model via OpenRouter** (decision D13), page-by-page detection, pages in parallel within the deadline, at most 30 OCR'd pages *(default choice)*, cost counted, CER ≤ 3% ([product §10.3](../product.md#103-v1-targets-revisable-after-the-benchmark-end-of-iteration-1)).
- **F-36 (P1)**: PNG, JPEG and WebP images, one image counting as one page, with a 422 `no_text_detected` for an image without text.
- **[product §4.1](../product.md#41-non-goals-of-v1)**: fine extraction of tables, formulas and diagrams is not a v1 goal.
- **[ingestion](../ingestion.md#pdf) and C-1**: pypdfium2 (BSD-3/Apache-2.0) because it is fast, has no system dependency, and **renders pages as images** for OCR. PyMuPDF is excluded (AGPL), pdfplumber is judged slow and Docling heavy.
- **[development](../development.md#anchor-points-for-features-not-built-yet)**: `Page.origin` and `Passage.origin` already exist, and the `ocr` task is planned in the routing.

**Gaps found.** The report does not give the numbers of skipped pages, whereas F-2 promises a usable warning. The 50-character threshold serves both as a scan detector and as a filter, which throws away short but complete pages. The PRD and DESIGN say nothing about vectorized text, damaged text layers or rotated pages.

---

## 2. Documents analysed

### 2.1 Real case: `hf-agents-course.md.pdf`

A 9-page A4 PDF produced by the Claude app (`Creator: Claude`) through macOS's PDF printing (`Producer: macOS … Quartz PDFContext`). Audit done with [pdf_page_audit.py](scripts/pdf_page_audit.py):

| Page | Characters extracted | Paths | glyph-sized | Images | Current decision | Proposed route |
|---|---|---|---|---|---|---|
| 1 | 0 | 732 | 670 | 12 (emojis) | skipped | vision |
| 2 | 0 | 1,006 | 971 | 0 | skipped | vision |
| 3 | 0 | 1,147 | 1,097 | 0 | skipped | vision |
| 4 | 27 | 1,330 | 1,275 | 0 | skipped (< 50) | vision |
| 5 | 0 | 932 | 906 | 0 | skipped | vision |
| 6 | 65 | 1,053 | 985 | 0 | kept | vision |
| 7 | 114 | 950 | 872 | 0 | kept | vision |
| 8 | 38 | 1,232 | 1,166 | 1 | skipped (< 50) | vision |
| 9 | 0 | 167 | 150 | 4 | skipped | vision |

**Diagnosis.** Text in a proportional font (the body, the tables) is converted to vector outlines: one path per glyph. Only the code in a monospace font (`CodeAgent`, `get_weather("Paris")`…) remains real text, hence the 27 to 114 characters of pages 4, 6, 7 and 8. Even pages 6 and 7, which "pass" the threshold, have lost almost all their content. The most likely hypothesis is a system font that Quartz cannot embed and therefore draws as outlines; it is not verified. The document is a series of two-column tables, rendered at 150 dpi in about 8 ms per page (JPEG of about 200 KB).

**What would be needed.** All 9 pages would go to vision, at an estimated cost of 9 × $0.0004 to $0.0005, i.e. about $0.004, and about 3 s in parallel. This is not measured: the document is private and was not sent. Before that, two free steps settle this case: an error that names the pages and their cause, and the ability to send **the original Markdown** (the file name shows it was one).

### 2.2 Other real documents (local analysis, content not reproduced)

| Document | Producer | Current result | Finding |
|---|---|---|---|
| Course exported to PDF from Word, 9 pages, about 8,000 characters | Microsoft Word | ✅ OK, 11 passages, `fr`, 85 ms | Images on 7 to 30% of the page area, with no text to extract. No repeated header or footer. |
| Consulting slides exported to PDF from PowerPoint, 35 pages in 16:9, about 12,000 characters | PowerPoint 365 | ⚠️ OK, but 6 pages skipped (2, 4, 5, 6, 12, 28) | 3 title or transition slides with complete text (16 to 44 characters) are wrongly thrown away. The other 3 slides are a single image; one of them is a humorous image with text. **Not everything that contains text deserves OCR**: a value filter is needed after transcription. |
| Course in DOCX, about 35,000 characters, 862 paragraphs | Microsoft Word | ❌ 415 | 7 tables carrying 18% of the text, 9 images, 6 text boxes, header and footer, empty footnotes. Headings have **localized** style identifiers (`Titre1`, `Titre2`), but their internal name remains `heading 1` and `heading 2`, with an `outlineLvl`. To recognize headings, read the style name or `outlineLvl`, never the identifier. No macro, maximum compression ratio of 25. |

### 2.3 Synthetic fixtures (`docs/research/fixtures/`)

They are generated by [make_dirty_pdfs.py](scripts/make_dirty_pdfs.py) from original texts (CC0), with reportlab, Pillow and pypdfium2, already in the dev environment. Vectorized text is obtained by replacing each glyph with its outline (`FPDFFont_GetGlyphPath`), as in the real case. The expected text of each page is in `ground_truth.json`. The scan noise is not seeded: each regeneration gives slightly different images.

| Fixture | Current extraction | Detected by the audit? | Vision (5 models, §5.3) |
|---|---|---|---|
| `vector_text.pdf` | 27 characters (the code only) | ✅ `texte_vectorise` (319 glyph paths) | ✅ full text (CER ≤ 0.5%) |
| `scanned.pdf` (skewed, then sideways) | 0 characters | ✅ `scan` | ✅ skewed page; sideways page missed by 2 models out of 5 |
| `sandwich_bad_ocr.pdf` | faulty OCR accepted | ✅ `texte_illisible` (invisible text on a scan, letter-digit tokens) | ✅ correct text |
| `no_tounicode.pdf` | accents lost | ✅ `texte_illisible` (1.4% control characters) | ✅ accents restored |
| `two_columns.pdf` | columns mixed | ❌ not detected (would need analysis of character positions, §4.3) | ✅ columns in order |
| `figure_with_text.pdf` | figure facts lost | ⚠️ `texte_et_figures` (image on 17% of the page) | ✅ labels and facts transcribed |
| `headers_footers.pdf` | header and footer interleaved | — (detected from one page to the next) | not tested |
| `form.pdf` | values missing | — (detected by reading the form fields) | not tested |
| `rotated.pdf` | lines reversed | — (`get_rotation() ≠ 0`) | not tested |
| `slides.pdf` | 422 `pdf_no_text_layer` | ✅ `texte_court`: keep the text layer | ✅ |

---

## 3. Formats to cover

The target uses are students, trainers, e-learning, HR (onboarding, procedures) and companies (internal documentation). The main customer remains the EdTech or LMS integrator ([product §5](../product.md#5-users), [product.md](../product.md)): it relays what its users upload.

**Frequency**: ●●● very common, ●● common, ● rare (qualitative estimate). **Value for a quiz**: quantity of verifiable facts and quality of the structure. **Difficulty**: effort, dependencies, risks.

| Priority | Format | Likely sources | Frequency | Value | Difficulty | Recommendation |
|---|---|---|---|---|---|---|
| ✅ done | Native PDF | courses, manuals, exported procedures | ●●● | high | — | quick wins §7.1 (short pages, rotation, forms) |
| ✅ done | Text, Markdown (JSON) | integrators, Notion, Obsidian, wikis | ●● | high | — | add `.md`/`.txt` file upload (§7.1) |
| **QW** | `.md`/`.txt` file | Notion, Obsidian or Google Docs exports (native Markdown since 2024) | ●● | high | very low | demo first, then `from-file` with format detection |
| **P1** | PDF from slides | training materials | ●●● | medium (elliptical text) | low | keep short pages; vision for slides made of images |
| **P1** | Scanned or photocopied PDF | handouts, HR archives, old manuals | ●● | high | medium | F-35 by vision |
| **P1** | PDF with vectorized text, or damaged text layer | "print to PDF" from some apps, old PDFs | ● to ●● | high | medium (same chain as F-35) | F-35 widened: detection in §4 |
| **P1** | DOCX | HR, trainers, companies, exported Google Docs | ●●● | high (headings, tables) | low | python-docx (MIT) |
| **P1** | PPTX | training, onboarding | ●●● | medium, high with speaker notes | low | python-pptx (MIT); slide number as page |
| **P1** | Images (photo of course notes, screenshot) | students on mobile | ●● | medium to high | medium | F-36, same chain as F-35; HEIC refused with a clear message |
| **P1** | Web page URL | e-learning, documentation, public wiki | ●● | high | medium (SSRF, extraction) | F-6 with trafilatura (Apache-2.0) |
| P2 | SRT or VTT subtitles, transcripts | e-learning videos, webinars | ●● | medium (spoken, redundant) | low | timestamp as location; it is also the answer to "YouTube" |
| P2 | EPUB | textbooks, books | ● | high, but often beyond 250,000 characters | medium (EbookLib is AGPL and therefore excluded; zip and HTML by hand) | on request, with `focus` |
| P2 | ODT, ODP | French national education, public sector (LibreOffice) | ● | high | medium (odfpy is abandoned: hardened XML by hand) | meanwhile, advise a PDF or DOCX export |
| P2 | LaTeX (`.tex`) | scientific higher education | ● | high (formulas) | medium (pylatexenc, MIT) | accept as plain text meanwhile |
| Later | Audio, video | recorded lectures, podcasts | ●● | medium | high: transcription at $0.0015 to $0.006 per minute, 25 MB and 60 s per call on OpenRouter, does not fit in 120 s beyond a few minutes of audio | only with asynchronous jobs |
| No | YouTube video by URL | e-learning | ●● | medium | high and risky: unofficial API, cloud IPs blocked, terms of service | ask for the subtitle file |
| No | XLSX, CSV | glossaries, FAQs, HR data | ● | low (data rather than written facts) | medium | refuse; a glossary can go through as text |
| No | RTF, Pages, Keynote, e-mails | various | ● | variable | variable | ask for a PDF or DOCX export |
| No dedicated work | Google Docs, Notion | companies, students | ●●● | high | — | they export to DOCX, PDF or Markdown; a Notion zip will come later (zip checks needed) |

---

## 4. Dirty documents: detection and handling

### 4.1 Measurable signals per page

They are all computed by pypdfium2 on the already-open PDF, in about 1 to 10 ms per page, and implemented in [pdf_page_audit.py](scripts/pdf_page_audit.py). The thresholds are starting points, to be calibrated on the N-1 corpus.

| Signal | Measure | What it detects | Proposed threshold |
|---|---|---|---|
| `chars` | non-whitespace characters of the text layer | empty or nearly empty page | 50, but only if the page draws something (see below) |
| `glyph_like_paths` | paths whose bounding box is at most 24 × 24 pt | **vectorized text** | ≥ 100 and more numerous than the characters |
| `image_coverage` | area of image objects relative to the page area (form XObjects included) | scan, figure | ≥ 0.5: scan; ≥ 0.1: figure |
| `invisible_text_objects` | text objects in render mode 3 (invisible) | OCR layer added by a scanner ("sandwich" PDF) | present and image ≥ 0.5: trust the text only if the quality is good |
| `control_ratio` | share of `Cc` characters in the raw text, **before normalization** | glyphs without a Unicode value (ToUnicode missing) | ≥ 1% |
| `replacement_ratio`, `private_use_ratio` | shares of `U+FFFD` and of private-use-area characters | fonts without a Unicode mapping, gibberish | ≥ 2% |
| `letter_ratio` | share of letters among the visible characters | gibberish made of symbols | < 0.5 |
| `plausible_word_ratio` | share of words of 2 to 25 letters, with a vowel and normal casing | alphabetic gibberish | < 0.6 |
| `mixed_token_ratio` | share of tokens that mix letters and digits (`n0yau`, `ce11ule`) | typical errors of an old OCR | ≥ 3% |
| `rotation` | `page.get_rotation()` | rotated page | ≠ 0: reset to 0 before extracting |

**Known limit.** These heuristics do not catch a faulty OCR that produces only plausible words. If the corpus contains any, the next step is a known-word rate, measured on a French and English frequency list of 10,000 words (about 100 KB, under a compatible licence to be checked). Language-based signals only hold for French and English, in line with the PRD (§4.1).

### 4.2 Per-page routing

| Page state | Route | `origin` |
|---|---|---|
| Good text layer, no notable figure | text layer | `text_layer` |
| Good text layer, but an image covers 25% of the page or more, or there are many paths | text layer; optional description of the figures, later | `text_layer` |
| Short text and nothing drawn (title slide, section page) | text layer, **without skipping it** | `text_layer` |
| Vectorized text | vision | `ocr` |
| Scan without a text layer | vision | `ocr` |
| Scan with a good-quality invisible OCR layer | text layer (free) | `text_layer` |
| Scan with a poor-quality invisible OCR layer, or damaged text layer | vision | `ocr` |
| Empty page (no text, no path, no image) | skipped, reported | — |

On the real case, this routing sends all 9 pages to vision. On the real slides, it keeps the 3 short slides and sends the 3 slides made of an image to vision. On the Word PDF, all pages stay on the text layer.

### 4.3 Case-by-case handling

- **Vectorized text.** There is no text layer to repair: only vision reads it. If the page also has a little real text (the code in the real case), we take the transcription of the whole page, so as not to merge two sources on the same page.
- **Scan, photo.** We render the page at 100 or 150 dpi (§5.3) and send it to a vision model with a strict schema `{text, has_text}`. A sideways page is misread by 2 models out of 5: we need either a robust model or a second attempt after rotation when the transcription is empty.
- **"Sandwich" PDF (scan and invisible OCR).** This is the most common case of PDFs scanned by a modern copier. The invisible text is free but of unknown quality: we keep it if it passes the quality thresholds, otherwise we redo the OCR.
- **Damaged text layer** (ToUnicode missing, Type 3 fonts, exotic encodings). We detect it **before** normalization, which today erases the control characters and therefore the evidence of the problem. The page then goes to vision; at a minimum, the report carries a warning.
- **Images that contain text** (diagrams, screenshots). In a page with a good text layer, vision transcribes the labels and can describe the figure (all the models tested returned "Glucose → Pyruvate → Acétyl-CoA" and "2 ATP et 2 NADH"). **Caution:** a figure description is written by the model, not copied from the document. A citation that relies on it does not prove the same thing as a literal citation. Proposal: mark this text with a distinct origin (`description`), exclude it from citations at first, and defer this option until after F-35.
- **Tables.** PDFium's text layer flattens tables line by line, which is often enough for an MCQ (structure is not a v1 goal, [product §4.1](../product.md#41-non-goals-of-v1)). The Markdown produced by vision keeps the table structure. For a DOCX or PPTX, the table is converted to Markdown from its structure, without loss.
- **Multi-column.** Detected zone by zone: on the character boxes (`get_charbox`), a wide empty vertical band crossing most lines signals a gutter. If one is found, either the characters are reordered column by column, or the page is sent to vision. Vision put the columns back in order with all 5 models tested. Low priority: the stream order is often correct.
- **Repeated headers and footers.** The first and last lines of each page are compared after replacing digits with `#`. A line present on at least half the pages (and 3 at minimum) is removed and its removal reported. On the real documents, the gain is small (a single repeated line over 35 slides); measurement on the N-1 corpus will decide.
- **Footnotes.** Kept: they are facts. Their position at the end of the page is enough.
- **Rotated pages.** Call `page.set_rotation(0)` before `get_textpage()` (verified on the fixture). The fix is one line.
- **Forms.** Call `pdf.init_forms()` before loading the pages, then `page.flatten()` (verified). Only needed if the PDF has an AcroForm; this is rare in courses.

### 4.4 Provenance of citations

- Provenance already exists per page (`Page.origin`, `Passage.origin`). A page transcribed by vision becomes a `Page(origin="ocr")`, and each passage inherits the origin of its first page.
- **Case to fix:** a passage that overlaps a `text_layer` page and an `ocr` page today carries only the origin of its first page ([segment.py](../../src/quiztonic/ingestion/segment.py), `build_passages`). Proposal: a `mixed` origin, or splitting at boundaries between pages of different origins; splitting is simpler for citations.
- For other formats, the location changes nature: slide number for a PPTX, heading path for a DOCX or a web page, timestamp for subtitles, URL for the web. §6.2 proposes generalizing `Page` accordingly.

---

## 5. The means: tools and state of the art (late 2026)

The information in this section was checked on the web on 2026-12-02 (sources in the appendix). "nv" means not verified.

### 5.1 Benchmarks

- **OmniDocBench** (v1.6, leaderboard updated up to 2026-11-26; a v1.7 is announced). Overall score: Sangfor-OCR 97.1, PaddleOCR-VL-1.6 96.3, MinerU2.5-Pro 95.8, **Gemini 3 Flash 92.6**, dots.ocr 90.8, Qwen3-VL-235B 89.8, GPT-5.2 86.6, olmOCR 85.7, Mistral OCR (2025 version) 85.7, Marker 78.4. Docling, MarkItDown and Unstructured are not listed.
- **olmOCR-Bench** (Hugging Face leaderboard): OXR-1.0 87.8, Chandra 2 85.8, dots.ocr 1.5 83.9, olmOCR 2 82.4, PaddleOCR-VL 80.0, Marker 76.1, Mistral OCR 72.0.
- **Successors.** PureDocBench (arXiv, May 2026, revised in September) considers OmniDocBench saturated; the best scores about 80 there (GLM-5.3-Flash 79.7, Gemini 3.6 Flash 78.3, Claude Opus 5 77.1). ParseBench (LlamaIndex, 2026) puts LlamaParse at the top and Docling at the bottom.
- **What it means for QuizTonic.** OCR specialists (PaddleOCR-VL, MinerU, dots, Chandra) dominate, but they need a GPU or have restrictive licences. Among general-purpose models callable by API, Gemini Flash ranks best. **No public benchmark scores Claude Haiku or OpenRouter's small cheap models**: we will have to measure ourselves (N-2).

### 5.2 Comparison of options

Costs per A4 page. Weight: what the option adds to the Docker image (today `python:3.14-slim` with pypdfium2).

| Option | Quality | Cost per page | Latency | Licence | Docker weight | Privacy |
|---|---|---|---|---|---|---|
| **pypdfium2** (in place) | perfect on a good text layer, nil without one | 0 | ~1 ms per page for extraction, ~8 ms for rendering at 150 dpi (measured) | BSD-3 / Apache-2.0 | ~4 MB, already there | local |
| pypdf, pdfplumber, pdfminer.six | text layer only; pdfplumber handles tables better | 0 | pypdf average; pdfplumber 40 to 110 ms per page | BSD-3, MIT, MIT | small | local |
| **Vision LLM via OpenRouter** (D13) | exact transcription on readable pages (measurement §5.3); Gemini 3 Flash at 92.6 on OmniDocBench | **$0.0004 to $0.0007** (measured) | 1.3 to 3.6 s per page, in parallel | API | **0** | page sent to the provider; `data_collection: deny`, ZDR possible |
| `mistral-ocr` engine of OpenRouter's PDF plugin | specialized; 85.7 on OmniDocBench for the 2025 version, no public score for the current version (OCR 4.1) | **$0.002** plus tokens (measured) | 1.4 s for 2 pages (measured) | API | 0 | PDF sent to Mistral via OpenRouter |
| Mistral OCR direct | same | $0.004 ($0.002 in batch, nv) | nv | API | 0 | outside the single gateway (contrary to D12) |
| Docling | good structure (headings, tables), multi-format | 0 | CPU: 0.4 to 0.6 s per page according to the technical report (configuration nv) | MIT code, weights nv | **over 1 GB** (torch and models, order of magnitude nv) | local |
| MarkItDown | simple conversion to Markdown; PDF via pdfminer, worse than pypdfium2 | 0 | fast | MIT | medium: magika (onnxruntime), and pandas for XLSX | local, except the Azure extra |
| Unstructured (open source) | multi-format | 0 | nv | Apache-2.0 | heavy depending on extras | local |
| Unstructured (API) | same | $0.002 to $0.03 | nv | API | 0 | third party |
| marker, Chandra (Datalab) | very good (olmOCR-Bench 76 to 86) | 0 locally | GPU required for quality | Apache-2.0 code, but **weights under a modified OpenRAIL licence, restricted for commercial use** | heavy | local |
| MinerU | excellent (95.8 in the Pro version) | 0 | CPU possible (ONNX), slow | in-house licence derived from Apache, nv | 0.8 to 2 GB of models | local |
| PaddleOCR-VL, olmOCR, DeepSeek-OCR, dots.ocr | among the best | 0 | **GPU required** | Apache-2.0 (dots: separate agreement, nv) | several GB | local, or third-party API (olmOCR on DeepInfra) |
| Tesseract | fair on clean printed text, weak on complex layouts, no figures | 0 | ~1 to 3 s per page on CPU (order of magnitude nv) | Apache-2.0 | ~30 to 40 MB with `fra` and `eng` (nv) | local |
| RapidOCR | fair, better than Tesseract on screenshots (nv) | 0 | CPU via onnxruntime, nv | Apache-2.0 | 27 MB wheel, plus onnxruntime and the models | local |
| LlamaParse, Reducto, Azure DI, Google Document AI, AWS Textract | good to very good | $0.001 to $0.05 | variable | API | 0 | third party, outside OpenRouter |

### 5.3 Measurement made: vision via OpenRouter

[vision_ocr_probe.py](scripts/vision_ocr_probe.py), raw results in `docs/research/results/`. The 8 fixture pages (skewed scan, sideways scan, vectorized text, bad existing OCR, missing ToUnicode, two columns, text with diagram, short slide) are rendered at 150 then 100 dpi. Each call uses a strict JSON schema and `data_collection: deny`. A model's 8 pages are sent in parallel. The CER is computed after normalizing whitespace and Markdown, on the 6 readable pages excluding the diagram; the diagram page is judged on the presence of the facts.

| Model | Cost per page at 150 dpi | at 100 dpi | Median latency | 8 pages in parallel | CER of readable pages | Sideways page | Diagram facts |
|---|---|---|---|---|---|---|---|
| `anthropic/claude-haiku-5.5` | $0.00042 | ≈ $0.00024 (estimated) | 2.7 s | 3.0 s | 0% | ✅ | ✅ |
| `google/gemini-3.1-flash-lite` | $0.00051 | $0.00051 (flat token count per image) | 1.7 s | 2.9 s | 0% | ✅ | ✅ |
| `mistralai/mistral-small-2603` | $0.00040 | $0.00027 | 1.3 s | 1.7 s | ≤ 0.3% | ❌ empty at 150 dpi, ✅ at 100 dpi | ✅ |
| `qwen/qwen3-vl-30b-a3b-instruct` | $0.00042 | $0.00024 | 3.6 s | 4.7 s | 0% | ✅ | ✅ |
| `openai/gpt-5.4-nano` | $0.00071 | $0.00042 | 2.1 s | 2.5 s | ≤ 0.5% | ❌ CER of 72 to 77% | ✅ |

**Reading.**

- The cost is about $0.0005 per page. OCR'ing the 30 pages of the F-35 cap therefore costs about $0.015, the equivalent of 8 questions delivered at $0.0019. A 10-question quiz on 10 scanned pages goes from about $0.019 to about $0.024 (+25%).
- The latency is about 3 s per wave of parallel pages. With 10 simultaneous calls, 30 pages make 3 waves, i.e. about 10 s. This is compatible with the 120 s deadline, but generation alone already has a p95 of 84 to 114 s ([development.md](../history.md#early-risks-and-what-was-found)). **OCR must have its own time budget** (see §6.3).
- **The fixtures are too clean to rank the models**: the font is sharp and the noise light, so 4 models out of 5 make 0% errors. Only the sideways page separates them. Choosing the model requires annotated real pages (N-2): photos of course notes, copier scans, tables, handwriting.
- **Haiku 5.5 goes through the maintainer's Anthropic key (BYOK).** OpenRouter then returns `cost: 0`, and the real cost is in `cost_details.upstream_inference_cost`. The script accounts for it since the last run, but the first two result files show $0 for Haiku. Haiku 5.5 does not accept `temperature`: with `require_parameters: true`, sending it gives a 404 "No endpoints found"; the same is true of gpt-5.4-nano.
- **A vision model can invent text.** This risk is not measurable on clean fixtures. The safeguards are the strict schema with `has_text`, temperature 0 when the model accepts it, the CER on N-2, and the `ocr` origin visible in citations.

### 5.4 OpenRouter's `mistral-ocr` engine, revisited

D13 had set it aside because it would not return "a transcription located by page usable for citations". **The test of 2026-12-02 qualifies this point.** On `scanned.pdf` (2 pages), the message's `file` annotation returns a `content` array containing one text part per page, framed by `<file name=…>` and `</file>`. The measured cost is $0.00404 for 2 pages ($0.002 per page plus $0.00004 of tokens), in 1.4 s.

We still recommend **keeping D13**, for four reasons:

1. This per-page structure **is not documented**: the docs describe no per-page organization, and a silent change would break citations.
2. The engine costs **4 to 5 times more** than the vision models measured ($0.002 against about $0.0005 per page).
3. It processes the whole PDF: the pages to OCR would have to be extracted into a new PDF (`PdfDocument.new()` and `import_pages`).
4. We lose the choice of model by benchmark (F-38). The engine remains a good fallback to evaluate on N-2 if tables or formulas matter.

One point in its favour, noted when rereading the raw results: on the sideways page of `scanned.pdf`, which two vision models out of five miss, the start of the engine's transcription is correct (only the first 160 characters were kept).

### 5.5 Verdict on the tools

- **PDF: keep pypdfium2 (C-1 confirmed).** It exposes everything the audit needs: object types, boxes, text render mode, fonts, rotation, forms and rendering to an image. No other tool offers more for zero image cost.
- **Difficult pages: vision via OpenRouter (D13 confirmed).** It adds zero bytes to the Docker image, costs about $0.0005 per page, meets the deadline, and also yields figures and tables.
- **DOCX and PPTX: python-docx and python-pptx (MIT, on lxml).** They are light, give control over headings, tables, slide notes and provenance, and add only a few MB (lxml, order of magnitude nv). We advise against MarkItDown, which would pull in magika and onnxruntime without doing better; Docling and Unstructured are too heavy for the instance.
- **Web: trafilatura** (Apache-2.0 since version 1.8; version 2.4.0 of 2026-11-23) behind an anti-SSRF httpx client. html2text is excluded (GPL-3.0).
- **Local OCR (Tesseract, RapidOCR)**: only as a "confidential mode" if an operator refuses to send pages to a third party. This is not a need today.

---

## 6. Target ingestion architecture

```mermaid
flowchart LR
    U[Upload or JSON] --> S{Signature}
    S -->|%PDF-| P[PDF: per-page audit]
    S -->|PK + Content_Types| O[DOCX / PPTX]
    S -->|PNG, JPEG, WebP| I[Image = 1 page]
    S -->|UTF-8 without NUL| T[Text / Markdown]
    S -->|other| E[415 + accepted formats]
    P -->|good text layer| L[Native text]
    P -->|vectorized, scan, damaged| V[Render + vision, in parallel]
    I --> V
    O --> L
    T --> L
    L --> D[Document: pages, sections, passages, origin]
    V --> D
```

### 6.1 Format detection by signature

A small in-house detector of about twenty rules is enough for an allowlist, and costs less than Magika (Apache-2.0, but it pulls in onnxruntime, about a 16 MB wheel plus its dependencies).

| Signature | Format |
|---|---|
| `%PDF-` | PDF |
| `PK\x03\x04` and `[Content_Types].xml` declaring `word/document.xml`, `ppt/presentation.xml` or `xl/workbook.xml` | DOCX, PPTX or XLSX (XLSX refused) |
| `PK` and a first `mimetype` entry equal to `application/vnd.oasis.opendocument.*` or `application/epub+zip` | ODT, ODP, EPUB (P2) |
| `\x89PNG`, `\xFF\xD8\xFF`, `RIFF....WEBP` | PNG, JPEG, WebP |
| `ftypheic` | HEIC: 415 asking for a JPEG |
| decodable as UTF-8 (or UTF-16 BOM), no NUL byte | text: Markdown if the extension is `.md` or if there are ATX headings, plain text otherwise; `WEBVTT` or SRT timestamps give subtitles (P2) |
| everything else | 415, with the list of accepted formats in the message |

The extension is only a hint, used only to tell Markdown from plain text. The declared `Content-Type` is ignored, as today.

### 6.2 Common intermediate representation

We keep `Document`, with three changes:

- `source_type`: add `docx`, `pptx`, `image`, `url`, then `subtitles`.
- **Location**: `Page` becomes a generic location unit. It can be a PDF page number, a slide number, an image index, then a timestamp. The label changes with the type ("p. 3", "slide 3"), and `Section` carries the heading path of DOCX files and web pages.
- **Origin**: `text_layer` (text layer of a PDF or native structure of a DOCX, PPTX or HTML), `ocr` (transcription by vision), then later `description` for figure descriptions, which citations do not use at first.

Each adapter produces a list of `(location, text, origin)`. Normalization, sections, passages and language remain common. Citations thus keep the same contract, whatever the format.

### 6.3 Per-page routing and time budget

1. **Extraction and audit** (thread, CPU): text, signals and route of each page, in a few milliseconds per page.
2. **Cap**: if more than 30 pages go to vision, the API answers 413 before any spending (F-35), with the number of pages concerned.
3. **OCR** (async, httpx or `ChatOpenRouter`): JPEG rendering at 100 or 150 dpi, parallel calls under a semaphore (10 by default), model chosen by the routing's `ocr` task.
4. **Own budget**: for example 25 s for the whole OCR phase. A page that has not completed within this time is reported (`pages_ocr_failed`) and the quiz is built on the rest, like a partial delivery. A page empty after transcription (`has_text: false`) is reported, without an error.
5. **Report**: OCR'd, skipped and failed pages with their numbers, and the OCR cost separately (F-17).

### 6.4 Synchronous or asynchronous jobs?

| Document | OCR (10 simultaneous calls, ~3 to 5 s per wave) | Generation (measured p95) | Total | Fits in 120 s? |
|---|---|---|---|---|
| 10 scanned pages | 1 wave, 3 to 5 s | 84 to 114 s | 87 to 119 s | yes, just barely at p95 |
| 30 scanned pages (cap) | 3 waves, 10 to 15 s | 84 to 114 s | 94 to 129 s | not always: the OCR budget is needed, or fewer questions |
| 100 scanned pages | 10 waves, 30 to 50 s | 84 to 114 s | 114 to 164 s | no |
| 1 h of audio | transcription in chunks, unknown latency | — | — | no |

**Recommendation.** Keep D1 (synchronous) with the 30 OCR'd pages cap and the OCR budget. Asynchronous jobs (`POST /v1/jobs`, then polling or webhook) are only worth it if integrators ask for large scans or audio. It is a change of contract and of operations (temporary storage, cleanup): keep it in P2, as an open question. Lever C-8 (continuous replacement) would also reduce the generation p95 and give OCR back some margin.

### 6.5 Security

| Risk | Control | When |
|---|---|---|
| Malicious PDF: PDFium is C (5 PDFium CVEs fixed in Chrome in 2026, including one remote code execution) | Track pypdfium2 releases. Before the public opening, parse in a disposable subprocess with `RLIMIT_AS`, `RLIMIT_CPU`, a hard timeout, no network, as a non-root user (already the case for the image). | Phase 4 (hardening); the risk already exists |
| Decompression bomb (DOCX, PPTX, EPUB, Notion zip) | Pre-validate the zip before the parser: at most 2,000 entries, 100 MB decompressed **counted on read** (the central directory's `file_size` can lie), a ratio of at most 100 per entry, no nested zip, no absolute path or `..` | with DOCX and PPTX |
| XML (XXE, billion laughs) | lxml with `resolve_entities=False`, without `huge_tree` or network; defusedxml for the standard library; check `pyexpat.EXPAT_VERSION` ≥ 2.7.2 in the image | with DOCX and PPTX |
| Macros, OLE objects, external relationships (remote template: tracking beacon, SSRF) | Refuse `.docm`, `.pptm`, `.xlsm`, and any file containing `vbaProject.bin` or `oleObject*.bin`. Never follow a `TargetMode="External"` relationship. Nothing is executed or downloaded. | with DOCX and PPTX |
| Image bomb | `Image.MAX_IMAGE_PIXELS` set (for example 50 Mpx), `DecompressionBombWarning` turned into an error, resizing before sending to the model | with F-36 |
| SSRF (URL) | Resolve the name, refuse private, local, link-local and metadata IPs (`169.254.169.254`, `fd00:ec2::254`), IPv4 in IPv6 and NAT64, then **connect to the validated IP** (against DNS rebinding). Revalidate each redirect (3 at most), cap the streamed size (5 MB) and the time (10 s), accept only HTML or text, ignore proxies from environment variables. | with F-6 |
| Prompt injection in a document or in the OCR'd text | The document remains data (F-30). The OCR prompt explicitly says not to follow instructions on the page. | with F-35 |
| Licences | Block GPL or AGPL dependencies in CI (html2text, EbookLib, PyMuPDF). | now |

---

## 7. Phased recommendation

### 7.1 Quick wins (about one day in all, zero cost, no new dependency)

**Shipped on 2026-12-02.** On the real case, the 422 now says: "Only pages 6, 7 of 9 have a usable text layer (193 characters, below the minimum of 500). Pages 1-5, 8, 9 have their text drawn as vector shapes, as in some print-to-PDF exports. Send a PDF exported with its text layer, or the text itself as plain text or Markdown to POST /v1/quizzes." The advice does not mention DOCX, which is not yet accepted.

| # | Change | Effort | Effect | Risk |
|---|---|---|---|---|
| QW1 | **Clear error for a PDF without enough text.** When the kept text falls below `min_chars` and pages were skipped, answer 422 `pdf_no_text_layer` naming the pages and their likely cause (text drawn as shapes, or image) and what to do: for example "Only pages 6–7 have a usable text layer (193 characters). Pages 1–5, 8, 9 have their text drawn as vector shapes (print-to-PDF export). Send the source file (Markdown, DOCX) or a PDF exported with text." | 2 to 3 h with tests | The real case becomes understandable. | The meaning of the code widens ("not enough text layer"): to be documented ([api.md](../api.md#errors)). The alternative is a new code `pdf_text_insufficient`. |
| QW2 | **Numbers of skipped pages in the report**, in addition to the `pages_skipped` warning | 1 h, plus the OpenAPI snapshot | The integrator knows which pages are missing (F-2). | Additive contract change |
| QW3 | **Stop throwing away short pages with no drawing.** The 50-character threshold applies only to pages that contain glyph paths or images. | 1 to 2 h | Title slides are kept (3 real slides out of 35). The `slides.pdf` fixture is only 131 characters: it goes from `pdf_no_text_layer` to `document_too_short`, not to a quiz (corrected after implementation). | Almost none |
| QW4 | **Demo: load a `.md` or `.txt` file.** The browser reads the file (`FileReader`) and sends it as JSON to `/v1/quizzes` (`markdown` or `text`); the file tab accepts `.pdf,.md,.markdown,.txt`. | 1 to 2 h, no server-side change | The real case goes through its original Markdown, for free. | None |
| QW5 | **Rotated pages**: `page.set_rotation(0)` before extraction | 30 min and a test | Lines in the right order | None |
| QW6 | **Damaged text layer**: count control characters before normalization and add a `text_layer_damaged` warning with the pages | 1 h | Lost accents are no longer silent. | False positives to watch (1% threshold) |
| QW7 | **415 message**: list the accepted formats | 15 min | Better integration experience | None |

### 7.2 P1 (PRD iteration 2)

| Step | Content | Effort | Cost per document | Risks |
|---|---|---|---|---|
| P1-a. PDF audit and OCR (F-35 widened) | Signals of §4.1, routing of §4.2, rendering at 100 or 150 dpi, parallel vision with a strict schema, 30-page cap, OCR budget, `origin="ocr"`, OCR cost in the report, `ocr` task validated at startup (image capability and structured output) | 3 to 5 days | ~$0.0005 per OCR'd page (measured); 0 for a native PDF | Invented text (CER on N-2), sideways page (model choice and second attempt), p95 beyond 120 s (OCR budget, C-8), pages sent to the provider (like the text today; ZDR possible) |
| P1-b. OCR benchmark | About twenty annotated real pages (N-2): copier scans, mobile photos, tables, vectorized text, sideways page; CER and cost per page for 4 or 5 models, with F-38 and the `mistral-ocr` engine as a control | 1 to 2 days of annotation, then ~$0.10 of measurement | — | Openly licensed pages to find (Q-4) |
| P1-c. Images (F-36) | Same chain, one image counting as one page, pixel and size caps, 422 `no_text_detected` | 1 day after P1-a | ~$0.0005 per image | HEIC (iPhone photos): 415 with a clear message; Safari generally converts to JPEG on upload (nv) |
| P1-d. Signature detection and safe zip | §6.1 and the controls of §6.5; `from-file` also accepts `.md` and `.txt` | 1 day | 0 | Low |
| P1-e. DOCX and PPTX | python-docx and python-pptx: headings by style name or `outlineLvl`, tables in Markdown, text boxes, slide notes, slide number as page; embedded images sent to vision only if they have value | 2 to 3 days | 0 (plus vision if images are transcribed) | Text boxes and footnotes poorly covered by python-docx (nv); zip bombs (P1-d) |
| P1-f. URL (F-6) | Anti-SSRF httpx and trafilatura | 2 to 3 days | 0 | SSRF (§6.5), JavaScript-rendered pages not covered |
| P1-g. Headers and footers, columns | Removal of repeated lines ([ingestion.md](../ingestion.md#normalization)); gutter detected, page sent to vision | 1 to 2 days | 0, or vision for column pages | False positives; gain to measure on N-1 before shipping |

**Recommended order:** P1-a, then P1-b, P1-c, P1-d, P1-e, P1-f and P1-g. F-35 settles the real case and all dirty PDFs. DOCX and PPTX have the best value-for-effort ratio among the new formats.

### 7.3 Later (P2)

- Description of figures in pages with good text, with the `description` origin and excluded from citations. Cost: one vision call per page concerned.
- SRT and VTT subtitles, EPUB, ODT and ODP, LaTeX, Notion export zip.
- Asynchronous jobs for large documents and audio (D1 to revise), if demand exists.
- Isolation of parsers in a subprocess (to do in Phase 4, before the public opening).
- Local OCR mode (Tesseract or RapidOCR) if an operator requires it.

### 7.4 What we advise against

- **Docling, MarkItDown or Unstructured as a dependency.** They weigh from a few tens of MB to over a GB, do no better than pypdfium2 and vision on our cases, and one of them (marker) has weights under a restrictive licence.
- **YouTube by URL.** It is an unofficial API, cloud IPs are blocked, and the terms of service are a problem. Better to accept the subtitle file.
- **Audio, video, XLSX** in v1: low value for an MCQ, or incompatible with the synchronous mode.
- **Lowering the 500-character threshold** to let the real case through: the document would remain meaningless. It is the detection that must be fixed.

---

## 8. Proposed changes to the PRD and DESIGN

**Applied on 2026-12-02** in PRD 0.11 to 0.13 and DESIGN 0.12 to 0.14; the justification of D13 and decision C-24 followed D-B. Two clarifications on application: `FileSource` was chosen rather than one type per format ([ingestion](../ingestion.md#sources), now [ingestion.md](../ingestion.md)), and the archive caps return 413 `payload_too_large`.

The section numbers below are those of the former French documents: PRD requirements and decisions are now in [product.md](../product.md) and [decisions.md](../decisions.md); [ingestion](../ingestion.md) is now [ingestion.md](../ingestion.md), §12 [api.md](../api.md), §19 and §21 [development.md](../development.md), §22 [decisions.md](../decisions.md).

### PRD (toward v0.11)

- **F-2**: short pages with no drawing are kept. When the usable text is insufficient because pages have no usable text, the response is 422 `pdf_no_text_layer`, with the page numbers and the cause. The report lists the numbers of the skipped pages.
- **F-35**: widen "page without usable text" to four cases: no text layer, vectorized text, damaged text layer (control, replacement or private-use characters), poor-quality invisible OCR layer. Add an OCR time budget within the F-16 deadline, and failed OCR pages reported without failing the request. Mention the measured cost (about $0.0005 per page in December 2026) and robustness to sideways pages in the benchmark.
- **F-36**: PNG, JPEG and WebP formats; HEIC refused with a conversion message.
- **New F-39 (P1)**: DOCX and PPTX upload. Sections drawn from headings, slide number as location, tables in Markdown, speaker notes included; `.docm` and `.pptm` refused.
- **New F-40 (P1)**: `.md` and `.txt` files accepted as uploads (UTF-8 detection).
- **New F-41 (P2)**: SRT and VTT subtitles (timestamp as location), EPUB, ODT and ODP.
- **N-14**: specify the zip checks (entries, size read, ratio, nesting), the refusal of macros, OLE and external relationships, hardened XML, the image pixel cap, and parser isolation before the public opening.
- **N-1**: add dirty PDFs to the corpus (vectorized text, scans, existing OCR, slides); the fixtures of this study can serve as a base.
- **§4.1**: explicitly exclude YouTube, audio, video and spreadsheets from v1.
- **D13**: complete the justification. The `mistral-ocr` engine does return one text part per page (observed on 2026-12-02, though undocumented), but it costs $0.002 per page against about $0.0005 measured for a vision model, and does not lend itself to benchmarking. The decision is unchanged.
- **New open question Q-14**: asynchronous jobs for documents with more than 30 pages to OCR and for audio, to decide according to integrator demand.

### DESIGN (toward v0.12)

- **§4.1**: extended sum type (`DocxSource`, `PptxSource`, `ImageSource`, `UrlSource`) or `FileSource` with the format detection of §6.1; `source_type` extended.
- **§4.2**: replace the 50-character rule with the audit and the routing table (§4.1 and §4.2 of this study); `set_rotation(0)` before extraction; detection of control characters before normalization; flattening of forms.
- **§4.4**: split passages at boundaries between pages of different origins (`text_layer` and `ocr`).
- **§4.6**: new caps: OCR'd pages (30), pixels per image, OCR budget, zip limits.
- **§12.4**: widen the definition of `pdf_no_text_layer`; add `no_text_detected`; 415 message listing the formats.
- **§19**: updated anchors: `ocr` task, JPEG rendering, semaphore, budget, `pages_ocr_failed`.
- **§21**: findings on vectorized text, reversed rotated pages and accents removed without a signal.
- **§22**: C-1 confirmed (the audit relies on pypdfium2). New decisions: C-22 (in-house signature detector rather than Magika), C-23 (python-docx and python-pptx rather than MarkItDown or Docling), C-24 (page-by-page vision rather than the `mistral-ocr` engine, with the measurements of this study).

---

## Appendices

### A. Reproduce

```bash
uv run python docs/research/scripts/make_dirty_pdfs.py
```

```bash
uv run python docs/research/scripts/pdf_page_audit.py docs/research/fixtures/vector_text.pdf --render-dpi 150
```

```bash
uv run --env-file .env python docs/research/scripts/vision_ocr_probe.py --dpi 150 --budget 0.40 --mistral-ocr
```

The last script is paid (about $0.02 per full run). It sends only the synthetic fixtures and stops at the given budget.

### B. Sources (consulted on 2026-12-02)

- OmniDocBench: https://github.com/opendatalab/OmniDocBench
- olmOCR and olmOCR-Bench: https://github.com/allenai/olmocr, https://huggingface.co/datasets/allenai/olmOCR-bench
- PureDocBench: https://arxiv.org/html/2605.07492; ParseBench: https://arxiv.org/abs/2604.08538
- OpenRouter, PDF and engines: https://openrouter.ai/docs/guides/overview/multimodal/pdfs; models: https://openrouter.ai/api/v1/models; ZDR: https://openrouter.ai/api/v1/endpoints/zdr; provider routing: https://openrouter.ai/docs/guides/routing/provider-selection; audio transcription: https://openrouter.ai/blog/tutorials/transcription-on-openrouter/
- Image token counting: https://platform.claude.com/docs/en/build-with-claude/vision, https://developers.openai.com/api/docs/guides/images-vision, https://aistudio.google.com/docs/media-resolution
- Mistral OCR: https://docs.mistral.ai/models/ocr-4-1, https://mistral.ai/pricing
- Docling: https://github.com/docling-project/docling, https://arxiv.org/html/2509.11720v1; MarkItDown: https://pypi.org/project/markitdown/; Unstructured: https://unstructured.io/pricing; marker: https://github.com/datalab-to/marker; Chandra: https://github.com/datalab-to/chandra; MinerU: https://github.com/opendatalab/MinerU; PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR; RapidOCR: https://pypi.org/project/rapidocr/; Tesseract: https://github.com/tesseract-ocr/tesseract
- LlamaParse: https://www.llamaindex.ai/pricing; Reducto: https://reducto.ai/pricing; AWS Textract: https://aws.amazon.com/textract/pricing/
- Security: OWASP File Upload https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html, OWASP SSRF https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html, Python XML https://docs.python.org/3/library/xml.html, zipfile https://docs.python.org/3/library/zipfile.html, lxml https://lxml.de/parsing.html, Pillow https://pillow.readthedocs.io/en/stable/reference/Image.html, remote template MITRE T1221 https://attack.mitre.org/techniques/T1221/, PDFium CVEs 2026 (for example https://nvd.nist.gov/vuln/detail/CVE-2026-6306)
- Libraries: PyPI (`https://pypi.org/pypi/<name>/json`) for python-docx, python-pptx, mammoth, docx2python, EbookLib (AGPL), html2text (GPL), trafilatura, markdownify, webvtt-py, pylatexenc, magika
- YouTube: https://github.com/jdepoix/youtube-transcript-api, https://developers.google.com/youtube/v3/docs/captions/download
- Google Docs Markdown export: https://developers.google.com/workspace/drive/api/guides/ref-export-formats; Notion export: https://www.notion.com/help/export-your-content
