# History

The project's changelog, newest first. It merges the version histories of the former product document (PRD, labels `PRD 0.x`) and the former design document (DESIGN, labels `DESIGN 0.x`); their version numbers are kept as labels because code, reports and other pages cite them. Section numbers (§) link to the English page that now holds that part. The current state is in [status.md](status.md), the lasting choices in [decisions.md](decisions.md); for a short overview, see [the guide](README.md#status).

From the end of the migration on, changes are recorded by pull requests and the Git history.

## Changelog

### 2026-12-07

- **DESIGN 0.54** — Bench runs mirrored into LangSmith experiments (C-58): `quiztonic quality publish`, `make quality-publish` ([§15.1](quality-bench.md)). *Why:* step 4 of [research/langsmith.md](research/langsmith.md): a comparison view for the demo.
- **DESIGN 0.53** — A demo review's aggregate figures are sent as feedback on the quiz's trace when the API traces, without extending its retention ([§14](operations.md)). *Why:* step 3 of [research/langsmith.md](research/langsmith.md): see reviews next to cost and configuration.
- **DESIGN 0.52** — Document text masked in traces by default (C-57, F-31). [§13](configuration.md): `QUIZTONIC_TRACE_CONTENT`. [§14](operations.md): `MaskingClient`, what is kept and what is dropped. *Why:* the repository is soon public, and anyone can turn tracing on ([research/langsmith.md](research/langsmith.md), step 2).
- **DESIGN 0.51** — Tester feedback without their documents. [§12.6](api.md): `quiztonic reviews summary --share`, aggregates in Markdown for the "Test feedback" form, with no question stem, quote, file name or path. *Why:* publication of the repository: testers use their own key, with no hosted instance (the publication audit: `git show 6cb72d3:docs/OPEN_SOURCE.md`).
- **DESIGN 0.50** — Real cost in LangSmith and a configuration fingerprint in every trace (C-56, C-7 completed). [§14](operations.md): `usage_metadata.total_cost` on every model call and on the root run (embeddings), `config_hash` and final numeric metadata. *Why:* step 1 of [research/langsmith.md](research/langsmith.md): LangSmith showed a zero cost for the three default models.
- **DESIGN 0.49** — Deciding quotes, on by default (C-55). [§8.1](generation.md): rule `deciding_quotes.md` at the end of the generation instructions, through `QUIZTONIC_GENERATION__DECIDING_QUOTES`. [§13](configuration.md): the setting. Quotes of hard questions that do not prove the answer drop by two thirds on the `dev` split, with no loss elsewhere. *Why:* quotes that prove the whole answer ([research/citation-support.md](research/citation-support.md) §7).
- **DESIGN 0.48** — Hedging of stalled verifications on by default at 20 s (C-54); 0 turns it off. [§7.5](architecture.md) and [§13](configuration.md): the default. [§11.3](models-and-costs.md): worst time over three `dev` runs, 81 s on average. *Why:* confirmation requested after C-52 ([research/latency.md](research/latency.md), §5.4).
- **DESIGN 0.47** — Grid for hard questions, as an option, off (C-53, PRD Q-15). [§8.1](generation.md): structured output `HardCandidateQuestion` and rule `hard_grid.md` through `QUIZTONIC_GENERATION__HARD_GRID`. [§9.1](verification.md): precheck `hard_grid`. [§13](configuration.md): the setting. Measured on a quick test: fewer truly hard questions than without the grid (6 against 9 out of 28) and more expensive; no default behaviour changes. *Why:* truly hard questions ([research/difficulty-levels.md](research/difficulty-levels.md) §7.7).
- **DESIGN 0.46** — Response time (C-52). [§7.5](architecture.md): `max_concurrency` goes from 10 to 20, the size of the largest quiz; hedging of verifications that get no answer (`HedgedModel`, `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S`), off by default. [§11.3](models-and-costs.md): measurement of 2026-12-07, where the time goes. [§13](configuration.md): the two settings. *Why:* worst time above N-7 ([research/latency.md](research/latency.md)).
- **DESIGN 0.45** — Quotes extended to whole sentences, as an option, off (C-51). [§9.1](verification.md): `QUIZTONIC_GENERATION__QUOTE_EXTENSION` and `generation/quotes.py`. [§13](configuration.md): the setting. Measured with no paid call on 268 questions: it does not pass the decision rule; no default behaviour changes. *Why:* quotes that do not prove the whole answer ([research/citation-support.md](research/citation-support.md) §6).
- **DESIGN 0.44** — Faithfulness judged on the quotes alone, as an option, off (C-50). [§9.2](verification.md): `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` and rule `verification_quotes.md`. [§13](configuration.md): the setting. [§15](quality-bench.md): options `--quote-faithfulness`, `--delivered-only` and `--difficulty` of `replay-verifier`. Replayed on 268 questions: it does not pass the decision rule; no default behaviour changes. *Why:* quotes that do not prove the whole answer ([research/citation-support.md](research/citation-support.md)).
- **DESIGN 0.43** — Difficulty levels, part two: measurements of the hard questions and of the mixed run (C-48 completed). [§8.1](generation.md): rule 12 of the generation instructions, no question about the document itself; the level threshold for medium questions read as a floor of 50% and a target of 80%; finding on hard questions (two distinct passages cited, but one is usually enough to choose: 8% truly hard; two fixes tried and withdrawn, PRD Q-15). *Why:* quality phase, medium and hard levels ([research/difficulty-levels.md](research/difficulty-levels.md)).
- **DESIGN 0.42** — Review mode of the test page (C-49). [§12.6](api.md): the owner's judgements recorded by `POST /demo/reviews` in `QUIZTONIC_DEMO__REVIEW_DIR` ([§13](configuration.md)), source returned by the page, `quiztonic reviews summary`; difficulty choice in the page. [§2.1](architecture.md): `api/review.py`, `cli/measure/reviews.py`. *Why:* the maintainer's tests on their own documents.
- **DESIGN 0.41** — Verifiable difficulty levels (PRD 0.28, F-10, C-48).
  - [§8.1](generation.md): the three levels defined by what the learner does, in `DIFFICULTY_DEFINITIONS`, the single source for the generator, the verifier and the judge; the generation instruction for medium questions aims higher than the definition (an answer that no single sentence gives).
  - [§6](retrieval.md): related passages of hard questions exclude the zone's neighbours; a zone without two distinct passages → medium questions.
  - [§9.1](verification.md): precheck `hard_one_passage`.
  - [§12.3](api.md): warning `hard_as_medium`.
  - [§15](quality-bench.md): passages and rewording per level in the report, conditions `retrieved_passage` and `cited_passages` of `answer-check`, profiles `medium-single` and `hard-single`.
  - *Why:* quality phase, medium and hard levels ([research/difficulty-levels.md](research/difficulty-levels.md)).
- **DESIGN 0.40** — Caps against hostile inputs that predate F-41 (C-47), with no change for real files.
  - [§4.6](ingestion.md): elements of an HTML page before trafilatura (50,000; 200,000 elements and attributes together; 1,000,000 for the sum of their depths), counted by libxml2's lexer; nodes of a DOCX or PPTX (400,000 for all its XML parts together); text of the pages of a PDF, PPTX or ODP bounded before normalization, OCR transcripts included.
  - [§4.7](ingestion.md): a part that `[Content_Types].xml` declares as XML is examined, held to UTF-8 or UTF-16 and counted whatever its name. The Word reader parses only the parts that `check_archive` counted (`office_xml_part`).
  - [§4.8](ingestion.md): cap before trafilatura on the URL, the pasted HTML and the text file that contains HTML, element depth included.
  - Numbers 0.40 and C-47 taken after 0.39 and C-46 of the F-41 pull request.
