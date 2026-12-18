# Decisions

The lasting choices still in force, each with its reason and the alternatives set aside. A choice is recorded here when it has a lasting reason or a rejected alternative; how it works and its measurements are on the part's reference page, and its history in [history.md](history.md) and Git. A decision that changed is written in its latest form, dated by when it was taken and last changed.

Identifiers are stable and cited from code, tests and reports:

- **`Dn`** (D1, D2…): product decisions (formerly [product §11](product.md#11-decisions-and-trade-offs));
- **`C-n`**: design choices (formerly DESIGN §22);
- repository decisions have no number: they are headings in the first section.

On a branch, a new design choice is written `C-new`; it gets its number in the last commit, after merging the base branch, since parallel branches would otherwise take the same number.

Each `Dn` and `C-n` entry gives the date it was decided and, when it changed later, the date of its last change; then the decision, the alternatives set aside and the reason (and, for `Dn`, the trade-off accepted). Section references of the former PRD and DESIGN point to the topic pages listed in [index.md](index.md).

## Repository and way of working

### Published as is, history kept

*2026-12-07.*

The repository goes public with its full history rather than a fresh single commit: an audit found no secret and no personal data in the history worth a rewrite, and rewriting a shared history means a forced push. `main` is the default branch and changes only through a pull request with green CI (branch model: C-70). There is no hosted public instance: testers clone the repository and pay their own model calls with their own OpenRouter key, so no one's documents go through a server run by the project, and no open endpoint has to be defended against abuse. The publication audit is in Git (`git show 6cb72d3:docs/OPEN_SOURCE.md`); what a shared instance would need is in [operations.md](operations.md#deploying-a-shared-instance-not-decided-yet).

### Everything in English

*2026-12-07.*

Code, comments, tests, commit messages and every document in the repository are in English, so that anyone who finds the project can read all of it. The product still handles French and English documents, and the benchmark's documents keep their own language: they are data, not documentation. The former French documents were translated in December 2026, in four batches and a cleanup; the French copies of the README and the tester guide were dropped rather than kept in step.

### Documentation in two tiers

*2026-12-07.*

- **A guide for people, exhaustive pages for agents.** [`docs/README.md`](README.md) is the page a person reads, short sections with links; the reference pages keep every detail, because the agents that work on the project do better with the many details a classic developer documentation leaves out. [`docs/index.md`](index.md) is the agents' map, which `AGENTS.md` sends them to first.
- **Each fact on one page,** linked from the others: facts written twice drift apart.
- **Topic pages rather than two large documents.** The former PRD and DESIGN, over 1,700 lines together, are split into one page per part, so that a task opens only what it needs. Identifiers (`F-n`, `N-n`, `Dn`, `C-n`, `Q-n`) stay as they are.
- **The README presents the project, not its author:** what it does, how it works, how quality is measured with its weak points, how to run it, how it is secured.

### Rules for agents in the repository, generic

*2026-12-07.*

Agent sessions share only what is committed, so the working rules live in `AGENTS.md` (read by most coding agents) and `CLAUDE.md` imports it, so a rule changes in one place. They hold what serves any contributor: commands, architecture rules, conventions, the paid-command policy, the frozen benchmark. One contributor's own preferences (language of their chat replies, currency, personal trackers) stay in their own agent memory or untracked files, never in the tree.

### Measured before decided

*2026-12-03, last changed 2026-12-07.*

Quality decisions (prompts, models, verifier, generation settings) rest on the frozen quality bench, with the cheapest measurement first (replays of stored questions, then a `smoke` run, then `dev`), a decision rule written before the run, and a report with a status line for each conclusion. Paid runs state their estimated cost first.

## Product decisions (`Dn`)

### D1 — Synchronous API, a single JSON response, no streaming

*Decided 2026-10-21.*

The API is synchronous and returns a single JSON response, with no streaming.

**Alternatives set aside:** asynchronous jobs with polling or a webhook; SSE streaming.

**Why:**
- The user waits for the quiz anyway.
- It is the simplest contract to integrate and to test.

**Trade-off accepted:**
- Input caps (F-4), a server deadline and partial delivery (F-16).
- No visible progress while waiting (possible follow-up: F-33).

### D2 — One-shot, no persistence: an in-memory passage index per request

*Decided 2026-10-21.*

One-shot use, no persistence: the passage index lives in memory and belongs to a single request.

**Alternatives set aside:** a persistent vector store (pgvector/Supabase, Qdrant); a cache keyed by fingerprint.

**Why:**
- Nothing to store for one-shot use.
- No user data to protect or purge.
- Simpler operations.

**Trade-off accepted:**
- The initial requirement of a "persistent vector store" is dropped.
- The document is ingested again (and OCRed again) on every request: the cost is measured, and a cache can be considered through F-34.

**Scope:** D2 covers the document, its passages and embeddings. Delivered quizzes are kept for their owner by the quiz memory (F-42, C-66), which stores no document text beyond the quotes.

### D3 — Generation from a coverage plan; similarity search serves verification

*Decided 2026-10-21.*

Questions are generated from a coverage plan. Similarity search serves:
- verification (the truth of each option against the whole document);
- distractors;
- deduplication.

**Alternatives set aside:** classic top-k RAG from a query.

**Why:** top-k search concentrates the questions on a few passages, which suits a quiz poorly.

**Trade-off accepted:** more LLM calls than a generation in a single prompt, offset by routing and measured (cost per quiz).

### D4 — Replace a question that keeps failing, within a bounded budget

*Decided 2026-10-21.*

A question that keeps failing is replaced, within a bounded budget.

**Alternatives set aside:** dropping it and delivering a partial quiz; delivering it marked "unverified".

**Why:** the integrator gets the number of questions asked for, and nothing unverified is delivered.

**Trade-off accepted:** cost and latency are less predictable, hence a global budget and a deadline (F-16).

### D5 — LangSmith for observability and evaluation

*Decided 2026-10-21.*

LangSmith is used for observability and evaluation.

**Alternatives set aside:** Langfuse Cloud; self-hosted Langfuse.

**Why:**
- Native to LangChain and LangGraph.
- pytest integration for evaluations.
- Public trace links.
- EU region.
- A free tier that is enough (5,000 traces a month).

**Trade-off accepted:** a proprietary SaaS, with traces kept 14 days on the free tier; hence standard instrumentation (N-21) and masking (F-31).

### D6 — Static API keys from the environment, rate and concurrency limits

*Decided 2026-10-21; limits deferred 2026-12-07.*

Static API keys come from the environment. Per-key rate and concurrency limits (F-23) are part of the decision but **not implemented**: there is no rate limiting, concurrency cap per key or quota today. They are deferred until a shared instance exists; a self-hosted instance used by its owner does not need them ([operations.md](operations.md#deploying-a-shared-instance-not-decided-yet), [status.md](status.md)).

**Alternatives set aside:** keys issued by an admin with a dollar budget per key; open sign-up.

**Why:** simplicity; no database needed.

**Trade-off accepted:** no budget per client key: financial protection rests on the credit limit of the OpenRouter key (N-25), and, once a shared instance exists, on the rate limits it will need.

### D7 — A verifier from another family than the generator, and a blind solver from a third

*Decided 2026-10-21, last changed 2026-12-04.*

- The verifier comes from another model family than the generator.
- The blind solver (F-13b) comes from a third family.
- The evaluation judge is independent of the verifier and calibrated against an annotation reference (N-2).

**Alternatives set aside:** the same model everywhere; an uncalibrated judge.

**Why:** it limits self-preference bias and makes the metrics defensible.

**Trade-off accepted:** an annotation reference has to be produced: by models from two families, arbitrated, with no human check in v1 (N-2).

### D8 — No UI in v1, but a core ready for one

*Decided 2026-10-21.*

No UI in v1, but a core ready for a UI (F-12).

**Alternatives set aside:** a static page; Streamlit or Gradio.

**Why:** the target user is a developer; a UI will come later, on any technology.

**Revisited by C-67 (2026-12-09):** the `/demo` page is now the product's interface, a React app shipped prebuilt; the API stays the product's core and contract.

**Trade-off accepted:** less telling for a non-technical audience, offset by the README and the traces.

### D9 — Single- or multiple-answer questions, the key always a list

*Decided 2026-11-27.*

Multiple-choice questions with a single or multiple answers; the key is always expressed as a list.

**Alternatives set aside:** single answer only; true/false; short answer.

**Why:**
- Integrators expect multiple answers, and they test understanding better.
- A single schema simplifies the contract.

**Trade-off accepted:** verification must judge the truth of each option (F-13b), and the evaluation publishes its metrics per question type.

### D10 — Python 3.14

*Decided 2026-10-21.*

Python 3.14.

**Alternatives set aside:** 3.15.

**Why:** 3.15 is recent; some native dependencies may not keep up.

**Trade-off accepted:** a re-evaluation is planned (Q-9).

### D11 — Static routing per task, configurable

*Decided 2026-10-21.*

Models are routed statically per task, and the routing is configurable.

**Alternatives set aside:** profiles per request; dynamic routing.

**Why:** simple to evaluate and to explain; the cost/quality frontier is published configuration by configuration.

**Trade-off accepted:** no fine adaptation to the difficulty of the passage (possible follow-up: F-28).

### D12 — OpenRouter as the single gateway to models, models chosen by benchmark

*Decided 2026-11-27.*

OpenRouter is the single gateway to the models, and the models are chosen by benchmark.

**Alternatives set aside:** the direct Anthropic, OpenAI and Mistral SDKs; a self-hosted LiteLLM proxy.

**Why:**
- One key and one integration for the whole catalogue: the benchmark compares dozens of models with no extra code.
- The real cost is returned with each call (no price table to maintain).
- Native fallback between providers.
- A credit limit per key caps the bill.

**Trade-off accepted:**
- Dependence on a single intermediary (a point of failure, one more network hop, platform fees).
- The LangChain package is still at 0.x.
- Data passes through one more party (N-15, N-26).

### D13 — OCR by a vision model through OpenRouter, page by page, only for pages without a text layer

*Decided 2026-11-27, last changed 2026-12-02.*

OCR is done by a vision model through OpenRouter, page by page, and only for pages without a text layer.

**Alternatives set aside:** local OCR (Tesseract, Docling); the `mistral-ocr` engine of OpenRouter's PDF-parsing plugin.

**Why:**
- No heavy dependency in the Docker image.
- Pages are processed in parallel, which fits the synchronous deadline (local OCR on a CPU struggles to handle 30 pages in under 2 minutes).
- Same gateway, traced cost, model chosen by benchmark (CER and cost per page).
- The `mistral-ocr` engine does return a text part per page (observed on 2026-12-02), but:
  - this split is not documented;
  - it costs $0.002 per page, against $0.0004 to $0.0007 measured for five vision models;
  - it takes away the choice of prompt, schema and model.

**Trade-off accepted:**
- Risk of a transcription invented by the model: CER is measured (N-2), temperature is zero, and pages are marked `ocr` in citations.
- The cost per page needs watching (published separately).
- Rotated pages were missed by two vision models out of five: this is a criterion of the OCR benchmark, where the `mistral-ocr` engine, which reads them, serves as a control and a possible fallback.

### D14 — MVP first, then iterations (P0 = MVP, P1 = v1)

*Decided 2026-11-27.*

MVP first, then iterations (P0 = MVP, P1 = v1).

**Alternatives set aside:** delivering everything in one block.

**Why:** a quiz verified end to end early, then improvements guided by measurement.

**Trade-off accepted:** some "showcase" requirements (benchmark, final README, public instance) arrive after the MVP.

### D15 — Questions on the document's important content, not required to be unique to it

*Decided 2026-12-07.*

Questions are asked on the document's important content, without requiring that content to be unique to the document.

**Alternatives set aside:**
- Asking only about what the document alone says.
- Testing during generation that a question cannot be guessed without reading, and rewriting it otherwise.

**Why:**
- A quiz serves to check that one has retained the essentials of a course, and the essentials of a course often overlap with general knowledge.
- Multiple-choice writing guides ask to avoid trivial details (Haladyna, Downing and Rodriguez, 2002).
- A test without the document would rewrite three quarters of the questions on real documents.

**Trade-off accepted:** some questions can be guessed without reading, from general knowledge. Guessability is tracked, with an indicative threshold on documents with invented facts, where it comes only from writing defects ([research/quality-phase.md](research/quality-phase.md)).

## Design choices (`C-n`)

### Ingestion

#### C-1 — pypdfium2 for PDFs

*Decided 2026-11-27, last changed 2026-12-02.*

PDFs are read with pypdfium2.

**Alternatives set aside:**
- PyMuPDF (AGPL);
- pdfplumber (slow);
- Docling (heavy).

**Why:**
- Permissive licence, fast, and renders page images for OCR.
- Confirmed by the formats study ([research/formats.md](research/formats.md)): it also exposes everything the page audit needs (objects, boxes, text render mode, rotation, forms).

#### C-2 — py3langid (full model; French and English kept, the rest "other")

*Decided 2026-11-27.*

Language detection uses py3langid with its full model; French and English are kept, and any other language is "other".

**Alternatives set aside:** lingua (170 MB); fast-langdetect (downloads at run time).

**Why:** light, offline, and enough for two languages.

#### C-22 — Format detection by an in-house signature detector

*Decided 2026-12-02.*

Input formats are detected by an in-house signature detector ([ingestion.md](ingestion.md)).

**Alternatives set aside:**
- Magika (onnxruntime).
- The declared `Content-Type` or the file extension.

**Why:**
- An allowlist of about twenty rules is enough, with no dependency.
- The declared type proves nothing.

#### C-23 — python-docx and python-pptx (MIT) for DOCX and PPTX

*Decided 2026-12-02.*

DOCX and PPTX files are read with python-docx and python-pptx (MIT licence).

**Alternatives set aside:**
- MarkItDown.
- Docling.
- Unstructured.

**Why:**
- They are light, and they give control over headings, tables, slide notes and location.
- MarkItDown would pull in magika and onnxruntime without doing better.
- Docling and Unstructured weigh up to more than a GB, for an instance at $20 a month.

#### C-24 — OCR by a vision model, page by page, through OpenRouter

*Decided 2026-12-02.*

OCR is done by a vision model, page by page, through OpenRouter (D13).

**Alternatives set aside:** the `mistral-ocr` engine of OpenRouter's PDF plugin.

**Why:**
- Formats study of 2026-12-02 ([research/formats.md](research/formats.md)): $0.0004 to $0.0007 per page for five vision models, against $0.002.
- The engine's per-page split was observed but is not documented, while citations depend on it.
- Prompt, schema and model (benchmark F-38) stay under control.
- The engine serves as the control of the OCR benchmark and as a possible fallback: it reads a sideways page that two of the five vision models miss.

#### C-32 — PDF line structure from the geometry PDFium gives

*Decided 2026-12-04.*

- The line structure of a PDF is derived, by simple rules, from the geometry PDFium gives (character boxes, baselines).
- It is carried through normalization by the Unicode separators `U+2028` and `U+2029` ([ingestion.md](ingestion.md)).

**Alternatives set aside:**
- Keep merging every single line break.
- List markers alone, without geometry.
- A layout-analysis library: pdfplumber or pdfminer (slow, already set aside by C-1); pdftext; layout models (heavy).

**Why:**
- Without geometry, a short line of an outline ("La richesse provient de la terre") cannot be told apart from a broken line of prose.
- pypdfium2 already exposes what is needed, with no extra dependency, for about 2 ms per page.
- The Unicode separators leave the text and its offsets intact.

#### C-33 — Plain-text line structure from rules on line lengths, without geometry

*Decided 2026-12-04.*

Plain-text line structure comes from rules on line lengths, without geometry ([ingestion.md](ingestion.md)):

- A text with one paragraph per line (at least 20% of lines longer than 150 characters) keeps all its single line breaks.
- Otherwise, a line break is kept before a bullet or a number, after a short line that ends a sentence, and around a heading.
- Same `U+2028` separators as PDFs; list markers shared.

**Alternatives set aside:**
- Keep merging every single line break.
- Bullets alone.
- Reuse as is the rules of the PDF fallback ("the next word would have fit", capital letter at line start).
- Treat all plain text as Markdown.

**Why:** measurement without a model call ([ingestion.md](ingestion.md)):

- Bullets alone recover only 22% of the structural line breaks of a PDF copy, and no paragraph of a text copied from the web.
- The PDF fallback rules wrongly keep 22 line breaks in 1,980 lines of broken prose from Project Gutenberg; these rules keep a single one, rightly.
- Keeping every line break, as Markdown does, would break all broken prose.
- The 150-character threshold separates the two forms of the corpus without overlap (9% at most against 31% at least).

#### C-36 — OCR of PDF pages without a usable text layer, routed by a page audit

*Decided 2026-12-04.*

OCR of PDF pages without a usable text layer (F-35, [ingestion.md](ingestion.md)):

- **Routing** by the page audit (`select_ocr_pages`).
- **Cap:** 30 pages without text, checked before any rendering and any call (413).
- **Rendering:** grayscale PNG, longest side at 1,754 pixels whatever the paper size, encoded with numpy and zlib.
- **Calls:** one call per page to the `ocr` model, 10 in parallel, within a budget of its own of 25 s bounded by the deadline.
- **Output:** capped at 8,000 tokens; leader dots written `...`; a header `has_text` and `rotation` before the text.
- **Rejected transcription:** when cut off, empty while the audit saw text, or looping; then a single second chance (temperature 0.3, or the image turned upright), transient errors included (same temperature).
- **Failure:** 422 when more than half of the pages that carry text are lost.
- **Default model:** `google/gemini-3.1-flash-lite` ([models-and-costs.md](models-and-costs.md)).

**Alternatives set aside:**
- Pillow for rendering (colour JPEG).
- Sending the whole PDF to the `mistral-ocr` engine (C-24).
- Also sending pages with a good text layer through vision.
- Beyond the cap, reading the first 30 pages.
- No output cap.
- Rendering at a fixed resolution (150 dpi).
- Longest side at 1,288 pixels (olmOCR).
- Up to 8 attempts at increasing temperature (olmOCR).
- A failure threshold computed on the OCRed pages only.
- An OCR threshold higher than the warning threshold.
- Language in the header.
- Wrapping page text in a tag derived from its fingerprint (R1, point 7, of the open-source study, [research/ingestion-oss.md](research/ingestion-oss.md)).
- Models `anthropic/claude-haiku-5.5`, `mistralai/mistral-small-2603`, `qwen/qwen3-vl-30b-a3b-instruct`, `openai/gpt-5.4-nano`.

**Why:**
- **Rendering:** pypdfium2 already renders the page as a numpy array; a grayscale PNG takes a few lines with no dependency and keeps letter edges sharp.
- **Good text layer:** such a page has nothing to gain from vision, which costs, takes time and can be wrong.
- **Cap:** reading only the start of a scanned book would silently give a quiz on part of the document, whereas the 413 says what to send.
- **Output cap:** without it, two table-of-contents pages out of 19 made the model loop on their leader dots until the budget ran out, with no answer.
- **Default model,** measurement of 2026-12-04 (`evals/results/OCR.md`): Gemini 3.1 Flash Lite reads the running text of annotated printed pages at 0.6% character errors (13 pages of 13 under 3%), with no failure on 47 pages, sideways or photographed ones included, for about $0.0015 per page and 11 s for 30 pages.
- **1,288 pixels:** Gemini costs the same (it counts the tokens of an image at a fixed resolution) and reads running text as well, but a differential-calculus page goes from 4.5% to 11.7% errors: a smaller image saves nothing and loses small characters.
- **Haiku 5.5** costs a third less but fails repeatably on one page.
- **Mistral Small** reads a sideways page (61%) and a photo (10%) badly.
- **Attempts:** a synchronous mode only has time for a second call per page.
- **Failure threshold:** counting failures on the OCRed pages only would fail a 40-page course because two figures were not read.
- **OCR threshold:** OCR reads better (0.6% errors) than a text layer that has lost 1% of its characters.
- **Language:** detected on the whole text (F-5); a language per page would serve no purpose.
- **Tags:** the OCR prompt contains no text to wrap (the page is an image, the answer a JSON field), and OCRed text joins `Document.text`, protected like the text layer; hardening the tags of the generation and verification prompts changes their inputs and needs a benchmark measurement, outside this work.
- **Qwen3-VL 30B** is too slow at its provider (half the pages exceed 25 s).
- **GPT-5.4 nano,** without reasoning, reads running text seven times worse (4.2%) for the same price, and one sideways page in four stays unreadable even when re-read upright.

#### C-40 — Reading DOCX and PPTX: archive bounded before any parser

*Decided 2026-12-04.*

Reading DOCX and PPTX (F-39, [ingestion.md](ingestion.md)):

- **Archive bounded before any parser:** entries read from the end-of-central-directory record, bytes counted while reading, compression ratio checked above 1 MiB.
- **Refused with 422 `document_unreadable`:** a DTD or entity, a nested archive, a trapped path.
- **DOCX** rendered as Markdown: headings by style name or outline level, lists, tables, text boxes, notes.
- **PPTX:** one page per slide (title, shapes, tables, notes); footers and slide numbers left out.
- Hidden text `w:vanish` ignored.
- OLE objects ignored without refusing the file.
- No readable slide: 422 `no_text_detected`.
- **Slide of images** read by OCR on a page composed of its images:
  - decoded by Pillow (MIT-CMU, direct dependency ≥ 13.0.0) with only the useful decoders and a cap of 50 Mpx checked before decoding;
  - frames clipped to the page, images placed one at a time, at most 250 Mpx decoded per presentation, each placement counted, all checked in the headers before any decoding (413).

**Alternatives set aside:**
- Refuse any file containing an OLE object (the rule in [ingestion.md](ingestion.md) before DESIGN 0.33).
- Parse DTDs, then reject them.
- Resolve internal entities.
- Read hidden text.
- One section per slide.
- Read footers.
- MarkItDown, Docling (C-23).
- Render the whole slide (LibreOffice as a subprocess: several hundred MB in the image, one more parser to isolate).
- OCR each image separately (one call per image, and no longer one page per slide).
- Decode images without Pillow.
- Beyond the pixel budget, leave images out rather than refuse.
- A cap on images per slide.

**Why:**
- A real DOCX often embeds a workbook or an object (chart, formula): refusing it would reject whole courses for an object nothing opens.
- Office never writes a DTD: refusing it before the parser closes XXE and entity expansion without depending on lxml's settings, and says clearly why.
- Hidden text is invisible to the person who sends the file, which makes it the most discreet injection vehicle. White text is still read, since the background is unknown, and the prompt treats the document as data (F-30).
- One section per slide would cut passages to 200 characters; a single section keeps 1,200-character passages, and the page carries the location.
- Footers and slide numbers repeat on every slide and would become question material.
- A slide of images is almost always a screenshot or a scan placed on the page: composing its images in place gives the model what the person sees, in one page and one call, through the already-measured PDF page chain.
- Pillow was already installed (python-pptx and reportlab depend on it); declaring it pins a version without the known vulnerabilities.
- On the corpus, the 7 accepted real DOCX and PPTX files are read, and the 3 generated files that have a ground truth recover it at 0% character errors.
- A security review (2026-12-04) showed that a file could make an image stretch to a chosen size (several GB) or decode a 49 Mpx image N times:
  - the frame clipped to the page bounds each resize;
  - placing images one at a time bounds memory;
  - the pixel budget bounds compute time.
- Beyond the budget, a 413 rather than an image left out: a missing image would remove text from the page without the report saying so, and a real presentation stays far below the cap.
- A cap on images per slide would refuse a wall of logos; the minimum of 10,000 pixels per placement already bounds a slide of thousands of small images.

#### C-41 — Uploaded images are a page without a text layer, read by OCR

*Decided 2026-12-04.*

Uploaded images (F-36, [ingestion.md](ingestion.md)):

- A PNG, JPEG or WebP image is a page without a text layer, read by the OCR chain of PDF pages.
- Decoded by Pillow with only the three decoders of these formats.
- Size read from the header and refused above 50 Mpx before any decoding.
- EXIF orientation applied, converted to grayscale, then scaled to 1,754 pixels on its longest side, reduced or enlarged, like a rendered PDF page.
- Decoded even without OCR (damaged or truncated image: 422 `document_unreadable`).
- No readable text: 422 `no_text_detected`.
- GIF, TIFF, BMP, HEIC and AVIF refused with a 415 that names the format to send.

**Alternatives set aside:**
- Keep a smaller image at its own size (fewer image tokens with models that bill per tile).
- Accept GIF, TIFF and BMP.
- Decode HEIC and AVIF (pillow-heif).
- Wrap the image in a PDF to go through PDFium.
- 422 `pdf_no_text_layer` for an image.

**Why:**
- Measurement of 2026-12-04 (`evals/results/OCR.md`, `images` set): the running text of the 16 images of printed pages is read at 0.6% character errors, like the same pages as PDF, for $0.0015 per image; a photo saved sideways is read like the upright page.
- Kept at its own size (1,663 pixels), a dense typewritten page lost a third of its text, silently and identically over three re-reads, while the same page as a PDF is read in full at 1,663 as at 1,754 pixels: the page is fragile, and the chain was measured at 1,754 pixels (C-36).
- Enlarged to that size, the image is read at 0.8%, and the default model bills an image at the same price whatever its size.
- GIF, TIFF and BMP are rare for a photo or a screenshot of a course, and Pillow's decoders most exposed to vulnerabilities are those of the old formats; a message asking for a PNG or a JPEG is enough.
- pillow-heif would be a new dependency, which bundles libheif and libde265 under LGPL; an iPhone can share a photo as JPEG, and the 415 says how.
- A PDF around the image would add a render and ignore the EXIF orientation.
- The 422 `no_text_detected` was planned for images ([api.md](api.md)); `pdf_no_text_layer` would talk about a PDF.

#### C-42 — Web pages by address, with in-process SSRF checks

*Decided 2026-12-04.*

Web pages by address (F-6, [ingestion.md](ingestion.md)):

- **In-process anti-SSRF checks**, for the starting address and every redirect:
  - syntax checked before the parser;
  - local names refused;
  - every address of the name must be public, IPv4 embedded in IPv6 included.
- **Connection pinned** to the checked addresses by an httpcore transport, with no httpx client and no proxy variable.
- **Limits:** 5 MB counted after decompression, 10 s in total, 3 redirects, ports 80 and 443, never `https` to `http`.
- HTML only (PDF: a 415 that invites an upload).
- The same 422 for an unknown name and a private address.
- **Main text by trafilatura** after an lxml cleanup (invisible content, Wikipedia apparatus), the better of its two modes by number of headings.
- The same extractor for pasted HTML (`html_converted`).
- JavaScript pages not read in v1.
- An egress firewall required before the public opening.

**Alternatives set aside:**
- An httpx client with an address check before the request.
- An allowlist of hosts.
- A headless browser for JavaScript pages.
- For extraction: readability-lxml with markdownify, jusText, MarkItDown.
- trafilatura's own client (`fetch_url`).
- Messages that distinguish DNS failure from a refused address.

**Why:**
- Checking the address then letting httpx resolve again opens a rebinding window: DNS can answer a public address at the check and an internal address at connection time.
- The pinned transport connects to the very address that was checked, and TLS still verifies the name; httpx would also read `HTTP_PROXY` from the environment.
- An allowlist of hosts would contradict the use (any course page).
- A headless browser is heavy and opens a much larger attack surface; the message says what to do instead.
- trafilatura (Apache-2.0) keeps headings, lists and tables in Markdown, hence the sections, which jusText loses.
- MarkItDown does not look for the main text.
- trafilatura's urllib3 client would bypass the checks, and a test makes the network fatal during extraction.
- Measurement of 2026-12-04 (reading bench, free):
  - 3.9% character errors on the course page;
  - 7.3% on the Wikipedia article (37.8% before the lxml cleanup, which removes notes and "edit" links);
  - 9 headings kept on the blog post, where the default mode alone kept only one.
- The corpus's pasted HTML has 22% tags, no other text more than 0.4%: the 10% threshold separates them widely.
- A message saying "unknown name" or "private address" would allow mapping the internal network.

#### C-46 — Subtitles, EPUB books and OpenDocument

*Decided 2026-12-04.*

Subtitles, EPUB books and OpenDocument (F-41, [ingestion.md](ingestion.md)):

- **Detection** by the `mimetype` entry (ODT, ODP, EPUB) and by the subtitle signature.
- **Same archive checks as C-40**, with rules per family (an entity declaration refused in any entry, rather than a DTD).
- **In-house readers** on lxml and on libxml2's HTML parser, with no new dependency.
- **ODT** as Markdown like a DOCX.
- **ODP** one page per slide like a PPTX; a slide of images ignored, without OCR.
- **EPUB** read in reading order, navigation and back matter left out, chapters as sections, DRM refused.
- **Subtitles** normalized cue by cue and joined into paragraphs, the time of each cue kept.
- **Citations** gain two optional fields, `timestamp` and `chapter`.

**Alternatives set aside:**
- EbookLib (AGPL).
- odfpy (Apache 2.0, but one more object model for what lxml already reads).
- pysrt and webvtt-py (dependencies for a few regular expressions).
- trafilatura for EPUB chapters.
- Refuse any DTD in an EPUB.
- Count elements after the parser (the memory is already taken).
- Read HTML tags with in-house regular expressions (bypassed by comments, raw text and quotes, for which HTML5 tokenization has about ten states).
- Move to a newer libxml2 (2.15 and the main branch build the HTML tree the same way).
- A blocklist of codecs (an allowlist lets nothing unexpected through).
- Guess the encoding of each chapter (one more second for a 2,000-chapter book).
- OCR of an ODP's image slides (a renderer for OpenDocument shapes would have to be written).
- One page per cue or per minute for subtitles.
- A generic location field instead of two fields.
- `chapter` limited to top-level headings.

**Why:**
- No dependency to get accepted: lxml already reads Office XML and web-page HTML.
- The reading rules (headings by outline level, lists, tables, notes, hidden text) are those of DOCX and PPTX, which gives the same text for the same document: on the corpus, the ODT and the DOCX of the same guide, the ODP and the PPTX of the same slides, and the EPUB and the ODT of the same programme are identical word for word.
- A book's XHTML declares a DTD (`<!DOCTYPE html>`) but never an entity; refusing the entity closes XXE and entity expansion without refusing every book.
- trafilatura, built to find the article of a web page, lost chapter headings placed in a list; in a book, everything is content.
- Chapter-level heuristics failed on the corpus (a table of contents in `h1` and chapters in `h2` in one report, chapters in `h1` in another): the nearest heading is always right and says where to look.
- A cue normalized on its own keeps its exact position, with no mapping table between raw and normalized text.
- Paragraphs keep passages of normal size (one page per cue would cut passages to a few words).
- Two typed fields are better than a generic field: a client knows what to display without knowing the format.
- **Security reviews**, each case now refused or read in under a second, with a test:
  - an independent review found files of a few MB that kept the server busy for minutes (quadratic regular expressions, counts and repetitions taken from the file, markup stored without compression);
  - a second review: quadratic HTML cleanup (on web pages and pasted HTML too), HTML attributes and XML nodes with no cap in front of libxml2, the number of cues, and NFKC expansion before the length check;
  - a third: tags hidden from the attribute guard, the `punycode` codec accepted, nested exponents, and UTF-7 in XML parts;
  - a fourth: an XML declaration padded with whitespace to hide its encoding, a null byte in an encoding name (500 error), and WHATWG standard labels missing from the encoding list (Turkish and Thai pages wrongly decoded).

#### C-47 — Caps against hostile inputs for the formats that predate F-41

*Decided 2026-12-07.*

Caps against hostile inputs for the formats that predate F-41 ([ingestion.md](ingestion.md)):

- **HTML page** refused before trafilatura above any of:
  - 50,000 elements;
  - 200,000 elements and attributes together;
  - 1,000,000 for the sum of its elements' depths;
  - counted by libxml2's lexical analyzer, which stops at the cap.
- **DOCX and PPTX:** XML parts are found by their name and by the type `[Content_Types].xml` declares, and their nodes counted together while reading the archive, 400,000 at most.
- The Word reader parses only the parts so counted (`office_xml_part`, one rule for both sides); the others are ignored as absent.
- **Page text** of a PDF, a PPTX or an ODP is bounded at once before normalization, text layers and OCR transcripts included.

**Alternatives set aside:**
- A byte cap on the HTML (a page saved with its inline images weighs 20 MB and reads in 0.25 s, while a flood of paragraphs is costly from 1 MB).
- trafilatura in fast mode, without its readability fallback, or another extractor (different text on real pages, reading bench to redo).
- A cap per PDF page (a hundred pages each under the cap add up).
- Office parts counted by name alone (bypassed by a renamed part) or all entries counted (an image's bytes contain random `<`).
- A cap per Office part (python-docx and python-pptx keep every part in memory).
- Refuse (422) a notes or styles part that is not XML rather than ignore it (Word would not read it either, and the text stays readable).
- A maximum depth rather than a sum (the cost follows the sum: 4,000 links at 250 levels cost as much as 10,000 at 100).

**Why:**
- Measurements of 2026-12-07, free, offline.
- **trafilatura's time follows the number of elements**, and grows faster than it on a flood of paragraphs (its readability fallback and an XPath query on each paragraph's text):
  - 25,000 paragraphs in 2 s, 100,000 in 14 s: 7 times more for 4 times more;
  - at 50,000 elements, the slowest page shape measured (paragraphs, links, tables, headings, lists) takes 3 to 7 s.
- **Its memory also follows attributes**, about 1 KB each, because it copies and serializes the tree: 230 MB at the 200,000-node cap, against 2 GB for 5 MB of tags with 31 attributes, which the attribute guard let through.
- **Real pages:** on 30 real pages (Wikipedia, MDN, Python documentation, Gutenberg, press, GitHub, specifications), the largest has 28,000 elements and 102,000 elements and attributes; the pages of the corpus and of the quality bench have fewer than 3,000.
- **The count and the tree come from the same analyzer:** on 20,000 randomly drawn documents they gave exactly the same elements and attributes, content after `</html>` included, and on 25,000 others the same sum of depths, implicit closings included.
- **Depth** costs about 1 µs per level per paragraph, 4 µs per link:
  - at 1,000,000 (50,000 elements at 20 levels on average), links read in 5.9 s and paragraphs in 4.1 s;
  - on the 37 real pages measured, the sum goes up to 458,000, the average depth up to 25, the depth up to 36 (beyond 256 levels, libxml2 cuts the tree and the page comes out empty).
- **Office cap** is the ODT one (about 100 MB in libxml2); python-docx took 360 MB for a 6 MB file of a million paragraphs, and a main part renamed `document.bin` is still read by python-docx, hence the content types.
- A notes part named `f.bin` and declared as bytes passed the count and was parsed by the Word reader: 2 million nodes, 0.46 s and 656 MB; 7 million, 2.7 s and 1.6 GB. Ignored, it costs nothing any more (0.07 s and 0.24 s, archive check included).
- **Pages:** a hundred pages of 40,000 U+FDFA took 9 s and became 72 million characters before the length check; a hundred-page PDF of 250,000 characters is still read.
- **Reading bench unchanged:** 150 conforming files, 7 skipped, 0 differences on the 45 quality-bench files.

### Index and plan

#### C-3 — In-house embeddings adapter

*Decided 2026-11-27.*

Embeddings go through an in-house adapter.

**Alternatives set aside:** `OpenAIEmbeddings(base_url=…)`.

**Why:** it reports usage and cost, and imposes no OpenAI tokenizer.

#### C-4 — numpy matrix and cosine similarity in `PassageIndex`, carried by the LangGraph context

*Decided 2026-11-27.*

`PassageIndex` holds the passage vectors in a numpy matrix and searches by cosine similarity; the index is carried by the LangGraph runtime context. This revised the first choice, langchain-core's `InMemoryVectorStore`, when the MVP was implemented ([retrieval.md](retrieval.md)).

**Alternatives set aside:** langchain-core's `InMemoryVectorStore`; FAISS; a persistent vector store.

**Why:**
- Consistent with D2.
- Small volumes (≤ ~250 passages).
- The vectors serve the centroid and duplicate detection.

#### C-5 — Deterministic coverage plan in equal zones

*Decided 2026-11-27.*

The coverage plan is deterministic: the document is split into equal zones.

**Alternatives set aside:** a plan drawn up by an LLM (concept extraction).

**Why:**
- Coverage is guaranteed, at no cost, and aligned with the coverage metric.
- Salience remains a measurable possible follow-up.

#### C-73 — Multiple-answer questions go to hard questions first, then medium, never easy

*Decided 2026-12-10 with the maintainer.*

The plan no longer pairs types with levels at random. The request still sets how many `multiple` questions a quiz has (F-37); `multiple_counts` (`generation/planner.py`) only chooses which levels receive them, aiming at no multiple in easy, a third in medium and half in hard (`MULTIPLE_TARGETS`, [retrieval.md](retrieval.md#coverage-plan)). The web app asks for a share that matches its level choice: a third for a mix or medium, half for hard, none for easy, whose box is then disabled. Its level names are those of the API: Easy, Medium, Hard.

**Why:**
- The maintainer found, testing the app, that multiple-answer questions are harder to answer, and that easy questions were not always easier than hard ones. Both have a reason: the app scores a multiple question all or nothing, and a model without the document guesses 66% of multiple questions against 85% of single ones on real documents ([research/guessability.md](research/guessability.md)). With a random pairing, an easy question was as likely to be multiple as a hard one.
- The level rubric (F-10, C-48) measures the reasoning needed to establish each correct option, not the format: on the mixed reference, multiple and single medium questions are confirmed medium equally often (12 of 22, 37 of 67, [levels reference](../evals/results/bench-v1/components/levels-reference/README.md)). Placing the format by level adds answering difficulty where the level promises it, without touching the rubric the verifier reads.

**Alternatives set aside:**
- Relabelling a multiple easy question as medium: the label would change, not the question, and the verifier would still check the easy definition.
- Never letting the API ask for an easy multiple question: the request is the integrator's; when every medium and hard slot is already multiple, the surplus goes to easy, with the one-fact-per-correct-option note (F-37).
- A fixed share of multiple per level set by the server: it would change the contract (the request gives the number of each type) for what is a spread, not a count.

**Measured** (screening run `2026-12-10_dev-screen_f529e94b_nojudge`, 6 `dev` documents, against `2026-12-07_dev_f529e94b_nojudge` restricted to them): delivery, coverage, first-attempt rejection, cost and time stable; multiple questions went from 5 easy, 8 medium and 5 hard to 0 easy, 10 medium and 8 hard (8 of 15 hard). One sample, large effects only. A weak reader (`llama-3.1-8b`, `answer-check`, given the passage closest to the stem) solves multiple questions about half as often as single ones (7 of 18 against 38 of 45 on the screening run; 9 of 17 against 35 of 48 on the same documents of the reference), and every easy question of the screening run (17 of 17, against 15 of 18). Hard questions as a whole are not measurably harder on 14 questions (10 of 14, against 8 of 14): the format adds difficulty where it lands, the sample is too small to see it on a level ($0.06 for both checks).

**Limits accepted:**
- Hard questions get harder to answer, not deeper to reason: the share of genuinely multi-step hard questions (8%, [research/difficulty-levels.md](research/difficulty-levels.md)) does not move.
- In the default mix of ten, one of the two hard questions and two of the five medium ones are multiple; a quiz of only easy questions has none unless the request insists.

### Graph and runtime

#### C-6 — A `StructuredModel` port between the graph and LangChain

*Decided 2026-11-27.*

A `StructuredModel` port sits between the graph and LangChain.

**Alternatives set aside:** LangChain's fake chat models.

**Why:** graph tests are simple and deterministic, including for structured output.

#### C-8 — Replacement in waves for the MVP

*Decided 2026-11-27.*

For the MVP, failed questions are replaced in waves.

**Alternatives set aside:** continuous replacement.

**Why:** simpler and deterministic; a switch is planned if latency calls for it.

#### C-13 — The credit limit is not retried and stops the whole run (`credit_limit_reached`)

*Decided 2026-11-27.*

- Reaching the credit limit is not retried, and it stops the whole run.
- `partial_reason` gains the value `credit_limit_reached`.

**Alternatives set aside:** retrying it like a provider error.

**Why:** retrying an exhausted key wastes the deadline and hides the cause (F-16).

#### C-14 — Async graph routers and a budget guarded by `threading.Lock`

*Decided 2026-11-27.*

The graph routers are `async`, and the budget is guarded by a `threading.Lock`.

**Alternatives set aside:** an asyncio lock; synchronous routers.

**Why:** a synchronous router runs in LangGraph's thread pool, where test-then-increment is not atomic without a lock.

#### C-15 — A model-call timeout counts as a provider failure when choosing 422 or 503

*Decided 2026-11-27.*

A model-call timeout counts as a provider failure when choosing between 422 and 503.

**Alternatives set aside:** counting it as a content rejection.

**Why:** a provider that no longer answers is an outage, not a bad document.

#### C-16 — Real wiring shared in `wiring.py` (API and measurement CLI)

*Decided 2026-11-27.*

The real wiring is shared in `wiring.py`, used by both the API and the evaluation CLI.

**Alternatives set aside:** wiring duplicated in the CLI.

**Why:** measure exactly what the API serves.

#### C-18 — History of each slot's failed attempts (`AttemptRecord`)

*Decided 2026-12-01.*

- Each slot keeps a history of its failed attempts (`AttemptRecord`): reasons and justifications, plus the candidate question when the attempt is rejected on its content.
- The candidate question is absent when a model or embeddings call failed.
- The history is exposed by `QuizService.generate(on_slots=…)` and written to the evaluation JSON.

**Alternatives set aside:** content in the logs.

**Why:** logs stay limited to codes; content goes only to the evals, whose corpus is CC0.

#### C-52 — The whole first wave of the largest quiz at once (`max_concurrency` 10 → 20)

*Decided 2026-12-07.*

- The whole first wave of the largest quiz at once (`max_concurrency` 10 → 20).
- Hedging of verification calls left without an answer after `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S`, as an option that is off ([architecture.md](architecture.md)). Verification hedging was later turned on by default, at 20 s: see C-54.

**Alternatives set aside:**

- Keep 10.
- Lower the 60 s call timeout.
- Hedge the generation calls.
- Continuous replacement (C-8).
- Change the verification model.

**Why:**

- A timed, free replay of the reference (answers and durations from the cache) shows three causes of the worst time:
  - the queue of 20-question quizzes (about 26 s of waiting);
  - about 1% of verifications blocked up to 60 s;
  - questions rejected in a chain.
- At 20, the replay goes from 80 to 72 s with nothing else changed: adopted.
- Lowering the timeout would lose slow but healthy verifications.
- Slow generation calls are slow because they write a lot (hedging tried in a paid run: never triggered).
- C-8 would gain little.
- The verification model is a quality decision.
- Verification hedging at 20 s, paid `dev` run: one trigger, no call cut, worst time 95 s against 97 s, because of chained rejections; the rule set beforehand (≤ 90 s or 10 s better) is not met, the setting stays off.
- The simulation on the 16 recorded runs predicts 81 s instead of 97 s on average.
- Measurements: [research/latency.md](research/latency.md).

#### C-54 — Hedged verification calls on by default, at 20 s

*Decided 2026-12-07.*

- Hedging of blocked verification calls on by default, at 20 s ([architecture.md](architecture.md)).
- 0 turns it off.

**Alternatives set aside:**

- Keep it off.
- Decide on a single run.

**Why:**

- One run per configuration did not settle it (95 s with hedging, 107 s without, for about ±20 s of noise).
- Two more paid `dev` runs, with a rule set beforehand (mean of the three worst times ≤ 90 s, at least 98% delivered, first-pass rejection and delivered wrong answers within noise, cost ≤ +5%):
  - worst time 95, 79 and 69 s, so 81 s on average;
  - 544 questions delivered out of 545;
  - 16.5% first-pass rejection, against 17.6 and 19.2%;
  - right answer found with the quoted sentence alone 97.9%, against 97.5%;
  - cost per question −7%.
- 15 hedges in three runs, 12 of them won by the copy.
- Limit: a replay from the cache returns live the original of a hedged call (about 2% of verifications).
- Measurements: [research/latency.md](research/latency.md), §5.4.

### Generation

#### C-12 — A shared difficulty rubric: the generator sees the three levels, the verifier and the judge only the target level

*Decided 2026-11-27.*

The difficulty rubric is shared (`DIFFICULTY_DEFINITIONS`):
- the generator sees all three levels;
- the verifier and the judge see only the definition of the target level.

**Alternatives set aside:** the full rubric everywhere.

**Why:** showing the whole rubric to the verifier makes it classify medium questions as "easy" (task 12b).

#### C-17 — Reasoning effort per task (`QUIZTONIC_REASONING__*`), empty by default

*Decided 2026-12-01.*

- Reasoning effort is set per task (`QUIZTONIC_REASONING__*`).
- Empty by default (the model's own default).
- Passed to `ChatOpenRouter(reasoning={"effort": …})`.
- Validated at startup against the catalogue (`supported_efforts`, `mandatory`).

**Alternatives set aside:**
- a hard-coded value;
- effort chosen by difficulty;
- `reasoning.exclude`, `verbosity`, or the schema's `maxLength`.

**Why:**
- Independent of the model.
- `low` clearly degrades the acceptance rate of the current models ([COST.md](../evals/results/COST.md)): the value is chosen per model in the benchmark.
- `exclude` is still billed.
- `verbosity` is not passed on by the SDK.
- A truncated output costs an attempt.

#### C-20 — Regeneration feedback, justifications and rubric left unchanged after the 2026-12-01 round

*Decided 2026-12-01.*

After the 2026-12-01 cost-reduction round, the regeneration feedback, the justifications and the difficulty rubric are left unchanged.

**Alternatives set aside:**
- cumulative feedback with the per-option justification (1a);
- one-sentence justifications (2b);
- a copying precheck (1b);
- an operational "medium" rubric (1c).

**Why:** measured in `evals/results/COST.md`:
- 1a: no gain, and the difficulty guardrail was missed.
- 2b: shifts tokens to reasoning and lowers acceptance.
- 1b: copying does not separate rejections from accepted questions.
- 1c: the expected gain is below the noise; postponed together with Q-13.

#### C-27 — Reversed stems forbidden: generation rule 11 and a deterministic precheck

*Decided 2026-12-04.*

Reversed stems are forbidden: rule 11 of the generation prompt, and a deterministic FR/EN precheck `negated_stem` ([verification.md](verification.md)).

**Alternatives set aside:**
- Let them through.
- A prompt rule alone.
- A verifier criterion.

**Why:**
- A "which one is not…" stem makes a false option the right answer, which the exact key and the blind check cannot read (Belebele has 48 of them in 200).
- The precheck costs zero calls.
- It flags only 2 of the 3,682 recorded stems, both real reversed stems.
- It lets legitimate negations through ("Pourquoi le plastique ne conduit-il pas…").

#### C-31 — "Rival answer" distractors: generation rules 2 and 7 rewritten

*Decided 2026-12-04.*

"Rival answer" distractors: rules 2 and 7 of the generation prompt rewritten ([generation.md](generation.md)); verifier and prechecks unchanged.

**Alternatives set aside:**
- Keep the prompt of DESIGN 0.18.
- A blind reader after verification, then rewriting of weak distractors (track B).
- Refuse and regenerate guessable questions.

**Why:**
- Guessability study ([research/guessability.md](research/guessability.md)): 40% of the distractors ruled out by common sense do not answer the stem.
- On bench-v1 `dev` (`evals/results/bench-v1/PROMPT_A.md`), the share of questions with at least two distractors that common sense rules out drops by about 7 points, combining two measurements, with delivery and rejections stable.
- The generator writes 15% more, about +8% cost per question.
- Track B gave a gain of the same order for +45% cost and 15 to 25 s more per affected question.
- Guessability by a model does not change (domain knowledge).

#### C-38 — Cost levers: slot-free system instructions with a prompt-cache breakpoint, optional batched generation

*Decided 2026-12-04.*

- The generation system instructions carry no slot variable and are marked as a prompt-cache breakpoint (on by default).
- Optionally, first attempts are written by groups of slots, each question keeping its own checks and verification ([generation.md](generation.md)).

**Alternatives set aside:**
- Verify only the "at risk" questions.
- A cheap first verifier.
- Less reasoning effort.
- Fewer regenerations.
- Free style checks before verification.

**Why:**
- Measured on bench-v1 `dev` ([research/cost-levers.md](research/cost-levers.md)): generation makes up nearly three quarters of the cost, verification less than a quarter.
- The other levers either cut the verification guarantee, were already measured as harmful (low effort, phase 1), or bring in almost nothing (style checks, regenerations).

#### C-43 — Wrong-option levers for easy questions, off

*Decided 2026-12-04.*

Two levers, both off by default:

- **A generation rule**, at the end of the system instructions, that makes the three distractors of an easy question come from the document (values, names or terms it attaches to something else of the same kind).
- **A free precheck `length_cue`** that refuses a single-answer question whose correct answer exceeds every distractor by at least 10 characters and 10%.

**Alternatives set aside:**
- Rewrite rules 2 and 7 of the prompt for all levels.
- A separate prompt file for easy questions.
- Refuse any option clearly longer than the others, correct or not.
- Balance lengths afterwards.
- One more criterion for the verifier.

**Why:**
- The proposed definition of "easy" ([research/quality-phase.md](research/quality-phase.md) §2.3) asks for distractors of the same type, taken from the document: only someone who spotted the sentence can decide.
- Haladyna, Downing and Rodriguez (2002) ask for options of roughly equal length (rule 24), no correct answer that stands out (rule 28) and plausible distractors (rules 29 and 30).
- In the two `easy-single` reference runs, the correct answer is the longest only slightly more often than chance once ties are counted (39% against 36%), but an option clearly longer than the others is the correct answer 30 times out of 53 (57%, against 25%): that cue is what the precheck targets, before verification, so with no paid call.
- Also refusing clearly longer distractors would double the refusals (15% of questions); refusing only the correct answer leaves a weak reverse cue (16 questions out of 180 in the measured run).
- A fragment added by the setting keeps the generation prompt and its fingerprint unchanged while the lever is off, and the instructions identical for every slot of a document (C-38).
- Measurement of 2026-12-04, both settings on (one quick test and one `dev` `easy-single` run, compared with the two reference runs; [research/quality-phase.md](research/quality-phase.md) §4.6):
  - no gain beyond noise (guessable on invented facts 12 out of 19, against 10 out of 20 twice; correct answer the longest 35%, for 38% by chance);
  - correctness unchanged on 90 re-read questions (1 defect, like the reference);
  - but 2.3 times more output tokens at generation, a cost per question up 35 to 40%, and a p95 of 120 s, above the 90 s target (N-7).
- Hence both settings off by default; the precheck alone was not measured.

#### C-48 — Three difficulty levels defined by what the learner does, with checkable marks

*Decided 2026-12-07.*

Three difficulty levels defined by what the learner does, with checkable marks ([retrieval.md](retrieval.md), [generation.md](generation.md), [verification.md](verification.md), [quality-bench.md](quality-bench.md)):

- **Easy:** recognize a fact stated in one sentence.
- **Medium:** understand or apply a passage (rephrasing, relation, application, link between sentences), using one passage or its neighbour; the generation instruction aims at an answer that no single sentence gives.
- **Hard:** combine facts from at least two passages that do not overlap, checked for free (`hard_one_passage`).
- Related passages for hard questions exclude the zone's neighbours.
- A zone without two distinct passages → medium questions and the warning `hard_as_medium`.
- Rephrasing and passages per level in the report.
- Order indicators (hurried reader) and necessity indicators on demand.

**Alternatives set aside:**

- Keep the MVP definitions.
- A judge or a model that rates difficulty.
- Make the number of copied words a precheck for medium questions.
- Let the verifier alone judge "several passages".
- Refuse a hard request on a document that is too short.

**Why:**

- The MVP definitions overlapped (Q-13), and nearly half of the rejections were hard questions judged too simple ([research/cost-levers.md](research/cost-levers.md), point 2).
- On the recorded runs, 18 to 31% of delivered hard questions rested their right answer on a single passage or on two neighbours that overlap: a structure a program checks at no cost, while the verifier does not see passage boundaries.
- With the definition alone, the annotation reference classed half of the medium questions as easy (level confirmed for 30% of 182): a stated fact said differently, or a cause that one sentence gives.
- Making the shared definition as strict made the verifier reject most attempts (82% delivered, cost multiplied by 2.5): only the generation instruction aims higher.
- Rephrasing stays an indicator: 40 to 50% of recorded medium questions copy more than four words, and a question that explains a cause can reuse the text.
- Models judge poorly the difficulty they are asked for (Acquaye et al., 2026): the order of levels is read from a small model that answers.
- A document without two distinct passages cannot carry a hard question: an announced medium question is better than a failure.
- Measurements of DESIGN 0.43:
  - the generation instruction brings confirmed medium questions to 55% on the mixed run, hence a floor of 50%;
  - two distinct passages are not enough to make a question hard when a single one rules out every wrong option (shortcut described by Min et al., 2019).
- Measurements: [research/difficulty-levels.md](research/difficulty-levels.md).

#### C-53 — Hard-question grid, optional and off

*Decided 2026-12-07.*

Grid for hard questions, as an option that is off ([generation.md](generation.md), [verification.md](verification.md)):

- A structured output that starts with two facts, their combination and the role of each wrong option.
- A free precheck `hard_grid`.
- `QUIZTONIC_GENERATION__HARD_GRID`.

**Alternatives set aside:**

- Ask for cross-checked wrong options in free text (tried, C-48).
- Write "necessary to choose" in the shared definition (tried, C-48).
- Have the verifier check each cell of the grid.
- Choose pairs of passages that share an entity.
- A stronger generator for hard questions (Q-16).

**Why:**

- The hard questions the annotation reference set aside do bring together two facts, but a single place in the document is enough to rule out every wrong option; the two free-text fixes changed nothing.
- A grid in the structured output forces the generator to state the two facts and the role of each wrong option before writing, and a program re-reads it at no cost.
- Measurement of 2026-12-07 (quick test, strict blind reading mixed with the older questions of the same documents; rule set beforehand: at least 9 out of 28 to pay for a `dev` run):
  - 6 truly hard out of 28, against 9;
  - first-pass rejection 21% against 36%;
  - cost €0.0038 (about $0.0044) per question against €0.0031 (about $0.0036) (the generator reasons longer).
- The grid's cells are wrong one time in two: the stem gives one of the facts, the two facts follow each other in the same section, or fact A also rules out the wrong option declared "right on A".
- The lever stays off; the `dev` run was not paid for.
- Measurements: [research/difficulty-levels.md](research/difficulty-levels.md) §7.7.

#### C-55 — Deciding-quotes rule, on by default

*Decided 2026-12-07.*

Rule of the quotes that decide, on by default ([generation.md](generation.md)):

- `llm/prompts/deciding_quotes.md` at the end of the system instructions, for every level.
- `QUIZTONIC_GENERATION__DECIDING_QUOTES`.

**Alternatives set aside:**

- Have the verifier judge faithfulness on the quotes alone (C-50: does not separate good questions from faulty ones).
- Mechanically widen each quote to its sentence (C-51: fixes only one fault in six).
- Reserve the rule for hard questions (would break the instructions' cache, and medium questions gain from it too).
- A stronger verifier (more expensive for every question).

**Why:**

- The generator quotes the context, or a sentence cut before the words that decide: 16% of hard and 7% of medium questions in the annotation reference.
- Only the generator knows which sentence carries the answer: a splitter does not find it, and a cheap verifier cannot tell an incomplete quote from a good rephrasing.
- Measurement of 2026-12-07 (adoption rule set beforehand; a strict blind reading mixing new and older questions of the `dev` set):
  - insufficient quotes in hard questions 10.2% against 30.2% in the same reading;
  - read literally, the 10% threshold is missed by 0.2 points, but it was written on the reference's scale, where the older questions are at 16%; the paired comparison (−66% against the −38% required) decides;
  - delivery 98.9%; wrong right answer 4 out of 180 against 7 out of 179; truly hard 22 against 21; €0.0031 (about $0.0036) per question; p95 117 s.
- Medium questions (quick test): 0 insufficient quotes out of 27 against 3 out of 28; 20 truly medium against 15.
- Measurements: [research/citation-support.md](research/citation-support.md) §7.

### Verification

#### C-10 — The model gives atomic verdicts, code aggregates them

*Decided 2026-11-27.*

The LLM returns atomic verdicts, and code aggregates them.

**Alternatives set aside:** asking the model for an overall verdict.

**Why:** fewer inconsistencies, auditable criteria, computable metrics.

#### C-11 — The "several answers" mention is added by the assembly

*Decided 2026-11-27.*

The "several answers" mention is added by the assembly step.

**Alternatives set aside:** a mention written by the generator and then checked.

**Why:** deterministic and uniform; one criterion fewer to verify.

#### C-26 — Rule (b): an undeterminable distractor no longer rejects a question alone; a blind solver from a third family decides

*Decided 2026-12-03.*

- A `not_determinable` distractor no longer rejects the question on its own.
- A blind solver from a third family (`deepseek/deepseek-v4-flash-0731`, effort `low`), which sees neither the key nor the explanation, must find no defensible option outside the key ([verification.md](verification.md)).

**Alternatives set aside:**
- The former strict rule (any undeterminable option rejects).
- (a) Accept the undeterminable without a check.
- (c) Depending on the type.
- Escalation to the whole document.

**Why:**
- The maintainer's decision of 2026-12-03, on `evals/results/UNDETERMINED.md`.
- On the recorded verdicts of bench-v1, first-pass rejection drops by about 11 points and the cost per delivered question by about 12%.
- The measured gap of (a) (a true distractor that is not cited) is closed.
- Escalation costs 11 to 33% more.
- Evals, the judge and replays keep the strict rule to stay comparable.

#### C-44 — Best-effort duplicate check: accepted with a warning when it cannot run

*Decided 2026-12-04.*

Best-effort duplicate check ([verification.md](verification.md)): if it cannot run (10 s timeout or the remaining time exceeded, embeddings provider error), the verified question is accepted unchecked, with the warning `duplicate_check_skipped`.

**Alternatives set aside:** reject the question with a reason and start a new generation (the previous behaviour on an error).

**Why:**
- The check protects against a rare and benign defect: 0.4 to 2% of attempts rejected as duplicates on the two `dev` reference runs.
- Rejecting throws away a paid, verified question.
- An embeddings provider outage would make every slot fail at its last step, that is a 503 after paying for every generation and verification.

#### C-50 — Faithfulness judged on quotes alone, optional and off

*Decided 2026-12-07.*

Faithfulness judged on the quotes alone, as an option that is off ([verification.md](verification.md)):

- The list of quotes at the end of the verifier's message, and a rule that replaces criterion (a), added by `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS`.
- Filters `--delivered-only` and `--difficulty` of `replay-verifier`.

**Alternatives set aside:**

- Show the verifier the quotes alone, without the passages.
- A free precheck that rejects a quote cut mid-sentence.
- A generation rule "quote the sentence that decides".
- A stronger verifier.

**Why:**

- The annotation reference finds quotes that do not prove the whole answer in 16% of hard and 7% of medium questions, against a threshold of 3%; the verifier reads the whole passage around the quote and accepts.
- Without the passages, the verifier could no longer judge the status of each option, nor understand a quote.
- The precheck does not separate: 69% of good hard questions also quote a sentence fragment.
- Measurement of 2026-12-07 (two wordings replayed on 268 questions, with the current verifier on the same questions): neither passes the rule set beforehand (≥ 50% flagged, ≤ 5% of good questions rejected):
  - 66% and 18%;
  - then 27% and 4.5%.
- The lever stays off; the generation rule was not tried, the decision rule making it conditional on the replay.
- Measurements: [research/citation-support.md](research/citation-support.md).

#### C-51 — Quotes widened to whole sentences, optional and off

*Decided 2026-12-07.*

Quotes widened to whole sentences, as an option that is off ([verification.md](verification.md)):

- `QUIZTONIC_GENERATION__QUOTE_EXTENSION` (`off`, `sentence`, `sentence_next`, `sentence_cut`).
- In-house sentence splitting, bounded by the passage's section and by 600 characters.
- Applied before verification.

**Alternatives set aside:**

- A sentence-splitting library (a new dependency for a lever not adopted).
- Extend at assembly only (the verifier with `QUOTE_FAITHFULNESS` would judge a different quote from the learner's).
- Let the extension leave the section.
- A cap in number of sentences.

**Why:**

- Half of the faulty quotes cut the sentence that decides or stop before the next one ([research/citation-support.md](research/citation-support.md) §1), and the extension is free.
- Measured without a paid call on the reference's 268 questions: it fixes 8 faults out of 34 (5 hard out of 28), far from the 11 needed to bring hard questions under 10%; the other faults need another sentence of the passage, another passage or a conclusion.
- It never removes evidence, but makes 3 good questions out of 40 less readable (Markdown tables and links, PDF formulas).
- `sentence_next` exceeds twice the median length.
- `sentence_cut` (next sentence only after a cut, layout safeguards) harms only 1 good question out of 40 but fixes the same faults: the quotes whose deciding sentence is the next one were already whole sentences.
- The lever stays off.
- Measurements: [research/citation-support.md](research/citation-support.md) §6.

### Models, costs and observability

#### C-7 — Real cost in the report and the root run's metadata, and in every model call's `usage_metadata`

*Decided 2026-11-27, last changed 2026-12-07.*

- The real cost goes into the report and into the root run's metadata.
- Since C-56, it also goes into `usage_metadata.total_cost` of every model call and of the root run (embeddings), so that LangSmith displays it.

**Alternatives set aside:** LangSmith price tables.

**Why:** a single source of truth (OpenRouter), with no table to maintain.

#### C-29 — One LangSmith trace per quiz; measurement commands untraced unless `--langsmith`

*Decided 2026-12-04.*

- The API traces per `LANGSMITH_TRACING`: one root run `quiz_generation` per generation.
- CLI commands never trace by default (`tracing_context(enabled=False)` in Typer's root callback).
- `--langsmith` traces one command: one trace per document for evaluations, one per command for replays.
- No more LangSmith experiment (`aevaluate`): evaluations write only their versioned reports (the maintainer's decision of 2026-12-04).

**Alternatives set aside:**
- Prefix every command with `LANGSMITH_TRACING=false`.
- A separate `.env` for the API.
- Sampling (`LANGSMITH_TRACING_SAMPLING_RATE`).
- A variable set in `os.environ` at CLI start-up.
- Removing tracing from the tools.
- Keeping the experiment behind `--langsmith`.

**Why:**
- The prefix depends on each session's memory and has already failed (4,800 stray traces in November, quota used up on 2026-12-02).
- Sampling would also lose quiz traces.
- The SDK caches its reading of the environment, whereas the tracing context is read first by LangChain's tracer.
- Keeping `--langsmith` allows examining one specific replay without spending the quota the rest of the time.
- The experiment duplicated the versioned reports and `bench compare`, already the sources of truth (C-21, C-25), added two evaluator traces per document, and made `bench run` go through a path with no stop at the spending cap between two documents.

#### C-56 — OpenRouter's cost sent to LangSmith on every model call, and a configuration fingerprint in every trace

*Decided 2026-12-07.*

- OpenRouter's cost sent to LangSmith in `usage_metadata.total_cost` of every model call (`CostedChatOpenRouter`).
- The embeddings' cost on the root run.
- The bench's `config_hash` in the metadata of the trace and of the graph's runs.

**Alternatives set aside:**

- Custom prices in LangSmith for each model.
- Total cost on the root run only.

**Why:**

- Prices would have to be kept up to date at every model change, and would ignore the cache discount and the provider keys (C-7).
- A total on the root alone would double if LangSmith one day priced a call itself, and would not say which call costs.
- The fingerprint links a real quiz to the bench runs of its configuration ([research/langsmith.md](research/langsmith.md), step 1).

#### C-57 — Document text masked in traces by default (`QUIZTONIC_TRACE_CONTENT=masked`); the full text is an option

*Decided 2026-12-07.*

- Document text masked by default in traces (`QUIZTONIC_TRACE_CONTENT=masked`, F-31).
- Done by a LangSmith client installed as the process's default client, with an allowlist of keys and values.

**Alternatives set aside:**

- `LANGSMITH_HIDE_INPUTS` and `LANGSMITH_HIDE_OUTPUTS` (hide everything, verdicts included).
- Pattern-based masking (`create_anonymizer`).
- Passing the client through `tracing_context(client=…)` at each entry point.
- Masking off by default.

**Why:**

- The repository goes public: a user who turns tracing on must not send their documents to a third party unknowingly.
- Hiding everything loses the verdicts and codes a trace is read for; patterns cannot recognize document text.
- Every `tracing_context` without a client resets the context's client, so a client passed through the context gets lost; the default client is the one point every run goes through.
- `full` stays available to debug on one's own documents.

#### C-58 — Recorded quality-bench runs mirrored into LangSmith experiments (`quiztonic quality publish`), without regeneration

*Decided 2026-12-07.*

- Bench runs mirrored into LangSmith experiments (`quality publish`), built from the run's JSON, without regeneration ([quality-bench.md](quality-bench.md)).
- C-29 still holds: no command creates an experiment while generating.

**Alternatives set aside:**

- Back to `aevaluate` during `quality run` (C-29 removed it).
- The SDK's `evaluate` with targets that read the report back (adds run and evaluator traces).
- Show nothing in LangSmith.

**Why:**

- LangSmith's comparison view shows per-document gaps between configurations well, which serves the public demo.
- Measurement stays with the bench, which knows the text read, the budget, the cache and the statistics.
- The direct upload costs one long-lived trace per document and nothing else, and does not touch the paid path of `quality run` ([research/langsmith.md](research/langsmith.md), step 4).

### API

#### C-9 — Two endpoints, JSON and multipart

*Decided 2026-11-27.*

Two endpoints: one takes JSON, the other multipart.

**Alternatives set aside:** a single multipart endpoint; base64 inside JSON.

**Why:** a natural contract for each kind of source, with no base64 overhead.

#### C-49 — Review mode on the test page: the owner's judgements, saved locally

*Decided 2026-12-07.*

Review mode on the test page ([api.md](api.md)):

- The owner's judgements on quizzes of their own documents: a verdict per option, pre-filled with the announced answer; perceived difficulty; labels; comments.
- Saved on the owner's machine with a copy of the source.
- The page sends the source back with the review.
- `quiztonic reviews summary`, offline, terminal output only.

**Alternatives set aside:**

- Keep each upload in the server's memory under the request id.
- Note the judgements in the conversation.
- Add them to the bench.
- A CSV file written by the browser.

**Why:**

- The bench is annotated by Claude, without human annotation: a sample of real use calibrates those labels and finds defects the bench does not have.
- Sending the source back does not touch the public route, keeps nothing between two requests and survives a server reload.
- Pre-filling the verdicts limits clicks to disagreements; not pre-filling the perceived difficulty and hiding the level until the answers are shown avoids anchoring the judgement.
- The documents are personal: no Git, no Docker, no logs, no versioned reports.

#### C-62 — The client key is checked before the body; a quiz stops when its client leaves

*Decided 2026-12-08 by the maintainer, after the 2026-12-08 project review ([history](history.md#project-reviews)).*

- A pure ASGI middleware (`ApiKeyGateMiddleware`) answers the 401 problem to a `POST` on a protected route without a valid key, before the body is read. The `require_api_key` dependency stays: it gives the route the key identifier and declares the scheme in OpenAPI.
- The quiz routes run the generation beside a watcher of `receive`. When the server reports `http.disconnect` before the answer, the generation is cancelled and the access log records 499.

**Alternatives set aside:**

- Reading the body by hand inside the routes, after the dependency: it would change the OpenAPI contract (no declared `file` and `options` fields).
- Polling `request.is_disconnected()`: a delay between polls, and one more loop per request.
- Keeping the generation running for a client that left: it pays model calls, up to the 120 s deadline, for nobody.

**Why:** FastAPI parses a JSON or multipart body before resolving any dependency, so an unauthenticated client could make the server receive and parse up to the upload cap (about 21 MiB). Starlette does not cancel a route whose client left. Both cost money or resources for no one, and neither changes the contract a client sees.

#### C-66 — The quiz memory: delivered quizzes in one SQLite file, per client key, never the document

*Decided 2026-12-09 by the maintainer (option "SQLite, standard library" of three proposed).*

- Every delivered quiz is stored, with its attempts, so that its owner can list it, review it, retake it and delete it (F-42, [api.md](api.md#quiz-memory)). The `/demo` page shows them in "My quizzes".
- One SQLite file, through Python's own `sqlite3`: no new dependency. `storage/quizzes.py` (`QuizStore`) opens one connection per operation in a worker thread; the schema version is `PRAGMA user_version`, with hand-written migrations.
- A row holds the API response as JSON (`QuizResult`) plus the columns a list needs; attempts are a second table, scored by the server against the right answers.
- The owner is recorded (the client key's identifier, or `session` for the browser), but QuizTonic has one user per instance: scope `instance` (default since 2026-12-09, the maintainer's call) shares one memory across every key and the browser session. Scope `key` keeps each key to its own quizzes, another key's answering 404 as a missing one, for a server shared by integrators. No user accounts.
- Kept: the response (its quotes included) and a title (file name, address or first line of a pasted text). Never kept: the document, its passages, its embeddings, the uploaded file.
- Retention 90 days and 500 quizzes per scope by default; purged at startup and at every new quiz; `secure_delete` on; file `0600`, folder `0700`. The memory can be turned off.
- The API stores the quiz after generation (`api/routes.py`); `service` and the graph know nothing of it, so measurement commands never write to it. A quiz that cannot be stored is still delivered, with `id: null`.

**Alternatives set aside:**

- SQLAlchemy or SQLModel with Alembic: automatic migrations and an easier move to Postgres, for two or three dependencies and more code than two tables need.
- Postgres (Supabase, Dokploy): a server to run beside the API and for every tester, while the instance is local and single-user (Q-1 set aside).
- Normalized tables for questions and options: nothing queries inside a quiz; the JSON is the response the client already knows, read back whole.
- Keeping the source text, to regenerate or re-read later: personal documents on disk, against D2 and the privacy promise; the quotes are enough to review a quiz.
- Quizzes kept in the browser (`localStorage`): lost with the browser's data, invisible to an API client, and the API is the product.

**Why:**

- The maintainer asked for quizzes saved in a database and available in the interface to review and retake.
- A single file needs no server, works offline for testers and in the Docker volume, and is backed up by a copy. The store is the only module that knows SQL: moving to Postgres later replaces one module.
- Scoring on the server keeps attempts consistent with the stored right answers, whatever the client.

### Measurement

#### C-19 — Compare series of 3 runs (`--repeat 3`) on the cost per delivered question

*Decided 2026-12-01.*

Configurations are compared on series of 3 runs (`--repeat 3`), on the cost per delivered question.

**Alternatives set aside:** a single run per configuration.

**Why:** the measured noise on the first-pass rejection rate is about 10 points from one run to the next.

#### C-21 — Benchmark one factor at a time, under the PRD v1 guardrails; replay the verifier on stored candidates

*Decided 2026-12-02.*

- The benchmark changes one factor at a time.
- The measure is the cost per delivered question, under the PRD v1 guardrails.
- Verifiers are compared by replaying them on the recorded candidate questions.

**Alternatives set aside:** a manual protocol; LangSmith experiments alone.

**Why** (the 2026-12-02 spec, §4):
- The manual protocol cannot be replayed in one command, leaves F-38 open, and compares verifiers on different questions (noise).
- LangSmith alone brings no decision rule, no spending cap, and no result versioned in the repository.

#### C-25 — A frozen benchmark: one folder per major version, files pinned by SHA-256

*Decided 2026-12-03.*

- A frozen benchmark: one folder per major version.
- Files pinned by SHA-256; `SHA256SUMS` and the core pinned in the tests.
- `dev` and `test` splits.
- A GitHub release for the downloads.
- Comparison paired by document.

**Alternatives set aside:**
- The `mini`/`fiction`/`long` suites corrected in place.
- Versioned LangSmith datasets as the source of truth.
- Git LFS.
- Files downloaded from their URL alone.

**Why:**
- The suites were used for tuning and are too small to conclude below 7 points.
- Correcting in place makes old runs incomparable (MMLU, SWE-bench).
- LangSmith keeps neither the source files nor the rule on `test` reads, and does not block a change.
- LFS bills CI bandwidth.
- 38% of the pages from 2013 have disappeared ([research/benchmark-strategy.md](research/benchmark-strategy.md), §2).

#### C-28 — Calibration of the evaluation judge

*Decided 2026-12-04.*

Calibration of the evaluation judge (N-3): `evals/bench/judge_calibration.py`, command `bench judge-calibrate`.

- **Items, per split:** every item of the reference at medium or low confidence; healthy high-confidence items drawn with a seed; and defects planted by `plant_defects` in other healthy items (`wrong_key` and `true_distractor` for the exact key, `wrong_passage` for faithfulness).
- **Judge inputs:** the same as in the evals (cited passages, 3 evidence passages per option).
- **Measures:** sensitivity and specificity with Wilson intervals, at high confidence and on all items.
- **Protocol:** tuning on `dev`, one measurement on `test`.
- **Judge settings:** the judge's exact key follows the definition in [product.md](product.md#101-definitions); default reasoning effort.
- **Published:** only the exact key and faithfulness are published as measurements (`CALIBRATED_JUDGE`, [quality-bench.md](quality-bench.md)).

**Alternatives set aside:**
- The strict rule of C-26 for the exact key (any undeterminable option rejects the question).
- Effort `low`.
- Changing the judge model.
- Measuring on the reference's own defects only.

**Why:**
- Measurement of 2026-12-04 ([../evals/results/bench-v1/JUDGE_CALIBRATION.md](../evals/results/bench-v1/JUDGE_CALIBRATION.md)): with the PRD definition, on `test`, exact key 8/8 defects and 22/22 healthy questions, faithfulness 5/5 and 23/24.
- The strict rule wrongly accused 15 to 20% of healthy questions (specificity 80 to 86%), always on "undeterminable" distractors, the least certain label of the reference; the product no longer rejects these cases since C-26.
- Effort `low` costs 43% less but missed the 3 faithfulness defects of its trial.
- The 204 high-confidence items have no defect: without planted defects, sensitivity could only be measured on the uncertain items.
- Distractors, difficulty and stem self-containment are outside the reference.

#### C-30 — Cheaper measurements: judge on demand, response cache

*Decided 2026-12-04.*

- **Judge on demand** (`--judge`).
- **Response cache** for `eval`, `benchmark` and `bench run` only (`quiztonic.llm.cache.ResponseCache`, plugged in by `open_wiring(settings, cache=...)`).
  - The cache is LangChain's `BaseCache` hook (`cache=` of `ChatOpenRouter`): standard-library SQLite in the main checkout, shared by the worktrees.
  - Cache entry identifier = model, serialized parameters and output schema (LangChain's `llm_string`) + messages, prefixed with the run number and the occurrence rank.
  - A failed call is not recorded.
  - A replay waits for the recorded duration and returns the original message, cost included: the `CostTracker`, the deadline and concurrency behave as live.
- **Embeddings:** `CachedEmbeddings` replays vectors, cost and tokens per request.
- **Reports:** product cost, actual spend, replayed calls.

**Alternatives set aside:**
- No cache.
- An in-house wrapper around the `StructuredModel` port.
- `SQLiteCache` from `langchain_community` (a new dependency, with no per-run space and no duration).
- Replay without waiting and mark latency "not measured".
- Judge by default.

**Why:**
- The judge costs ~$0.024 per question, several times the generation (~$4.4 on `dev`), and serves only changes that touch answer correctness and milestone measurements.
- The LangChain hook already covers parameters and schema in its identifier and goes back through the callbacks, so cost is never a silent zero.
- Without a per-run space, `--repeat N` would return N copies, and generation at temperature 0.7 would lose its variance.
- Replaying the duration keeps latency and deadline stops faithful; a run's wall-clock time is therefore not reduced, only its spend.
- Outside the API by construction: a real quiz is never served from a cache.

#### C-34 — Every bench run pins the text it read; replays and comparisons refuse a different text

*Decided 2026-12-04.*

- Every benchmark run pins the text it read: the SHA-256 of the text extracted from each document, and a fingerprint of the set (`pins.ingestion`).
- `bench compare` refuses (exit code 2) runs whose read text differs, and warns for runs without a fingerprint ([quality-bench.md](quality-bench.md)).

**Alternatives set aside:**
- A note in `REFERENCE.md` only.
- Also refuse runs without a fingerprint.
- Pin the whole ingestion fingerprint (passages, sections, language).
- Compare only the documents whose text has not changed.

**Why:**
- The line-structure changes (C-32, C-33) changed the text of 27 PDFs, with nothing preventing the comparison of runs from before and after.
- Refusing runs without a fingerprint would make every existing reference unusable at once.
- The split into passages is a setting a comparison can study; the extracted text is the benchmark's input.
- A subset of documents would change the sample and the manifest's thresholds, which are calibrated on the whole tier.

#### C-35 — A "single LLM" baseline: one call per whole document, same options and rules

*Decided 2026-12-04.*

- A "single LLM" baseline: one call per whole document, with the same options and the same condensed rules as generation.
- Scored by the product's deterministic checks.
- Results kept apart from the runs (`baselines/`).
- Calibrated judge on a sample ([quality-bench.md](quality-bench.md)).

**Alternatives set aside:**
- Compare with hand-made quizzes.
- A naive user prompt.
- Split the document as the product does.
- Replay the judge metrics on all questions.
- Store baselines in `runs/` and the history.

**Why:**
- The product question is what the pipeline (plan, verification, replacement) adds to a single model that reads the whole document, cost included: a naive prompt would exaggerate the gap, and a split would rebuild the pipeline.
- The same report format reuses, with no new code, the free metrics, `answer-check` and the judge.
- The judge costs $0.024 per question, hence a sample.
- `compare` and the history assume the same system up to configuration.

#### C-59 — The plain-model prompt is assembled from the product's rule fragments

*Decided 2026-12-08. Amends C-35: the plain model gets the product's full rules, not a condensed copy.*

- The generation rules live once, as fragments in `llm/prompts/rules/`, and the verifier criteria shared with the plain model in `llm/prompts/verify/`. A prompt includes a fragment with an `@include rules/<name>` line (`llm/prompts.py`, `expand`). The generation prompts (single and batch) and the verification prompt are assembled from them.
- A prompt's version hashes its assembled text. Moving a rule into a fragment leaves the prompt byte-identical and its version unchanged; `tests/unit/test_prompt_fragments.py` pins the assembled text.
- The plain-model prompt (`evals/bench/baseline_prompt.md`) includes every rule fragment, the fragments the product's default generation settings append (`generation.generator.system_sections`: deciding quotes, C-55, today), and a final self-review on the verifier's criteria. A test fails if a fragment is missing. Its version, recorded in every baseline report, hashes the assembled text.
- The product's own verification, blind check and regeneration stay out of the plain arm: what they add is what the comparison measures.

**Alternatives set aside:**
- Keep a hand-written condensed copy: it had drifted to about 500 words against about 2,300, without deciding quotes or most of the distractor rules, which made the plain arm weaker than it should be.
- Generate the plain prompt by concatenating whole product prompt files: their per-slot framing (passages, slots, previous attempt) does not apply to a whole document.
- Include the rules the product leaves off by default (easy distractors, hard grid): the plain arm gets what the product applies, no more. The hard grid also changes the output schema, so the baseline refuses it.

**Why:**
- A fair baseline is the strongest single call built from the same rule source, with the equivalence checkable by a test; the pipeline's gain over it is then the ablation of plan, verification and regeneration.
- One source also removes the duplication between `generation.md` and `generation_batch.md`.

#### C-37 — Two benches named by what they test: the quality bench and the reading bench

*Decided 2026-12-04.*

- Two measurement benches named by what they test:
  - the **quality bench** (`quiztonic quality`, `make quality-*`): bench-v1 generates quizzes and measures them;
  - the **reading bench** (`make reading-*`, `quiztonic reading check`): how files are read, without a model.
- The `mini`, `fiction` and `long` suites, `quiztonic eval` and `quiztonic benchmark` are retired.
- The old command names stayed for a while as deprecated aliases; they were removed on 2026-12-08 (whole-project review).

**Alternatives set aside:**
- Keep the suites for quick checks.
- Also rename the `bench-v1` folder.

**Why:**
- The suites' documents are in bench-v1's `dev` split (byte-identical copies): `eval` did the work of `quality run --tier smoke` on less well pinned documents.
- Three names ("frozen suites", "benchmark", "test corpus") blurred what each tool measures.
- The `bench-v1` folder keeps its name, referenced by the pins, the history and the run fingerprints.
- Model comparison goes through one bench run per configuration and `quality compare`, which gives the interval and refuses non-comparable runs.

#### C-39 — Request profiles for the quality bench (`--profile easy-single`…)

*Decided 2026-12-04.*

- A run can replace the difficulty and type split of every document (`--profile easy-single`) without touching the frozen folder, and keeps the count, focus, language and seed.
- The profile is pinned in the run; `compare`, the replays and `baseline-compare` refuse to mix two profiles.

**Alternatives set aside:** a new major version `bench-v2` per question mix.

**Why:** a `bench-v2` per mix would have multiplied the frozen folders and broken comparison with the history, for a change of request only.

#### C-45 — Indicators of the "easy" definition: anchoring in every report, cited-sentence answering on demand

*Decided 2026-12-04.*

Indicators of the "easy" definition ([quality-bench.md](quality-bench.md)):

- The anchoring of correct answers in every run's report, by difficulty, free and deterministic.
- Answering with only the cited sentences, as the `cited_sentence` condition of `answer-check`, on demand.

**Alternatives set aside:**
- Make anchoring a product precheck.
- Run the sentence-only condition on every run.
- Compare meaning vectors rather than words.
- Require only complete anchorings.

**Why:**
- Measurement of 2026-12-04 on the recorded questions ([research/quality-phase.md](research/quality-phase.md) §4.8, rule fixed before the computation).
- **Anchoring measures difficulty, not correctness:**
  - in the mixed reference run, it orders the levels (86% of easy, 68% of medium, 36% of hard questions; fully anchored 55%, 15%, 3%);
  - but none of the 6 easy defects of the references is flagged.
- As a precheck, it would refuse 9% of easy questions, all correct according to the reference.
- **The sentence alone checks the citation, not the level:** it solves 107 of the 108 easy questions the model does not guess without the document, but also 99% of medium and 97% of hard ones, and flags only one defect out of 16, for about $0.0001 per question.
- Words rather than vectors: the definition talks about reusing the sentence's words, and the indicator stays free and readable.
- The half threshold is the definition's ("most of the content words"); complete anchoring is given alongside.

#### C-60 — A screening subset of `dev` for cheap stage-1 runs (`--subset screen`)

*Decided 2026-12-08.*

- A `dev` run can read only `screen`, six fixed and stratified `dev` documents (68 questions of 182), defined in code outside the frozen folder (`evals/bench/subsets.py`) and pinned by a test ([quality-bench.md](quality-bench.md#screening-subset-stage-1-before-dev)).
- The subset is pinned in the run; `compare` pairs a screening run with full runs only with `--subset`, which restricts every run to the six documents, so a stored full `dev` run is a free baseline. The replays and `baseline-compare` refuse to mix a screening run with a full run.
- Use: stage 1 of a model swap or a big prompt change, with a decision rule written before the run; the full `dev` run of a promoted idea replays the screened documents from the response cache (C-30).

**Alternatives set aside:**

- A new tier in the manifest: the manifest is frozen, and a tier change is a new major version.
- A pseudo-tier `screen` in the pins: `compare` and the history group by tier, and a subset of `dev` would then look unrelated to `dev`, which the free baseline needs.
- Picking documents at random per run: no fixed baseline, and the noise would mix the draw with the configuration.
- Always measuring on full `dev`: $2 to $5 per idea with the judge or repeats, mostly spent on ideas that turn out worse.

**Why:**

- Measured for free on nine pairs of identical `dev` runs ([SCREEN.md](../evals/results/bench-v1/SCREEN.md)): screening intervals are 1.5 to 1.9 times wider than `dev`'s (±10 points of coverage), enough for the large effects a model swap aims at, not for small ones.
- About $0.16 for the current defaults, and the stage-2 `dev` run pays roughly the other ten documents, since the cache key holds neither the tier nor the other documents: two stages cost about as much as one full `dev` run, and a rejected idea about 40 % of it.
- The English invented-fact fiction rather than the French one: the only guessability test immune to world knowledge, English for a third of the subset, and a document `smoke` does not already have.

#### C-61 — A guess-resistance rule for the generator, off by default

*Decided 2026-12-08.*

- `QUIZTONIC_GENERATION__GUESS_RESISTANCE` appends `llm/prompts/guess_resistance.md` to the generation system prompt: the passages, not knowledge of the subject, must decide the answer; no distractor that general knowledge rules out; the key must not be the only "textbook" option; a final self-check as an expert who has not read the passages ([generation.md](generation.md#guess-resistance)).
- Off by default. Off, the prompt and the configuration hash are byte-identical to before; on, the fragment's version joins the hash.

**Alternatives set aside:**

- Editing rules 2 and 7 in place: it would move every prompt version and the plain-model baseline for an unmeasured idea.
- Turning it on by default: measured with no effect on guessability ([GENERATOR_SCREEN.md](../evals/results/bench-v1/GENERATOR_SCREEN.md)).

**Why:**

- The audit of the generation rules found the form cues (length, stem echo, absolutes, balanced halves) and "plausible to a non-reader" covered, but nothing on the domain-knowledge share of guessable questions (about a third, [research/guessability.md](research/guessability.md) §3.4) or on distractors that general knowledge refutes.
- D15 does not require questions unique to the document, so the rule stays a lever to measure, not a product change.

#### C-63 — The test page: one card at a time, and typefaces served by the API

*Decided 2026-12-09.*

The `/demo` page ([api.md](api.md#web-app)) is the project's showcase as much as a test bench:

- Four screens in one self-contained HTML file: document and options (tabs for a file, a text or a web page), waiting (elapsed time against about two minutes; Cancel closes the connection, which stops the generation, C-62), the quiz one card at a time (once checked, a **See the quotes** button unfolds the cited passage and the explanation; review mode shows them open), then the results (score by level, each answer with its quote, the report in plain words: cost, coverage, models, warnings).
- The look ("Carnet": light, flash cards, hard shadows) uses two typefaces under the SIL Open Font License, Bricolage Grotesque and Literata, kept in `api/static/fonts/` (latin subset, about 140 KB) and served by `GET /demo/fonts/{name}` from an allow-list, cached a week.
- Review mode (C-49) keeps its data, draft and route; its controls appear on each card once checked, and the save button sits on the results page.

**Alternatives set aside:**

- Google Fonts or another CDN: a third party sees each visit, the page stops working offline, and a strict CSP would have to allow that host.
- A front-end framework and a build step: a dependency chain and a build for one page, against D8's "core ready for a UI", not a UI project (revisited by C-67: the page became a React app, built once and shipped prebuilt).
- System fonts only: works, but the page is the portfolio's first impression.
- The whole quiz on one page: long multi-answer questions and their quotes made it a wall of text; one card keeps the focus and the quote next to its answer.

**Why:**

- The API answers once, at the end, so the waiting screen shows time, not invented progress; its steps describe the work.
- Same-origin fonts keep the page self-contained (`tests/api/test_demo.py`) and compatible with a `'self'`-only CSP.

#### C-64 — `start.sh` runs the app as a user gets it; review and reload are options

*Decided 2026-12-09.*

`./start.sh` (and `make demo`) starts QuizTonic the way a user meets it:

- no review mode: the script clears `QUIZTONIC_DEMO__REVIEW_DIR` for its server unless `--review` is given;
- no reload on code changes, unless `--dev`;
- the page opens with its session key and shows no key box; a refused key there means the session stopped, and the page says to run `./start.sh` again;
- the terminal speaks of the app and its activity, not of keys or uvicorn.

**Alternatives set aside:**

- Review mode on by default, `--no-review` to turn it off: every visitor met a tool for the maintainer's judgements.
- A separate script for the maintainer: two scripts to keep in step for one flag.

**Why:**

- The page is the portfolio demo: a first visit should look like a finished product.
- Review mode copies each document to disk (C-49): an explicit choice, not a default.
- Reload restarts the server, and so revokes its key, on every edit of `src/`: useful for development only.

#### C-65 — A landing page as a static site on GitHub Pages

*Decided 2026-12-09.*

The project's landing page is one static HTML file, `site/index.html`, with its typefaces beside it in `site/fonts/`. `.github/workflows/pages.yml` publishes the folder to GitHub Pages when it changes on `main`, the release branch (C-70); the job is skipped while the repository is private.

- It presents the project and leads to the repository: features, the LangGraph workflow, the cost of a quiz, the comparison with a single model call, the architecture, the security.
- It uses the test page's Carnet style (C-63): the same palette and the same font files, kept identical by `tests/unit/test_site.py`.
- Nothing loaded from another site except the visit counter (C-76); the figures are those of the README and its reports.
- Links to it show a large preview image, `site/og.png` (Open Graph and X card tags), rendered from `scripts/og-image.html` by `scripts/render_og_image.sh` with a local headless Chrome.

**Alternatives set aside:**

- Serving it from the API at `/`: every self-hosted copy would show a presentation page instead of the tool.
- A subdomain on the maintainer's own server: a server to run for a static page.

**Why:**

- Free, with no server, versioned and reviewed like the code.
- One file is enough to edit by hand.


#### C-67 — The web app in React, built once and shipped prebuilt

*Decided 2026-12-09 by the maintainer, revisiting D8 and C-63's "no front-end framework".*

The `/demo` page becomes the product's interface, presentable as such, not only a test aid ([api.md](api.md#web-app), [development.md](development.md#web-app)):

- **Stack:** React and TypeScript, built by Vite, in `web/`. Runtime dependencies: `react` and `react-dom` only; no UI kit and no router library (five addresses, a few lines in `web/src/lib/router.ts`). The API types are generated from the OpenAPI snapshot (openapi-typescript), the calls use the browser's `fetch`.
- **Shipped prebuilt:** the build goes into `src/quiztonic/api/static/app/` and is committed. Users still run `./start.sh` with uv only, and the Docker image has no Node; Node is needed only to change the app. CI rebuilds it and fails if the committed build, or the generated client, differs from the source.
- **Screens with addresses:** new quiz `/demo`, quiz `/demo/play`, results `/demo/results`, "My quizzes" `/demo/quizzes` (the library, from the header) and a kept quiz `/demo/quizzes/{id}`; the server sends the same page on each. Back, reload and links work.
- **What "presentable" adds:** an empty "My quizzes" that invites to make a first quiz, loading placeholders, errors that say what to do, a phone layout (full-width card and actions), a keyboard (letters pick, Enter checks and moves on, arrows move between cards), a skip link, visible focus, reduced motion respected. A strict Content-Security-Policy (`'self'` only, no inline script).
- **Kept from C-63 and C-49:** the Carnet style and its two typefaces (shared with `site/`), one card at a time with folded quotes, the waiting screen, the report in plain words, review mode and its draft, and the `#key=` hand-off from `start.sh`.

**Alternatives set aside:**

- Keeping the single hand-written HTML file: 1,500 lines of DOM code that grew with each view; every new screen made it harder to change safely, and nothing typed its contract with the API.
- Building the app at install or at start (`start.sh` runs `npm`): Node for every user and every tester, a network step at start, and a build that can differ from the reviewed one.
- A UI kit (MUI, Chakra, shadcn) or a CSS framework: the Carnet style is already written and shared with the landing page; a kit would bring its own look and weight.
- A router library, a state library or a data-fetching library: five screens and one state object do not need them.
- Next.js or another server framework: a Node server beside FastAPI, while a static build served by the API is enough.

**Why:**

- The maintainer wants the interface to be presentable as a product (2026-12-09), for the portfolio and the testers.
- Components, types generated from the contract and tests in the browser's terms make the interface changeable without fear, while users keep the one-command start.
- A committed, reproducible build keeps the Python package self-contained: what was reviewed is what runs.

**Trade-off accepted:** a second toolchain (Node, npm) for contributors who change the interface, a CI job, and about 85 KB of compressed script for a page that was 0 KB of library before.

#### C-68 — Secrets in `.env`, settings in an optional `quiztonic.toml`, defaults in the code

*Decided 2026-12-09 by the maintainer.*

`src/quiztonic/config.py` is the one place for defaults; users write only what differs ([configuration.md](configuration.md#secrets-and-settings)):

- **`.env` holds the secrets only:** the OpenRouter key, the client key hashes and the LangSmith variables. `.env.example` lists them and nothing else; `start.sh` writes a `.env` with the pasted key only.
- **An optional `quiztonic.toml`** holds the settings someone changes: top-level names, then one table per group (`[models]`, `[generation]`, …). Absent by default, ignored by git and Docker, mounted read-only in Compose when wanted; `QUIZTONIC_CONFIG_FILE` names another path. Read by pydantic-settings' own `TomlConfigSettingsSource` with the standard library's `tomllib`: no new dependency.
- **Order:** code arguments, environment, `.env`, `quiztonic.toml`, defaults. The environment stays first, so `start.sh`'s throwaway key hash and container platforms keep working.
- **Strict file:** an unknown name stops startup, a misspelled table included (the environment ignores an unknown group name, as pydantic-settings does). A credential in the file stops startup too, naming the key, never its value.
- **Tidying an older `.env`:** `quiztonic config check` and `migrate` list its lines that repeat a default or would better live in `quiztonic.toml`, by name only, and on a yes remove or move them after a private backup. `start.sh` runs them and `quiztonic config get` for the quiz memory's settings, so the shell repeats no default. These commands are in the installed package, beside `hash-key`.
- **Docs held to the code:** a test checks that each default shown in the variables table of `configuration.md` is the code's.

**Alternatives set aside:**

- Keeping the full `.env.example`: forty copies of the defaults that `start.sh` wrote into every user's `.env`, where they beat the code. A default changed later (the model of a task, the concurrency raised from 10 to 20) never reached those users, and the file was long enough to put people off.
- Warning, not refusing, for a secret in the settings file: the file is the one people copy, share and paste into an issue, and a warning scrolls by in the logs while the key sits in it.
- YAML or JSON for the settings file: YAML needs a dependency, JSON has no comments; TOML is in the standard library and is already the project's format (`pyproject.toml`).
- The settings file above `.env`: a `.env` line would then lose to the file silently, against the rule that the closer, more private source wins; and the environment must stay above both.
- Rewriting an existing `quiztonic.toml` when migrating: the standard library cannot write TOML and a rewrite would drop the user's comments; `migrate` lists what to copy instead.
- The defaults repeated in `start.sh` to detect redundant lines: a second copy that drifts; Python reads them from `config.py`.

#### C-69 — A password and a signed cookie for the web app on a server

*Decided 2026-12-09 by the maintainer.*

A server of one's own opens the web app with a password, not a client key to paste in each browser ([api.md](api.md#browser-sessions)):

- **One instance password**, `QUIZTONIC_APP_PASSWORD`, at least 15 characters, a secret like the others (refused by `quiztonic.toml`). Unset, nothing changes: the web app asks for a key, and `./start.sh` hands it one.
- **A stateless session:** the cookie holds its end date and an HMAC of it. The HMAC key comes from the password through scrypt, once at startup, so a stolen cookie gives no fast way to guess the password; a new password ends every session. No session table, nothing to migrate or purge.
- **Thirty days, never extended.** `HttpOnly`, `SameSite=Strict`, `Secure` over HTTPS (behind a proxy too). The memory owner of a session is `session`.
- **Same origin for changes:** `SameSite` stops other sites but not a sibling subdomain, so any change made with the cookie must carry this server's own `Origin`, else 403 `cross_origin`.
- **Sign-in limited** to 5 attempts a minute per address and 20 in all, in memory.
- **Keys stay** for integrators: both are accepted on every protected route.

**Alternatives set aside:**

- A key remembered in the browser (`localStorage`): the page's script can read it, so any flaw in the page leaks a key that never expires; and it has to be generated with a command and pasted into each browser.
- A session table: revoking one session alone is not worth a table for a single user; changing the password revokes them all.
- A CSRF token: the strict origin check covers the same requests for a same-origin app, with nothing to thread through the page.
- User accounts: QuizTonic serves one person or one integrator per instance; accounts would bring sign-up, password reset and e-mail for no user who needs them.

**Why:**

- Baptiste found the `.env` too long and complex for users (2026-12-09), and a user should need one line, the key.
- One source of defaults means a default changed in the code reaches every user who did not choose otherwise.

**Trade-off accepted:** a second place for configuration besides the environment, and a `.env` written by an older version still overrides new defaults until its owner accepts `start.sh`'s offer to tidy it.

#### C-70 — Two long-lived branches: `development` for work, `main` for releases

*Decided 2026-12-09 by the maintainer.*

Pull requests target `development`, the integration branch. `main` is the default branch, the one visitors see and the landing page is published from; it changes only through a `development` → `main` pull request with green CI, merged as a merge commit, so both branches keep one history and no force push is ever needed.

- CI runs on pull requests and on pushes to both branches; Dependabot opens its pull requests against `development`.
- The landing page (C-65) goes live from `main` only: a change to `site/` reaches the site once `development` is merged into `main`.

**Alternatives set aside:**

- Work straight on `main`: every merged pull request would reach visitors and the site at once, before a set of changes is checked together.
- An integration branch as the default, with `main` left behind: visitors saw an outdated README and docs, and GitHub lists only the default branch's workflows in the Actions tab.
- Squash or rebase merges from `development` to `main`: they rewrite the commits, so the two branches drift apart and the next merge conflicts.

**Trade-off accepted:** one more merge step before a change is public.

**Until the public launch** (the maintainer's call, 2026-12-09): the repository is public but not yet announced, so pull requests target `main` directly and `development` is not kept. At the launch, `development` is created again from `main`, and Dependabot and the rules above apply.

#### C-71 — The web app is "the app", at `/app`; "demo" is kept for the public instance

*Decided 2026-12-09 by the maintainer.*

The interface served next to the API is the product's app, not a demo ([api.md](api.md#web-app)). "Demo" will mean a separate public instance built from `main`, read-only, whose visitors retake quizzes already in its memory without generating any.

- **Address:** `/app`, its screens at `/app/play`, `/app/results`, `/app/quizzes` and `/app/quizzes/{id}`, its files at `/app/assets/` and `/app/fonts/`, the review route at `POST /app/reviews`. `GET /` still redirects to `/app`.
- **The former `/demo` addresses answer 404,** with no redirect: the app had no users outside the maintainer's circle, `./start.sh` opens the new address, and a redirect would keep the old word alive in the route table.
- **Settings:** the group `QUIZTONIC_APP__*` holds `ENABLED` and `REVIEW_DIR` (`[app]` in `quiztonic.toml`); `QUIZTONIC_APP_PASSWORD` stays top-level, as a secret. The former names (`QUIZTONIC_DEMO_ENABLED`, `QUIZTONIC_DEMO__REVIEW_DIR`, and `demo_enabled` or `[demo]` in the settings file) stop startup with their new name, never their value; `quiztonic config migrate` renames them in `.env`.
- **Commands:** `make start` runs `./start.sh` (it was `make demo`). The quality bench and `quiztonic reviews` keep their names.

**Alternatives set aside:**

- The app at `/` itself: its screens (`/play`, `/quizzes`) would share the root with the API's own pages (`/docs`, `/redoc`, `/openapi.json`) and sit next to `/v1/quizzes` with another meaning; a prefix keeps the app's addresses apart, lets a proxy route it on its own, and leaves `/` free for a landing page later.
- Accepting the old setting names with a warning: an environment variable the code no longer reads would be ignored without a word (pydantic-settings drops unknown top-level names), and a warning scrolls by in the logs; a clear refusal, plus `migrate` to fix `.env`, costs one command once.
- Redirecting `/demo` to `/app`: see above; bookmarks are few and the start command opens the right address.

**Why:** the maintainer wants the interface to be presented as the product (2026-12-09), and the word "demo" kept for the public, read-only instance, so the two are never confused.

**Trade-off accepted:** an old bookmark to `/demo` breaks, and an older `.env` that set a demo setting must be migrated before the server starts.

#### C-72 — A public demo instance: the same image, read-only, open to anyone, real quizzes reset every night

*Decided 2026-12-09 with the maintainer.*

`QUIZTONIC_DEMO=true` turns an instance of the same image into the public showcase announced by C-71: visitors browse and retake quizzes already in its memory, and nothing they do costs money ([deployment.md](deployment.md#a-demo-instance), [api.md](api.md#a-demo-instance)).

- **One strict flag:** only `true` or `false`, so a typo neither opens nor closes a public instance by surprise.
- **Fail closed on secrets:** a demo refuses to start with `OPENROUTER_API_KEY`, client key hashes, the instance password or a LangSmith key. It needs none (it calls no model), and anything set on an instance open to anyone would be exposed. The OpenRouter key stays required everywhere else.
- **One gate:** every request passes as the key id `demo`; the gate answers 403 `demo_read_only` to every POST (attempts included since C-75), before the body is read, and the generation, deletion and attempt routes refuse again on their own. The web app explains the refusal in a dialog, but the API is what refuses.
- **Real quizzes, committed as data:** ten quizzes made once by QuizTonic from Wikipedia articles (five French, five English, every level), by `scripts/make_demo_quizzes.py`, which focuses each quiz on the article's own sections (not its references, bibliography or "popular culture" lists) and checks each quote against the text it read; then curated by hand, since a showcase's first cards must show the product at its best: questions answerable from the options alone, resting on a doubtful fact or repeating another are removed and the best come first, each file recording what changed and the original count (`curation`) while its report counts the kept questions; stored as `QuizResult` JSON in `src/quiztonic/api/demo_quizzes/` under CC BY-SA 4.0, like their sources. Not the bench-v1 documents: those are measurement data, and a showcase should be general-interest.
- **The memory is guarded and reset:** the demo writes its mark in the SQLite header (`application_id`) before any quiz, and refuses a file that holds quizzes without it. At startup and every night at 03:00 UTC, a task inside the API empties the memory and writes the quizzes again through `QuizStore.save`, dated from the reset.
- **Attempts:** replaced by C-75: each visitor's rounds stay in their browser.
- **Deployment:** a second Dokploy application from `main`, with its own volume and domain (`demo.quiztonic.bvelabs.dev`) and no secret, so the demo always shows the current code.

**Alternatives set aside:**

- A fork, branch or separate build for the demo: it would drift from the product it shows.
- A SQL dump of a real memory: it bypasses the app's own write paths and its schema migrations, and would carry dates and owners from another instance.
- Generation on a capped key: every visitor would spend the maintainer's money, and the instance would need the rate limits and egress firewall a shared instance needs ([operations.md](operations.md#deploying-a-shared-instance-not-decided-yet)).
- Refusals made in the web app only: a script calls the API directly.
- Attempts kept in the browser only: set aside at first, adopted by C-75.

**Limits accepted:**

- Reads have no rate limit of their own: the reverse proxy is the protection against floods.
- The nightly reset runs in the API process, so the demo runs a single process, as the image does by default.
- The quizzes show the articles as they were on the day they were generated.

#### C-74 — Per-visitor preferences stay in the browser; the web app gets a dark theme

*Decided 2026-12-10 with the maintainer.*

The web app's Settings page (`/app/settings`) holds choices that belong to one person in one browser, the colour theme (light, dark, or the device's own, the default) and the choices a new quiz opens with ([api.md](api.md#web-app)).

- **Kept in `localStorage` only:** never sent to the server, so the API, the quiz memory (one per instance, C-66) and the public demo (C-72) stay unaware of them, and a shared instance needs no account to remember them. A browser that refuses storage still applies the choice until the page closes, and says so.
- **The device's theme needs no script:** the stylesheet follows `prefers-color-scheme` unless `data-theme` on `<html>` says otherwise; `lib/theme.ts` sets that attribute from the stored choice before the first render (no inline script, for the CSP).
- **The dark palette keeps Carnet:** the ink turns light for text and outlines, the hard offset shadows stay dark, and the yellow marker keeps dark ink on it; colours that sit on a filled surface are tokens (`--on-ink`, `--on-cta`, `--on-marker`, `--shadow`).

**Alternatives set aside:**

- Preferences stored on the server per key: a single shared memory has no notion of person, and the demo would share them between visitors.
- A theme switch with no stored choice: it would reset at every visit.

#### C-75 — The demo records no round: each visitor's scores stay in their browser

*Decided 2026-12-11, to make the public demo clearer for first-time visitors.*

On a demo instance (C-72) the API refuses `POST /v1/quizzes/{id}/attempts` with 403 `demo_read_only`, like every other POST, and the web app keeps each visitor's rounds in `localStorage` (`web/src/lib/demoRounds.ts`): count, last and best score, and the last answers for Review. "My quizzes" shows facts about the quizzes (how many, how many questions, the model cost per quiz) and the visitor's own rounds, never another visitor's ([api.md](api.md#a-demo-instance)).

**Why:** shared scores worked against the showcase. A visitor who answered one question and opened the results recorded 1 out of 10, and every later visitor saw "10 % best score, on average" until the nightly reset; before any round, "0 rounds played" suggested nobody came. Anyone with a script could also write what all visitors see.

- **The demo writes nothing for its visitors:** the memory changes only at the reset, so the attempt cap C-72 needed is gone from `QuizStore`.
- **Rounds follow the quiz ids,** which change at every reset: rounds of quizzes no longer listed are dropped, as the banner says ("the quizzes reset every night").

**Alternatives set aside:**

- Count only full rounds on the server: still one visitor's score shown to all, and still writable by a script.
- Remove the numbers from the demo: "My quizzes" would lose the facts that sell the product (questions checked, cost per quiz).

**Limits accepted:** a visitor's rounds do not follow them to another browser, and a private window keeps them until it closes (the results say so when the browser refuses storage).

#### C-76 — The landing page counts its visits with GoatCounter

*Decided 2026-12-18.*

`site/index.html` loads the GoatCounter script (`https://gc.zgo.at/count.js`), which counts page views on the maintainer's `bvelabs` account. It is the only script of the page and the only file it loads from another site (C-65); `tests/unit/test_site.py` checks that exact pair of tags.

- **No cookie and no personal data:** GoatCounter keeps the page, the referring site, the browser size, the country and a visitor hash it forgets after a few hours; the page needs no consent banner.
- **Pages are recorded with the host** (`quiztonic.bvelabs.dev/`), so other sites counted on the same account keep their own rows.
- **The maintainer's own visits are left out** by opening the page once with `#toggle-goatcounter` in each browser.
- **The web app counts nothing:** `/app` keeps its `'self'`-only Content-Security-Policy, and a self-hosted copy never reports to anyone.

**Alternatives set aside:**

- Cloudflare Web Analytics: free and cookie-free too, but it cannot leave out the maintainer's own visits.
- Umami on the maintainer's server: one more service to run and update for a static page.
- Plausible: the same features, paid.
