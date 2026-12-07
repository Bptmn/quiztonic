# How open source projects wire their ingestion

> **Status as of 2026-12-04:** up to date — recommendations 1 and 2 (robust OCR, unreadable-page detectors) have been in production since DESIGN 0.27 (C-36). Recommendations 3, 4 and 6 (repeated headers and footers, per-page status, tiny sections) remain to be done.

| | |
|---|---|
| **Date** | 2026-12-04 |
| **Status** | Study. No product code changed, no paid call. |
| **Base** | branch `feat/mvp`, commit `623b540`, PRD 0.15, DESIGN 0.25 |
| **Method** | Code read through the GitHub API (file contents at a pinned commit) and web documentation. Nothing was cloned, downloaded or run. |
| **Complements** | [formats.md](formats.md) (2026-12-02), which compares the libraries and OCR engines and settled the choices (pypdfium2, OCR by vision model D13/C-24, python-docx and python-pptx C-23). Here, we look at **how real products wire** these building blocks. |

## Summary

**What we learn, in short.** Twelve projects read: seven RAG applications (RAGFlow, Kotaemon, Open WebUI, AnythingLLM, Dify, R2R, LlamaIndex), three conversion pipelines (Docling, Unstructured, Haystack), Allen AI's olmOCR OCR engine, and the quiz or Anki card generators that work from documents.

1. **QuizTonic is already ahead on the point that matters for it: traceability.** No open source quiz generator links each question to a verified literal citation, and none has the answers re-checked by a second model. The closest one only checks that the words of the answer appear somewhere on the page. On the RAG side, most lose or distort the exact position of the text when splitting, and several even lose the page number.
2. **QuizTonic is also ahead on page-by-page sorting.** Several products decide "text or OCR" for the whole document: a PDF that mixes text pages and scanned pages then silently loses its scans (AnythingLLM, Unstructured). QuizTonic's report, which names each skipped page with its cause, has an equivalent only in Docling.
3. **Where the others are better: OCR robustness and page cleanup.** olmOCR, RAGFlow and Docling have proven rules for deciding that a page is unreadable, rejecting a failed transcription, retrying, and removing repeated headers and footers. This is what to take over, as ideas and thresholds, without adding a dependency.
4. **Mistakes not to repeat, seen in the code**: writing a page's error message into the document text, where it becomes material for questions (R2R); recognizing a format by its extension only (almost all); deduplicating by file name (Kotaemon, AnythingLLM, R2R); opening a zip without limits (Kotaemon).

**What changes for the product: nothing right away.** Recommendations 1 and 2 concern OCR, which another session is coding: they are passed on to it without touching its code. The others refine work already planned.

**Recommendations, ranked by value for effort**

