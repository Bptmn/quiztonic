# Product

This page says **what** QuizTonic does and **why**: summary, problem, goals, non-goals, users, user stories, functional requirements (`F-n`), non-functional requirements (`N-n`), constraints, success metrics, open questions (`Q-n`), phases, glossary and sources. The short version is in [the guide](README.md#what-it-does); the **how** (architecture and code) is on the other reference pages listed in [index.md](index.md). The product decisions (`Dn`) are in [decisions.md](decisions.md), and the changelog of this page (former PRD versions) in [history.md](history.md). Identifiers (`F-n`, `N-n`, `Dn`, `Q-n`, `US-n`, `O-n`) are stable: a removed identifier is never reused. Items marked *(default choice)* are proposals that development may adjust without an explicit decision.

Version labels such as "(PRD 0.9)" or "(DESIGN 0.35)" name the version of the former PRD or DESIGN document that introduced a fact; [history.md](history.md) keeps them.

---

## 1. Summary

QuizTonic is a REST API that turns content (text, PDF, then scanned PDFs, images and web pages) into **verified multiple-choice questions, with a single or multiple correct answers**, and later into flashcards. Each question cites its source passage or passages, and has gone through an automatic verification loop (faithfulness, exact answer key, plausible distractors, difficulty) before delivery.

QuizTonic is first of all **a public reference project**. It must show, with numbers, what a production RAG system is: measured quality, reliability, controlled cost, observability. It is built as a real product for a real persona, EdTech/LMS developers, but it does not aim at revenue in v1.

**Approach: MVP first, then improvement by iterations.** The MVP delivers the core end to end (covering generation, citations, verification, cost, traces). The following iterations measure quality, choose the models by benchmark, widen the input formats and harden the service before publication.

---

## 2. Problem

### 2.1 For EdTech/LMS integrators

Producing good quizzes from course material costs a lot of human time. Existing LLM generators have three recurring problems:

1. **Hallucinations and ambiguity.** Questions not grounded in the document, ill-defined correct answers, absurd or trivially false distractors. For teaching, a single wrong question is enough to ruin trust.
2. **Biased coverage.** A classic RAG approach (similarity search, top-k) concentrates the questions on a few passages close to a query and leaves whole parts of the document out. A quiz must instead cover the content.
3. **Opacity.** No cited source, no cost figure, no quality signal. The integrator can neither check nor justify what they publish.

### 2.2 As a public reference project

RAG demos are many, and few public projects show **measured, replayable quality**, a **tracked cost per unit of work**, a **model choice based on benchmarks** and **reasoned decisions**. QuizTonic must fill that gap and serve as concrete evidence of what a production RAG system looks like.

---

## 3. Goals

| # | Goal | Measure |
|---|---|---|
| O1 | Deliver **reliable** questions: grounded in the source, exact answer key, plausible distractors | Faithfulness and exact-key rates ≥ 95% (§10) |
| O2 | **Cover** the whole document (or the targeted zone), not just a few passages | Coverage@N ≥ 80%, with a measured gain over a naive top-k baseline |
| O3 | Make each question **traceable** to its source | 100% of delivered questions have at least one located, valid citation |
| O4 | **Control the cost** and make it visible | Real cost per quiz returned in every response; default configuration at the best price/quality ratio measured by the benchmark (§10.3, F-38) |
| O5 | **Choose models on measurements**, not by default | Published benchmark: cost/quality frontier per task, justified default configuration |
| O6 | Make every generation **observable** | 100% of generations traced, trace found from the returned identifier |
| O7 | Make quality **replayable** | Full evaluation rerun in one command; versioned results |
| O8 | Be **credible as a production project** | Green CI, Docker, no committed secret, README centred on decisions and metrics |

---

## 4. Non-goals and anti-goals

### 4.1 Non-goals of v1

- **Monetisation:** no billing, self-service sign-up or terms of service.
- **Content persistence:** QuizTonic stores no document, passage or embedding between two requests, and no persistent vector store (decision D2, [decisions.md](decisions.md)). The only thing it keeps is each delivered quiz, for its owner to find again (F-42, C-66).
- **Asynchronous execution:** no jobs, webhooks or polling. The API is synchronous (Q-14 for after v1).
- **Streaming** of results (SSE) on the API side.
- **User interface:** no UI in v1. The core must however be easy to plug into a future UI (requirement F-12).
- **Question types** other than single- or multiple-answer multiple choice: no true/false, short answer or matching.
- **Fine extraction of complex tables, formulas and diagrams:** their text is extracted as well as possible, with no guarantee of structure. Scanned PDFs and images of text, on the other hand, **are** in v1 (F-35, F-36).
- **Languages** other than French and English (not guaranteed, not evaluated).
- **YouTube video by URL, audio, video and spreadsheets** (XLSX, CSV): access to YouTube goes through an unofficial API, blocked from cloud IPs and against its terms of use; audio and video do not fit the synchronous mode; a spreadsheet lends itself poorly to a quiz. A subtitle file covers the video need (F-41, P2).
- **MCP server:** planned after v1.
- **Advanced multi-tenancy:** no accounts, organisations, or dollar budget per client key.
- **Direct calls to model providers' APIs:** everything goes through OpenRouter (decision D12, [decisions.md](decisions.md)).

### 4.2 Anti-goals (failure even if "it works")

- Delivering an **unverified** question, or one whose citation does not support the answer.
- Publishing **non-reproducible** metrics, or metrics measured by the same model as the one that verifies (circular evaluation).
- Choosing models **without measuring** their quality/cost ratio.
- A project that reads like a **list of technologies** instead of a series of reasoned decisions.
- A public instance whose **bill can drift** without a cap.
- A "demo" effect: happy path only, with no error handling, no limits, no tests.

---

## 5. Users

| Persona | Role | What matters to them |
|---|---|---|
| **Integrator** (primary) | Developer of a training platform, an LMS or a learning app, who calls the API from their backend | Stable, documented API contract, explicit errors, reliable quality, predictable latency, known cost, cited sources to display |
| **Operator** | Whoever deploys an instance, chooses models by benchmark and runs evaluations | Browsable traces, cost per quiz, replayable evaluation and benchmark, configuration without redeploying code |
| **Technical evaluator** | Someone who reads the repository and runs it locally to judge it | Clear README (decisions, trade-offs, metrics), local start in a few commands, verifiable evidence |
| **AI agent** (after v1) | Agent that uses QuizTonic as a tool through MCP | Well-described tools, structured outputs |

---

## 6. User stories

Priorities: **P0** = MVP; **P1** = v1, delivered by the iterations after the MVP; **P2** = after v1.

### Integrator

- **US-1 (P0).** As an integrator, I send a PDF or a text and receive, in the same HTTP response, N verified questions with their citations, to import them into my LMS.
- **US-2 (P0).** As an integrator, I set the number of questions, the difficulty mix and the share of multiple-answer questions, to fit the quiz to my audience.
- **US-3 (P0).** As an integrator, I restrict generation to a page range or to sections, to produce one quiz per chapter.
- **US-4 (P0).** As an integrator, I receive for each question the precise location of the source (page, position in the text, excerpt), to display and highlight the passage in my interface.
- **US-5 (P0).** As an integrator, I receive a generation report (questions requested, delivered, replaced and why, cost, latency), to know what I publish and what it costs.
- **US-6 (P0).** As an integrator, I receive stable, explicit errors (document too long, PDF without text, quota exceeded…), to handle them in my code and show them to my users.
- **US-7 (P0).** As an integrator, I send a document in French or English and receive a quiz in the same language, or in the language I impose.
- **US-8 (P1).** As an integrator, I give the URL of a web page instead of a file.
- **US-9 (P1).** As an integrator, I generate a set of verified, sourced flashcards from the same content.
- **US-18 (P1).** As an integrator, I send a scanned PDF or an image of text (photo of course notes, screenshot) and get a quiz as for a native PDF.

### Operator

- **US-10 (P0).** As an operator, I find the full trace of a generation (each step, each model call, costs, rejections) from the identifier returned to the integrator.
- **US-11 (P0).** As an operator, I change the model assigned to a task by configuration (OpenRouter model identifier), without changing code.
- **US-12 (P1).** As an operator, I rerun the full evaluation in one command and compare the result with the previous one.
- **US-13 (P0).** As an operator, I deploy with Docker without any secret in the repository, and I set keys, quotas and models through environment variables.
- **US-14 (P1).** As an operator, I stay served when a model or a provider goes down, thanks to automatic failover to a fallback model.
- **US-19 (P1).** As an operator, I run a benchmark of several candidate models per task and get their cost/quality frontier, to choose the default configuration on measurements.

### Technical evaluator

- **US-15 (P1).** As an evaluator, I understand in 5 minutes of reading the README the key decisions, their trade-offs and the metrics obtained.
- **US-16 (P0).** As an evaluator, I run QuizTonic locally in at most 3 commands, with my own OpenRouter key.

### AI agent (after v1)

- **US-17 (P2).** As an AI agent, I call QuizTonic as an MCP tool to generate a quiz from a content.

---

## 7. Functional requirements

**P0** = MVP; **P1** = v1; **P2** = after v1.

### 7.1 Ingestion

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-1 | P0 | **Accept plain text and Markdown** in the request body. | Markdown headings are recognised as sections. An empty text returns a 422. |
| F-2 | P0 | **Accept a PDF** (file upload) that has a text layer. | Extraction keeps the page number of each passage. An encrypted or corrupted PDF returns an explicit 422. **In the MVP**, a short page on which nothing is drawn (slide or section title) is kept. A blank page, or one whose content is outside the text layer (text drawn as vector shapes, image, figure), is skipped: the report gives its number (`skipped_pages`) with a warning. When these pages leave no text, or too little, the response is a dedicated 422 (`pdf_no_text_layer`) that names the pages, their likely cause and what to send instead. A damaged text layer (glyphs without a Unicode value, lost accents) is flagged with a warning and the page numbers (`damaged_pages`). Since F-35 (PRD 0.20), these pages go through OCR: the 422 only comes if OCR is disabled, finds nothing to read or fails, and its message says so. |
| F-3 | P0 | **Split the document into located passages.** | Each passage carries an identifier, its location (page of a PDF or of an image, slide number of a presentation; from F-41, timestamp of a subtitle and chapter of a book in the citations), the start and end positions in the extracted text, the parent section when there is one, and the origin of the text (`text_layer` or `ocr`). Every returned citation resolves to an existing passage. |
| F-4 | P0 | **Cap the input size** so that the synchronous mode holds. | Beyond 100 pages, about 250,000 characters *(default choice)* or 20 MB *(default choice)*, a 413 response with the limit in the message. The limits are configurable. A dedicated limit on the number of pages to OCR applies (F-35): 30 *(default choice)*, beyond which a 413 is returned before any model call. |
| F-5 | P0 | **Detect the language** of the document (FR or EN). | The quiz is produced in the detected language, unless the `language` parameter is given. A language other than FR/EN is accepted, with a warning in the report (not guaranteed). |
| F-6 | P1 | **Accept a web URL** and extract its main content. | SSRF protection: private, local and metadata IPs refused, including after a redirect. Size, duration and number of redirects limited. Non-HTML content types refused. The extracted content excludes navigation and footer. The source URL is kept in the citations. The same extractor converts HTML pasted into the text field (text that starts with `<!DOCTYPE` or `<html`, or is too rich in tags), with the warning `html_converted`. Caps *(default choice)*: 5 MB read, 10 s in total, 3 redirects, ports 80 and 443, never a fall back from `https` to `http`. An address that leads to a PDF gets a 415 inviting to upload it. A page built by JavaScript in the browser is not read in v1: a 422 whose message says what to send instead. Before the public opening, an egress firewall is added to the code's checks (Phase 4). **Delivered** 2026-12-04 (DESIGN 0.35). |
| F-35 | P1 | **OCR of PDF pages without a usable text layer** (scanned, mixed or badly exported PDFs). Pages without usable text are detected, rendered as images and transcribed by a **vision model through OpenRouter** (decision D13). Pages that have a good text layer do not go through OCR. | See the list below the table. |
| F-36 | P1 | **Accept images of text** (PNG, JPEG, WebP): photo of course notes, screenshot, single scanned page. | Same OCR chain as F-35, one image counting as one page, counted in the cap of pages to OCR. Format read from the content, never from the name. Caps *(default choice)*: 20 MB like a PDF, 50 million pixels (413). A phone photo saved sideways is turned upright (EXIF orientation). Image without readable text, or OCR disabled: dedicated 422 (`no_text_detected`); damaged or truncated image: 422 `document_unreadable`. A HEIC or AVIF photo (iPhone) gets a 415 asking to send it as JPEG; a GIF, TIFF or BMP image, a 415 asking for a PNG or a JPEG. **Delivered** 2026-12-04 (DESIGN 0.34). |
| F-39 | P1 | **Accept a Word document or a presentation** (DOCX, PPTX) as an upload. | Sections taken from headings (style name or outline level, whatever the language of Word). Slide number as the location of passages and citations. A slide counts as a page: at most 100 slides (413 `too_many_pages`). A slide without text that shows images is read by the OCR of F-35 and counts in the cap of pages to OCR; a slide with nothing readable is skipped and reported; no readable slide: 422 `no_text_detected`. Tables rendered as Markdown; text boxes, footnotes and speaker notes included; hidden text, deleted revisions and table of contents left out. Macro files (`.docm`, `.pptm`), templates and slide shows (`.dotx`, `.potx`, `.ppsx`) refused with a 415 naming the format to use. Archive and XML checks of N-14; a damaged file, or one refused for security, gets a 422 `document_unreadable`. |
| F-40 | P1 | **Accept a Markdown or text file** (`.md`, `.txt`) as an upload. | Format detected from the content. Known signatures go first (RTF, XML and SVG, HTML, WebVTT, SRT): a 415 listing the accepted formats, or the format's adapter when there is one. Only then, fall back to text (UTF-8, or UTF-16 with a BOM, with no null byte), for the extensions `.txt`, `.md` and `.markdown` only; the extension tells Markdown from plain text. Same processing as F-1. An empty text file gets the 422 `document_too_short` of a text that is too short. Any other format gets a 415 listing the accepted formats. **Delivered** 2026-12-04 (DESIGN 0.31). |
| F-41 | P2 | **Accept subtitles, books and OpenDocument documents** (SRT, VTT, EPUB, ODT, ODP). | See the list below the table. **Delivered** 2026-12-04 (DESIGN 0.39). |

**F-35 acceptance criteria:**

- Page-by-page detection of four cases: no text layer, text drawn as vector shapes, damaged text layer (control, replacement or private-use characters), invisible OCR layer of poor quality (thresholds *(default choice)*, [ingestion.md](ingestion.md)).
- OCR'd pages processed in parallel, with their own time budget inside the F-16 deadline.
- A page whose OCR fails or exceeds that budget is reported without failing the request, as long as OCR has not lost more than half of the pages that carry text *(default choice)*. Beyond that, the request fails (422) naming the pages, rather than delivering a quiz on a small part of the document.
- A transcription that is cut, empty while the page carried text, or that loops, is rejected and retried once.
- Passages from OCR are marked `ocr` in the citations.
- OCR cost counted in the quiz cost and detailed in the report.
- Cap on OCR'd pages per request *(default choice: 30)*, beyond which a 413.
- Character error rate (CER) measured on a set of annotated pages (§10), sideways pages included.
- Measured on 2026-12-04 with the default model (`evals/results/OCR.md`): 0.6% character errors on the running text of the annotated printed pages; about $0.0014 per page on book and course pages ($0.0005 estimated earlier on sparse synthetic pages); 2 to 3 s per page and about 12 s for 30 pages.

**F-41 acceptance criteria:**

- Timestamp as the location for subtitles (`timestamp` field of the citations: start of the cue that carries the citation); chapter for an EPUB (`chapter` field: the nearest heading above the citation).
- Subtitles recognised by their content, whatever the file name, in UTF-8 or UTF-16 with a BOM: numbers, timings, style tags and `NOTE`, `STYLE` and `REGION` blocks removed; repetitions of rolling subtitles written once; cues grouped into paragraphs; speaker name written at the head of the paragraph.
- EPUB read in the book's reading order, chapters as sections; table of contents, ancillary documents and external resources left out; a DRM-protected book refused with a 422 `document_unreadable` and a clear message.
- ODT read like a DOCX (headings, lists, tables, notes); ODP read like a PPTX, one slide per page, at most 100. A slide that only shows an image is skipped and reported, without OCR *(default choice: export it as PDF to have it read)*.
- Macro files, password-protected files (422), templates (`.ott`, `.otp`), master documents and OpenDocument spreadsheets refused with the format to use.
- Same archive checks as F-39, plus: no XML entity declaration accepted in the archive, reading order capped at the number of entries, text of a file bounded while reading.

### 7.2 Question generation

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-7 | P0 | **Generate N questions** (1 ≤ N ≤ 20), each with a type (`single` or `multiple`), a stem, 4 options *(default choice)*, the list of the indices of the correct answers, an explanation and a difficulty level. | The response follows the published schema (validated by the contract tests). The schema is identical for both types: the key is always a list (`correct_indices`), of length 1 for `single`. N out of bounds returns a 422. The position of the correct answer does not depend on the model: options are shuffled reproducibly from the seed (PRD 0.9), and evaluations measure the share of correct answers in first position and as the longest option. |
| F-37 | P0 | **Multiple-answer questions.** The integrator sets the share of `multiple` questions (number or proportion, default: 0 *(default choice)*). | A `multiple` question has at least 2 correct answers and at least 1 wrong one *(default choice)*; otherwise it would be a disguised single-answer question or a question without a distractor. A normalised note, added automatically to the stem in the quiz language, says that several answers are expected, without giving their number *(default choice)*. The requested mix is respected, to within one question, except for a reported partial delivery. *Clarification (PRD 0.4):* an easy `multiple` question stays easy recall even if it asks for one explicit fact per correct answer (at least two facts in total). |
| F-8 | P0 | **Generate according to a coverage plan** of the whole document or targeted zone, not by similarity search. | Coverage@N (§10) is measured from the MVP. Target ≥ 80% on the full evaluation set, clearly above the naive top-k baseline (measured in iteration 1). Two questions of the same quiz are not about the same fact (deduplication checked). |
| F-9 | P0 | **Cite the sources:** each question references the passage or passages it rests on, with a verbatim excerpt. | 100% of delivered questions have at least one citation. Each cited excerpt appears as is in the extracted text (automatic check, not by an LLM). For a `multiple` question, each correct answer is covered by at least one citation. |
| F-10 | P0 | **Respect the requested difficulty mix** (`easy`, `medium`, `hard`), as numbers or proportions. | See the list below the table. |
| F-11 | P0 | **Target a zone** (`focus` parameter): page range for a PDF, section headings for text or Markdown. | All citations fall in the targeted zone. An empty or nonexistent zone returns a 422. Coverage is measured on the targeted zone. Targeting by sections in a PDF follows Q-8. |

**F-10 acceptance criteria:**

- The delivered quiz respects the mix, to within one question per level, except for a reported partial delivery, or a targeted zone without two distinct passages: hard questions there become medium, with the warning `hard_as_medium` (PRD 0.28).
- Definitions *(default choice, PRD 0.28)*, by what the learner must do (revised Bloom taxonomy, Webb levels 1 to 3):
  - **easy** = recognising a fact stated in one sentence of a passage (at most two consecutive sentences); the correct answer may reuse its words;
  - **medium** = understanding or applying a passage: the fact said in other words, a relation (cause, consequence, purpose, comparison, order), a new example or the application of a rule, or the link between several sentences of the passage;
  - **hard** = combining at least two facts from two distinct passages, each necessary: a chain of facts, a conclusion no sentence states, or a fine distinction between close notions.
- Difficulty never comes from a trick wording, an ambiguous key or an obscure detail.
- Detail and verifiable markers: [generation.md](generation.md), [research/difficulty-levels.md](research/difficulty-levels.md).

### 7.3 Verification loop

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-13 | P0 | **Verify each candidate question** against its source before delivering it, on the criteria (a) to (f) listed below the table. | Each verdict is structured (criterion, pass or fail, justification; for (b) the verdict option by option, and the blind check's verdict when it takes place) and visible in the trace. No delivered question has a failed criterion. |
| F-14 | P0 | **Regenerate a question that fails**, passing on the reason for the failure, within a number of attempts per question (default: 2 *(default choice)*). | A regenerated question is verified again per F-13. The number of regenerations appears in the report and in the trace. |
| F-15 | P0 | **Replace a question** that still fails after its attempts with a new question, drawn on the least covered zone of the document. | The replacement respects the targeted difficulty and type. Coverage does not degrade because of the replacement (measured in evaluation). |
| F-16 | P0 | **Bound the total effort:** global attempt budget per quiz (default: 2 × N *(default choice)*) and server deadline (default: 120 s, configurable). | Budget or deadline reached: a 200 response with the questions already validated, `delivered < requested` and the reason in the report (`partial_reason`: `budget_exhausted`, `deadline_exceeded` or `credit_limit_reached`). Zero validated questions: explicit error (Q-5). The credit limit cannot be retried: as soon as it is reached, generation stops for the whole request. Never a silent timeout. |
| F-17 | P0 | **Generation report** attached to every response. | It contains: questions requested and delivered (by type and by difficulty); number of rejections per criterion; rejections at the first verification (`first_pass_rejections`); regenerations; replacements; coverage of the zone; total cost and cost per task, in dollars and in tokens; latency; models used per task (generation, verification, embeddings: `models.embeddings`); OCR'd pages and pages whose OCR failed, with their numbers (from F-35); trace identifier; warnings (language, skipped pages, damaged text layer, partial delivery); numbers of the skipped PDF pages and of the pages with a damaged text layer. |

**F-13 verification criteria:**

- **(a) Faithfulness:** each correct answer is supported by the cited passages.
- **(b) Exact key:** the truth of **each option** is checked against the **whole** document, not only against the cited passage. For `single`, exactly one option is true; for `multiple`, the set of true options is exactly the declared set. An option the verifier cannot decide does not reject the question on its own: a second model, from a family other than the generator's and the verifier's, and which does not know the key, then judges whether an option outside the key is defensible; the question is rejected if it finds one, or if it does not answer (PRD 0.17).
- **(c) Plausible distractors:** same nature as the correct answers, neither absurd nor trivially false.
- **(d) Difficulty** matching the targeted level.
- **(e) Self-containment:** the stem is understandable without the document *(default choice)*.
- **(f) Language and format** compliant (the multiple-answers note is added at assembly, F-37), with a stem that asks what is true, never for the false option or the exception ("which one is not…", PRD 0.17).

### 7.4 API and integration

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-12 | P0 | **A transport-independent core, ready for a UI.** The generation logic can be used as a Python library. The REST API (and later the MCP server) is only an adapter of it. | Generation is tested and called without HTTP. The OpenAPI contract is versioned (`/v1`). CORS is configurable. Citations are precise enough for highlighting (F-3, F-9). |
| F-18 | P0 | **Synchronous REST API:** one call generates and returns the full quiz as JSON. | The generation endpoint accepts a file or text, plus the parameters (N, difficulties, types, focus, language). The OpenAPI and Swagger documentation is generated and up to date (checked in CI). |
| F-19 | P0 | **Normalised errors** in the Problem Details format (RFC 9457), with a stable machine code. | Codes covered at least: 400, 401, 413, 415, 422, 429 (with `Retry-After`), 502 or 503 (OpenRouter or models unavailable). Each machine code is documented and tested. |
| F-20 | P0 | **Operations endpoints:** `health` (liveness) and `ready` (valid configuration and OpenRouter reachable). | Used by the Docker healthcheck. Neither consumes LLM tokens. |
| F-21 | P0 | **Correlation:** each response exposes a `request_id` and a `trace_id`. | Both appear in the headers, the report, the logs and the trace. |
| F-42 | P1 | **Quiz memory:** every delivered quiz is kept for the client key that made it, which can list it, read it again, retake it (attempts scored by the server) and delete it, one quiz or all. The document is never kept; a quiz expires after a retention period. Decided by the maintainer on 2026-12-09. | A key never reaches another key's quiz (404). Stored rows hold the quiz and its quotes, never a passage no question quotes (tested). Retention and a per-key cap are settings. A quiz that cannot be stored is still delivered. |

### 7.5 Authentication and limits

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-22 | P0 | **API key authentication**, with static keys provided through an environment variable. | A request without a key or with an invalid key gets a 401. The comparison is done in constant time. Keys never appear in logs or traces: only a non-reversible identifier is found there. |
| F-23 | P1 | **Rate limiting** per key (requests per minute) and a **limit on concurrent generations** per key and overall *(default choice: 10 req/min, 2 concurrent per key, 4 in total)*. Required before the public instance opens. | Beyond, a 429 response with `Retry-After`. The limits are configurable. Counters are stored in memory, single instance: the limitation is documented. |

### 7.6 Models (through OpenRouter), costs and benchmark

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-24 | P0 | **OpenRouter as the single gateway** to the models: one key, access to the models of many providers (Anthropic, OpenAI, Mistral, Google, open-weight models…). LangChain integration through the dedicated package `langchain-openrouter` (`ChatOpenRouter`). Embeddings through OpenRouter's embeddings API. | Each task can be assigned to any compatible model of the OpenRouter catalogue, by its identifier (`provider/model`), by configuration and without a code change. The service starts with a single provider key: `OPENROUTER_API_KEY`. |
| F-25 | P0 | **Routing per task.** Tasks: generation, verification, embeddings, then OCR (F-35) and evaluation judge (outside production). The coverage plan is deterministic and uses no model (`C-5`, [decisions.md](decisions.md)). | The configuration is validated at startup: the models exist and have the required capabilities (structured output, vision for OCR). The **verifier must belong to a model family other than the generator's** (different provider prefix in the identifier), otherwise startup fails, unless an explicit, reported override is set. |
| F-26 | P0 | **Tracking the real cost per quiz.** The cost of each call is the one OpenRouter returns in the response (`usage.cost` field), aggregated per task. QuizTonic maintains no price table. | Total cost and cost per task in the report (F-17) and in the trace metadata. Gap ≤ 1% with OpenRouter's generation statistics for the same requests (checked on the evaluation set). A call with no returned cost, or cut by a timeout, is reported (incomplete cost, warning `cost_incomplete`), never silently counted as zero; a cost estimated for lack of a returned cost is marked as such. If the operator routes a model through their own provider key (BYOK), the cost billed directly by the provider is added to the cost and shown separately (PRD 0.10). |
| F-38 | P1 | **Model benchmark.** Each candidate model for a task is measured by a run of the quality bench (the frozen evaluation set, N-1), compared with the reference configuration (since PRD 0.21; before, a dedicated command ran the evaluation suites), and the measurements give the cost/quality frontier of each task. The default configuration is the one with the best price/quality ratio on that frontier, with faithfulness and exact key as hard limits (§10.3, PRD 0.8); the choice is argued in the report. | At least 3 candidates for generation and 3 for verification, from different families. "One factor at a time" method (the other tasks fixed) to bound the cost, with a capped budget per run. Replayable, versioned report, published in the README (cost/quality table and chart). The benchmark is rerun as soon as a new candidate model appears. |
| F-27 | P1 | **Automatic failover:** a list of fallback models per task, used by OpenRouter when the primary model is unavailable, rate-limited or in error. Failover between providers of the same model is handled by OpenRouter. | Failover is reported in the report and the trace (model actually used). The verifier ≠ generator rule still holds with the fallback models (validated at startup). Tested with a model simulated as down. |
| F-28 | P2 | **Quality profiles per request** (for example `economy` or `quality`), taken from the benchmark frontier. | Each profile has its own published evaluation results. |

### 7.7 Flashcards

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-29 | P1 | **Generate N flashcards** (front, back, citation) with the same coverage plan and the same parameters (N, focus, language). | Adapted verification: faithfulness, atomicity (a single fact per card), self-contained front, no duplication. Same regeneration, replacement and report rules as for questions. Added to the evaluation set. |

### 7.8 Content robustness

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| F-30 | P1 | **Resist prompt injection** contained in documents, including in OCR'd text: content is treated as data, never as an instruction. | The evaluation set contains at least 2 trapped documents (FR and EN). No generated question executes or relays the injected instructions. |
| F-31 | P1 | **Configurable masking** of document content in traces, **on by default**. | In masked mode, the trace keeps structure, verdicts and costs, without the source text (tested). A setting sends the full text, to debug on one's own documents. |

### 7.9 After v1

| ID | Prio | Requirement |
|---|---|---|
| F-32 | P2 | MCP server exposing quiz and flashcard generation as tools, as an adapter of the same core (F-12). |
| F-33 | P2 | Progress events emitted by the core (steps, validated questions), for a UI or future streaming. |
| F-34 | P2 | Cache of passages, OCR transcriptions and embeddings by content fingerprint, if measurements show that re-ingestion weighs on cost or latency. |

---

## 8. Non-functional requirements

### 8.1 Quality and evaluation

| ID | Prio | Requirement | Acceptance criteria |
|---|---|---|---|
| N-27 | P0 | **Minimal MVP evaluation:** 3 to 5 documents (FR and EN, text and PDF), one command that computes the deterministic metrics (valid citations, Coverage@N, delivery rate, cost, latency) and an **uncalibrated** LLM judge score, presented as indicative. | Report generated locally. Serves as the reference before iteration 1. |
| N-1 | P1 | **Versioned, frozen evaluation set** (benchmark, `C-25`). See the list below the table. | Licence and attribution of each document stated. Each file is pinned by its SHA-256; a silent change fails the tests; a correction creates a new version, with a datasheet and a changelog. Uncommitted files have an immutable copy (GitHub release) and are downloaded by script with a fingerprint check. Version 1: 33 documents, 364 questions. |
| N-2 | P1 | **Annotation** of candidate questions, **accepted and rejected** by the verifier, of both types (`single` and `multiple`), on the criteria of F-13. See the list below the table. | See the list below the table. |
| N-3 | P1 | **Independent evaluation judge:** different from the pipeline's verifier (another model, or at least another family and another prompt), and calibrated on the annotation reference (N-2). | See the list below the table. |
| N-4 | P1 | **Evaluation replayable in one command**, producing a report (JSON and Markdown) versioned in the repository. | Two runs on the same configuration give comparable metrics (documented gap). The report states the configuration, the models, the versions and the date. |
| N-5 | P1 | **Comparison baselines:** (a) naive top-k RAG generation without verification; (b) pipeline without the verification loop (ablation). | The report quantifies the coverage and faithfulness gain over (a) and (b). |
| N-6 | P1 | **Smoke eval in CI** on every PR: 2 to 3 documents (`smoke` tier of the quality bench, under $0.10), cost capped below $0.50 per run; the PR fails if a threshold is not met. Full evaluation on demand and on a release tag. | Thresholds are defined in the repository (benchmark manifest). Secrets are not exposed to PRs from forks (smoke eval skipped, reported). |

**N-1 requirement, in detail:**

- Student documents, mostly in French (about 70% of the questions) and in English, under a free licence.
- Varied lengths (2 to 100 pages), domains and genres (courses, lecture notes, slide decks, theses, articles, official texts), including dirty PDFs.
- Split into a `dev` set for tuning and a `test` set reserved for milestones, never seen during tuning.
- The same content in several formats (text, PDF, DOCX, PPTX, HTML, scan) to measure the effect of the format.
- The corpus in `evals/datasets/corpus/` separately covers the ingestion edge cases.

**N-2 requirement and acceptance criteria, in detail:**

- All of them (220) annotated by Claude (extended reasoning), and by a model from a family other than the generator's and the verifier's; the questions where their verdicts differ are arbitrated and marked "low confidence".
- Plus about twenty OCR pages transcribed by hand to measure the CER.
- Acceptance criteria:
  - A written annotation guide.
  - The annotations are versioned and frozen with the benchmark (`verifier` component), annotated blind (neither key nor verdict visible), each label marked with its source and its confidence.
  - It is a model reference, not a human truth: the reliability of the main annotator is measured on public questions corrected by humans (Belebele), which also measure the verifier's false rejections. About ten questions checked by a person would consolidate it (optional).
  - They serve to calibrate the evaluation judge, to measure the verifier's sensitivity and specificity (N-3), and the OCR quality.

**N-3 acceptance criteria:**

- For the judge as for the verifier, measured against the reference: **sensitivity ≥ 0.80** (it stops at least 8 defective questions out of 10) and **specificity ≥ 0.90** (it keeps at least 9 sound questions out of 10), published with their confidence interval.
- The reference counts only 12 defective questions: sensitivity stays coarse there (an interval of about 40 points), and planted defects (`replay-verifier --plant`) complement it.
- **State of the judge as of 2026-12-04 (PRD 0.18):** measured (`evals/results/bench-v1/JUDGE_CALIBRATION.md`).
  - Threshold met for the **exact key** (definition in §10.1; on the exam set, 8 defects out of 8 and 22 sound questions out of 22) and for **faithfulness** (5 out of 5 and 23 out of 24), on small samples.
  - Plausible distractors, difficulty accuracy and stem self-containment are not covered by the reference: their rates stay indicative.

### 8.2 Performance

| ID | Prio | Requirement | Criterion |
|---|---|---|---|
| N-7 | P0 | Latency of the reference quiz (10 questions, document of about 30 pages with a text layer), measured from the MVP. | v1 target: p95 ≤ 90 s on the evaluation set. |
| N-8 | P0 | Server deadline (F-16) respected on the largest inputs (20 questions, 100 pages; cap on OCR'd pages from F-35). | 0 client-side timeouts on the evaluation set. Partial delivery reported if needed. |
| N-9 | P0 | Independent steps (generation and verification of distinct questions, OCR of distinct pages) run in parallel. | Visible in the traces. Latency sublinear in N, measured. |

### 8.3 Reliability

| ID | Prio | Requirement | Criterion |
|---|---|---|---|
| N-10 | P0 | Retries with backoff on OpenRouter's transient errors, with a timeout per call. | Tested with a simulated client (5xx error, 429, timeout). |
| N-11 | P0 | Model outputs **structured and validated** by schema. An invalid output counts as a failed attempt, never as a crash. | No 500 on the evaluation set nor in the output fuzzing tests. |
| N-12 | P0 | The service keeps no business state between two requests, except the quiz memory (F-42), a file that outlives a restart. A restart loses nothing else but the rate-limit counters. | Documented. Tested by a restart in CI (smoke). |

### 8.4 Security and privacy

| ID | Prio | Requirement | Criterion |
|---|---|---|---|
| N-13 | P0 | **No committed secret:** `.env.example` provided, secret scanning in pre-commit and in CI. | CI fails if a secret is detected. |
| N-14 | P0 | Strict input validation (size, real MIME type, parameters) and parsing of PDFs and images within resource limits. | See the list below the table. |
| N-15 | P0 | **Transparency on data flows:** the README says that content is sent to OpenRouter then to the providers of the configured models, and to LangSmith (trace retention: 14 days on the free plan), and that it is not stored by QuizTonic. | Dedicated README section. |
| N-26 | P0 | **Configurable OpenRouter data policy:** routing limited to providers that do not collect data (`data_collection: deny`, the default value *(default choice)*), and a "zero data retention" (ZDR) option. | The setting appears in the configuration, in the benchmark report (it restricts the available models) and in the README. |
| N-16 | P0 | Docker image run as a non-root user, locked dependencies (lockfile). In P1: dependency vulnerability scanning in CI. | Checked in CI. |

**N-14 criteria:**

- Tests with malformed or large files: no crash and no runaway memory.
- From F-36, F-39 and F-41: archives checked before any parsing (number of entries, uncompressed size counted while reading, compression ratio per entry, no nested archive and no absolute or `..` path); macros refused; OLE objects never opened and external relationships never followed, nothing is downloaded or executed; XML read without entity resolution or network access; pixel cap per image.
- From F-6: address and redirects checked, connection made to the checked address, never to a second DNS answer.
- Before the public opening (Phase 4), file parsing in an isolated subprocess (bounded memory, CPU and duration, no network).

### 8.5 Observability

| ID | Prio | Requirement | Criterion |
|---|---|---|---|
| N-17 | P0 | **One trace per generation** in LangSmith, with one step per phase (ingestion, OCR, plan, generation, verification, regeneration, replacement) and one record per model call (actual model, tokens, cost, latency). Nothing else is traced by default: the command-line measurement tools trace only on request (`--langsmith`), even when tracing is enabled for the API. | 100% of generations traced when tracing is enabled, each in exactly one trace (checked by a test). Trace found by `trace_id`. No trace sent by a command-line tool run without `--langsmith` (checked by a test). |
| N-18 | P0 | **Trace metadata:** `request_id`, non-reversible key identifier, document fingerprint, parameters, routing configuration, application version. | Filtering by these fields possible in the tool. |
| N-19 | P0 | **Structured logs** (JSON) correlated by `request_id` and `trace_id`, with no document content and no secret. | Checked by a test. |
| N-20 | P1 | **Public example traces** linked from the README (at least 3: a nominal case, a case with regeneration or replacement, a partial delivery case). | Valid links at the v1 release. |
| N-21 | P1 | Tracing stays replaceable: instrumentation through standard mechanisms (LangChain callbacks, OpenTelemetry compatibility), with no dependency on the tool in the business logic. | Tracing is disabled by configuration without touching the business code. |

### 8.6 Maintainability and delivery

| ID | Prio | Requirement | Criterion |
|---|---|---|---|
| N-22 | P0 | **Automated tests:** unit tests (with deterministic simulated models), tests of the generation and verification graph, API and contract tests. | CI runs lint, type checking, tests and the Docker build. Tests call no real LLM (except the smoke eval). |
| N-23 | P0 | **Docker:** `docker compose up` starts the API with a `.env` file. A minimal README (quick start, example call) comes with the MVP. | Local start in at most 3 commands from a clone (US-16). |
| N-24 | P1 | **Decision-oriented README:** problem, approach, decisions and trade-offs (taken from [decisions.md](decisions.md)), table of metrics and comparison baselines, cost/quality frontier of the benchmark, known limits, public traces, quick start. | Reviewed by at least one outside person *(default choice)*. |
| N-25 | P1 | **Public instance** deployed, within a total budget ≤ $20/month (hosting + LLM): **monthly credit limit on the instance's OpenRouter key**, demo keys with a low quota. | Cap documented (with no secret value). A request refused because the cap is reached returns an explicit 503. The instance answers the healthcheck. |

---

## 9. Constraints

### 9.1 Technical stack (versions checked on 2026-11-27 on PyPI and docs.langchain.com)

| Item | Constraint | Current version found |
|---|---|---|
| Python | **3.14** (3.15.0 released on 2026-10-09, to reassess, see Q-9). LangChain now requires Python ≥ 3.11. | 3.15.0 latest stable, 3.14 maintained until 2030-10 |
| LangChain | 1.x (`>=1.0,<2.0`) | langchain 1.5.2, langchain-core 1.8.5 |
| LangGraph | 1.x (`>=1.0,<2.0`) for orchestrating generation/verification (conditional loops, parallel execution through `Send`, per-node timeouts) | 1.2.24 |
| Model access | **OpenRouter only**, through `langchain-openrouter` (`ChatOpenRouter`: structured output `json_schema` or `function_calling`, cost returned in the metadata, provider routing parameters, plugins and reasoning). The package is still 0.x: pin the minor version. | langchain-openrouter 0.3.0 |
| Embeddings | OpenRouter's embeddings API (OpenAI-compatible) | OpenRouter catalogue |
| Splitting | langchain-text-splitters 1.x | 1.2.0 |
| Observability | LangSmith (`langsmith` SDK), EU region possible | 0.16.2 |
| API | FastAPI, Pydantic 2 | fastapi 0.165.0, pydantic 2.14.4 |
| Dependency licences | Compatible with a permissive licence for the repository: **no AGPL dependency** (for example PyMuPDF or pymupdf4llm are excluded) | — |

### 9.2 Other constraints

- **Timeline:** 4 to 6 weeks part-time in total; the MVP first (§13).
- **Budget:** public instance ≤ $20/month in total. Evaluation and benchmark: budget capped per run, set at design time (target order of magnitude: a few dollars).
- **No persistence:** no database or persistent vector store is required to run the service.
- **Single instance** for the public instance (rate-limit counters are in memory).
- **Hosting platform:** its HTTP timeout must exceed the server deadline (F-16) with margin (see Q-1).
- **Open source:** public repository, permissive licence (see Q-3). The evaluation corpus must be compatible with the licence.

---

## 10. Success metrics

### 10.1 Definitions

| Metric | Definition | Measured by |
|---|---|---|
| **Faithfulness rate** | Share of delivered questions whose correct answers are all supported by the cited passages. | Calibrated judge (N-3), checked on the annotated sample |
| **Exact-key rate** | Share of delivered questions whose set of options true according to the whole document is exactly the declared key (one option for `single`, the declared set for `multiple`). Also published per type. | Calibrated judge |
| **Distractor plausibility** | Share of distractors judged plausible (same nature, neither absurd nor trivially false). | Judge, indicative: outside the annotation reference (PRD 0.18) |
| **Difficulty accuracy** | Share of questions whose judged difficulty matches the requested level. | Judge, indicative: outside the annotation reference (PRD 0.18) |
| **Coverage@N** | The document (or the targeted zone) is split into N contiguous zones of equal size, where N is the number of delivered questions. Coverage = share of zones containing at least one cited passage, **counting every citation of every delivered question** (not only the first of each question; clarification PRD 0.4). *(default choice, see Q-10)* | Deterministic computation |
| **First-pass rejection rate** | Share of candidate questions rejected by the verifier at the first verification. A tracked indicator, with no target: a rate close to 0% suggests a verifier that is too lax. It is measured on at least 3 runs, because a single run varies by about 10 points (clarification PRD 0.6). | Generation reports |
| **Verifier sensitivity** | Share of defective questions (according to the annotation reference, N-2) that the verifier rejected. It replaces the "verifier recall" (PRD 0.17). Published with its interval; planted defects complement it, because the reference counts only 12. | Annotations (N-2), planted defects |
| **Verifier specificity** | Share of sound questions (according to the annotation reference) that the verifier accepted. Published with its interval (PRD 0.17). | Annotations (N-2) |
| **Delivery rate** | Questions delivered / questions requested. | Generation reports |
| **Cost per quiz** | Real cost in dollars of a generation, all tasks included (embeddings and OCR included), as returned by OpenRouter. | Report (F-26) |
| **Cost per delivered question** | Real generation cost (judge excluded) divided by the number of delivered questions. It includes the lost attempts: it is the main metric of the model benchmark (F-38), rather than the price per token (added in PRD 0.6). | Evaluation |
| **Latency** | End-to-end duration of the request, p50 and p95. | Evaluation and traces |
| **Judge sensitivity and specificity** | Same definitions as for the verifier, applied to the evaluation judge's verdict; they replace the judge/reference agreement (PRD 0.17). | Annotations (N-2) |
| **OCR CER** | Character error rate of the OCR transcriptions, compared with human transcriptions. | Annotated pages (N-2) |
| **OCR cost per page** | Average cost of transcribing one page. | Generation reports |

### 10.2 MVP exit criteria

*The state of each criterion and the measurements behind it are in [history.md](history.md) and [status.md](status.md), not on this page.*

- A PDF with a text layer or a text sent to the API, running in Docker, returns a verified quiz with citations, mixing `single` and `multiple` questions if requested.
- 100% of citations are valid (F-9) and no 500 error occurs on the minimal evaluation (N-27).
- Real cost and latency appear in every report; every generation has its LangSmith trace.
- CI is green: lint, type checking, tests, Docker build, secret scanning.
- The minimal evaluation has produced a first reference measurement (with no blocking target).

### 10.3 v1 targets (revisable after the benchmark, end of iteration 1)

Reference quiz: 10 questions, document of about 30 pages with a text layer, default routing configuration taken from the benchmark.

| Metric | Target |
|---|---|
| Faithfulness rate | ≥ 95% |
| Exact-key rate | ≥ 95% (`single` and `multiple` published separately) |
| Distractor plausibility | ≥ 90% *(default choice)* |
| Difficulty accuracy | ≥ 75% *(default choice)* |
| Coverage@N | ≥ 80%, and at least 20 points above the top-k baseline *(default choice for the gap)* |
| Delivery rate | ≥ 95% *(default choice)* |
| Verifier: sensitivity / specificity | ≥ 0.80 / ≥ 0.90, with intervals (PRD 0.17) |
| Cost per delivered question | No numeric target (PRD 0.8): default configuration at the best price/quality ratio, see below (PDF with a text layer; the cost of OCR'd documents is published separately) |
| Latency p95 | ≤ 90 s |
| Judge: sensitivity / specificity | ≥ 0.80 / ≥ 0.90, with intervals (PRD 0.17) |
| OCR CER | ≤ 3% on legible printed pages *(default choice)* |
| Valid citations (F-9) | 100% |

**Cost (PRD 0.8).** There is no longer a numeric cost target: the default configuration is the one with the **best price/quality ratio** measured by the benchmark (F-38).

- Faithfulness and exact key stay hard limits: a configuration under 95% on either is never chosen, whatever its price.
- Above these limits, the benchmark publishes the frontier between the cost per delivered question and the judged quality. The judged quality is the mean of faithfulness, exact key, difficulty accuracy and distractor plausibility. The choice of the default configuration is argued on that frontier.
- The target of $0.001 per delivered question (PRD 0.7) was dropped after the measurements of 2026-12-02 (`evals/results/BENCHMARK.md`):
  - verification alone by the MVP's verifier already costs $0.0012 to $0.0014 per delivered question;
  - no cheaper generator reaches an acceptable quality;
  - the cheapest measured configuration costs about $0.0019.

### 10.4 Reference-project success

- The README presents at least 5 reasoned decisions, each with its trade-off and a number to back it.
- The comparison with the baselines (naive top-k, without verification) and the cost/quality frontier of the benchmark are published.
- At least 3 public traces are linked.
- An evaluator runs the project locally in at most 3 commands.

---

## 11. Decisions and trade-offs

§11 (decisions) moved to [decisions.md](decisions.md).

---

## 12. Open questions

These questions will be settled during development, at the latest at the stated step; the answer will be recorded on this page.

| # | Question | Impact | Proposal | Deadline |
|---|---|---|---|---|
| Q-1 | **Hosting platform** of the public instance: HTTP timeout ≥ server deadline + margin, ≤ $20/month, EU region desirable. | F-16 deadline, N-25 budget | To compare at design time (serverless containers or a small VM) | Iteration 3 |
| Q-6 | **Distribution of demo keys** for the public instance: published with a very low quota, or given on request? | Budget, exposure | On request, with a low quota | Iteration 3 |
| Q-7 | **Default values** of the limits (rate, concurrency, deadline, attempt budget, OCR pages). | Experience and cost | Those of this page, to adjust after measurements | Iteration 1 |
| Q-8 | **Focus by sections in a PDF:** heading detection in a PDF is not reliable. | F-11 | MVP: page ranges for a PDF, headings for text or Markdown; PDF sections if a reliable detection turns out to be simple | Iteration 2 |
| Q-9 | **Move to Python 3.15** once the ecosystem is ready. | Maintenance | Review at the v1 release | v1 |
| Q-11 | **Pedagogical relevance** (questions on the important notions rather than on details): is a dedicated metric needed? | Perceived quality | A judge criterion, with no numeric target in v1 | Iteration 1 |
| Q-12 | **Per-option explanation** for multiple-answer questions (why each option is true or false). | Teaching value, cost | Global explanation in the MVP; per-option explanation if the measured extra cost is low | Iteration 1 |
| Q-14 | **Asynchronous jobs** (`POST /v1/jobs`, then polling or webhook) for PDFs with more than 30 pages to OCR, and for audio. | Synchronous mode (D1), operations (temporary storage, cleanup) | To settle according to integrators' demand; until then, the cap on OCR'd pages (F-35) bounds the processing time. | After v1 |
| Q-15 | **Truly hard questions (F-10):** a hard question cites two distinct passages of the document, which a free check enforces, but one is usually enough to choose the correct answer; the model-made reference confirms only 8% of them (target threshold: 80%). | Promise of the "hard" level, perceived quality | See the list below the table. | Iteration 1 |
| Q-16 | **One generator per difficulty level:** give medium or hard questions to a stronger model than the one for easy ones? | Level reached, cost | Not as long as a strong model costs more than the bound of about $0.006 per question: Claude Sonnet 5.5 would cost about $0.031 per medium question. To review if a cheaper strong model appears or if the bound changes ([research/difficulty-levels.md](research/difficulty-levels.md), §6.6) | Iteration 1 |

**Q-15 proposal:**

- Deliver hard questions as they are, with this honest meaning (decided on 2026-12-07).
- Three fixes tried changed nothing:
  - "crossed" wrong options asked of the generator;
  - "necessary to choose" in the definition the verifier reads;
  - then the grid of wrong options built in a structured output and re-read by a program (6 truly hard out of 28 against 9 without the grid, more expensive; setting switched off). The small generation model fills the grid without respecting it.
- Remaining leads: have the verifier check each cell of the grid, or a stronger generator for hard questions (Q-16, above the cost bound) ([research/difficulty-levels.md](research/difficulty-levels.md), §7.5 to §7.7).

### Settled questions

Kept for their numbers, which other documents cite.

| # | Question | Answer |
|---|---|---|
| Q-13 | **Boundary between easy and medium (F-10):** the definitions overlapped on rephrased recall. | **Settled on 2026-12-07** (PRD 0.28, decision delegated by the maintainer to the coding agent): each level is defined by what the learner must do, with verifiable markers. "Easy" is recognising a fact that a sentence states; a rephrasing, a relation, an application or a link between sentences makes the question medium; "hard" requires two distinct passages, which a free check verifies. Measurements: [research/difficulty-levels.md](research/difficulty-levels.md). |
| Q-2 | **MVP models** before the benchmark, and the **list of candidates** for the benchmark. | **Settled by the benchmark of 2026-12-02** (`evals/results/BENCHMARK.md`, [models-and-costs.md](models-and-costs.md)): `anthropic/claude-haiku-5.5` for generation, `openai/gpt-oss-120b` for verification (instead of `openai/gpt-6-luna` in the MVP), `openai/text-embedding-3-small`. 8 generators and 5 verifiers from different families were measured |
| Q-3 | **Licence** of the repository. | **Settled: MIT** (all chosen dependencies are compatible) |
| Q-4 | **Exact composition of the corpus** and the right to redistribute it in the repository. | Resolved in PRD 0.14: benchmark `evals/datasets/bench-v1/` (33 documents, licences and attributions in its `LICENSE.md`), chosen by the audit in [research/benchmark-v1-audit.md](research/benchmark-v1-audit.md). Licence policy decided in PRD 0.15: CC0, CC BY, public domain, Licence Ouverte 1.0 and 2.0, and CC BY-SA for data files only |
| Q-5 | **HTTP code when no question is validated** (budget or deadline exhausted). | **Settled** ([api.md](api.md)): 422 `no_valid_question` if the attempts completed but were all rejected; 503 `upstream_unavailable` if most of them failed on OpenRouter errors or on model-call timeouts (PRD 0.4); 503 `credit_limit_reached` if the credit limit was reached |
| Q-10 | **Definition of coverage:** equal-size zones (proposed) or weighted structural sections? | **Settled: equal-size zones**, also used by the planner ([retrieval.md](retrieval.md)) |

---

## 13. Phases

Indicative schedule for 4 to 6 weeks part-time. Each phase ends on a deliverable that can be demonstrated. After the MVP, the order of the iterations may change according to what the measurements reveal; this page is then updated.

### Phase 1 — MVP (weeks 1 to 3)

**Milestone 1a — Foundations (week 1)**

- Repository, CI (lint, type checking, tests, Docker build, secret scanning), Docker and `docker compose`, configuration by environment.
- Skeleton API: authentication (F-22), errors (F-19), operations endpoints (F-20), correlation (F-21).
- Ingestion of text, Markdown and PDF with a text layer, located passages (F-1 to F-5).

**Milestone 1b — Core (weeks 2 and 3)**

- Coverage plan, `single` and `multiple` questions, citations, difficulties, focus (F-7 to F-11, F-37).
- Verification loop, regeneration, replacement, budget and deadline (F-13 to F-16), report (F-17).
- OpenRouter, routing per task, real cost (F-24 to F-26), data policy (N-26), LangSmith traces (N-17 to N-19).
- Minimal evaluation (N-27), quick-start README (N-23).
- **Deliverable:** MVP exit criteria met (§10.2).

### Phase 2 — Iteration 1: measure and choose the models (week 4)

- Full corpus, annotation of about 100 questions and of OCR pages, judge calibration (N-1 to N-3).
- Replayable evaluation, top-k and no-verification baselines (N-4, N-5), smoke eval in CI (N-6).
- **Model benchmark through OpenRouter** (F-38); choice of the default configuration; revision of the targets (§10.3).
- **Deliverable:** first evaluation report and first benchmark report published in the repository.

### Phase 3 — Iteration 2: widen inputs and outputs (week 5)

- OCR of scanned PDFs and images (F-35, F-36), with an audit of the pages and a benchmark of the OCR model (CER and cost per page).
- Format detection by signature, Markdown and text files as uploads (F-40), DOCX and PPTX (F-39); subtitles, EPUB and OpenDocument (F-41), brought forward from phase 5 and delivered on 2026-12-04.
- Web URL (F-6), flashcards (F-29).
- **Deliverable:** a scanned PDF, an image, a DOCX, a PPTX and a URL produce a verified quiz; flashcards available.

### Phase 4 — Iteration 3: harden and publish (week 6)

- Rate and concurrency limiting (F-23), model failover (F-27), prompt injection (F-30), trace masking (F-31), replaceable instrumentation (N-21), vulnerability scanning (N-16).
- Egress firewall that forbids the service private networks and the cloud metadata address, required by F-6 before the public opening.
- Public instance with an OpenRouter credit limit (N-25, Q-1), public traces (N-20), final README (N-24).
- **Deliverable:** public v1, with README, metrics, benchmark and traces.
- **Set aside on 2026-12-07:** no public instance for now; the repository is published and testers run QuizTonic on their own machine with their own key. Rate limiting (F-23) and the egress firewall wait for a shared instance ([status.md](status.md)). The smoke eval in CI (N-6) of phase 2 is not done either.

### Phase 5 — After v1

- MCP server (F-32), progress events and UI (F-33), cache by fingerprint if measurements justify it (F-34), per-request profiles (F-28), other question formats. OCR of the images of an OpenDocument presentation if the need is confirmed (F-41).

---

## 14. Appendices

### 14.1 Glossary

- **Passage:** unit into which the document is split, located (page, start and end positions, origin `text_layer` or `ocr`).
- **Coverage plan:** distribution of the questions to generate over the whole document or the targeted zone.
- **Answer key:** list of the indices of a question's correct options (a single index for `single`).
- **Verifier:** pipeline step that checks each candidate question (F-13).
- **Evaluation judge:** model used outside production to grade the delivered questions, calibrated on the annotation reference (N-2, N-3).
- **Partial delivery:** response that contains fewer questions than requested, with the reason in the report.
- **CER** (Character Error Rate): edit distance between the OCR transcription and the human transcription, divided by the number of characters.

### 14.2 Verified sources

- Package versions: PyPI's JSON API (`pypi.org/pypi/<package>/json`), read on 2026-11-27.
- Python: [python.org/downloads](https://www.python.org/downloads/).
- LangChain and OpenRouter: [models and `ChatOpenRouter`](https://docs.langchain.com/oss/python/langchain/models), [OpenRouter provider](https://docs.langchain.com/oss/python/integrations/providers/openrouter); fields of `ChatOpenRouter` checked in the `langchain-openrouter` 0.3.0 package.
- OpenRouter: [PDFs and parsing engines](https://openrouter.ai/docs/guides/overview/multimodal/pdfs), [usage and cost accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting), [model fallbacks](https://openrouter.ai/docs/guides/routing/model-fallbacks), [data collection control](https://openrouter.ai/docs/guides/features/sovereign-ai), [embeddings](https://openrouter.ai/docs/api_reference/embeddings), [credit limit per key](https://openrouter.ai/docs/guides/best-practices/capping-shared-agent-keys).
- LangGraph, the `Send` API and timeouts: [graph-api](https://docs.langchain.com/oss/python/langgraph/graph-api#send), [fault-tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance).
- Structured output: [structured-output](https://docs.langchain.com/oss/python/langchain/structured-output).
- LangSmith: [retention and billing](https://docs.langchain.com/langsmith/usage-and-billing), [sharing traces](https://docs.langchain.com/langsmith/manage-trace#share-a-trace), [pytest integration](https://docs.langchain.com/langsmith/pytest), [pricing](https://www.langchain.com/pricing-langsmith).
- Langfuse (alternative set aside): [LangChain integration](https://langfuse.com/integrations/frameworks/langchain), [acquisition by ClickHouse](https://langfuse.com/blog/joining-clickhouse).