- **PRD 0.31** — F-31: masking of document text in traces is on by default; the full text becomes the option. The repository will be public, and anyone can turn tracing on toward their own account.
- **PRD 0.30** — Q-15: a third fix tried, the grid of wrong options built in a structured output; it does not make questions harder and costs more: setting off, the question stays open. *Why:* measurement of 2026-12-07 ([research/difficulty-levels.md](research/difficulty-levels.md), §7.7).
- **PRD 0.29** — Two open questions after measuring the difficulty levels: Q-15 (a hard question cites two distinct passages, but one alone is usually enough to choose the right answer) and Q-16 (one generator per level, set aside while a strong model costs more than the bound of €0.005 (about $0.006) per question). *Why:* measurements of 2026-12-07 ([research/difficulty-levels.md](research/difficulty-levels.md), §6.6 and §7).
- **PRD 0.28** — Verifiable difficulty levels (F-10, decision delegated by the maintainer to the coding agent).
  - The three levels are defined by what the learner must do: easy = recognize a fact that one sentence states ("recognition" replaces "recall", "one sentence of a passage" replaces "a single passage"); medium = understand or apply a passage; hard = combine facts from two distinct passages.
  - A targeted zone without two distinct passages gets medium questions instead of hard ones, with the warning `hard_as_medium`.
  - Q-13 settled.
  - D15: questions on the important content of the document, with no guessability test during generation.
  - *Why:* quality phase, medium and hard levels ([research/difficulty-levels.md](research/difficulty-levels.md)).

### 2026-12-04

