# The guide to QuizTonic

**Start here: this is the page to read.** It explains what QuizTonic does and how it is built, then each part in a short section of its own, readable alone, with the names you will meet in the code.

> [!NOTE]
> **The other pages are exhaustive on purpose.** They hold every mechanism, setting, measurement and reason, because the AI agents that work on the project do better with details a classic documentation leaves out. You do not need to read them: each section below ends with a link to its page. [index.md](index.md) is the agents' map of them.
>
> Some reference pages are still being translated from French ([migration](migration.md)); until then, their links point to the French source.

## Contents

**The whole project**

- [What it does](#what-it-does) · [A quiz in numbers](#a-quiz-in-numbers)
- [A request's journey](#a-requests-journey)
- [The architecture in brief](#the-architecture-in-brief)
- [The choices that shape it](#the-choices-that-shape-it)

**The parts**

- Reading: [Ingestion](#ingestion) · [Index and plan](#index-and-plan)
- Writing and checking: [Generation](#generation) · [Verification](#verification)
- Around the graph: [Models and costs](#models-and-costs) · [API and demo page](#api-and-demo-page) · [Configuration](#configuration) · [Running it](#running-it)

**Measuring quality**

- [The two benches](#the-two-benches) · [Reading a result](#reading-a-result)

**Around the code**

- [Status](#status) · [Decisions](#decisions) · [Development](#development) · [Glossary](#glossary) · [Research](#research) · [Working with agents](#working-with-agents)

---

## What it does

You give QuizTonic a document; it gives back a multiple-choice quiz where:

- 📌 every answer comes with the **quote that proves it**, word for word, with its page, slide, chapter or timestamp;
- 🔍 every question was **re-checked by a second model** from another vendor family before delivery;
- 🗺️ the questions **cover the whole document**, not just its first pages;
- 💸 the response says **what the quiz cost**, task by task.

It is an API, not an app: a client (a learning platform, a script, the bundled `/demo` page) sends a document and options, and receives JSON. Nothing is stored.

### A quiz in numbers

Orders of magnitude from the quality bench, 2026-12-07; each figure is kept with its conditions in [status.md](status.md):

- **Cost:** about $0.002 a question, $0.02 for 10, plus about $0.0015 per page read by OCR.
- **Time:** tens of seconds; the slowest quiz of a bench run takes 81 s on average, under a 120 s deadline.
- **Delivery:** 544 questions out of 545 asked.
- **Weak spots:** hard questions rarely need real multi-step reasoning (8 %); easy ones are often guessable (8 in 10).

## A request's journey

1. **The client sends** a file, a text or a web address to `POST /v1/quizzes/…`, with a client key and options: number of questions, difficulty, language.
2. **The document is read:** text layer, OCR for scanned pages, sections and passages with their exact position.
3. **An index** of the passages is built in memory, for this request only.
4. **A plan** splits the document into one zone per question.
5. **Each question is solved in parallel:** written with its quotes, prechecked in code, verified by another model, accepted or rewritten.
6. **Failed slots are replaced** in waves, while time and budget allow.
7. **The quiz is returned** with its generation report: cost per task, coverage, warnings.

## The architecture in brief

```mermaid
flowchart LR
    A[Document] --> B[Ingestion<br/>text, OCR,<br/>passages]
    B --> C[Index<br/>per request]
    C --> D[Plan<br/>N zones]
    D --> S[solve_slot × N<br/>generate · precheck ·<br/>verify · blind check]
    S --> R[Replan<br/>replacements]
    R --> Q[Quiz +<br/>report]
```

- **Layers:** `domain` (shared models, no dependency) → `ingestion`, `retrieval`, `llm` → `generation` → `service` → `api`. A test enforces it.
- **One process, no database:** everything a request needs lives for that request.
- **Measurements live apart** in `evals/`, which the Docker image leaves out.

→ Reference: [architecture](../DESIGN.md) (French: DESIGN §1–3 and §7)

## The choices that shape it

- **A workflow, not an agent.** LangGraph runs fixed steps; models never pick what happens next, so cost and failures are predictable.
- **Coverage by plan, not by retrieval.** Equal zones guarantee the whole document is used; search serves verification instead.
- **A verifier from another family.** The same model family tends to share the same blind spots.
- **Models give verdicts, code decides.** The verifier judges each option; code aggregates the verdicts with fixed rules.
- **Measured before shipped.** Every quality change goes through the frozen bench, cheapest measurement first.

→ Reference: [decisions](decisions.md)

---

## Ingestion

- **Formats:** PDF, Word, PowerPoint, OpenDocument, EPUB, SRT and WebVTT subtitles, PNG, JPEG and WebP images, Markdown, plain text, pasted HTML, a public web page. The format is recognized from the content, not the file name.
- **Scans:** a page without a usable text layer goes to a vision model (OCR); a page it cannot read is skipped and named in the report.
- **Passages:** 1,200 characters with 150 of overlap, never across a section, with absolute offsets so every quote can be located.
- **Defences:** caps on size, pages and characters, archive checks before office and book parsers, a guard against private network addresses for web pages.

→ Reference: [ingestion](../DESIGN.md#4-ingestion) (French: DESIGN §4)

## Index and plan

- **Index:** the passages' embeddings in a numpy matrix, cosine similarity, built per request and never saved.
- **Three uses:** related passages for hard questions, evidence for each option during verification, duplicate detection.
- **Plan:** N equal zones for N questions, deterministic and seeded, so the same document gives the same plan.

→ Reference: [retrieval and plan](../DESIGN.md#5-index-et-recherche) (French: DESIGN §5–6)

## Generation

- **One call per question,** with the zone's passages and a related passage when the question is hard.
- **Three levels:** easy (recognize a fact), medium (understand or apply a passage), hard (combine two distinct passages).
- **Deciding quotes:** the generator quotes the words that establish the correct answer, in whole sentences.
- **Prompts** are versioned Markdown files in `src/quiztonic/llm/prompts/`.

→ Reference: [generation](../DESIGN.md#8-génération) (French: DESIGN §8)

## Verification

- **Prechecks in code, free:** quotes exist verbatim, options are well formed, no reversed stem, a hard question really cites two passages.
- **The verifier:** another model judges each option against its evidence; code turns the verdicts into accept or reject.
- **The blind check:** a third model, without the answer key, looks for another defensible option.
- **Duplicates and assembly:** near-identical questions are dropped; the quiz is assembled with its "several answers" mention when needed.

→ Reference: [verification](../DESIGN.md#9-vérification-f-13-à-f-15) (French: DESIGN §9)

## Models and costs

- **One model per task,** through OpenRouter: generation, verification, blind check, OCR, embeddings (and a judge for measurements).
- **Checked at startup:** every configured model must exist; generation and verification must come from different families.
- **Cost tracking:** a callback adds up the real cost per task; a missing cost is estimated and flagged, never a silent zero.
- **Data policy:** providers that keep or train on data are excluded by default.

→ Reference: [models and costs](../DESIGN.md#10-accès-aux-modèles) (French: DESIGN §10–11) · current defaults in [status.md](status.md#default-configuration)

## API and demo page

- **Endpoints:** a JSON route for text and web addresses, a multipart route for files, plus health and readiness.
- **Client keys:** only their SHA-256 hashes are configured; `quiztonic hash-key` makes one.
- **Errors:** RFC 9457 problems with stable machine codes.
- **`/demo`:** a test page; with `make demo`, a review mode lets you judge each question, saved on your machine only (with tracing on, only the review's figures go to the quiz's trace).

→ Reference: [API](../DESIGN.md#12-api-rest) (French: DESIGN §12) · the live contract at `/docs`

## Configuration

- **Environment variables** prefixed `QUIZTONIC_`, nested with `__` (for example `QUIZTONIC_MODELS__GENERATION`).
- **A typo stops the startup** instead of being ignored.
- **`.env.example`** lists what a user sets, one comment each.

→ Reference: [configuration](../DESIGN.md#13-configuration) (French: DESIGN §13)

## Running it

- **Locally:** `make demo` or `make run`; **in a container:** `docker compose up -d --build`.
- **Spend:** capped by your OpenRouter key's credit limit.
- **Logs:** JSON or readable console lines, each with a request and trace id, never document text.
- **Traces:** one LangSmith trace per quiz when `LANGSMITH_TRACING=true`, without document text by default (each text becomes its length).

→ Reference: [operations](EXPLOITATION.md) (French)

---

## The two benches

- **Quality bench:** 33 frozen documents; generates quizzes and measures delivery, correctness, quotes, coverage, level, cost and time. A `dev` split for tuning, a `test` split for milestones.
- **Reading bench:** how files are read, with no model, free and offline.
- **Cheapest first:** replay stored questions when only checking changes; run `smoke`, then `dev`, when generation changes.

→ Reference: [the quality bench, explained](BENCHMARK.md) (French) · [bench datasheet](../evals/datasets/bench-v1/README.md) (French)

## Reading a result

- **Compare like with like:** same bench version, same tier, same profile.
- **Look at the interval,** not the point: a gap of a few points on one run is noise.
- **Every conclusion has a report** with a status line saying whether it still holds.

→ Reference: [evals/results/README.md](../evals/results/README.md) (French) · runs listed in [HISTORY.md](../evals/results/bench-v1/HISTORY.md)

---

## Status

Versions, what is shipped, the default configuration, which bench runs are valid references, and the decisions still open.

→ [status.md](status.md)

## Decisions

Each lasting choice with its reason and the alternatives set aside: product decisions (`D-n`), design choices (`C-n`), repository decisions.

→ [decisions.md](decisions.md)

## Development

- `make install`, then `make lint typecheck test` before any push: about 2,000 tests, all offline (scripted models, fake embeddings, mocked HTTP).
- CI adds gitleaks and a Docker build; it runs on pull requests and on `main`.
- Dependencies: permissive licences only.

→ [CONTRIBUTING.md](../CONTRIBUTING.md) · reference: [development](../DESIGN.md#16-stratégie-de-test-n-22) (French: DESIGN §16–21)

## Glossary

Passage, zone, slot, verifier, blind check, bench, tier, profile… explained simply.

→ [glossary](GLOSSAIRE.md) (French)

## Research

Studies behind the choices, each opening with a status line: input formats, open-source OCR, benchmark strategy, guessability, cost levers, the easy-question quality phase, difficulty levels, citations, latency, LangSmith.

→ [research/](research/) (French)

## Working with agents

The project is built with coding agents. Their rules are in the repository, so every session shares them: [AGENTS.md](../AGENTS.md) for any agent, imported by [CLAUDE.md](../CLAUDE.md), and the `benchmark` skill for measurements.
