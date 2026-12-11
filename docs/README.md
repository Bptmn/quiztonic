# The guide to QuizTonic

**Start here: this is the page to read.** It explains what QuizTonic does and how it is built, then each part in a short section of its own, readable alone, with the names you will meet in the code.

> [!NOTE]
> **The other pages are exhaustive on purpose.** They hold every mechanism, setting, measurement and reason, because the AI agents that work on the project do better with details a classic documentation leaves out. You do not need to read them: each section below ends with a link to its page. [index.md](index.md) is the agents' map of them.

## Contents

**The whole project**

- [What it does](#what-it-does) · [A quiz in numbers](#a-quiz-in-numbers)
- [A request's journey](#a-requests-journey)
- [The architecture in brief](#the-architecture-in-brief)
- [The choices that shape it](#the-choices-that-shape-it)

**The parts**

- Reading: [Ingestion](#ingestion) · [Index and plan](#index-and-plan)
- Writing and checking: [Generation](#generation) · [Verification](#verification)
- Around the graph: [Models and costs](#models-and-costs) · [API and web app](#api-and-web-app) · [Configuration](#configuration) · [Running it](#running-it)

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

At its core it is an API: a client (a learning platform, a script, the bundled web app at `/app`) sends a document and options, and receives JSON. The document is never kept; the quiz is, so that its owner can review or retake it ([quiz memory](api.md#quiz-memory)).

### A quiz in numbers

Orders of magnitude from the quality bench, 2026-12-07; each figure is kept with its conditions in [status.md](status.md), and [EVALUATION.md](../EVALUATION.md) explains why two runs give different timings:

- **Cost:** about $0.002 a question, $0.02 for 10, plus about $0.0015 per page read by OCR.
- **Time:** tens of seconds, 43 s on average on the bench; the slowest quizzes (95th percentile) take 59 to 95 s depending on the run (target: 90 s; every request stops at 120 s).
- **Delivery:** all 182 questions asked in the latest run of the default settings; 544 out of 545 over the three runs of the reference.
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

- **Layers:** `domain` (shared models, no dependency) → `ingestion`, `retrieval`, `llm` → `generation` → `service` → `api`, with `storage` (the quiz memory) and `wiring` (the real dependencies) beside them. A test enforces it.
- **One process, one small state:** everything a request needs lives for that request; the only thing kept is the quiz memory, one SQLite file, never the document.
- **Measurements live apart** in `evals/`, which the Docker image leaves out.

→ Reference: [architecture](architecture.md)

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

→ Reference: [ingestion](ingestion.md)

## Index and plan

- **Index:** a similarity search over the document's passages, built per request and never saved.
- **Three uses:** related passages for hard questions, evidence for each option during verification, duplicate detection.
- **Plan:** N equal zones for N questions, deterministic and seeded, so the same document gives the same plan.

→ Reference: [retrieval and plan](retrieval.md)

## Generation

- **One call per question,** with the zone's passages and a related passage when the question is hard.
- **Three levels:** easy (recognize a fact), medium (understand or apply a passage), hard (combine two distinct passages).
- **Deciding quotes:** the generator quotes the words that establish the correct answer, in whole sentences.
- **Prompts** are versioned Markdown files in `src/quiztonic/llm/prompts/`.

→ Reference: [generation](generation.md)

## Verification

- **Prechecks in code, free:** quotes exist verbatim, options are well formed, no reversed stem, a hard question really cites two passages.
- **The verifier:** another model judges each option against its evidence; code turns the verdicts into accept or reject.
- **The blind check:** a third model, without the answer key, looks for another defensible option.
- **Duplicates and assembly:** near-identical questions are dropped; the quiz is assembled with its "several answers" mention when needed.

→ Reference: [verification](verification.md)

## Models and costs

- **One model per task,** through OpenRouter: generation, verification, blind check, OCR, embeddings (and a judge for measurements).
- **Checked at startup:** every configured model must exist; generation and verification must come from different families.
- **Cost tracking:** the real cost of every call is added up per task; a missing cost is estimated and flagged, never a silent zero.
- **Data policy:** providers that keep or train on data are excluded by default.

→ Reference: [models and costs](models-and-costs.md) · default models in its [routing table](models-and-costs.md#routing-per-task)

## API and web app

- **Endpoints:** a JSON route for text and web addresses, a multipart route for files, plus health and readiness.
- **Client keys:** only their SHA-256 hashes are configured; `quiztonic hash-key` makes one.
- **Errors:** a standard error format (RFC 9457) with stable machine codes.
- **Quiz memory:** every quiz is kept in a local SQLite file for the key that made it, 90 days by default, with routes to list, read, retake and delete it; never the document.
- **`/app`:** the web app `./start.sh` (or `make start`) opens, ready to use (a React app, shipped prebuilt: no Node needed to run it), with a "My quizzes" view to review or retake past quizzes; with `./start.sh --review`, a review mode lets you judge each question, saved on your machine only (with tracing on, only the review's figures go to the quiz's trace).

→ Reference: [API](api.md) · the live contract at `/docs`

## Configuration

- **Secrets in `.env`, nothing else:** the OpenRouter key (`./start.sh` asks for it and writes it), and for a server of your own the client key hashes and the LangSmith key. `.env.example` lists them.
- **Every other setting has a default** in the code. To change one, write it in an optional `quiztonic.toml` (`[models]`, `[generation]`, …); environment variables prefixed `QUIZTONIC_` still win over it.
- **A typo stops the startup** instead of being ignored.
- **An older `.env`** that copied every default: `./start.sh` offers to tidy it (`quiztonic config migrate`).

→ Reference: [configuration](configuration.md)

## Running it

- **Locally:** `./start.sh` (or `make start`) or `make run`; **in a container:** `docker compose up -d --build`.
- **On a server:** Docker Compose behind an HTTPS proxy, signed in with a password; step by step in [deployment.md](deployment.md#on-a-server).
- **Spend:** capped by your OpenRouter key's credit limit.
- **Logs:** JSON or readable console lines, each with a request and trace id, never document text.
- **Traces:** one LangSmith trace per quiz when `LANGSMITH_TRACING=true`, without document text by default (each text becomes its length).

→ Reference: [operations](operations.md); install guide: [deployment](deployment.md)

---

## The two benches

- **Quality bench:** 33 frozen documents; generates quizzes and measures delivery, correctness, quotes, coverage, level, cost and time. A `dev` split for tuning, a `test` split for milestones.
- **Reading bench:** how files are read, with no model, free and offline.
- **Cheapest first:** replay stored questions when only checking changes; run `smoke`, then `dev`, when generation changes.

→ For a visitor: [the evaluation in two minutes](../EVALUATION.md) · Reference: [the quality bench, explained](quality-bench.md) · [bench datasheet](../evals/datasets/bench-v1/README.md)

## Reading a result

- **Compare like with like:** same bench version, same tier, same profile.
- **Look at the interval,** not the point: a gap of a few points on one run is noise.
- **Every conclusion has a report** with a status line saying whether it still holds.

→ Reference: [evals/results/README.md](../evals/results/README.md) · runs listed in [HISTORY.md](../evals/results/bench-v1/HISTORY.md)

---

## Status

Versions, what is shipped, the default configuration, which bench runs are valid references, and the decisions still open.

→ [status.md](status.md)

## Decisions

Each lasting choice with its reason and the alternatives set aside: product decisions (`Dn`), design choices (`C-n`), repository decisions.

→ [decisions.md](decisions.md)

## Development

- `make install`, then `make lint typecheck test` before any push: about 2,000 tests, all offline (scripted models, fake embeddings, mocked HTTP).
- CI adds gitleaks and a Docker build; it runs on pull requests and on the `development` and `main` branches.
- Dependencies: permissive licences only.

→ [CONTRIBUTING.md](../CONTRIBUTING.md) · reference: [development](development.md#tests)

## Glossary

Passage, zone, slot, verifier, blind check, bench, tier, profile… explained simply.

→ [glossary](glossary.md)

## Research

Studies behind the choices, each opening with a status line: input formats, open-source OCR, benchmark strategy, guessability, cost levers, the easy-question quality phase, difficulty levels, citations, latency, LangSmith.

→ [research/](research/)

## Working with agents

The project is built with coding agents. Their rules are in the repository, so every session shares them: [AGENTS.md](../AGENTS.md) for any agent, imported by [CLAUDE.md](../CLAUDE.md), and the `benchmark` skill for measurements.