- **DESIGN 0.39** — Subtitles, EPUB books and OpenDocument (PRD 0.27, F-41, C-46).
  - [§2.1](architecture.md): `ingestion/opendocument.py`, `epub.py`, `subtitles.py`.
  - [§4.1](ingestion.md): `source_type` gains `odt`, `odp`, `epub` and `subtitles`; `Document` gains `cues` (timestamped lines) and `chapters`.
  - [§4.6](ingestion.md): archive caps extended to ODT, ODP and EPUB, bounded EPUB reading order, written text counted during reading, table repetitions capped; after four security reviews: markup (16 MiB per part; nodes counted before the parser: 400,000 per ODT or ODP, 200,000 per book, 50,000 for its package; HTML attributes counted by libxml2's lexer, without the tree), XML parts in UTF-8 or UTF-16 only, XML declaration at the start and finished within the first 512 bytes, budget and number of cues for subtitles, text bounded before normalization, list levels and start numbers capped.
  - [§4.7](ingestion.md): `mimetype` row of the detector (OpenDocument macros, templates, master documents and spreadsheets get a 415), subtitles accepted by their signature; reading rules for subtitles, EPUB, ODT and ODP; security: archive rules per family, `parse_xml` refuses any entity declaration; encoding of an EPUB chapter read from its XML declaration, otherwise guessed once per book.
  - [§4.8](ingestion.md): linear HTML cleanup and attribute guard, also for web pages and pasted HTML; encodings read from the label table of the WHATWG Encoding standard; pasted HTML judged on its extracted text.
  - [§12.1](api.md): upload formats. [§12.3](api.md): `timestamp` and `chapter` fields of citations. [§19](development.md): F-41 delivered.
- **DESIGN 0.38** — Indicators for the definition of "easy" (C-45), with no product change. [§15](quality-bench.md): the run report gives the anchoring of right answers per difficulty (`evals/anchoring.py`, `totals.anchoring_by_difficulty`); `answer-check` gains the condition `cited_sentence` (`--condition`, repeatable), which shows the model only the cited sentences, and a report name suffix outside the default conditions. Measurement: [research/quality-phase.md](research/quality-phase.md) §4.8.
- **DESIGN 0.37** — Product robustness (review of 2026-12-04, C-44).
  - [§7.4](architecture.md): no model call starts after the deadline; a call cut off or never started is not a provider error (empty quiz → 422 naming the deadline); indexing keeps the time of one attempt or answers 503.
  - [§7.1](architecture.md): the replacement wave is capped at the remaining attempts.
  - [§9.4](verification.md): best-effort duplicate check (timeout of 10 s or the remaining time; a verified question is accepted without the check, with the warning `duplicate_check_skipped`, [§12.3](api.md)).
  - [§5.1](retrieval.md), [§10.1](models-and-costs.md), [§12.4](api.md): a 403 is a credit limit only if the message names a key or credit limit.
  - [§12.4](api.md): a lone half-character in a `detail` is replaced instead of causing a 500.
  - [§13](configuration.md): an unknown nested setting stops startup.
  - [§14](operations.md): a 500 is logged only once.
- **DESIGN 0.36** — Levers for the wrong options of easy questions, off by default (C-43). [§8.1](generation.md): rule `easy_distractors.md` appended to the system instructions by `QUIZTONIC_GENERATION__EASY_DISTRACTORS`. [§9.1](verification.md): precheck `length_cue` through `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK`. [§13](configuration.md): the two settings. Measured together on the quality bench ([research/quality-phase.md](research/quality-phase.md), §4.6): no gain, slower; no default behaviour changes. Numbers 0.36 and C-43 taken after 0.35 and C-42 of the web pages pull request.
- **DESIGN 0.35** — Web pages by URL (PRD 0.26, F-6, C-42).
  - [§2.1](architecture.md): `ingestion/web.py` and `ingestion/html.py`.
  - [§4.1](ingestion.md): `UrlSource`, `source_type` `html`, `Document.url`.
  - [§4.7](ingestion.md): pasted HTML delivered (threshold of 10% tags, measured on the corpus); an HTML file is still refused on upload.
  - New [§4.8](ingestion.md): anti-SSRF checks (syntax, local names, public addresses, connection pinned to the checked address, at every redirect), caps (5 MB, 10 s, 3 redirects), extraction by trafilatura after an lxml cleanup (encoding names that are not text ignored, extraction error as 422 `document_unreadable`), JavaScript pages not read, egress firewall required before the public opening.
  - [§12.1](api.md) to [§12.4](api.md): source `url`, `Citation.url`, warning `html_converted`, 422 `url_not_allowed`, 502 `url_fetch_failed`, 504 `url_timeout`, 413 and 415 for a web page.
  - [§13](configuration.md): `QUIZTONIC_WEB__*`. [§16](development.md), [§17](development.md): offline network tests, deployment requirement. [§18](development.md): trafilatura and its 8 dependencies, httpcore and charset-normalizer declared. [§19](development.md): F-6 anchor delivered.
  - Numbers 0.35 and C-42 taken after 0.34 and C-41 of the images pull request.
- **DESIGN 0.34** — Images of text on upload (PRD 0.25, F-36, C-41).
  - [§4.1](ingestion.md): `source_type` gains `image`. [§4.2](ingestion.md): `build_paged_document` also assembles images. [§4.6](ingestion.md): an uploaded image counts as one page to OCR; cap of 50 Mpx.
  - [§4.7](ingestion.md): image row of the detector delivered (PNG, JPEG and WebP read; GIF, TIFF, BMP, HEIC and AVIF refused with a 415 naming the format to send); reading rules for an image (`read_image`), scaled to 1,754 pixels like a PDF page.
  - [§12.1](api.md): upload accepts images. [§12.4](api.md): 413 above 50 Mpx, `document_unreadable` and `no_text_detected` for an image.
  - [§15](quality-bench.md): `images` set of `ocr-check`. [§18](development.md): Pillow also serves uploaded images. [§19](development.md): F-36 anchor delivered.
  - Numbers 0.34 and C-41 taken after 0.33 and C-40 of the Word and PowerPoint pull request.
- **DESIGN 0.33** — Word and PowerPoint files (PRD 0.24, F-39, C-40).
  - [§2.1](architecture.md): `ingestion/ooxml.py`, `word.py`, `powerpoint.py`. [§4.1](ingestion.md): `source_type` gains `docx` and `pptx`.
  - [§4.6](ingestion.md): archive caps checked before any parser, slides counted before being read.
  - [§4.7](ingestion.md): ZIP row of the detector (format read from the content types; macros, XLSX, templates, slideshows, OpenDocument and EPUB refused with a 415 naming them; damaged archive as 422); reading rules for DOCX and PPTX; security rewritten (DTDs and entities refused before the parser, OLE objects ignored instead of refusing the file, lxml and not expat); image slides read by OCR on a page composed of their images (`ingestion/image.py`, Pillow); cap of 50 Mpx per image read before decoding; frames cropped to the page, images placed one by one and at most 250 Mpx decoded per presentation (security review), linked-only image left aside.
  - [§12.1](api.md): upload accepts DOCX and PPTX. [§12.4](api.md): `document_unreadable`, `no_text_detected` delivered for slides.
  - [§13](configuration.md): `QUIZTONIC_LIMITS__MAX_ARCHIVE_ENTRIES`, `__MAX_ARCHIVE_MB`, `__MAX_ARCHIVE_RATIO`. [§18](development.md): python-docx, python-pptx and their dependencies, Pillow declared as a direct dependency. [§19](development.md): F-39 anchor delivered.
  - Numbers 0.33 and C-40 taken after 0.32 and C-39 of the request profiles pull request.
- **DESIGN 0.32** — Request profiles of the quality bench (*C-39*). [§15.1](quality-bench.md): `quality run --profile` (`mixed` by default, `easy-single`), profile pinned in the run, its name, its report and `HISTORY.md`; `compare`, replays and `baseline-compare` refuse to mix two profiles; `estimate --profile`. Proposal for a quality phase (definition of "easy", exit thresholds) in [research/quality-phase.md](research/quality-phase.md).
- **DESIGN 0.31** — Markdown and text files on upload (PRD 0.23, F-40).
  - [§4.1](ingestion.md): `FileSource` replaces `PdfSource`; its format is read from its content.
  - [§4.7](ingestion.md): detector `ingestion/detect.py` delivered for PDF and text; known signatures refused with a 415 naming the format (RTF, XML and SVG, HTML, WebVTT, SRT, archives, old Office, images) before the fallback to text; UTF-8 or UTF-16 text with BOM, without null bytes, for the extensions `.md`, `.markdown` and `.txt`; a text file follows the JSON text path; empty `.txt` file: 422 `document_too_short`.
  - [§4.2](ingestion.md), [§12.1](api.md), [§12.4](api.md): messages of the 415.
  - [§15.2](quality-bench.md): CER of the read text against the ground truth in the reading bench (`max_cer`).
  - `/demo` page: `.md` and `.txt` files go to upload, no longer as JSON.
- **DESIGN 0.30** — Full project review of 2026-12-04 ([project reviews](#project-reviews)), with no change to the API's responses.
  - [§2](architecture.md): layering rule rewritten and checked by `tests/unit/test_layers.py` (source descriptions and client keys in `domain`, `CatalogMonitor` in `llm`, diagnostic `quiztonic.smoke`, PNG tools in `png`); the product CLI has only `hash-key`, and the measurement commands (`cli/measure/`) appear only in a checkout that contains `evals/`.
  - [§5.1](retrieval.md), [§11.1](models-and-costs.md), [§12.3](api.md), [§12.4](api.md): a call cut off by a timeout counts in the cost report, marked incomplete with the warning `cost_incomplete`, and a task with an estimated cost is flagged; the OpenAPI contract describes errors as `application/problem+json`.
  - [§15](quality-bench.md): each run keeps the reading of each document (text fingerprint, OCR transcripts), and replays reread the same text or refuse; the metrics and the judge of `quality run` apply to the document as read by the service.
  - [§2.1](architecture.md), [§13](configuration.md), [§17](development.md), [§18](development.md): tree, two settings, a CI line and four dependencies updated; header reduced to the version.
- **DESIGN 0.29** — Cost levers (C-38). [§8.1](generation.md): slot type and difficulty in the user message, system instructions marked as a cache breakpoint (on by default), batched generation of first attempts as an option (`generation_batch.md`, `CandidateBatch`). [§13](configuration.md): `QUIZTONIC_GENERATION__PROMPT_CACHE`, `QUIZTONIC_GENERATION__BATCH_SIZE`. [§22](decisions.md): C-38. Measurements: [research/cost-levers.md](research/cost-levers.md).
- **DESIGN 0.28** — Evaluation suites retired, two measurement benches named (PRD 0.21, F-38). [§15](quality-bench.md): `quiztonic eval`, `quiztonic benchmark` and the suites `mini`, `fiction` and `long` retired, the per-document evaluator kept for the quality bench, `--suite bench-v1` by default for replays. [§15.1](quality-bench.md): "quality bench", commands `quiztonic quality` and `make quality-*`. New [§15.2](quality-bench.md): "reading bench" (`make reading-fetch`, `make reading-check`, `make reading-bench-check`, `quiztonic reading check`). Old names kept as deprecated aliases for one version. [§22](decisions.md): C-37.
- **DESIGN 0.27** — OCR of PDF pages without usable text (PRD 0.20, F-35, F-2, F-4).
  - [§3](architecture.md) and [§4.2](ingestion.md): pages without text and pages with unreliable text read by a vision model, page by page, in parallel within their own budget; cap of 30 pages (413 before any call); 422 `pdf_no_text_layer` only when OCR is off, reads nothing or fails.
  - [§4.4](ingestion.md): a passage does not mix text layer and OCR. [§4.6](ingestion.md): OCR caps.
  - [§10.2](models-and-costs.md) and [§10.3](models-and-costs.md): task `ocr`, default model `google/gemini-3.1-flash-lite`, image input checked at startup.
  - [§11.1](models-and-costs.md), [§12.3](api.md) and [§12.4](api.md): cost `by_task["ocr"]`, `ocr_pages`, `ocr_failed_pages`, warning `pages_ocr_failed`, origin `ocr` for citations.
  - [§13](configuration.md): settings `QUIZTONIC_OCR__*` and `QUIZTONIC_LIMITS__MAX_OCR_PAGES`. [§14](operations.md): child run `ocr` in the quiz trace, logs `ocr_*`.
  - [§15](quality-bench.md) and [§15.1](quality-bench.md): command `ocr-check`, pages to OCR in the bench's ingestion fingerprint, and the OCR model in the pinned read text.
  - [§4.2](ingestion.md) also: a transcript is rejected when it is cut off, empty while the audit saw text, or looping, with a single second chance; a rotated page is reread upright; 422 when OCR loses more than half of the pages that carry text; rendering scaled to the longest side in pixels; `(cid:N)` marks and scan noise detected (study of open-source projects, [research/ingestion-oss.md](research/ingestion-oss.md), R1 and R2).
  - [§15.1](quality-bench.md): the "plain LLM" baseline pins the text it really reads, without OCR pages; the output-token cap of the OpenRouter adapter also serves OCR.
  - [§22](decisions.md): C-36. Measurement in `evals/results/OCR.md`.
- **DESIGN 0.26** — "Plain LLM" baseline for the bench. [§15.1](quality-bench.md): `bench baseline` (one call per whole document, answers scored by the product's deterministic checks, free `--dry-run`), `bench baseline-judge` (calibrated judge on a sample), `bench baseline-compare`; the OpenRouter adapter accepts an output-token cap, not used by the product. [§22](decisions.md): C-35. No PRD requirement changes.
- **DESIGN 0.25** — Read text pinned in every bench run. [§15.1](quality-bench.md): `bench run` records the SHA-256 of the extracted text of each document read and their fingerprint (`pins.ingestion`, run report, `history.jsonl`); `bench compare` refuses (exit code 2) two runs whose read text differs, and warns for older runs, which have no fingerprint. [§22](decisions.md): C-34. No PRD requirement changes.
- **DESIGN 0.24** — Line structure of plain text. [§4.3](ingestion.md): a text with one paragraph per line keeps its single line breaks; a text wrapped at a fixed width keeps them before a bullet or a number, after a short line that ends a sentence, and around a heading (`ingestion/lines.py`, list markers shared with PDFs); measured on the copies of the bench PDFs, Project Gutenberg prose and texts copied from the web. [§22](decisions.md): C-33. Bench ingestion fingerprint re-recorded: three text variants move, no main file. No PRD requirement changes.
- **DESIGN 0.23** — Line structure of PDFs. [§4.3](ingestion.md): each PDFium line break is classified from the geometry of the drawn lines (merge, line break, paragraph); separators `U+2028` and `U+2029` kept by normalization; effect measured on the bench PDFs. [§22](decisions.md): C-32. Bench ingestion fingerprint re-recorded: runs before and after no longer read the same text.
- **DESIGN 0.22** — "Rival answer" distractors (track A of [research/guessability.md](research/guessability.md)). [§8.1](generation.md): option-writing rules in the generation prompt (version `42d101490d62`). [§22](decisions.md): C-31. Measurement on bench-v1 `dev` in `evals/results/bench-v1/PROMPT_A.md`. No PRD requirement changes.
- **DESIGN 0.21** — Cheaper measurements. [§11.1](models-and-costs.md) and [§15](quality-bench.md): the evaluation judge runs only with `--judge`; response cache for the commands `eval`, `benchmark` and `bench run` (`--no-cache`), which replays cost and duration, with one namespace per `--repeat` run; reports with product cost, actual spend and replay rate; the `bench run` cap applies to actual spend. [§22](decisions.md): C-30.
- **DESIGN 0.20** — One LangSmith trace per quiz (PRD 0.19, N-4, N-17). [§14](operations.md): the API keeps tracing according to `LANGSMITH_TRACING`, and a generation gives exactly one root run (tested offline, startup, `/v1/ready` and embeddings included); CLI commands no longer trace by default, `--langsmith` replaces `--no-langsmith` (kept, with no effect), one trace per document for evaluations, one per command for replays; the `--smoke` diagnostic never traces. [§15](quality-bench.md): no more LangSmith experiment (`evals/langsmith_experiment.py` removed), `bench run` always stops at the cap between two documents. [§22](decisions.md): C-29.
- **DESIGN 0.19** — Calibration of the evaluation judge (PRD 0.18, N-3). [§9.3](verification.md): the judge follows the definition of PRD [§10.1](product.md) for the exact key, while evaluations and replays keep the strict rule. [§15](quality-bench.md): judge banner according to its configuration (`CALIBRATED_JUDGE`): exact key and faithfulness calibrated, other criteria indicative. [§15.1](quality-bench.md): commands `judge-calibrate` (paid) and `judge-report` (free); judge cost estimated at $0.024 per question. [§22](decisions.md): C-28.
- **DESIGN 0.18** — Rule (b) and negated stems (PRD 0.17, F-13, N-3). [§7.1](architecture.md): `blind_check` node of the subgraph. [§9.1](verification.md): precheck `negated_stem`. [§9.3](verification.md): an undeterminable distractor no longer rejects on its own; blind check (reasons `blind_defensible`, `blind_output_invalid`); strict rule kept for evaluations. [§10.2](models-and-costs.md): route `blind`. [§10.3](models-and-costs.md): family check of the solver. [§12.3](api.md): `blind_check` and `models.blind` in the report. [§13](configuration.md): `QUIZTONIC_MODELS__BLIND`, `QUIZTONIC_REASONING__BLIND`, `QUIZTONIC_GENERATION__BLIND_TIMEOUT_S`. [§22](decisions.md): C-26, C-27.
- **PRD 0.27** — F-41 delivered: SRT and WebVTT subtitles, EPUB books, OpenDocument documents and presentations (ODT, ODP) accepted on upload.
  - Citations gain two optional fields: `timestamp` (timestamp in a video) and `chapter` (chapter of a book).
  - An ODP slide that shows only an image is skipped and reported, without OCR *(default choice)*.
  - Book under DRM and password-protected file: 422 `document_unreadable`; OpenDocument macros, templates and spreadsheets: 415.
  - F-3: timestamp and chapter as locations.
  - [§13](product.md): F-41 moved forward from phase 5 to phase 3.
  - *Why:* the maintainer's priority of 2026-12-04 (formats first); implementation of F-41 (DESIGN 0.39, C-46).
- **PRD 0.26** — F-6 delivered: a quiz from a web page, by its URL.
  - Caps set (5 MB, 10 s, 3 redirects, ports 80 and 443, no downgrade to `http`).
  - A URL that leads to a PDF gets a 415 inviting the user to upload it.
  - Pages built by JavaScript are not read in v1, with a message saying what to do.
  - HTML pasted into the text field is converted (`html_converted`).
  - N-14 and Phase 4: egress firewall required before the public opening.
  - *Why:* the maintainer's decisions of 2026-12-04 on the web-page proposal (its study note, removed once implemented, is in Git: `git show 6cb72d3:docs/research/url-proposal.md`); implementation of F-6 (DESIGN 0.35, C-42).
- **PRD 0.25** — F-36 delivered: images of text in PNG, JPEG and WebP accepted on upload and read by the OCR of F-35, one image counting as one page. Caps set: 20 MB and 50 million pixels. Image with no readable text: 422 `no_text_detected`; damaged image: 422 `document_unreadable`; GIF, TIFF and BMP refused with a 415 advising to send a PNG or a JPEG. *Why:* implementation of F-36 (DESIGN 0.34, C-41).
- **PRD 0.24** — F-39 delivered: Word documents and PowerPoint presentations accepted on upload.
  - A slide without text that shows images is read by OCR (Pillow image library, the maintainer's approval of 2026-12-04); a slide with nothing readable is skipped and reported.
  - New 422 `no_text_detected` when no slide has text, 422 `document_unreadable` for a damaged file or one refused for security; templates and slideshows get a 415 asking for a `.docx` or a `.pptx`.
  - N-14: OLE objects and external relationships are ignored rather than refused, since they are never opened or followed.
  - *Why:* implementation of F-39 (DESIGN 0.33, C-40).
- **PRD 0.23** — F-40 delivered: Markdown and text files accepted on upload. The `.markdown` extension joins `.md` and `.txt`; an empty text file gets a 422 `document_too_short` rather than a 415. *Why:* implementation of F-40; the empty-file case had been left "to be decided" by the test corpus.
- **PRD 0.22** — F-26 specifies what the report says about an incomplete cost (call cut off by a timeout) or an estimated one (project review, #23). [§12](product.md): the settled questions (Q-2, Q-3, Q-4, Q-5, Q-10) leave the table of open questions, with their answer.
- **PRD 0.21** — F-38: model comparison goes through the quality bench, one run per candidate configuration compared with the reference and its interval; the dedicated command and the evaluation suites `mini`, `fiction` and `long`, whose documents are in the bench, are retired. The two measurement tools are now called "quality bench" (the quizzes) and "reading bench" (the files). *Why:* decision of 2026-12-04: three names ("frozen suites", "benchmark", "test corpus") blurred what each tool measures (DESIGN 0.28, C-37).
- **PRD 0.20** — F-35 delivered: PDF pages without usable text are read by a vision model.
  - F-2: the 422 `pdf_no_text_layer` now comes only if OCR is off, reads nothing or fails, and its message says so.
  - F-4: cap of 30 pages to OCR, 413 before any model call.
  - F-35: character errors, cost and latency measured on real pages; a doubtful transcript is rejected and retried once; 422 when OCR loses more than half of the pages that carry text.
  - *Why:* implementation of F-35 and measurement of 2026-12-04 (`evals/results/OCR.md`): on book pages, the cost per page is about three times the estimate made on sparse synthetic pages; study of open-source projects ([research/ingestion-oss.md](research/ingestion-oss.md), R1).
- **PRD 0.19** — N-17: exactly one trace per generation, and nothing else by default. The command-line measurement tools (evaluations, benchmark, replays) now trace only on request, `--langsmith`: in November, their isolated calls made 98% of the traces and exhausted the free quota on December 2, so that no quiz was traced any more. N-4: no more LangSmith experiment; the versioned report in the repository is enough (the maintainer's decision).
- **PRD 0.18** — N-3: the evaluation judge is measured against the annotation reference; threshold reached for the exact key and faithfulness, while the three pedagogical criteria stay indicative ([§10.1](product.md)). The judge's exact key follows the definition of [§10.1](product.md): a wrong option that the document does not allow to decide is no longer counted as a defect. *Why:* calibration of 2026-12-04 (`evals/results/bench-v1/JUDGE_CALIBRATION.md`): with the old rule, the judge wrongly accused 15 to 20% of sound questions, always on these options; the reference does not cover the pedagogical criteria.
- **PRD 0.17** — F-13(b): an option the verifier cannot decide no longer rejects the question on its own; a blind solver from a third family, which does not see the key, must find no other defensible option. F-13(f): negated stems forbidden. N-3 and [§10](product.md): agreement ≥ 85% and verifier recall become sensitivity ≥ 0.80 and specificity ≥ 0.90, published with intervals, for the judge and the verifier; the reference has only 12 defects, and planted defects complete it. D7: family of the solver. *Why:* the maintainer's decisions of 2026-12-03 on `evals/results/UNDETERMINED.md`: an overall agreement hides missed defects when they are rare; undeterminable options rejected sound questions.

### 2026-12-03

- **DESIGN 0.17** — Benchmark `bench-v1` 1.1.0 and 1.2.0 (PRD 0.16, N-2). [§15.1](quality-bench.md): component `belebele` and commands `belebele-sample`, `belebele`; annotation reference of the verifier made by models (Claude (extended reasoning), Mistral Large, arbitration of disagreements, confidence per label), commands `annotate-llm` and `belebele-labels`, `annotate-page --annotator`. Benchmark 1.2.0.
- **DESIGN 0.16** — The maintainer's decisions on the corpus (PRD 0.15). [§4.6](ingestion.md): the 100-page cap covers PPTX slides; slides without text count toward the pages to OCR. [§4.7](ingestion.md): signatures RTF, XML and SVG, HTML, WebVTT and SRT tested before the fallback to text, which is reserved for the extensions `.txt` and `.md`; pasted HTML converted by the F-6 extractor with the warning `html_converted`.
- **DESIGN 0.15** — Frozen, versioned benchmark (PRD 0.14, N-1, N-2, F-38). New [§15.1](quality-bench.md): set `bench-v1`, freeze by `SHA256SUMS` and core, splits `dev` and `test` with 3 reads per version, tiers, contamination, commands `quiztonic bench` and `make bench-*`, paired comparison per document and regression thresholds from the manifest, verifier and OCR components. [§16](development.md): tests of the freeze and of the tooling. [§22](decisions.md): C-25.
- **PRD 0.16** — N-2: the annotation reference is made by models, with no human annotation: Claude (extended reasoning) and Mistral Large (another family) annotate the 220 questions, disagreements on the verdict are arbitrated and marked low confidence, and Claude's score on public questions corrected by humans (Belebele) measures its reliability. N-3, D7 and the verifier and judge metrics speak of an annotation reference. *Why:* the maintainer's decision (2026-12-03): human annotation took too much time; a model with extended reasoning serves as the reference to see what the production models miss.
- **PRD 0.15** — F-40: known signatures (RTF, XML and SVG, HTML, WebVTT, SRT) tested before the fallback to text, which is reserved for the extensions `.txt` and `.md`. F-39: a slide counts as a page (100 at most), and slides without text count toward the cap of pages to OCR. F-6: HTML pasted into the text field goes through the extractor, with the warning `html_converted`. Q-4: licence policy of the evaluation set (CC0, CC BY, public domain, Licence Ouverte 1.0 and 2.0, CC BY-SA for data only). *Why:* the maintainer's decisions on the corpus and benchmark questions (2026-12-03).
- **PRD 0.14** — N-1: frozen, versioned evaluation set (benchmark v1: 33 documents, 75% of questions in French, `dev` and `test` splits, the same content in several formats, SHA-256 fingerprints, immutable copy). N-2: annotations frozen with the benchmark, blind. N-6: the smoke eval is the `smoke` tier of the benchmark. Q-4 resolved, except the licence policy. *Why:* benchmark strategy ([research/benchmark-strategy.md](research/benchmark-strategy.md)) and audit of the documents ([research/benchmark-v1-audit.md](research/benchmark-v1-audit.md)).

### 2026-12-02

- **DESIGN 0.14** — [§22](decisions.md): C-24, OCR by a vision model page by page rather than OpenRouter's `mistral-ocr` engine, which stays the control of the OCR benchmark (PRD 0.13, D13).
- **DESIGN 0.13** — Input formats of v1 (PRD 0.12). [§4.1](ingestion.md): `FileSource` and P1 source types, the page as the unit of location. [§4.2](ingestion.md): P1 routing of pages to vision, flattening of forms. [§4.4](ingestion.md): passages cut at changes of origin. [§4.6](ingestion.md): P1 caps (pages to OCR, OCR budget, pixels, archives). New [§4.7](ingestion.md): detection by signature, DOCX and PPTX adapters, security checks. [§12.4](api.md): `no_text_detected`. [§19](development.md): OCR and format anchors. [§21](development.md): finding on misleading text layers. [§22](decisions.md): C-1 confirmed, C-22 and C-23. The decision on the `mistral-ocr` engine (future C-24) remains pending.
- **DESIGN 0.12** — Quick wins of the formats study ([research/formats.md](research/formats.md), §7.1).
  - [§4.2](ingestion.md): page rotated upright before extraction; the 50-character threshold applied only to pages whose content is drawn (cause `vector_text`, `image`, `figure` or `no_text`); damaged text layer (`stats.damaged_pages`, warning `text_layer_damaged`); `pdf_no_text_layer` widened to text made insufficient by skipped pages, with the pages and their cause in the message.
  - [§12.3](api.md): `skipped_pages` and `damaged_pages` in the report, list of warning codes. [§12.4](api.md): messages of the 415 and of `pdf_no_text_layer`.
  - `/demo` page: the File tab also accepts `.md` and `.txt`, read by the browser and sent as JSON to `POST /v1/quizzes`.
- **DESIGN 0.11** — Local demo in one command: `start_demo.sh` (target `make demo`) generates an ephemeral client key (`quiztonic hash-key --plain`), passes its hash only to the server it starts, through an environment variable, waits for `/v1/ready`, checks the key with a free request (422), shows the page and the key, follows the logs and stops the whole process group on Ctrl+C. [§13](configuration.md): `QUIZTONIC_LOG_FORMAT`. [§14](operations.md): readable logs in a terminal, JSON otherwise. [§17](development.md): ShellCheck in `make lint` and the CI.
- **DESIGN 0.10** — Reproducible shuffle of the options at assembly.
  - [§9.5](verification.md): the four options are permuted after verification, with a generator seeded by the seed and the slot identifier; `correct_indices` and `supports_options` are renumbered.
  - Measurement of position and length biases in evaluations (`correct_first_option_rate`, `correct_longest_option_rate`, distribution of positions in the Markdown report).
  - [§15](quality-bench.md): evaluation tools `replay-verifier --plant` (planted defects `wrong_key`, `true_distractor`, `wrong_passage`) and `answer-check` (answer test with options only or a single passage).
  - Generation prompt (rules 2, 7 and 10): the right answer is neither the longest nor the most detailed, each distractor embodies a precise confusion, and the distractors of a hard question are false conclusions built like the right one; on `mini`, the share of right answers that are the longest goes from 58% to 35% (`evals/results/BENCHMARK.md`).
  - [§11.1](models-and-costs.md): cost of calls made through a provider key (BYOK), `cost.provider_billed_usd` in the report.
- **DESIGN 0.9** — Model benchmark.
  - [§15](quality-bench.md): commands `quiztonic benchmark` (candidates in versioned TOML, mandatory spending cap with an estimate for failed candidates, earlier runs `--prior` and `--repeat 0`, decision rule applied by the code, latency threshold relative to the reference, detailed guardrails per configuration) and `quiztonic replay-verifier` (replay of recorded questions through another verifier, cited passages checked before any spending, invalid outputs counted separately), outputs in `evals/benchmark/`.
  - Decision C-21.
  - [§11.2](models-and-costs.md): no more numeric cost target (PRD 0.8); choice by the best price/quality ratio.
- **DESIGN 0.8** — [§11.2](models-and-costs.md): cost target aligned with PRD 0.7 (≤ $0.001 per delivered question); the MVP models do not meet it (about $0.0028).
- **PRD 0.13** — D13 confirmed and its justification updated: the `mistral-ocr` engine does split by page, although this is not documented, and costs about 4 times more than the vision models measured; it serves as the control of the OCR benchmark. *Why:* the maintainer's decision on the formats study (D-B of [research/formats.md](research/formats.md)).
- **PRD 0.12** — Input formats.
  - New requirements F-39 (DOCX and PPTX, P1), F-40 (Markdown and text files on upload, P1) and F-41 (subtitles, EPUB, OpenDocument, P2).
  - F-35: four cases of pages without usable text, OCR time budget, failed pages reported without failing the request, order of magnitude of the cost.
  - F-36: HEIC refused with a conversion message.
  - F-3 and F-17: location by slide, failed OCR pages.
  - N-1: dirty PDFs, DOCX and PPTX in the corpus.
  - N-14: archive, XML, macro and pixel checks, parser isolation before the public opening.
  - [§4.1](product.md): YouTube, audio, video and spreadsheets set aside from v1.
  - New open question Q-14 (asynchronous jobs).
  - [§13](product.md): formats added to phase 3.
  - D13 unchanged pending the decision on the `mistral-ocr` engine.
  - *Why:* the maintainer's decisions on the formats study (D-C, D-D, D-E of [research/formats.md](research/formats.md)).
- **PRD 0.11** — F-2: a short PDF page without drawings is kept; a skipped page has a cause (vector text, image, figure, empty page); the 422 `pdf_no_text_layer` also covers text made insufficient by skipped pages and names the pages; a damaged text layer is reported. F-17: numbers of skipped and damaged pages in the report. *Why:* formats study ([research/formats.md](research/formats.md), quick wins of §7.1): the PDF of a Markdown course printed from macOS, its text drawn as outlines, got a 422 `document_too_short` with no explanation.
- **PRD 0.10** — F-26: with a provider key (BYOK), the real cost includes what the provider bills directly, and the report shows it separately. *Why:* the maintainer added an Anthropic key on OpenRouter: OpenRouter then returns a zero cost for these calls, and the real cost was underestimated.
- **PRD 0.9** — F-7: the position of the right answer is evenly distributed by a reproducible shuffle of the options (seed), and evaluations measure position and length biases. *Why:* open-source watch: out of 1,015 delivered single-answer questions, the right answer was A in 63% of cases, D in 0.3%, and the longest option in 58%.
- **PRD 0.8** — Numeric cost target abandoned (O4, [§10.3](product.md), F-38): the default configuration is the one with the best price/quality ratio measured by the benchmark. Faithfulness and exact key (≥ 95%) stay hard limits, and the cost/quality frontier is published. *Why:* the maintainer's decision after the benchmark measurements: verification alone already costs more than $0.001 per question with the MVP verifier, and no cheaper generator reaches an acceptable quality.
- **PRD 0.7** — Cost target revised (O4, [§10.3](product.md)): **≤ $0.001 per delivered question** (about $0.01 for the reference quiz of 10 questions), instead of ≤ $0.10 per quiz. The quality targets keep priority: if no benchmark configuration (F-38) holds the cost without missing a quality target, the cost target will be revised. *Why:* the old target was met with a margin of a factor of 3 to 4 (about $0.028 per 10-question quiz) and no longer guided the choice of models; the maintainer's decision before the benchmark.

### 2026-12-01

- **DESIGN 0.7** — Round of cost reduction per question (`evals/results/COST.md`). Decisions C-17 to C-20. [§13](configuration.md): `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE`. [§14](operations.md): reasoning settings in the trace metadata. [§15](quality-bench.md): history of slots and delivered questions in the evaluation JSON, breakdown of rejections by reason and by difficulty, cost per delivered question, `--repeat N`; the configuration hash covers reasoning when it is set. Risk table: new finding on rejections. Regeneration feedback and prompts unchanged (1a and 2b measured, then reverted).
- **DESIGN 0.6** — Feedback from the first manual test: [§14](operations.md) (event `slot_finished` per slot, `/v1/health` excluded from the access log); generation prompt (the explanation designates options by their content, never by a number or a letter); icon declared by the `/demo` page.
- **DESIGN 0.5** — Minimal test page: `api/demo.py` serves `api/static/demo.html` on `GET /demo` (and redirects `/`), outside the OpenAPI contract, can be turned off by `QUIZTONIC_DEMO_ENABLED` ([§13](configuration.md)). A single HTML file with no external resource, a plain client of the public endpoints using the operator's key: no server-side logic. It is not the product UI (D8 unchanged).
- **PRD 0.6** — [§10.1](product.md): new metric "cost per delivered question" (main metric of the benchmark); first-pass rejection is measured over at least 3 runs. Q-13: finding of 2026-12-01, the question stays open. No requirement changed: cost levers independent of the model gained nothing beyond noise (`evals/results/COST.md`). *Why:* round of cost reduction per question.
- **PRD 0.5** — Added a minimal test page (`/demo`) to try the API from a browser: send a PDF or a text, display and grade the quiz. A test tool, not the product UI: D8 and the non-goals ([§4.1](product.md)) are unchanged. *Why:* maintainer's request.

### 2026-11-27

- **DESIGN 0.4** — Fixes from the final MVP review: [§10.1](models-and-costs.md) (any exception from a model call becomes a domain error; rule for the 403); [§5.1](retrieval.md) and [§7.5](architecture.md) (embedding retries, check of the number of vectors); [§4.3](ingestion.md) (lone UTF-16 surrogates); [§12.2](api.md) (unknown fields refused); [§12.4](api.md) (400 for unparsable JSON, 404 `not_found`, 405 `method_not_allowed`, `X-Trace-ID` on errors, headers exposed by CORS); [§12.5](api.md) (fingerprint format); [§13](configuration.md) (bounds of the settings, loading of `.env` outside Docker); [§14](operations.md) (summarized outputs of the ingestion and indexing runs, `trace_id` in all logs); [§17](development.md) (CI permissions and triggers); `llm/upstream.py` in the tree.
- **DESIGN 0.3** — Feedback from the MVP implementation: C-4 revised (numpy matrix, [§5.2](retrieval.md)); [§7.3](architecture.md) (`async` routers and `threading.Lock`); [§7.4](architecture.md) (`NodeTimeoutError` through `add_node(error_handler=…)`, safety net `remaining + 5 s`); [§9.5](verification.md) (coverage over all citations, order of `partial_reason`, credit limit); [§10.1](models-and-costs.md) (`callbacks`, `smoke_model`); [§12](api.md) (`create_app(settings, *, service, catalog)`, `BodyLimitMiddleware`, `wiring.py`); [§14](operations.md) (rubric version in the trace); [§15](quality-bench.md) (`--no-judge`, `_nojudge`, uncalibrated judge, original `mini` corpus); [§21](development.md) (findings from real trials); decisions C-12 to C-16.
- **DESIGN 0.2** — Language detection on the full model, NFKC normalization, root trace `@traceable` with UUID v7, replacement outside failed zones.
- **PRD 0.4** — **Feedback from the MVP implementation** (identifiers unchanged).
  - F-17: fields `first_pass_rejections` and `models.embeddings`.
  - F-16: `partial_reason` gains `credit_limit_reached`; the credit limit is not retryable and stops the whole request.
  - Q-5: timeouts of model calls count as provider failures (503 `upstream_unavailable`), and 503 `credit_limit_reached` if the credit limit is reached.
  - F-37: clarification on easy `multiple` questions.
  - [§10.1](product.md): Coverage@N counts all the citations of each question.
  - Q-4: the `mini` suite is made of original CC0 texts.
  - New open question Q-13 (easy/medium boundary of F-10).
  - [§10.2](product.md) points to the README for the state of the criteria.
  - *Why:* MVP exit check and quality tuning (tasks 12b and 13).
- **PRD 0.3** — Alignment with the design document (DESIGN 0.1, then DESIGN 0.2 with no impact on the requirements): deterministic coverage plan, removed from model routing (F-25); mention of multiple answers added to assembly (F-37, F-13f); Q-2 (MVP models), Q-3 (MIT licence), Q-5 (HTTP codes) and Q-10 (coverage) settled. *Why:* MVP design.
- **PRD 0.2** — **Multiple answers** added (F-37, F-7, F-9, F-13, D9, "exact key" metric). **OCR** of scanned PDFs and images added in P1 (F-35, F-36, D13), instead of a non-goal. **OpenRouter** as the single gateway (F-24 to F-27, D12, N-25, N-26) and **model benchmark** (F-38). Real cost returned by OpenRouter instead of a price table. **Priorities rebuilt around an MVP** (P0 = MVP, P1 = v1; D14, [§10.2](product.md), [§13](product.md)); minimal evaluation at the MVP (N-27). Licence constraint (no AGPL). Stack versions updated. The PRD explicitly becomes a living document. *Why:* the maintainer's review of version 0.1.

### 2026-10-21

- **PRD 0.1** — First version, from the Q&A.

## MVP review (2026-11-27)

> **Status as of 2026-12-04:** history — the MVP review as of 2026-11-27, moved out of the README. The commands `quiztonic eval` and `quiztonic benchmark` and the `mini` suite are retired; the current state is in [status.md](status.md).

### Exit criteria

MVP exit criteria ([product.md](product.md) §10.2), checked on 2026-11-27 on the `feat/mvp` branch:

| Criterion | State | Evidence |
|---|---|---|
| Verified quiz from a text and from a PDF, in Docker, with `single` and `multiple` | ✅ | Docker image started by `docker compose`. Markdown (`plate_tectonics.md`): 200, 6/6 questions (3 `single`, 3 `multiple`), 65 s, $0.016; PDF (`photosynthese.pdf`): 200, 5/5 (3 `single`, 2 `multiple`), 106 s, $0.017. Full cost and citations present in both cases. |
| 100% valid citations, no 500 error on the minimal evaluation | ✅ | 100% valid citations and no error on the 4 documents (`evals/results/mini/2026-11-27_6e97ef0b.md`). |
| Real cost and latency in every report | ✅ | `report.cost` (total, per task, `complete`) and `report.latency_ms` in every response and every evaluation report. |
| One LangSmith trace per generation | ⏳ | Tracing is wired (`trace_id` returned, root run `quiz_generation`), and an offline test checks that a generation gives exactly one trace, regenerations, blind check and replacements included. The check in real conditions remains to be done: the LangSmith free quota was exhausted on December 2 by the measurement tools, which no longer trace by default. |
| Green CI (lint, typing, tests, Docker build, secret scan) | ⏳ | Local equivalent: `ruff check`, `ruff format --check`, `mypy --strict`, 391 tests and `docker build` pass. CI on GitHub: waiting for the first push. |
| Versioned reference measurement | ✅ | `evals/results/mini/2026-11-27_30d59308.{json,md}` (reference) and `2026-11-27_6e97ef0b.{json,md}` (final configuration). |

### First measurements (`mini` suite)

These first measurements date from the MVP. The `mini` suite has been retired since 2026-12-04: its documents are in the quality bench (see below).

`mini` suite: 4 original documents (2 FR, 2 EN; text, Markdown, 2 PDFs), 36 questions requested, a single run per configuration (at this size, a gap of 2 to 3 questions is noise).
Models: generation `anthropic/claude-haiku-5.5`, verification `openai/gpt-6-luna`, judge `google/gemini-4-hydrogen`.

| Metric | Reference `30d59308` | Final `6e97ef0b` | Tuning target |
|---|---|---|---|
| Delivery rate | 72.2% (26/36) | **100%** (36/36) | ≥ 90%: met |
| First-pass rejection | 56.2% | 47.5% | ≤ 35%: **missed** |
| Valid citations | 100% | 100% | 100%: met |
| Coverage@N (**lower bound**: computed with the first citation of each question, fixed since) | 84.3% | 72.5% | — |
| Judge (uncalibrated): faithfulness / exact key | 100% / 100% | 100% / 100% | ≥ 95%: met |
| Judge (uncalibrated): plausible distractors | 84.6% | 80.6% | ≥ 85%: **missed** |
| Judge (uncalibrated): difficulty accuracy | 88.5% | 88.9% | ≥ 75%: met |
| Latency p50 / p95 | 94 s / 114 s | 45 s / 84 s | p95 ≤ 90 s: met on this measurement, not reliably |
| Cost per quiz (generation) | ≈ $0.028 | ≈ $0.025 | ≤ $0.10: met |

- The judge's scores are **indicative**: no human annotation had calibrated it yet, and it is not an exit criterion.
- The two missed targets (first-pass rejection, distractor plausibility) are documented with their likely causes and the levers of iteration 1 in [`evals/results/TUNING.md`](../evals/results/TUNING.md).
- A round of cost reduction, measured over 3 runs per configuration (command `quiztonic eval`, retired since), is described in [`evals/results/COST.md`](../evals/results/COST.md). It showed that a single run varies by about 10 points on first-pass rejection (33.5% on average over 3 runs of the current configuration), and that no lever independent of the model lowered the cost per delivered question (about $0.003) beyond this noise.
- Since PRD 0.8, there is no numeric cost target: the default configuration is the one with the best price/quality ratio measured by the model benchmark, with faithfulness and exact key as hard limits.
- The log of this benchmark is [`evals/results/BENCHMARK.md`](../evals/results/BENCHMARK.md). It was done with the command `quiztonic benchmark`, retired on 2026-12-04 along with the suites: models are now compared by running the quality bench once per configuration, then `quiztonic quality compare`. `quiztonic replay-verifier` still replays recorded questions through another verifier (OpenRouter credits, reports in `evals/benchmark/`).
- Result of 2026-12-02: the default verifier becomes `openai/gpt-oss-120b`, with `anthropic/claude-haiku-5.5` for generation. The cost goes from about $0.0029 to $0.0019 per delivered question, with no drop in quality as measured by the judge. This verifier is, however, more permissive on replay; the reservations are detailed in the log.
- The coverage of the versioned results is a lower bound: the initial computation looked only at the first citation of each question, whereas the PRD counts all citations. It is fixed in the code, without a paid re-run of the measurements.

### Build order

Each step ended with green tests and a commit.

1. **Skeleton:** pyproject (uv), `src/` structure, configuration, CI, pre-commit, Dockerfile, `/v1/health`.
2. **Domain:** Pydantic models, errors, Problem Details, authentication.
3. **Ingestion:** text, Markdown, PDF, normalization, segmentation, language, caps.
4. **Index:** embeddings adapter, `PassageIndex`, `CostTracker`.
5. **Planner** and prechecks (purely deterministic, tested thoroughly).
6. **Model access:** port, ChatOpenRouter implementation, catalog and validation, prompts.
7. **Graph:** slot subgraph, parent graph, budget, deadline, collector, report assembly; scripted tests.
8. **Service and API:** `QuizService`, endpoints, traces and logs, OpenAPI snapshot.
9. **Minimal evaluation:** `mini` set, judge, reports; first reference measurement.
10. **Getting-started README** and check of the MVP exit criteria ([product §10.2](product.md#102-mvp-exit-criteria)).

### Early risks and what was found

| Risk | Impact | Planned check |
|---|---|---|
| Strict structured output uneven across OpenRouter models | lost attempts, skewed benchmark | manual integration test per candidate model from step 6; fallback to `function_calling` if needed, flagged in the catalog. **Finding (task 9): strict `json_schema` accepted by the three MVP models, no fallback needed** |
| No `usage.cost` in embeddings responses | incomplete cost | checked at step 4; fallback to the flagged estimate ([retrieval.md](retrieval.md#embeddings)). **Finding: embeddings cost negligible ($0.0005 for the 4 quizzes of the `mini` suite)** |
| Quoted extracts slightly reworded by the generator | `citation_not_found` rejections in series | measured from the first trials; stronger instruction, if needed a controlled tolerance (minimal edit distance) recorded in the product requirements. **Finding: `citation_not_found` rare (1 rejection out of 72 attempts in the reference, 0 in the final measurement), no tolerance needed** |
| Latency of replacement waves | p95 above 90 s | measured by the minimal evaluation; lever C-8. **Finding: p95 from 84 to 114 s depending on the configuration (114 s for the reference, 109 s then 84 s in tuning); about 15 s per attempt, and a document goes over 90 s as soon as a slot fails several times and then its replacement too. The target is not met reliably; lever C-8 to consider in iteration 1** |
| Badly ordered PDF text (columns, headers) | incoherent passages | multi-column fixtures; normalization improvement in iteration 1 |
| Misleading PDF text layer | pages lost or wrong text without a signal | **Finding (formats study, 2026-12-02): a Markdown course printed to PDF from macOS has its text drawn as outlines (193 characters over 9 pages); a `/Rotate` page outputs its lines upside down; a font without ToUnicode silently loses its accents.** The last two cases and the explanation of the first were delivered; vector text waits for OCR (F-35) |
| Difficulty and distractor rejections dominant | low delivery, cost and latency up | **Finding (task 12b): first-pass rejection of 47.5 % (tuning target 35 %, missed). Main reasons: `difficulty_matches` (14) then `distractors_plausible` (11). Main cause: the product's "easy" and "medium" definitions overlap (Q-13); the verifier that sees the whole rubric classifies instead of verifying (C-12). Judge not calibrated, unexplained gap on distractors (80.6 %). Finding of 2026-12-01 (3 runs, [`evals/results/COST.md`](../evals/results/COST.md)): first-pass rejection of 33.5 % (22.5 to 42.5 % depending on the run). Hard questions have the highest first-pass rejection rate (13 out of 27, against 16 out of 54 for medium ones) and concentrate 25 of the 37 difficulty rejections, because the answer fits in a single passage despite two citations. The model-independent levers tested gained nothing beyond noise (C-20); the remaining lever is the choice of models (F-38)** |
| `langchain-openrouter` package in 0.x | breaking changes | minor version pinned, integration tests at update time |

## Project reviews

Whole-project reviews, each made without a paid model call. Their findings were fixed in their own pull requests, their lasting rules live in `AGENTS.md` ("Recurring mistakes") and their decisions in [decisions.md](decisions.md); the review records themselves were removed from `docs/` on 2026-12-09 and stay in Git.

- **2026-12-04** (`git show 6cb72d3:docs/archive/2026-12-review.md`): PDF reading serialised (PDFium is not thread-safe), console logs without local variables, replays that read each document as its run did, a cost report without silent zeros, the layering test, `docs/status.md` and the CI hardening (DESIGN 0.30).
- **2026-12-08** (`git show 6cb72d3:docs/archive/2026-12-08-review.md`): documentation checked against the code with the link and settings-page tests, error messages masked in traces, typed test fakes, the deprecated command aliases removed; its two open questions became C-62.
- **2026-12-09**: before and after the repository went public; documentation cleaned of finished reviews, plans and stale pages, the code and tooling brought in line with current practice (pull requests titled `review`).