| # | Recommendation | Why | Effort | Linked to |
|---|---|---|---|---|
| 1 | **Make OCR robust**: a page whose OCR fails leaves no text (never an error message), a truncated or looping transcription is rejected, a single retry, and a request that fails too badly (for example more than half the pages failed) gets a clear error rather than a thin quiz. Image calibrated on its longest side in pixels rather than at a fixed DPI. | Avoids questions on invented text or on an error message, and bounds the cost per page whatever the paper size. | Small (a few hours in the ongoing work) | F-35, C-24 (**OCR session in progress**) |
| 2 | **Three more unreadable-page detectors**, free: presence of `(cid:N)` in the text, "scan noise" (no run of 4 lowercase letters), and the inverse rule: keep the text layer when the script is not readable by the OCR model. | Catches damaged text layers that the current signals let through. | Small | F-35, [ingestion.md](../ingestion.md#pdf) (**OCR session in progress**) |
| 3 | **Remove repeated headers and footers** by recurrence across pages, looking only at the top and bottom of each page, with numbers replaced by a wildcard, and removing only the line found, before computing positions. | These lines pollute passages and can become citations ("Page 3 sur 12"). Already planned; we now have a proven recipe (RAGFlow) and a counter-example (Haystack). | Medium (1 to 2 days with the measurement on the corpus) | [ingestion.md](../ingestion.md#normalization), formats.md P1-g |
| 4 | **A per-page status in the report**: a single `pages` list with, for each page, its origin (text, OCR), its state (kept, skipped, OCR failed, timed out) and its cause, plus a "partial delivery" status when pages are missing. | Replaces three separate lists with a single view readable by the integrator; this is Docling's model. | Small to medium (additive contract change) | F-17 (to evolve) |
| 5 | **Replay OCR from the measurement cache**: check that the C-30 cache key contains the image bytes (or their hash), the model and the prompt version. | Evals and the benchmark will replay the same scanned pages: without this, OCR is paid on every run. | Small (check and a test) | C-30; F-34 remains in P2 for the API |
| 6 | **Merge tiny sections** (heading followed by fewer than 200 characters) into the next one when headings come from DOCX or PDFs. | Avoids two-line passages born from a false heading (bold line, OCR). | Small, but only with F-39 or Q-8 | F-39, Q-8 (new design point) |

**To decide (maintainer)**: nothing urgent. Approve or not that recommendations 1 and 2 be integrated into the ongoing OCR work (they were passed on to it through this report) and that recommendation 4 evolve the report contract (F-17).

---

## 1. Scope and method

**Questions asked of each project**: format detection; per-page sorting between text layer and OCR; OCR strategy (local or vision, resolution, parallelism, cost); layout (reading order, columns, headers and footers, tables, figures); splitting and survival of positions up to citations; cache by hash; errors reported to the user; security; tests.

**Projects selected and commits read**

| Project | Licence | Commit (date) | Activity |
|---|---|---|---|
| [infiniflow/ragflow](https://github.com/infiniflow/ragflow) | Apache-2.0 | `c1ef14ec` (2026-12-04) | very active; **rewritten in Go** in 2026 (Python DeepDoc removed on 2026-09-28) |
| [Cinnamon/kotaemon](https://github.com/Cinnamon/kotaemon) | Apache-2.0 | `9ad3e4e4` (2026-05-30) | slowed down |
| [open-webui/open-webui](https://github.com/open-webui/open-webui) | custom licence (BSD-3 + branding clause) | `926f826e` (2026-11-25) | very active; **ideas only, no code** |
| [Mintplex-Labs/anything-llm](https://github.com/Mintplex-Labs/anything-llm) | MIT | `b0144700` (2026-11-24) | active; JavaScript |
| [langgenius/dify](https://github.com/langgenius/dify) | modified Apache-2.0 (multi-tenant and logo restrictions) | `f0b7318e` (2026-12-04) | very active; **ideas only** |
| [SciPhi-AI/R2R](https://github.com/SciPhi-AI/R2R) | MIT | `9c5a94d1` (2025-11-07) | dormant for 13 months |
| [docling-project/docling](https://github.com/docling-project/docling) (+ docling-core `b33fc1ff`) | MIT | `63524ccd` (2026-12-04) | very active |
| [Unstructured-IO/unstructured](https://github.com/Unstructured-IO/unstructured) | Apache-2.0 | `1c303268` (2026-12-03) | active |
| [deepset-ai/haystack](https://github.com/deepset-ai/haystack) | Apache-2.0 | `3632b253` (2026-12-04) | active |
| [run-llama/llama_index](https://github.com/run-llama/llama_index) | MIT | `abf5e307` (2026-12-02) | active; LlamaParse is a closed service |
| [allenai/olmocr](https://github.com/allenai/olmocr) | Apache-2.0 | `f7cfe4c2` (2026-03-25) | active |
| [lfnovo/content-core](https://github.com/lfnovo/content-core) (open-notebook's ingestion) | MIT | `edc1a66f` (2026-12-01) | active |

**Quiz and card generators from documents.** The field is thin: GitHub searches ("quiz generator pdf", "mcq generation pdf llm", "flashcards pdf llm anki", "quiz from pdf") mostly turn up student projects with fewer than 30 stars. Selected, because active in 2026:

| Project | Licence | Commit | Ingestion | OCR | Citation |
|---|---|---|---|---|---|
| [ZeKaiNie/universal-examprep-skill](https://github.com/ZeKaiNie/universal-examprep-skill) (558 ★) | MIT | `5a9e16c0` | pypdfium2 then pypdf; DOCX and PPTX via zip + XML | no: page < 20 characters marked empty | "(file p. N)" requested from the model, **never verified** |
| [FrostySL/anki-card-forge](https://github.com/FrostySL/anki-card-forge) | MIT (depends on PyMuPDF, AGPL) | `9341a375` | pymupdf4llm, Tesseract if < 20 letters | yes, local | **verified by word overlap** (warning < 50%, error < 25%), on the cited page |
| [suncloudsmoon/quizzer](https://github.com/suncloudsmoon/quizzer) | MIT | `81714d81` | pages rendered as images at 72 DPI, questions generated directly from the image | all vision | **none** (the prompt forbids it) |
| [shbernal/pdfanki](https://github.com/shbernal/pdfanki) | MIT | `3bd43ad7` | pdf.js, EPUB, one chapter per call | no | none |

Open-notebook (42,000 ★) has no quiz feature; its ingestion, content-core, is studied below.

---

## 2. Comparison table

Legend: ✅ does it well, ⚠️ partial, ❌ absent or faulty.

| | Format detection | Text/OCR sorting | OCR | Headers and footers | Positions up to citations | Content cache | Per-page errors | Notable security |
|---|---|---|---|---|---|---|---|---|
| **QuizTonic (today)** | ✅ `%PDF-` signature | ✅ per page, cause recorded | planned (F-35) | ❌ planned P1 | ✅ absolute offsets + page + origin | measurements only (C-30) | ✅ `skipped_pages`, `damaged_pages` | caps before extraction |
| RAGFlow | ❌ extension | ✅ per page, gibberish detectors | local ONNX at 216 DPI, 2nd attempt zoomed; vision path **sequential, 1 failure = document failed** | ✅ recurrence, parity, number sequence | ✅ per-character positions re-split with the text | ✅ xxh3 of the file + cache per model call | ✅ recoverable page failure, N/N progress | SSRF with pinned IP; no zip guard |
| Kotaemon | ❌ extension | ❌ mode chosen by the user | external services | delegated | ⚠️ inherited page; fuzzy highlighting (ratio 0.5) | ❌ by file name | ❌ per file | ❌ zip without limits; URLs sent to a third party |
| Open WebUI | ❌ extension then MIME | ❌ OCR of all images | 8 engines; retries on 5xx/429 only | delegated | ⚠️ page kept, offset relative to the page | ⚠️ SHA-256 of the extracted text | ⚠️ per file | ✅ most complete SSRF; zip guard |
| AnythingLLM | ❌ extension, text fallback | ❌ OCR only if **no** page has text | Tesseract, 4 workers, 300 s; takes the embedded image instead of rendering the page | ❌ | ❌ pages joined, numbers lost | ❌ by file name | ❌ silent partial | ❌ SSRF declared "not a control" |
| Dify | ❌ extension | ❌ no native OCR | via Unstructured | ❌ | ⚠️ page kept | ✅ SHA3 of the file, embeddings cache | ❌ silent empty page | ✅ everything goes through a filtering Squid proxy |
| R2R | — | ❌ all vision | 150 DPI, semaphore 5 to 20 | ❌ (the prompt keeps them) | ⚠️ one page = one chunk | ❌ id = name + user | ❌ **error message indexed as text** | — |
| Docling | ✅ content (8 KB) then extension | ✅ per region; `replace_broken_text_layer` per page | local, 216 DPI, batches of 4 | ✅ layout model's "furniture" layer | ✅ page + box + character range per element | ❌ | ✅ `PARTIAL_SUCCESS` + error per page and category | zip limits; caps disabled by default |
| Unstructured | ✅ signature, then MIME, libmagic, extension | ❌ decision **per document** | Tesseract 350 DPI, sequential | ⚠️ only in `hi_res` | ❌ coordinates discarded on splitting | ❌ | ❌ | pixel cap |
| Haystack | ❌ extension | ❌ | ❌ | ⚠️ n-grams common to all pages, global `replace` | ✅ page + source offset per chunk | ⚠️ id = content hash | ❌ "log and move on" | ❌ |
| LlamaIndex | ❌ extension | ❌ | LlamaParse (closed) | ❌ | ⚠️ inherited page; offset found by `find()` | ✅ content hash + transformation | ❌ "log and move on" | ❌ |
| olmOCR | — (PDF only) | document filter | vision, **longest side 1,288 px**, 8 attempts at increasing temperature | — | ✅ `[start, end, page]` ranges on the concatenated text | id = SHA-1 of the text | ✅ failure threshold per document | — |
| content-core | ✅ signature (512 bytes), zip inspection | delegated | optional Docling | ❌ | ❌ | ❌ | ✅ written rule (see §3.12) | — |

---

## 3. Notes per project

Links point to the commit read. RAGFlow paths are those of the current Go code; its comments cite the original Python line.

### 3.1 RAGFlow (DeepDoc)

- **Per-page sorting** ([`internal/deepdoc/parser/pdf/parser.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/parser/pdf/parser.go), `processPage`): a page has "clean characters" if it has some, without scan noise or gibberish. Clean pages keep their text (OCR only groups the lines and reads the empty areas); the others go to full OCR.
- **Gibberish detectors** ([`util/garbled.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/parser/pdf/util/garbled.go)):
  - `IsGarbledText`: at least 30% private-use, `U+FFFD`, control or unassigned characters, **or** presence of `(cid:N)`;
  - `IsGarbledByFontEncoding`: subset font prefix (`ABCDEF+`) on at least 30% of characters, less than 5% CJK and more than 40% ASCII punctuation;
  - `IsScanNoise`: at least 30 characters; real text if at least 10% digits; otherwise noise if the longest run of Latin lowercase letters is shorter than 4;
  - no decision under 20 characters;
  - `OcrCanRepresent`: if the OCR model's alphabet covers less than 80% of the page's characters, the text layer is **kept** rather than replaced by an OCR that cannot read that script.
- **OCR**: local ONNX models, rendering at 216 DPI, a single new attempt at a higher zoom (cap 9) if the page yields nothing; 16 pages in parallel. The vision-model path ([`pdf_vision_dispatch.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/ingestion/component/pdf_vision_dispatch.go)) renders PNG at 216 DPI, processes pages **one by one** and fails **the whole document** at the first page failure: not to be reproduced.
- **Headers and footers** ([`layout/toc_header_footer.go`](https://github.com/infiniflow/ragflow/blob/c1ef14ecfeaf22f7c043f6fd2683c862beaf82a8/internal/deepdoc/layout/toc_header_footer.go), `RemoveHeaderFooterBoxes`): zones of the top and bottom 10% (14% if there is a gap of at least 18 pt), documents of 3 pages or more; three tracks: **parity** (text present on at least 40% of even or odd pages, for the alternating headers of books), **locality** (at least 3 consecutive pages, same height within 4 pt), **number sequence** (a number that increases by 1 over at least 3 pages); regular expressions for "Page X of Y", "- 3 -", Roman numerals. The table of contents is removed using the PDF outline.
- **Columns**: gutter detector plus k-means, 4 columns at most, tuned on 70 annotated pages.
- **Positions**: each text unit carries its positions `@@page x0 x1 y0 y1##`, removed from the final text; `general_pdf_source_positions.go` (`pdfSourceSpan{start, end, positions}`) re-splits these positions by character offsets when a unit is cut. This is the closest equivalent to QuizTonic's offsets.
- **Cache**: xxh3-128 hash of the file on upload to skip unchanged documents; cache of model results per chunk, key = hash of length-prefixed fields (task, model, chunk, settings).
- **Errors**: policy written at the top of `parser.go`: a rendering, OCR or layout failure on a page is recoverable, the page falls back on its native characters and the error is kept; page-by-page progress.
- **Tests**: 549 test files, "golden" parity tests against the old Python output.

### 3.2 Kotaemon

- Format by extension; OCR = mode chosen by the user for the whole document, no per-page sorting. Bug: pages with a non-numeric label (Roman numerals) are silently discarded ([`loaders/pdf_loader.py`](https://github.com/Cinnamon/kotaemon/blob/9ad3e4e49aa35b8acddd235918a5d9753c1cfdf9/libs/kotaemon/kotaemon/loaders/pdf_loader.py), l. 80-90).
- **Citations**: the model returns excerpts, found by `difflib.SequenceMatcher` with thresholds of 25% and 35% ([`indices/qa/utils.py`](https://github.com/Cinnamon/kotaemon/blob/9ad3e4e49aa35b8acddd235918a5d9753c1cfdf9/libs/kotaemon/kotaemon/indices/qa/utils.py)); highlighting in the PDF compares in the browser with a ratio of 0.5. These thresholds would accept a paraphrase: QuizTonic's literal citation is stricter, to be kept.
- Duplicates by **file name**; zips extracted by `extractall` without limits; URLs sent to `r.jina.ai` (leak to a third party).

### 3.3 Open WebUI (ideas only: custom licence)

- Format by extension, client MIME as fallback; only content check: `zipfile.is_zipfile` for the anti-bomb guard.
- **Zip guard**: sum of decompressed sizes ≤ `min(max(10 MB, 100 × file size), cap)`, 100 MB by default.
- **Mistral OCR** ([`retrieval/loaders/mistral.py`](https://github.com/open-webui/open-webui/blob/926f826eaef6179c092a936eede6c7363e425975/backend/open_webui/retrieval/loaders/mistral.py)): 3 retries with exponential backoff, **only** on 5xx, 429 and timeouts; separate timeouts for upload (120 s) and processing (300 s); count of skipped pages. Docling failures returned in an HTTP 200 response are checked explicitly.
- **SSRF** ([`retrieval/web/utils.py`](https://github.com/open-webui/open-webui/blob/926f826eaef6179c092a936eede6c7363e425975/backend/open_webui/retrieval/web/utils.py)): refusal of `\`, tab, CR and LF in the URL (`urlparse` confusion); http(s) only; resolution then `is_global`, IPv4 hidden in IPv6 included (mapped, 6to4, Teredo, NAT64); check at connection time on the same resolution (against DNS rebinding); redirects refused; **compressed bodies refused** (`assert_identity_encoding`), since their decompressed size is chosen by the sender.
- Splitting: 1,024 characters, overlap 100, `add_start_index=True` but **relative to the page**.

### 3.4 AnythingLLM

- Format by extension; text fallback if the first KB has less than 10% null or control bytes ([`collector/utils/files/index.js`](https://github.com/Mintplex-Labs/anything-llm/blob/b01447009150507ae0cfd1304e3492fcaf2a92d8/collector/utils/files/index.js)).
- **OCR only if no page has text** ([`convert/asPDF/index.js`](https://github.com/Mintplex-Labs/anything-llm/blob/b01447009150507ae0cfd1304e3492fcaf2a92d8/collector/processSingleFile/convert/asPDF/index.js)): a mixed PDF silently loses its scans. The OCR does not render the page: it takes the first embedded image, and so loses vectorized text and overlays. Global budget of 300 s; on expiry, the pages done are returned **without reporting** the others.
- Pages joined with `\n\n`: page numbers disappear; a metadata header is added to each chunk, which inflates its size and shifts positions.

### 3.5 Dify (ideas only: modified Apache licence)

- [`pdf_extractor.py`](https://github.com/langgenius/dify/blob/f0b7318ef9520137a938e1ac0343ef2f19c36a3e/api/core/rag/extractor/pdf_extractor.py) uses pypdfium2 page by page, like QuizTonic, with explicit closing of the page and its text layer in `finally` blocks. No native OCR: a scanned page gives an empty document, without a warning.
- Word tables converted to Markdown (first row = header, cells filled in).
- SHA3-256 hash of the file on upload, embeddings cache by (model, hash, provider).
- **SSRF**: all outgoing requests go through a Squid proxy whose list blocks private networks; the proxy resolves and connects itself, which covers rebinding and redirects. Even the external images of a DOCX go through this path.

### 3.6 R2R (dormant)

- `VLMPDFParser` ([`py/core/parsers/media/pdf_parser.py`](https://github.com/SciPhi-AI/R2R/blob/9c5a94d151f90876bd7eb860f300a8fd662dc481/py/core/parsers/media/pdf_parser.py)): rendering by pdf2image (poppler, GPL) at 150 DPI, JPEG in base64, semaphore of 5 to 20 calls, pages put back in order. **No sorting**: all pages go to vision.
- **Serious flaw** (l. 218-226): on an exception, the page becomes `"Error processing page: …"`, text then split and indexed as content. Empty response: `""` with a mere warning in the logs. No retry.
- Document identifier = file name + user, not the content.

### 3.7 Docling

- **Format** ([`docling/datamodel/document.py`](https://github.com/docling-project/docling/blob/63524ccd3249a038abb61fbd86f479186bf79795/docling/datamodel/document.py), `_guess_format`): `filetype` on the first 8,192 bytes, then extension; inspection of a zip's members to distinguish Office formats.
- **Sorting**: the old threshold `bitmap_area_threshold=0.05` (OCR of the whole page if images cover more than 75%, of image areas only above 5%, nothing below) is replaced by `OcrOptions.mode`. The default mode OCRs a region only if it overlaps an image, has no visible text, or contains a path the text does not explain ([`models/base_ocr_model.py`](https://github.com/docling-project/docling/blob/63524ccd3249a038abb61fbd86f479186bf79795/docling/models/base_ocr_model.py)). New: `replace_broken_text_layer` detects a broken text layer **per page** and replaces the text of that page alone by OCR; a per-page quality score is exposed.
- Rendering at 216 DPI (`scale=3.0`), batches of 4 pages, one queue per stage; `document_timeout` disabled by default (90 to 120 s advised).
- **Errors**: `ConversionStatus` = SUCCESS, PARTIAL_SUCCESS, FAILURE, SKIPPED; `ErrorItem(component, module, message, category, page_no)` with categories (TIMEOUT, INFERENCE_FAILURE…); a timeout gives PARTIAL_SUCCESS with "X/Y pages processed". This is the best partial-report model seen.
- **Provenance**: `ProvenanceItem(page_no, bbox, charspan)` per element, range relative to the element's text; `HybridChunker` chunks keep the list of elements (hence their pages) and the heading path.
- Zip limits: 256 MiB per member, 1 GiB in all, 10,000 members; `max_num_pages` and `max_file_size` unlimited by default.

### 3.8 Unstructured

- **Format** ([`file_utils/filetype.py`](https://github.com/Unstructured-IO/unstructured/blob/1c30326805f7a0d7512967cba5cd74a88c7bea69/unstructured/file_utils/filetype.py)): binary signatures first, then the declared type (deliberately placed after), then libmagic, then the extension.
- **Per-document sorting**: `auto` chooses `fast` if at least one page has text, `ocr_only` otherwise. A scanned appendix in a text PDF is not OCR'd.
- Tesseract OCR at 350 DPI, sequential pages, no per-page error capture.
- `chunk_by_title`: 500 characters by default; `combine_text_under_n_chars` absorbs tiny sections born from elements wrongly taken for headings. On splitting, coordinates are **discarded** and only the first page is kept.

### 3.9 Haystack

- Routing by extension (`mimetypes`). Pages joined with `\f`, which allows recounting each chunk's page; each chunk keeps its offset in the source (`split_idx_start`).
- **Headers and footers** ([`preprocessors/document_cleaner.py`](https://github.com/deepset-ai/haystack/blob/3632b25325a7943eaea9fe6ba3ca9329fbf1d615/haystack/components/preprocessors/document_cleaner.py), `_find_and_remove_header_footer`): first and last 300 characters of each page, n-grams of 3 to 29 words **common to all pages** (excluding the first and last), then `page.replace(...)`. Three flaws: a single different page prevents detection, "Page 3 of 4" counters are not seen (the docstring says so), and the `replace` also removes the pattern in the middle of the text.
- Errors: "log and move on"; a PDF without text gives an empty document with a warning.

### 3.10 LlamaIndex and LlamaParse

- Reader chosen by extension; `PDFReader` (pypdf) produces one document per page with `page_label`, inherited by each chunk.
- Chunk offsets are **found after the fact** by `parent_doc.text.find(...)` ([`node_parser/interface.py`](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/node_parser/interface.py)); on failure, they stay empty without a warning. QuizTonic computes its offsets during splitting: to be kept.
- Pipeline cache: SHA-256 hash of the content, of **all** the metadata and of the transformation's configuration.
- LlamaParse (closed service): levels `fast` to `agentic_plus`, configurable page separator with `{pageNumber}`, option to ignore diagonal text (watermarks).

### 3.11 olmOCR

- **Rendering** ([`olmocr/data/renderpdf.py`](https://github.com/allenai/olmocr/blob/f7cfe4c22098b154c76b6ec950d1c0a464eecf8d/olmocr/data/renderpdf.py)): the resolution is computed so that the **longest side** is 1,288 px, whatever the paper size. The number of image tokens per page is thus bounded.
- **Anchor text**: the first prompts injected the PDF's text layer, with positions, to limit invention; the current pipeline no longer uses it with the new models. The text layer still serves as a fallback.
- **Structured output**: a header (language, valid rotation, rotation correction, table, diagram); a wrong rotation triggers a new rotated rendering.
- **Validation**: response rejected if `finish_reason != "stop"` (truncation, repetition loop); up to 8 attempts with a temperature rising from 0.1 to 1.0 to break loops; 8,000 tokens at most per page.
- **Failure policy** ([`pipeline.py`](https://github.com/allenai/olmocr/blob/f7cfe4c22098b154c76b6ec950d1c0a464eecf8d/olmocr/pipeline.py), l. 557-566): a page that exhausts its attempts falls back on the text layer and is flagged; beyond a rate of failed pages (0.4%, tuned for a training corpus), the whole document is discarded.
- **Provenance**: `pdf_page_numbers` = list of `[start, end, page]` on the concatenated text: exactly QuizTonic's `Document.pages` model.

### 3.12 content-core

- Detection by signature on 512 bytes, then zip inspection (`META-INF/container.xml` = EPUB) ([`file_detector.py`](https://github.com/lfnovo/content-core/blob/edc1a66fda5f08139ab256a3276a132f80385e70/src/content_core/content/identification/file_detector.py)).
- Its `ARCHITECTURE.md` sets three clear rules: an explicitly chosen engine is honoured or the call fails (only `auto` may fall back); "a total failure raises an error, degrade only within the source"; empty content must mean a truly empty source, never an error.

### 3.13 Quiz and card generators

- **universal-examprep-skill**: pypdfium2 then pypdf; page of fewer than 20 characters marked empty, `some_pages_without_text` warning; removal of repeated lines (`strip_repeated_lines`). `coach/guard.py` frames the document text between two lines whose identifier is a hash of the text itself, so that it cannot fabricate its own end tag, and spots injection phrases after removing zero-width characters. The "(file p. N)" citations are not verified.
- **anki-card-forge**: `<!-- p. N (OCR) -->` marker per page; `tools/grounding_check.py` compares the content words of the answer with the source (warning under 50%, error under 25%), then with the cited page alone. This is the only citation check found, and it verifies neither exact quotation nor position.
- **quizzer**: questions generated directly from the page image (72 DPI), prompt that forbids any reference to the source; a page failure is a mere `print(err)`.
- **pdfanki**: output validated against a format, retry per section, raw output of a failed section saved; retries on 429 and 5xx.

---

## 4. What QuizTonic should take over (detail of the recommendations)

### R1. Robust OCR (F-35, C-24) — for the ongoing OCR session

1. **No text for a failed page.** Never an error message in `Document.text` (R2R flaw); the page goes into the report with its cause. A page empty after transcription is "without text", not an error (content-core rule).
2. **Reject a doubtful transcription**: `finish_reason` other than a normal end (truncation by `max_tokens`), empty output when the audit saw text, or a repetition loop (the same line repeated more than N times). A single retry, temperature slightly raised, within the 25 s budget (olmOCR does 8, too many for a synchronous mode).
3. **Network retries only on 429, 5xx and timeout**, with a short exponential backoff (Open WebUI); a 4xx error is not retried.
4. **Document failure threshold**: if more than half the pages to OCR fail *(default choice, to be measured)*, or if the remaining text falls below `MIN_CHARS`, answer with an error naming the pages rather than deliver a quiz built on a few pages. olmOCR discards the document beyond 0.4% failed pages, but its context (training corpus) is not ours.
5. **Rendering set on the longest side in pixels** (olmOCR: 1,288 px; formats.md measured at 150 DPI, i.e. about 1,750 px for an A4), with pypdfium2's `page.render(scale=target / max(width, height))`. The cost and latency per page no longer depend on the paper size (an A3 at 150 DPI doubles the pixels). The exact value is set on the OCR benchmark (formats.md P1-b).
6. **Ask the model for a small structured header**: `has_text`, rotation, language. A figure or blank page comes back explicitly "without text" instead of invented text; a reported rotation allows a second rotated rendering (two models out of five miss sideways pages, formats.md §5.3).
7. **Frame the page text** in the OCR prompt and in the generation prompt with a tag whose identifier derives from the text's hash (`guard.py`), so that the document cannot close its own tag. Complements F-30; the OCR'd text is also controlled by the attacker.
8. **Not to do**: process pages one by one, or fail the document at the first failure (RAGFlow's vision path); extract the embedded image instead of rendering the page (AnythingLLM); generate questions directly from the image (quizzer), which breaks the literal citation.

Anchor text (giving the model the page's partial text layer) is a lead to measure, not a recommendation: olmOCR abandoned it with stronger models.

### R2. Unreadable-page detectors (F-35, [ingestion](../ingestion.md#pdf)) — for the ongoing OCR session

In addition to the signals of formats.md §4.1 (`control_ratio`, `replacement_ratio`, `private_use_ratio`, `letter_ratio`), take over from RAGFlow:

- **`(cid:N)` in the text**: marks glyphs without a Unicode mapping (Haystack measures it too). With pypdfium2, this pattern rarely appears, but it costs one regular expression.
- **Scan noise**: at least 30 characters, less than 10% digits, and no run of at least 4 Latin lowercase letters (or of at least 4 non-ASCII letters). Spots a poor-quality invisible OCR layer, one of the four cases of F-35.
- **Inverse rule**: do not replace a text layer in a script that the OCR model reads poorly. For a general-purpose vision model, this is rare in French and English; to keep in mind if the `other` language is ever accepted.
- **RAGFlow's thresholds are wider than ours** (30% against 1 to 2%): RAGFlow replaces the page with OCR, we report first. Keep our low thresholds for the warning and a higher threshold for sending to vision; to calibrate on the N-1 corpus with `make corpus-check`.

### R3. Repeated headers and footers ([ingestion](../ingestion.md#normalization), formats.md P1-g)

Recipe drawn from RAGFlow, avoiding Haystack's flaws:

1. Look only at the first and last 2 to 3 lines of each page (the line structure of C-32 provides them), not 300 characters.
2. Normalize digits to a wildcard (`#`) so that "Page 3 sur 12" and "Page 4 sur 12" merge; also recognize a number sequence increasing by 1.
3. Require presence on a share of the pages (RAGFlow: 40% of even **or** odd pages, or 3 consecutive pages), not on all; only from 3 pages up.
4. Remove **the line found at that position**, never all occurrences of the pattern in the page.
5. Remove before building `Document.text`, so that offsets and citations stay exact; count the removed lines in the stats.
6. Measure on the 24 PDFs of the benchmark before shipping (`make bench-check`), as for C-32.

### R4. Per-page status in the report (F-17)

Today, the report carries `skipped_pages`, `damaged_pages`, and F-35 will add the OCR'd and failed pages. Docling shows a simpler model for the integrator: a `pages` list with, per page, `number`, `origin` (`text_layer`, `ocr`), `status` (`kept`, `skipped`, `ocr_failed`, `ocr_timeout`, `no_text`) and `cause`, plus a partial-delivery flag when pages are missing. An additive change is possible (keep the current lists for a while). To decide after F-35, so as not to touch the contract during the OCR work.

### R5. Measurement cache for OCR (C-30)

LlamaIndex and RAGFlow put in the cache key everything that changes the result: content, model, settings. For OCR, this means the bytes of the rendered image (or their hash), the model, the prompt version and the rendering scale. Check that the C-30 cache key covers the image part of multimodal messages; otherwise, two different pages could share a response, or each run could pay for OCR again. The API stays without a cache (D2); F-34 remains in P2.

### R6. Tiny sections (F-39, Q-8)

When headings come from DOCX (F-39) or from detection in PDFs (Q-8), merge a section of fewer than 200 characters *(default choice)* with the next one, like Unstructured's `combine_text_under_n_chars`. The rule "a passage never crosses a section" remains true for real sections.

### What confirms existing choices

- **Detection by signature** (C-22): only Docling, Unstructured and content-core look at the content; the other seven rely on the extension. Unstructured deliberately places the declared type *after* the signatures.
- **Per-page sorting** (F-2, F-35): the failures of AnythingLLM and Unstructured (per-document decision) confirm the choice.
- **Absolute offsets computed during splitting** ([ingestion.md](../ingestion.md#sections-and-passages)): more solid than offsets relative to the page (Open WebUI), found after the fact (LlamaIndex) or lost (AnythingLLM, Unstructured).
- **No local layout model**: Docling OCRs by region because local OCR costs little per region; a vision model costs the same per page, so the whole page remains the right unit (D13).
- **Security**: formats.md §6.5 already covers zip bombs, XML, macros and SSRF. Three additions for F-6 and F-39: refuse compressed HTTP bodies or count the decompressed bytes (Open WebUI); refuse `\`, tab, CR and LF in a URL before parsing it; zip cap relative to the file size, `min(max(10 MB, 100 × size), 100 MB)`.

## 5. Licences

Nothing is to be copied as is: the recommendations take over ideas and thresholds, rewritten in Python in QuizTonic. If a code excerpt were ever taken over, only the MIT or Apache-2.0 projects allow it (RAGFlow, Kotaemon, AnythingLLM, R2R, Docling, Unstructured, Haystack, LlamaIndex, olmOCR, content-core and the quiz generators), with the licence notice. Open WebUI (custom licence) and Dify (modified Apache): ideas only. To avoid as dependencies: PyMuPDF and pymupdf4llm (AGPL), poppler and pdf2image (GPL), used by anki-card-forge, quizzer, R2R and olmOCR; pypdfium2 already covers rendering.

## 6. Limits of the study

- Code reading, no execution: the behaviours described are those of the code at the commit read, not measured.
- RAGFlow was read in its current Go version; the thresholds were ported from the old Python, according to the code comments.
- The field of quiz generators was swept by GitHub search; a well-made but poorly referenced project may have been missed.
- The thresholds cited come from other contexts (local OCR, training corpus): each is to be recalibrated on the N-1 corpus and the benchmark before adoption.
