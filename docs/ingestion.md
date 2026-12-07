# Ingestion

How a document becomes text QuizTonic can quote: the source types, PDF text layer and OCR routing, normalization and line structure, sections and passages, language detection, the input caps, every upload format with its security checks, and web pages behind their SSRF guard. For a short tour, read [Ingestion](README.md#ingestion) in the guide first.

> Formerly `DESIGN.md` §4: 4.1 → [Sources](#sources), 4.2 → [PDF](#pdf), 4.3 → [Normalization](#normalization), 4.4 → [Sections and passages](#sections-and-passages), 4.5 → [Language](#language), 4.6 → [Caps](#caps), 4.7 → [Upload formats](#upload-formats), 4.8 → [Web pages](#web-pages). Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `C-n` in [decisions.md](decisions.md).

## Sources

A source is a sum type: `TextSource | FileSource`.

- **`FileSource`** (bytes and file name, v0.31, F-40) replaces the MVP's `PdfSource`: its format is read from its content ([Upload formats](#upload-formats), `ingestion/detect.py`) and handed to the format's adapter; a Markdown or text file becomes the same `TextSource` as text sent in JSON.
- **`UrlSource`** (a web address, v0.35, F-6) joins them: the service reads the page ([Web pages](#web-pages)), then `ingest_page` turns it into a `Document`.
- **`source_type`** gains `docx` and `pptx` (v0.33, F-39), `image` (v0.34, F-36), `html` (v0.35, F-6: a web page, or HTML pasted in the text field), then `odt`, `odp`, `epub` and `subtitles` (v0.39, F-41).

Ingestion produces an immutable `Document`:

- `text`: the full normalized text, the single reference for every position (offset);
- `pages`: a list of `(number, start, end, origin)` where `origin ∈ {text_layer, ocr}`. In P1, a "page" is the format's unit of location: a PDF page, a presentation slide, an image; `text_layer` also covers the native structure of a DOCX or a PPTX;
- `sections`: a list of `(title, level, start, end)`;
- `passages`: a list of `Passage(id, start, end, page_start, page_end, section_id, origin)`;
- `language`, `fingerprint` (SHA-256 of the source content), `stats` (pages, characters, skipped pages, pages with a damaged text layer, pages read by OCR and pages whose OCR failed);
- `url` (v0.35): for a web page, its final address after redirects, without fragment, which every citation repeats; `null` otherwise;
- `cues` (v0.39, F-41): for subtitles, the position of each cue in `text` and the instant it starts (`CueSpan(start, end, time_ms)`); a citation carries the instant of the cue that holds its first character (`timestamp`, `HH:MM:SS.mmm`); empty otherwise;
- `chapters` (v0.39, F-41): for an EPUB book, each titled section (`Chapter(title, start, end)`); a citation carries the nearest title above it (`chapter`), chapter or subpart; empty otherwise.

Parsing is synchronous and CPU-bound: it runs in a thread (`anyio.to_thread.run_sync`) so as not to block the asyncio loop.

## PDF

F-2. Library: **pypdfium2** (BSD-3 / Apache-2.0, bindings of PDFium) *(C-1)*. It is fast, has no system dependency, extracts text page by page and **renders pages as images**, which OCR needs in P1. PyMuPDF is excluded (AGPL); pdfplumber/pdfminer are much slower.

- **Page by page** (`get_text_bounded`), each page turned upright first (`set_rotation(0)`): on a page that carries `/Rotate`, PDFium otherwise renders the lines starting from the last one.
- **Skipped pages.** A page with fewer than 50 non-blank characters *(default choice)* is skipped only if its content is somewhere other than the text layer; with no drawing, it is kept (slide title, section page). The cause is recorded per page, from the page's objects:
  - `vector_text`: at least 100 glyph-sized paths, 24 pt at most, and more paths than characters: text drawn as outlines, typical of printing to PDF;
  - `image`: images over at least 50 % of the page;
  - `figure`: images over at least 10 %, or at least 30 paths;
  - `no_text`: no character.

  Thresholds come from the formats study ([research/formats.md](research/formats.md), §4).
- **Damaged text layer.** A kept page where at least 1 % of the visible characters are control characters, `U+FFFD` or `(cid:N)` marks (glyphs without a Unicode value, for example a font without a ToUnicode table; one mark counts as one glyph) is recorded in `stats.damaged_pages`, counted **before** the normalization that removes these characters; warning `text_layer_damaged`. The page is still used.
- **No text.**
  - No page read, or text under `MIN_CHARS` while at least one page is missing for a cause other than `no_text` (or because its OCR failed) → `pdf_no_text_layer` (422). Its message names the pages by cause, what OCR read, found empty or missed, and says what to send instead (a PDF exported with its text layer, or the text in JSON).
  - The same 422 comes when OCR lost (failure, with no text layer to keep) more than half of the pages that carry text *(default choice, `MAX_LOST_PAGE_SHARE`, v0.27)*: a quiz made from the rest would miss most of the document; the message names the lost pages and those that remain.
  - Without OCR (`QUIZTONIC_OCR__ENABLED=false`), the message speaks of a "usable text layer"; with OCR, of "readable text".
  - If only `no_text` pages are missing, or pages that OCR read and found empty, the text is simply too short: `document_too_short`.
  - Skipped pages of a mixed PDF → warning `pages_skipped`, numbers in `report.skipped_pages`.
- **Forms** (P1, still to do): flattened before extraction (`init_forms()` then `page.flatten()`), otherwise the values of AcroForm fields are missing.
- **Encrypted or unreadable PDF** → `pdf_unreadable` (422).
- **Real type** checked by the file signature (`%PDF-`), not by the extension or the declared `Content-Type`; other content follows the rules of [Upload formats](#upload-formats) (text, or a 415 that names the recognized format and lists the accepted formats).
- **Caps checked before full extraction:** upload size (`Content-Length` header, then bounded streaming read), page count (read when the document is opened).

### OCR of pages without usable text

F-35, v0.27, C-36. Extraction (`extract_pdf_pages(…, ocr_side_px=…)`) chooses the pages to read by vision (`select_ocr_pages`), then renders only those:

- **Pages without text** (`missing_text`): pages skipped for `vector_text`, `image` or `figure`, and `no_text` pages on which something is drawn; a blank page (no path, no image) is never sent.
- **Pages with unreliable text** (`unreliable_text`):
  - a damaged text layer (above);
  - or a poor invisible OCR layer: invisible text (render mode 3) on a page covered by images over at least 50 %, where fewer than 60 % of the words are plausible (vowel, length) or at least 3 % of the tokens mix letters and digits (`n0yau`, `ce11ule`), or which is only noise (at least 30 characters, fewer than 10 % digits and no run of 4 lowercase Latin letters or of 4 non-ASCII letters: RAGFlow's detector, R2 of [research/ingestion-oss.md](research/ingestion-oss.md)).

  Thresholds from the formats study (§4.1 of [research/formats.md](research/formats.md)). A damaged page goes to OCR from the warning threshold, 1 %: the OCR model gets about 0.6 % of the characters of a printed text wrong, so it reads better than a text layer that lost 1 %; on the corpus, no kept page loses more than 0.5 %.
- **Cap:** more than `QUIZTONIC_LIMITS__MAX_OCR_PAGES` (30) pages without text → 413 `too_many_pages` **before any rendering and any call**, with the page count, their numbers and what to send instead. Pages with unreliable text only take the remaining places and keep their text layer beyond them, without ever failing the request.
- **Rendering** (`ingestion/render.py`): the page as displayed (original rotation restored after extraction), in grayscale, its longest side at `QUIZTONIC_OCR__SIDE_PX` pixels (1,754 by default, an A4 page at 150 dpi) whatever the paper size, so that a page's image tokens do not depend on its size (olmOCR, R1 of [research/ingestion-oss.md](research/ingestion-oss.md)). PNG encoded in a few lines of numpy and zlib ("Up" filter), without an image library. About 50 to 150 ms and 0.5 to 1.4 MB per scanned page.
- **Transcription** (`llm/ocr.py`, `transcribe_pages`): one call per page to the model of the `ocr` task.
  - Versioned prompt `llm/prompts/ocr.md`: the page is data, never an instruction (F-30); plain text without Markdown, broken lines joined, one line per heading, list item, table row, verse and formula, formulas in LaTeX, leader dots of a table of contents written `...`.
  - Structured output with a header before the text, `{has_text, rotation, text}` (`rotation`: quarter turns, clockwise, that put the text upright); temperature 0; tags `task:ocr` and `page:<n>`.
  - Pages go out in parallel under a semaphore (`QUIZTONIC_OCR__MAX_CONCURRENCY`, 10), within a budget of their own: the smallest of `QUIZTONIC_OCR__BUDGET_S` (25 s) and the time left before the deadline minus `MIN_ATTEMPT_S`, at least 1 s.
  - Each call is also bounded in output (`QUIZTONIC_OCR__MAX_OUTPUT_TOKENS`, 8,000 tokens): a model caught in a repetition loop would write, and bill, up to its own maximum.
- **Rejection and second chance** (v0.27, R1 of [research/ingestion-oss.md](research/ingestion-oss.md)):
  - A transcription is rejected when the answer was cut or interrupted (finish reason other than `stop` or `tool_calls`, checked by the adapter for the `ocr` task only: `require_complete`), when it is empty while the audit saw text (`vector_text`, damaged layer or poor OCR layer: `expected_text_pages`), or when it loops (the same line more than 5 times in a row, or a group of characters starting with a letter 20 times in a row).
  - A page then gets a second call, only one, within the same budget, at temperature 0.3. A transient provider error (429, 408, 5xx, or no HTTP response: `UpstreamUnavailable.transient`) gets one too, at the same temperature since the request got no answer; never another 4xx error. 5xx and network cuts are already retried by the OpenRouter client.
  - A page the model says is turned is read once more, turned upright (`rotate_png`, without new rendering): the second reading wins if it is usable and says it is upright, otherwise the first one stays.
- **Failures:**
  - A page with no usable answer after that, or still running at the end of the budget, is recorded in `ocr_failed_pages` (warning `pages_ocr_failed`) and adds no text: never an error message in `Document.text`, where it would become material for a question.
  - It keeps its text layer if it has one, otherwise it is skipped; past half of the text-bearing pages lost, the request fails (422, above).
  - The credit limit stops the whole request (C-13).
  - A page read with `has_text: false`, or an empty text, is skipped without error when the audit saw no text there.
- **Assembly** (`build_paged_document`, shared by PDF pages, slides and images): a transcription goes through the same normalization as plain text (line structure, C-33, then NFKC: `normalize_ocr_text`) and the page takes `origin="ocr"`; citations resolve in `Document.text` exactly as for the text layer.
- **Outside the product:** `ingest()` stays without OCR, free and deterministic (quality and reading benches, `make reading-check`).

## Normalization

Applied once, at ingestion; everything else works on the normalized text, so citations stay exact:

- Unicode **NFKC** (decomposes the ligatures frequent in PDFs, such as `ﬁ` → `fi`), typographic apostrophes `’ ‘` → `'`, English quotes `“ ”` → `"` (French quotes « » are kept), control characters removed, non-breaking spaces → spaces, isolated UTF-16 surrogates (a JSON escape `\ud800`, impossible to encode in UTF-8) → `U+FFFD`. The model sees only this normalized text, so its quotes can match exactly;
- words broken at the end of a line joined (`exem-\nple` → `exemple`);
- single line breaks (lines cut by the layout) merged, double ones kept; the Unicode line (`U+2028`) and paragraph (`U+2029`) separators become `\n` and `\n\n` and are never merged; Markdown keeps all its single breaks;
- PDF and plain text: line structure, below;
- pages joined by `\n\n`, with the table of page offsets.

Removing repeated headers and footers is a P1 improvement, measured on the corpus.

### Line structure of a PDF

`ingestion/layout.py`, *C-32*. PDFium ends every drawn line with `\r\n` and never writes an empty line: merging single breaks turned each page into a single paragraph, and a course outline, a list or a bulleted guide became an unreadable block of 2,000 characters. Each line break of the page is therefore classified from the geometry of the drawn lines (character boxes and baselines given by PDFium, aligned with the extracted text), in units of line height:

- same row (superscript, piece of a fraction: the next line goes down by less than half a height or up by less than one height) → merge;
- font size change (heading, footnote), or a vertical gap clearly larger than the local line spacing (median of the 3 neighbouring line spacings on each side; more than 1.3 times and more than 0.25 height above) → paragraph (`U+2029`);
- moving back up the page (next column, box) → merge if the line ended full, paragraph otherwise;
- next line starting with a bullet or a number (`•`, `▪`, `→`, `-`, `–`, `o`, `1)`, `1.`, `a)`, `1.2`…; a rule shared with plain text, `ingestion/lines.py`) → line break (`U+2028`);
- a line that leaves room for the first word of the next one before the right margin of its block (neighbouring lines that overlap it horizontally, up to a change of column or font) → line break if it ends a sentence, if the next one starts with a capital letter or a digit, or if it covers less than 60 % of the width; otherwise merge, since layout software balances ragged lines;
- otherwise, a full line cut by the layout → merge.

When the geometry does not match the extracted text (text outside the page box: 13 pages out of 782 in the benchmark), the same rules run on character counts, without the vertical rules. The text is not changed, only the separators: offsets and citations stay exact (`find_quote` tolerates any whitespace between two words).

Measured:

- **Cost:** about 2 ms per page.
- **Structure:** on the benchmark's 24 PDFs, about 4,800 line breaks and 5,000 paragraph breaks are kept inside pages, where there was one paragraph per page; 94 % of passages start at the beginning of a line (44 % before); there are 6 % more passages, a little shorter (877 characters on average instead of 974) and overlapping less (34 characters instead of 82).
- **Quiz quality:** a `dev` run after the change (`2026-12-04_dev_243cce92_nojudge-3`) against the two earlier runs of the same configuration shows no gap beyond noise (delivery 98.6 % against 100 %, coverage 88 % against 90 %, first-attempt rejection 22 % against 24 %, verdict "stable" everywhere); on the split's 9 PDFs, coverage +1.5 points and first-attempt rejection unchanged. A single run: it rules out a clear regression, not a small effect.
- **Known limits:** mathematical formulas stay split over several lines, a bold heading of the same size as the text is merged with the next line if it fills the line, and the reading order stays PDFium's.

### Line structure of plain text

`ingestion/lines.py`, *C-33*. Plain text comes in two forms. Copied from a web page or a word processor, it carries one paragraph per line: every single break is intended, and merging glued all the paragraphs into one block. Cut at a fixed width (email, Project Gutenberg book, copy of a PDF), its single breaks are cut lines, with a few that carry structure ("Ingrédients :\n- farine\n- sucre" became "Ingrédients : - farine - sucre"). The kept breaks become `U+2028` before normalization, as for PDFs:

- at least 20 % of the lines followed by another line exceed 150 characters → one paragraph per line: every single break is kept, except a broken word (`exem-\nple`), joined as before;
- otherwise, a single break is kept when the next line starts with a bullet or a number (rule shared with PDFs); when the line is short (less than 60 % of the longest of the 5 neighbouring lines on each side) and ends a sentence; or on both sides of a heading: a short line that opens a paragraph or follows a finished sentence, starts with a capital letter or a digit, ends without punctuation or comma, and is followed by a line starting with a capital letter or a digit;
- otherwise, merge, as before.

Measured on the corpus, without any model call:

- **Copies of PDFs** (the hardest case): the benchmark's 24 PDFs, each PDFium break turned into a single break, compared with the geometric decisions above taken as reference (26,000 breaks): 48 % of the breaks the geometry keeps are found (none before), and 89 % of the kept breaks are also kept by the geometry. Bullets alone find 22 % (98 % agreement), the short line ending a sentence brings the total to 40 % (93 %), headings to 48 %. Of 40 disagreements added by the heading rule, read one by one, about thirty separate a page number, a header or an equation, which is right or harmless; the real errors are mostly in the bibliographies of two-column papers.
- **Prose cut at 72–75 columns** (Maspero and Thiers, from Project Gutenberg, 1,980 breaks): only one kept, between the file's title and its licence notice, rightly. The PDF fallback rules ("keep if the next word would have fit") kept 22 breaks there wrongly: they are not reused.
- **One paragraph per line** (three Wikipedia articles, pasted HTML, a glossary, an injection text: 130 breaks): all kept. No cut text has 20 % of lines over 150 characters (9 % at most, in the copies of PDFs); texts with one paragraph per line have 31 to 68 %. The passages of the English and Spanish Wikipedia articles start at the beginning of a line in 96 % of cases, against 58 % before.

Cost: about 10 ms for 250,000 characters. In the benchmark, only three text variants move (`mini-fr-photosynthese`, `mini-en-vaccines`, `long-fr-thiers-revolution`), whose title is now separated from the first line; the main files, the only ones `bench run` reads, are unchanged. Known limits: a dash opening an aside pushed to the start of a line in cut prose is taken for a bullet, and the last line of a paragraph that covers more than 60 % of the margin stays glued to the next paragraph when no empty line separates them.

## Sections and passages

F-3.

- **Markdown:** ATX headings (`#` to `######`) delimit sections, by a simple line-by-line analysis that keeps offsets. LangChain's `MarkdownHeaderTextSplitter` is not used, since it does not keep positions.
- **Plain text and PDF:** one implicit section per document in the MVP (Q-8 for PDF headings).
- **Passages:** each section is split with `RecursiveCharacterTextSplitter` (langchain-text-splitters) with `chunk_size=1200` characters, `chunk_overlap=150`, `add_start_index=True` *(default choice)*. A passage's absolute offset is the section's offset plus `start_index`. A passage never crosses a section boundary.
- The overlap does not hinder citations: a citation is resolved to absolute offsets in `Document.text`, not in the passage.
- A passage does not cross a boundary between pages of different origins either (`text_layer` and `ocr`, v0.27): `build_passages` splits each section into runs of consecutive pages of the same origin, then splits each run. Any citation from an `ocr` passage therefore comes from a page read by vision.

## Language

F-5. **py3langid** (BSD-3, 4.6 MB, no download at startup) *(C-2)*. Lingua, more accurate, weighs 170 MB per wheel; fast-langdetect downloads its model at runtime.

Detection uses the **full** model (all languages), on a sample spread over the document: if the most likely language is neither `fr` nor `en`, the document is classed "other" and the report carries the warning `language_unsupported`. Restricting the model to FR/EN is not an option: tested, it then classes a German text as English with 97 % confidence.

## Caps

F-4.

| Cap | Default | Error |
|---|---|---|
| File size | 20 MB | 413 `payload_too_large` |
| PDF pages, PPTX slides (F-39, v0.33), ODP slides (F-41, v0.39) | 100 | 413 `too_many_pages`, checked before reading the slides |
| Characters after extraction | 250,000 | 413 `document_too_long` |
| Empty or too short text (< 500 characters) | — | 422 `document_too_short` |
| Pages to OCR (F-35, F-39, F-36): PDF pages without usable text, slides without text that show images (v0.33), uploaded image (one page, v0.34) | 30 | 413 `too_many_pages`, checked before any rendering, any image decoding and any call |
| OCR time budget (F-35) | 25 s, bounded by the deadline | none: remaining pages reported (`ocr_failed_pages`, warning `pages_ocr_failed`) |
| Output of one OCR call (F-35) | 8,000 tokens | none: the page is reported as failed |
| Pixels per image (image of a slide to read in v0.33, uploaded image in v0.34, F-36) | 50 Mpx | 413 `payload_too_large`, read from the header before any decoding; Pillow's guard (`DecompressionBombWarning`) at the same cap, raised as an error |
| Pixels of the slide images to read, per presentation (F-39, v0.33) | 250 Mpx, each placement of an image counted, 10,000 pixels at least | 413 `payload_too_large`, read from the headers before any decoding |
| DOCX or PPTX archive (F-39, v0.33), ODT, ODP or EPUB (F-41, v0.39) | 2,000 entries, 100 MB uncompressed counted while reading, ratio of 100 per entry over 1 MiB | 413 `payload_too_large`, checked before any parser |
| Reading order of an EPUB (F-41, v0.39) | as many documents as allowed entries (2,000) | 413 `payload_too_large`, before reading a chapter |
| Text written by an ODT, an ODP or an EPUB (F-41, v0.39) | 2 × 250,000 characters, counted while reading, list markers, indents, separators and table padding included | 413 `document_too_long`, without finishing the read |
| Subtitle text (F-41, v0.39) | 2 × 250,000 characters kept, 16 × 250,000 characters of lines read, one block (cue) per 5 characters allowed, that is 50,000 | 413 `document_too_long`, without finishing the read |
| Text before normalization (F-41, v0.39): sent text or text file, Markdown, text drawn from a DOCX, an ODT, an EPUB, a web page or pasted HTML (judged on its extracted text, like a page); text of the pages of a PDF, of the slides of a PPTX or of an ODP, text layers and OCR transcriptions counted together (0.40) | 16 × 250,000 characters, before as after the expansion of compatibility characters (NFKC, up to 18 characters for one), bounded without normalizing; 2 × 250,000 for subtitle text | 413 `document_too_long`, before normalization |
| Markup of an OpenDocument part (`content.xml`, `styles.xml`) or of an EPUB's reading order (F-41, v0.39) | 16 MiB uncompressed | 413 `payload_too_large`, before the parser |
| Markup nodes (tags and attributes) of an ODT, an ODP or an EPUB (F-41, v0.39), of a DOCX or a PPTX (0.40) | ODT or ODP: 400,000 for `content.xml` and `styles.xml` together; EPUB: 200,000 for all its chapters, 50,000 for each of its container, its package and its encryption list; DOCX or PPTX: 400,000 for all its XML parts together, by their name or by the type `[Content_Types].xml` declares; counted in the bytes | 413 `payload_too_large`, before the parser |
| Elements of an HTML page before trafilatura: web page, pasted HTML, text file that contains HTML (0.40) | 50,000 elements, 200,000 elements and attributes together, and 1,000,000 for the summed element depths (each counts its ancestors and itself); counted by libxml2's tokenizer, which stops at the first element too many | 413 `payload_too_large`, before the tree is built |
| Attributes of HTML tags: web page, pasted HTML, EPUB chapter (F-41, v0.39) | a tag with 32 attributes or more counts the square of its attribute count; 4,194,304 (2²²) at most for the page; counted by libxml2's tokenizer, without the tree | 413 `payload_too_large`, before the tree is built |
| Repetitions of an OpenDocument table row or cell (F-41, v0.39) | 64, empty cells removed | none: the rest is ignored |
| Numbers of an ODT, an ODP or an EPUB (F-41, v0.39): list level, start number | indent of 10 levels at most, start at most 1,000,000 | none: the value is brought back to the cap (start beyond it: 1) |

## Upload formats

P1: F-36, F-39, F-40; P2: F-41. The format comes from the content, never from the declared `Content-Type`; the extension only tells Markdown from plain text, and lets a text file in. A home-made detector of about twenty rules is enough for an allow list *(C-22)*. Delivered for PDF and text in v0.31 (F-40, `ingestion/detect.py`, `detect_file`), for DOCX and PPTX in v0.33 (F-39), for PNG, JPEG and WebP images in v0.34 (F-36), for subtitles, EPUB and OpenDocument in v0.39 (F-41):

| Signature | Format |
|---|---|
| `%PDF-` | PDF ([PDF](#pdf)) |
| `PK\x03\x04`, then the type of the main part declared by `[Content_Types].xml` | DOCX or PPTX (v0.33). Refused with a 415 that names them, whatever their name: macro-enabled file (`vbaProject.bin` entry, or `macroEnabled` main part), XLSX workbook, template (`.dotx`, `.potx`), slide show (`.ppsx`), any other ZIP archive. An archive that does not open: 422 `document_unreadable`; too many entries: 413 |
| `PK\x03\x04` with a `mimetype` entry | ODT, ODP or EPUB (v0.39) depending on its exact content. Refused with a 415 that names them: macro-enabled OpenDocument (a module under `Basic/`, apart from indexes of empty libraries, or an entry under `Scripts/`), template (`.ott`, `.otp`, advice: save as `.odt` or `.odp`), master document (`.odm`), spreadsheet, drawing or any other OpenDocument |
| `\x89PNG`, `\xFF\xD8\xFF`, `RIFF....WEBP` | PNG, JPEG or WebP image (v0.34): an image is one page, read by OCR. GIF, TIFF and BMP: a 415 that names them and advises PNG or JPEG |
| `ftypheic`, `ftypavif` and neighbouring brands | HEIC or AVIF photo: a 415 that asks for a JPEG and says how to get one on an iPhone |
| `WEBVTT` (followed by whitespace or the end), SRT block (number then `00:00:00,000 -->`), after an optional BOM and spaces, in UTF-8 or UTF-16 with BOM | subtitles (v0.39), whatever the file name; in another encoding, a 415 that advises UTF-8 |
| `{\rtf`, `<?xml` or `<svg`, `<!DOCTYPE html` or `<html`, after an optional BOM and spaces | recognized but not accepted format: a 415 that lists the formats. The HTML file stays refused even since v0.35, where the F-6 extractor exists ([Web pages](#web-pages)): accepting it as an upload is a possible next step |
| UTF-8 (or UTF-16 with BOM) without a null byte, extension `.txt`, `.md` or `.markdown` | Markdown if the extension is `.md` or `.markdown`, or if there are ATX headings outside code blocks; plain text otherwise |
| anything else | 415, whose message lists the accepted formats |

### Text

F-40, v0.31.

- A Markdown or text file follows exactly the path of text sent in JSON (F-1): same normalization, same sections drawn from ATX headings, same fingerprint (SHA-256 of the decoded text), no page location.
- The UTF-8 BOM is removed; UTF-16 with BOM, little or big endian, is decoded.
- Refusals each have their own message, followed by the list of accepted formats: null byte (binary file, or text in another encoding), text that is neither UTF-8 nor UTF-16 with BOM (advice: save as UTF-8, the typical case being Windows-1252), text whose name does not end in `.md`, `.markdown` or `.txt`, unrecognized format.
- An empty `.txt` file is a valid but empty text: 422 `document_too_short`, not 415.
- The check of known signatures covers the start of the file (4 KiB) after the BOM and whitespace.
- Recognized binary formats that are not read (ZIP archive, old Office formats `.doc`, `.ppt` and `.xls`, GIF, TIFF, BMP images, HEIC or AVIF photos) also have a 415 that names them, with advice for images (v0.34: PNG or JPEG, JPEG for a photo); a BMP is recognized only by its 4 reserved null bytes, so that a text starting with "BM" stays text.
- The detector runs in a thread, since it decodes the text (up to 20 MB).

### DOCX

F-39, v0.33, `ingestion/word.py`. python-docx *(C-23)* opens the package once the archive is checked, then the body is walked in document order and rendered as Markdown, which then follows the Markdown path (sections drawn from headings, passages, no page location; fingerprint: SHA-256 of the file).

- **Headings:** by the style's internal name, never by its identifier, which Word translates (`Titre1`): `Title` at level 1, `heading N` at level N + 1, otherwise by the outline level of the paragraph or its style (`outlineLvl` N at level N + 2, 9 being body text).
- **Lists:** `- ` for a bullet, `1. ` for any numbered format, numbering tracked per list and per level, indentation by level, numbering taken from the style, `numId` 0 removing it.
- **Tables** in Markdown (a real DOCX of the study held 18 % of its text in them), merged cells filled, a one-column table (a frame) rendered as paragraphs.
- **Text box:** after the paragraph that anchors it, read only once (the VML copy of `mc:Fallback` is ignored).
- **Footnotes and endnotes** numbered in the order of their first reference (`[^1]`) and defined at the end.
- **Left out:** headers and footers, comments, deleted revisions, field codes, tables of contents (`toc N` styles), hidden text (`w:vanish`: invisible to the reader, a known injection vector, F-30; white text stays, the document is data and never an instruction).
- Embedded objects (OLE) are never opened and are ignored, like images (no OCR of a DOCX's images).
- A file python-docx cannot read: 422 `document_unreadable`.

### PPTX

F-39, v0.33, `ingestion/powerpoint.py`. python-pptx *(C-23)*.

- A slide is one page, numbered in presentation order, and citations carry its number.
- Content of a slide: its title, then its other shapes in slide order (text boxes and placeholders paragraph by paragraph, tables in Markdown, groups opened), then its speaker notes after an empty line, behind `Notes : ` (`Notes: ` if the presentation is not in French).
- Each paragraph is a line; a line break inside a paragraph becomes a space.
- Footer, date and slide-number placeholders, repeated on every slide, are left out; hidden slides are read.
- A slide's text goes through page normalization ([Normalization](#normalization)); slides are joined like PDF pages (`build_paged_document`, which also serves PDFs) and form a single section.
- More than 100 slides: 413 `too_many_pages` before reading the slides.
- A slide without text is skipped and named in `skipped_pages` (warning `pages_skipped`), with its cause: an image (any text it has is in the image) or nothing written.
- No readable slide: 422 `no_text_detected`, whose message names the slides and their cause and advises sending the presentation exported as PDF.

### Slides of images

F-39, F-35, v0.33, `ingestion/image.py`. When OCR is on, a slide without text (no shape, no notes) that shows images goes through the OCR chain of PDF pages ([OCR of pages without usable text](#ocr-of-pages-without-usable-text): same model, same prompt, same upright second chance, same failures).

- **Drawing the page without a rendering engine:** a white page of the slide's shape, its longest side at `QUIZTONIC_OCR__SIDE_PX` (1,754) pixels like a PDF page, where each image is placed in its frame, cropped as the slide shows it, groups brought back to their child space, in stacking order. A turned or flipped shape is placed upright; the model straightens a page read askew, not a single image.
- **Pillow** *(C-40)*: PNG, JPEG, WebP, GIF and BMP decoders only (not TIFF, FlashPix or WMF, whose decoders have had flaws), size read from the header and refused beyond 50 Mpx (413) before any decoding, EXIF orientation applied, transparency laid on white, grayscale (a 16-bit PNG keeps its 8 high bits, which Pillow's conversion would clip to white).
- An image that no allowed decoder reads (vector, damaged), or that is not in the file (a simple link, `r:link`), is left out and noted in the logs (`slide_picture_unreadable`); a slide none of whose images can be read stays skipped with the cause `image`.
- These slides count in the cap of pages to OCR, checked before any decoding ([Caps](#caps)). Without OCR (`ingest()`, reading bench, OCR off), they stay skipped and named.
- **File sizes bounded** (N-14): an image's position and size, and a group's child space, come from the file, which may announce a frame of 10^12 EMU or a child space of one unit. Each frame is therefore clipped to the page, and the image to the part that stays visible: a frame outside the page is neither drawn nor decoded, and no resizing targets more pixels than the page has (1,754 × 1,316 for a 4:3 slide), which `paste_region` also checks. An unreadable or infinite geometry leaves the image out instead of refusing the presentation.
- **Work bounded before any decoding:** each image is opened once per slide to read its header, and what it will decode is counted for each of its placements (a JPEG at the smallest scale, 1/2, 1/4 or 1/8, that still covers its frames; a placement counts at least 10,000 pixels, for the fixed work of a paste).
  - Beyond 250 million pixels for the whole presentation *(default choice)*, 413 `payload_too_large`, which names the slides and advises sending fewer slides or the presentation exported as PDF.
  - Decoding and stretching cost about 5 ms per million pixels (measured 2026-12-04), so about one second at the cap; 30 slides each showing a full-frame phone photo decode about 90 million pixels, 30 Full HD screenshots about 60 million.
  - The same image placed N times counts N times: a 49 Mpx image compressed to a few tens of KB, placed 10 times, is refused without being decoded.
- **Memory bounded:** a slide's images are placed one by one, in stacking order (decoded, cropped, stretched, placed, then released before the next); memory holds the page and one image, never all the images of a slide. An image placed several times in a row is decoded only once; keeping all the decoded images of a slide to place them again would hold several images at once, and the pixel budget already bounds the work if placements alternate between two images.
- **DOCX:** a DOCX's images are neither decoded nor rendered (`word.py` reads only the text), so these bounds do not apply to it.

### Images

F-36, v0.34, `ingestion/image.py`, `read_image`. A PNG, JPEG or WebP image is a page without a text layer, read by the OCR chain of PDF pages ([OCR of pages without usable text](#ocr-of-pages-without-usable-text): same model, same prompt, same upright second chance, same failures) and assembled by `build_paged_document`; citations carry page 1.

- It goes through Pillow like slide images *(C-41)*, with only the PNG, JPEG and WebP decoders: file size bounded like a PDF (20 MB), pixel size read from the header and refused beyond 50 Mpx (413) before any decoding, EXIF orientation applied (a phone photo saved lying down arrives upright), transparency laid on white, grayscale, then PNG.
- The image is set to `QUIZTONIC_OCR__SIDE_PX` (1,754 pixels) on its longest side, reduced or enlarged, like a rendered PDF page: the OCR chain was measured at this size, and the default model bills an image at the same price whatever its size. A larger JPEG is decoded directly at the nearest reduced scale that still covers this size.
- The image is decoded even without OCR, so that a damaged or truncated image is a 422 `document_unreadable` in every case.
- Without readable text, 422 `no_text_detected`, whose message says why (OCR off, no result, or failed and worth retrying) and advises a sharper photo or the text itself. Without OCR (`ingest()`, reading bench, OCR off), an image is therefore always this 422.

### Subtitles

F-41, v0.39, `ingestion/subtitles.py`. An SRT or WebVTT file is a sequence of cues; the reader keeps the text and start instant of each and removes the rest:

- removed: `WEBVTT` header and its metadata, `NOTE`, `STYLE` and `REGION` blocks, numbers and identifiers, timings and position settings, style tags (`<b>`, `<i>`, `<c.class>`, `<lang>`, `<font>`), ruby annotations, instants inside a cue, SSA commands (`{\an8}`), direction marks; entities are decoded;
- a cue identical to the previous one, or that starts again with the previous one's last line (rolling subtitles of automatic transcripts), is written only once;
- the speaker comes from a voice tag (`<v Ana>`) or from a "Name:" that opens at least two cues (Zoom transcripts); it is written once, at the head of the paragraph;
- cues are joined into paragraphs: a new paragraph when the speaker changes, or after a cue that ends a sentence when the paragraph reaches 500 characters or a 2 s silence follows, and at the latest at 1,500 characters without a sentence end *(default choice)*;
- each cue is normalized alone, then cues are joined by a space and paragraphs by an empty line: the position of each cue in the text is therefore exact (`Document.cues`);
- a single section, no pages; citations carry `timestamp`;
- no text cue: 422 `document_too_short`.

### EPUB

F-41, v0.39, `ingestion/epub.py`.

- **What is read:** `META-INF/container.xml` names the package document (OPF), whose manifest and reading order (`spine`) give the documents to read, each once.
- **Left out:** the navigation document (`properties="nav"`, or `toc` of the EPUB 2 guide), which repeats the headings; `linear="no"` documents (appendices); whatever is neither XHTML nor HTML; any reference outside the package (address, absolute path or one that climbs above the root): nothing is downloaded, no style sheet, font or script is loaded. A page made of at least 5 links to the book's other documents, carrying at least 80 % of its text, is an unmarked table of contents, left out *(default choice)*.
- **Decoding:** each document is decoded by its XML declaration (an EPUB 2 may be in Windows-1252; an encoding outside the list of [Web pages](#main-text-extraction) is ignored), otherwise like a web page (`decode_html`), charset-normalizer's detection done once per book, its chapters sharing one encoding.
- **Parsing:** by libxml2's HTML parser (`html.parse_html`: no network, no external entity), cleaned like a web page (`html.clean`: scripts, hidden elements), then rendered as Markdown by a home-made walk and not by trafilatura, whose main-text search lost chapter titles placed in a list (Google Docs exports): headings `h1` to `h6`, paragraphs, lists `- ` and `1. ` (start number included), tables in Markdown (merge bounded to 64 columns, one-column table as paragraphs), preformatted blocks; images, navigation, ruby annotations and page markers (`epub:type="pagebreak"`) left out.
- The Markdown follows the Markdown path (sections drawn from headings, passages, no pages); each titled section becomes a `Chapter`.
- **Refused:** a book under DRM (`META-INF/rights.xml` or `sinf.xml`, or `META-INF/encryption.xml` that encrypts something other than obfuscated fonts): 422 `document_unreadable` that says so. A book without a readable container or package, or that the parsers cannot read: 422 `document_unreadable`.

### ODT

F-41, v0.39, `ingestion/opendocument.py`. `content.xml` and `styles.xml` are read by lxml without entities or network, and the body is rendered as Markdown like a DOCX:

- `text:h` heading of outline level N at level N + 1, `Title` style (or one inheriting from it) at level 1, a paragraph style with an outline level like a heading;
- lists `- ` or `1. ` by the level's list style, numbering continued (`continue-numbering`, `continue-list`) and start value;
- tables in Markdown, covered cells filled;
- frames and shapes after the paragraph that anchors them;
- footnotes and endnotes numbered in the order of their first reference.
- **Left out:** headers and footers, comments, deleted revisions, generated indexes and tables of contents, hidden text and sections (`text:display="none"` or conditional, hidden paragraph field: invisible to the reader, a known injection vector, F-30), alternative text of images, displayed numbers, embedded objects never opened.
- A password-protected file (`encryption-data` in `META-INF/manifest.xml`): 422 `document_unreadable`.

### ODP

F-41, v0.39. Read like a PPTX, one slide per page: its title (`presentation:class="title"`), then its other frames and shapes in order (tables in Markdown, groups opened), then its notes behind `Notes : `; footer, date and number frames left out.

- More than 100 slides: 413 before reading one.
- A slide without text that shows an image is skipped with the cause `image`, without OCR *(default choice)*: composing the page would need a rendering of OpenDocument shapes that `image.py` does not do, and an ODP of images can be exported as PDF, which OCR reads; the message advises it.

### Pasted HTML

F-6, v0.35, `ingestion/html.py`, `looks_like_html`.

- A text sent in JSON, as `plain` as well as `markdown`, is read as HTML if it starts with `<!DOCTYPE html` or `<html`, or if at least 5 known HTML tags make up at least 10 % of the visible characters, outside Markdown code blocks and code spans *(default choice)*.
- It then goes through the web-page extractor ([Web pages](#web-pages)); its `source_type` is `html`, without an address, and the report carries the warning `html_converted`.
- Corpus measurement: the pasted HTML fragment there has 62 tags, 22 % of its visible characters; no other text or Markdown of the corpus and the bench exceeds 0.4 % (an MDN page that talks about tags, the list of URLs to refuse).
- A fragment without `<html>` or `<body>` is read whole as a single article: there is no main text to search for in it.

### Security of archives and markup

N-14, v0.33, `ingestion/ooxml.py`. No parser opens the archive before `check_archive`.

- **Entries and sizes.** The entry count is read from the end record before `zipfile` loads the central directory (a ZIP64 archive writes 65,535 there: refused too); the file size is bounded like a PDF's; then each entry is read once and its uncompressed bytes are counted as reading goes, without trusting the declared sizes: beyond 100 MB in all, or a ratio of 100 for an entry over 1 MiB (a small repetitive XML part exceeds this ratio harmlessly), 413 `payload_too_large`.
- **Refused before any parser** (422 `document_unreadable`): an entry that fails its CRC or does not decompress makes the file damaged; an absolute or `..` path, two names identical up to case (part names are case-insensitive), a nested archive (ZIP, gzip, 7z, RAR, xz, bzip2), except Office packages embedded under `embeddings/` (a chart's workbook, never opened), and an XML part that declares a DTD or an entity (`<!DOCTYPE`, `<!ENTITY`, in UTF-8 as in UTF-16; Office never writes one).
- **No outside reach.** `TargetMode="External"` relationships are never followed (python-docx and python-pptx record them without opening them; tested without network) and OLE objects are never opened.
- **XML parsing.** XML is read by lxml (libxml2, not expat) without entity resolution, without DTD and without network, in both libraries as in `ooxml.parse_xml`, which also refuses, since v0.39, any document that declares an entity (seen in the parsed tree, whatever the encoding, UTF-32 included).
- **Parts by declared type** (since 0.40, *C-47*). An entry that `[Content_Types].xml` declares as XML (a type in `xml`, declared for its name or its extension, as python-docx and python-pptx read it) is an XML part whatever its name, examined and held to UTF-8 or UTF-16 like the others: these libraries read a part by its declared type, and a main part renamed `document.bin` was read without these checks.
- **Node count.** The nodes of all XML parts are counted in the bytes while the archive is read (each `<` and each `=`), 400,000 at most together, as for an ODT: python-docx and python-pptx read all parts at once, without a cap of their own (360 MB for a 6 MB Word file of a million paragraphs; 100 MB uncompressed would hold 50 million nodes). The largest real file of the corpus has 64,000; the 355-slide presentation 250,000, refused for its slides.
- **One rule for which parts count.** `ooxml.office_xml_part` (name in `.xml`, `.rels` or `.vml`, or declared type in `xml`) says which parts `check_archive` counts and which parts a reader may parse: python-docx builds the tree only of the types it knows (styles, numbering), the Word reader parses the other parts it reads itself (footnotes and endnotes, or styles and numbering of an unknown type), and such a part outside the rule is ignored as if absent. Before, a notes part named `f.bin` and declared as bytes escaped the count and was read: 7 million nodes in a 10 MB file, 2.7 s and 1.6 GB per request.

**OpenDocument and EPUB** (v0.39): the same archive checks (`check_archive` with per-family rules, `ArchiveRules`), with two differences: every entry is examined, and it is an entity declaration (`<!ENTITY`, in UTF-8 as in UTF-16) that gets the file refused, not a DTD, since a book's XHTML declares one; carried Office packages (workbook, `.thmx` theme) are allowed as nested archives, never opened. The repetition counts of an OpenDocument table are capped at 64 and the written text is counted while reading ([Caps](#caps)), so that a small file does not expand into a huge text.

**Hardening from independent security reviews** (files built to cost time or memory). Each case is refused or read in under a second, with a test.

- *First review:*
  - markup capped at 16 MiB per part and in nodes (tags and attributes) counted in the bytes before the parser, which bounds the time and memory of reading a file stored without compression: libxml2 takes about 130 bytes per element or text and 250 per attribute, so about 100 MB for an ODT's 400,000 nodes, when the largest file of the corpus has 77,000;
  - list markers, indents and table padding counted in the budget;
  - list levels and start numbers from the file capped;
  - chains and cycles of styles resolved once each;
  - linear-time regular expressions for subtitle tags and for spaces around line breaks (`normalize`, also for the other formats);
  - subtitles read as a stream, with their own budget.
- *Second review:*
  - HTML cleaning (`html.clean`) in a single pass, each changed text written once, instead of lxml's `drop_tree` and `drop_tag`, which copied all the text gathered so far at each removed element (8 s for 20,000 hidden elements, a few minutes for a 5 MB page); this closes the same hole for web pages and pasted HTML;
  - the attribute guard before the HTML tree, for these three paths: libxml2's HTML tree builder, in 2.14 as in 2.15 and on its main branch, walks the attributes already set to add each one, so 200,000 attributes on one tag took 35 s, when its tokenizer alone reads them in 0.03 s. Attributes are counted by that tokenizer, run without a tree (`html.count_attributes`), and not by a home-made reading of the tags, which a comment, raw text (`script`, `textarea`, `title`…) or an open quote fooled; the same count serves a book's node cap;
  - the number of cues capped (250,000 one-letter cues took 2 s);
  - text length bounded before normalization, NFKC expansion included (20 MB of U+FDFA took 36 s and 3 GB);
  - ODT and ODP readers without nested generators, each level of which went over every paragraph again;
  - in cleaning, only the superscripts that can still be numbers follow the text (250 nested superscripts made each element pay 250 steps);
  - encodings limited to those browsers read ([Main text extraction](#main-text-extraction): `punycode`, which Python decodes in quadratic time, would have taken hours for a 16 MB chapter that declares it);
  - XML parts of a DOCX, a PPTX, an ODT, an ODP and an EPUB's package refused (422) if they declare an encoding other than UTF-8 or UTF-16, which their standards impose (in hand-written UTF-7, `+ADw-` is a `<` that the byte count does not see), at the archive check since python-docx and python-pptx read their parts themselves.
- *Fourth review:* the XML declaration must come first (after the byte order mark only) and end within the first 512 bytes, otherwise the part is refused too: blanks added inside the declaration pushed its encoding out of sight, and a null byte in its name caused a 500 error instead of a refusal (422).

Nesting is bounded by libxml2 (256 levels in XML, beyond which the file is unreadable; 255 in HTML, beyond which deeper text is lost), which also bounds the readers' recursion.

## Web pages

F-6, v0.35. `POST /v1/quizzes` with `{"source": {"type": "url", "url": "https://…"}}`. The server reads the page itself (`ingestion/web.py`, `PageFetcher`), within the request's deadline, then extraction (`ingestion/html.py`) runs in a thread *(C-42)*.

### SSRF guard

N-14. An address given by the client could make the server read a machine on its own network: cloud metadata service, database, admin page. The starting address and each redirect go through the same checks, in this order:

1. **Syntax, before the URL parser:** 2,048 characters at most; control character, tab, line break and backslash refused; then `http` or `https`, no user name or password, port 80 or 443 (or implicit), a host name, an IPv4 in canonical dotted notation or an IPv6 in brackets. A host such as `2130706433`, `0x7f000001` or `127.1`, which the system resolver turns into 127.0.0.1, is refused.
2. **Names that never lead to the public web:** `localhost` and the domains `local`, `localdomain`, `internal`, `intranet`, `lan`, `home`, `corp` and `arpa`, as well as a name without a dot.
3. **Addresses:** every address of the name (A and AAAA) must be public; a single other one is enough to refuse. Refused: private, loopback, link-local (including 169.254.169.254, the metadata address), multicast, reserved, unspecified, shared (100.64.0.0/10), and any IPv6 that leads to a non-public IPv4: IPv4-mapped (`::ffff:`), NAT64 (`64:ff9b::/96`, judged by the IPv4 it carries, while Python classes the whole range as reserved), 6to4 and Teredo.
4. **Connection to the checked address:** the network transport under httpcore (`PinnedBackend`) connects only to the addresses checked in step 3 for this host and port, never to a second DNS answer (rebinding); TLS always checks the certificate against the host name.

Fetching:

- Requests go out through an httpcore pool (one connection, no retry), without an httpx client: no proxy variable from the environment is read, no cookie or credential is sent.
- Redirects (301, 302, 303, 307, 308) are followed by hand, 3 at most, never from `https` to `http`.
- A total time limit (10 s) covers resolution, connections, redirects and body.
- The body is limited to 5 MB, counted on receipt then after decompression (gzip, deflate); a larger `Content-Length` is refused before reading.
- Only HTML is read (`text/html`, `application/xhtml+xml`, or no declared type): a PDF by address gets a 415 that invites sending it as an upload; any other type or a binary body gets a 415 that says so.

Messages never say which address a name gave, nor whether the refusal comes from DNS or from the address check: an unknown name and a private address get the same 422 `url_not_allowed`, so that a caller cannot map the internal network. Logs (`web_page_fetched`, `web_page_refused`, `web_page_failed`, `web_page_timeout`) and the trace (`{"type": "url", "host": …}`) carry only the host, never the path or the parameters of the address, which may contain a token.

Errors: 422 `url_not_allowed` (address refused, or reading of web pages turned off), 422 `document_unreadable` (HTML that decoding or the extractor cannot read: any unexpected error is brought back to it, never a 500; also applies to pasted HTML), 502 `url_fetch_failed` (server unreachable, response other than 2xx, redirect without target or one too many, unknown compression), 504 `url_timeout`, 413 `payload_too_large`, 415 `unsupported_media_type`.

### Main text extraction

By trafilatura *(C-42)*, on the HTML already read, never with its own client (`fetch_url`):

- **Decoding** (`decode_html`): BOM, then the charset of the `Content-Type` header, then that of the `<meta>` of the first 4 KiB (latin-1 and ASCII read as Windows-1252, as a browser does), then UTF-8 if valid, then charset-normalizer's detection, then Windows-1252.
  - Encoding names are read as the WHATWG Encoding standard, the browsers' one, says (v0.39): each of its 221 labels leads to the decoder it designates (`iso-8859-9` and `latin5` to Windows-1254, `tis-620` and `iso-8859-11` to Windows-874, `gb2312` to GB18030, `euc-kr` to Windows-949, `shift_jis` to Windows-31J, `big5` with its Hong Kong extension).
  - Another name that Python knows (`latin-1`, `iso8859_9` guessed by charset-normalizer) is read like the labels of the same codec, and the Windows code page of Big5 is allowed.
  - Its "replacement" labels (ISO-2022-KR, HZ-GB-2312, ISO-2022-CN), which can hide markup, `x-user-defined` and any other name, including a name that contains a null byte, are ignored like an unknown name, detection included: a codec that is not a text encoding (`zlib`, `base64`, `hex`, `rot13`…) cannot make decoding fail, nor can a codec slow on hostile bytes (`punycode`: about 10 minutes for 5 MB) occupy it, nor UTF-7 hide markup.
- **Cleaning by lxml** before trafilatura, without network, comments and processing instructions removed:
  - what a reader does not see (`hidden` attribute, `aria-hidden="true"`, inline `display:none` or `visibility:hidden`, `template`, `noscript`, scripts, styles, frames, objects, forms), a known injection vector (F-30) and the rule of a DOCX's hidden text;
  - Wikipedia's apparatus ("edit" links, note references and lists, navigation boxes);
  - a numeric superscript written `^` (`10^6`, not `106`).

  Content hidden by a style sheet is still read: F-30 treats it like the rest of the document. A page whose tags carry thousands of attributes is refused before the tree is built (413, [Caps](#caps), v0.39), and cleaning is done in one linear pass (v0.39).
- **Cap before trafilatura** (0.40, C-47): a page of more than 50,000 elements, of 200,000 elements and attributes together, or whose summed element depths pass 1,000,000, is refused before the tree is built (413 `payload_too_large`, which advises sending the text), on the three paths that lead to the extractor (address, pasted HTML, text file that contains HTML).
  - Elements are counted by libxml2's tokenizer, the one that builds the tree: it sees every element the tree will have, comments, raw text and content after `</html>` included, and the count stops at the first element too many (a 20 MB paste is refused in a few milliseconds).
  - trafilatura is neither linear nor frugal: 100,000 short paragraphs (2 MB) took 14 s, and 5 MB of tags with 31 attributes 2 GB; the largest real pages measured ("Paris" and "France" on Wikipedia, 3 MB) have 28,000 elements and 102,000 elements and attributes, read in 0.9 s with 86 MB.
  - trafilatura's time also follows depth, because it weighs each block by its descendants: 40,000 paragraphs in 250 nested blocks took 13 s, 40,000 links in 100 blocks 18 s; the summed depths of real pages go up to 460,000 ("Paris", 36 levels at most).
- **trafilatura to Markdown:** headings, lists and tables, no links, images or comments. Both modes (default and precision) run, and the result that keeps the most headings wins, the default mode on a tie; headings left empty are removed.
- The page then follows the Markdown path (sections drawn from headings, passages, no page location); fingerprint: SHA-256 of the body read.

Reading-bench measurements (`make reading-check`, free): the corpus's course page is read at 3.9 % character error against its ground truth, without its menu, its cookie banner, its breadcrumb, its sidebar or its hidden block; the Wikipedia article at 7.3 % against the same article as text, which lacks its tables; the blog post keeps its 9 headings.

### Limits of v1

A page built by JavaScript in the browser has almost no text in its HTML: 422 `document_too_short`, whose message advises copying the page's text or printing it to PDF. No headless browser, and no page behind a login.

### Deployment requirement, before any public opening

The checks above live in the process. A public deployment adds a second line, outside the code: an egress firewall (network rules of the container, the host or the virtual network) that forbids the service the private ranges, loopback, link-local and the cloud metadata address (169.254.169.254, `fd00:ec2::254`), and lets out only ports 80 and 443. An egress proxy would also do, but would need `PageFetcher` to go through it: the code ignores proxy variables today. Without this second line, `QUIZTONIC_WEB__ENABLED=false` turns off reading of web pages.
