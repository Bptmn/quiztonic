# Decisions

The lasting choices still in force, each with its reason and the alternatives set aside. A choice is recorded here when it has a lasting reason or a rejected alternative; how it works and its measurements are on the part's reference page, and its history in `history.md` (pending, batch 1) and Git. A decision that changed is written in its latest form, dated by when it was taken and last changed.

Identifiers are stable and cited from code, tests and reports:

- **`D-n`**: product decisions (formerly PRD §11);
- **`C-n`**: design choices (formerly DESIGN §22);
- repository decisions have no number: they are headings in the first section.

On a branch, a new design choice is written `C-new`; it gets its number in the last commit, after merging the base branch, since parallel branches would otherwise take the same number.

> [!NOTE]
> **Skeleton.** The repository decisions below are complete. The `D-n` and `C-n` entries have their English title and topic; their reason and rejected alternatives are still in French in [PRD.md §11](../PRD.md) and [DESIGN.md §22](../DESIGN.md), and are translated here in batch 1 of the [migration](migration.md). Each table row then becomes a `### C-n — title` section under its topic, with *Decided …, last changed …*, the decision, the alternatives set aside and the reason.

## Repository and way of working

### Published as is, history kept

*2026-12-07.*

The repository goes public with its full history rather than a fresh single commit: an audit found no secret and no personal data in the history worth a rewrite, and rewriting a shared history means a forced push. `main` becomes the default branch and changes only through a pull request with green CI. There is no hosted public instance: testers clone the repository and pay their own model calls with their own OpenRouter key, so no one's documents go through a server run by the project, and no open endpoint has to be defended against abuse. Audit and settings: [OPEN_SOURCE.md](OPEN_SOURCE.md).

### Everything in English

*2026-12-07.*

Code, comments, tests, commit messages and every document in the repository are in English, so that anyone who finds the project can read all of it. The product still handles French and English documents, and the benchmark's documents keep their own language: they are data, not documentation. The former French documents are being translated ([migration.md](migration.md)); the French copies of the README and the tester guide were dropped rather than kept in step.

### Documentation in two tiers

*2026-12-07.*

- **A guide for people, exhaustive pages for agents.** [`docs/README.md`](README.md) is the page a person reads, short sections with links; the reference pages keep every detail, because the agents that work on the project do better with the many details a classic developer documentation leaves out. [`docs/index.md`](index.md) is the agents' map, which `AGENTS.md` sends them to first.
- **Each fact on one page,** linked from the others: facts written twice drift apart.
- **Topic pages rather than two large documents.** The former PRD and DESIGN, over 1,700 lines together, are split into one page per part, so that a task opens only what it needs. Identifiers (`F-n`, `N-n`, `D-n`, `C-n`, `Q-n`) stay as they are.
- **The README presents the project, not its author:** what it does, how it works, how quality is measured with its weak points, how to run it, how it is secured.

### Rules for agents in the repository, generic

*2026-12-07.*

Agent sessions share only what is committed, so the working rules live in `AGENTS.md` (read by most coding agents) and `CLAUDE.md` imports it, so a rule changes in one place. They hold what serves any contributor: commands, architecture rules, conventions, the paid-command policy, the frozen benchmark. One contributor's own preferences (language of their chat replies, currency, personal trackers) stay in their own agent memory or untracked files, never in the tree.

### Measured before decided

*2026-12-03, last changed 2026-12-07.*

Quality decisions (prompts, models, verifier, generation settings) rest on the frozen quality bench, with the cheapest measurement first (replays of stored questions, then a `smoke` run, then `dev`), a decision rule written before the run, and a report with a status line for each conclusion. Paid runs state their estimated cost first.

## Product decisions (`D-n`)

| ID | Decision (English title) | Body |
|---|---|---|
| D1 | Synchronous API, a single JSON response, no streaming | *pending, batch 1* |
| D2 | One-shot, no persistence: an in-memory passage index per request | *pending, batch 1* |
| D3 | Generation from a coverage plan; similarity search serves verification | *pending, batch 1* |
| D4 | Replace a question that keeps failing, within a bounded budget | *pending, batch 1* |
| D5 | LangSmith for observability and evaluation | *pending, batch 1* |
| D6 | Static API keys from the environment, rate and concurrency limits | *pending, batch 1* |
| D7 | A verifier from another family than the generator, and a blind solver from a third | *pending, batch 1* |
| D8 | No UI in v1, but a core ready for one | *pending, batch 1* |
| D9 | Single- or multiple-answer questions, the key always a list | *pending, batch 1* |
| D10 | Python 3.14 | *pending, batch 1* |
| D11 | Static routing per task, configurable | *pending, batch 1* |
| D12 | OpenRouter as the single gateway to models, models chosen by benchmark | *pending, batch 1* |
| D13 | OCR by a vision model through OpenRouter, page by page, only for pages without a text layer | *pending, batch 1* |
| D14 | MVP first, then iterations (P0 = MVP, P1 = v1) | *pending, batch 1* |
| D15 | Questions on the document's important content, not required to be unique to it | *pending, batch 1* |

## Design choices (`C-n`)

### Ingestion

| ID | Choice (English title) | Body |
|---|---|---|
| C-1 | pypdfium2 for PDFs | *pending, batch 1* |
| C-2 | py3langid (full model; French and English kept, the rest "other") | *pending, batch 1* |
| C-22 | Format detection by an in-house signature detector | *pending, batch 1* |
| C-23 | python-docx and python-pptx (MIT) for DOCX and PPTX | *pending, batch 1* |
| C-24 | OCR by a vision model, page by page, through OpenRouter | *pending, batch 1* |
| C-32 | PDF line structure from the geometry PDFium gives | *pending, batch 1* |
| C-33 | Plain-text line structure from rules on line lengths, without geometry | *pending, batch 1* |
| C-36 | OCR of PDF pages without a usable text layer, routed by a page audit | *pending, batch 1* |
| C-40 | Reading DOCX and PPTX: archive bounded before any parser | *pending, batch 1* |
| C-41 | Uploaded images are a page without a text layer, read by OCR | *pending, batch 1* |
| C-42 | Web pages by address, with in-process SSRF checks | *pending, batch 1* |
| C-46 | Subtitles, EPUB books and OpenDocument | *pending, batch 1* |
| C-47 | Caps against hostile inputs for the formats that predate F-41 | *pending, batch 1* |

### Index and plan

| ID | Choice (English title) | Body |
|---|---|---|
| C-3 | In-house embeddings adapter | *pending, batch 1* |
| C-4 | numpy matrix and cosine similarity in `PassageIndex`, carried by the LangGraph context | *pending, batch 1* |
| C-5 | Deterministic coverage plan in equal zones | *pending, batch 1* |

### Graph and runtime

| ID | Choice (English title) | Body |
|---|---|---|
| C-6 | A `StructuredModel` port between the graph and LangChain | *pending, batch 1* |
| C-8 | Replacement in waves for the MVP | *pending, batch 1* |
| C-13 | The credit limit is not retried and stops the whole run (`credit_limit_reached`) | *pending, batch 1* |
| C-14 | Async graph routers and a budget guarded by `threading.Lock` | *pending, batch 1* |
| C-15 | A model-call timeout counts as a provider failure when choosing 422 or 503 | *pending, batch 1* |
| C-16 | Real wiring shared in `wiring.py` (API and measurement CLI) | *pending, batch 1* |
| C-18 | History of each slot's failed attempts (`AttemptRecord`) | *pending, batch 1* |
| C-52 | The whole first wave of the largest quiz at once (`max_concurrency` 10 → 20) | *pending, batch 1* |
| C-54 | Hedged verification calls on by default, at 20 s | *pending, batch 1* |

### Generation

| ID | Choice (English title) | Body |
|---|---|---|
| C-12 | A shared difficulty rubric: the generator sees the three levels, the verifier and the judge only the target level | *pending, batch 1* |
| C-17 | Reasoning effort per task (`QUIZTONIC_REASONING__*`), empty by default | *pending, batch 1* |
| C-20 | Regeneration feedback, justifications and rubric left unchanged after the 2026-12-01 round | *pending, batch 1* |
| C-27 | Reversed stems forbidden: generation rule 11 and a deterministic precheck | *pending, batch 1* |
| C-31 | "Rival answer" distractors: generation rules 2 and 7 rewritten | *pending, batch 1* |
| C-38 | Cost levers: slot-free system instructions with a prompt-cache breakpoint, optional batched generation | *pending, batch 1* |
| C-43 | Wrong-option levers for easy questions, off | *pending, batch 1* |
| C-48 | Three difficulty levels defined by what the learner does, with checkable marks | *pending, batch 1* |
| C-53 | Hard-question grid, optional and off | *pending, batch 1* |
| C-55 | Deciding-quotes rule, on by default | *pending, batch 1* |

### Verification

| ID | Choice (English title) | Body |
|---|---|---|
| C-10 | The model gives atomic verdicts, code aggregates them | *pending, batch 1* |
| C-11 | The "several answers" mention is added by the assembly | *pending, batch 1* |
| C-26 | Rule (b): an undeterminable distractor no longer rejects a question alone; a blind solver from a third family decides | *pending, batch 1* |
| C-44 | Best-effort duplicate check: accepted with a warning when it cannot run | *pending, batch 1* |
| C-50 | Faithfulness judged on quotes alone, optional and off | *pending, batch 1* |
| C-51 | Quotes widened to whole sentences, optional and off | *pending, batch 1* |

### Models, costs and observability

| ID | Choice (English title) | Body |
|---|---|---|
| C-7 | Real cost in the report and the root run's metadata, and in every model call's `usage_metadata` | *pending, batch 1* |
| C-29 | One LangSmith trace per quiz; measurement commands untraced unless `--langsmith` | *pending, batch 1* |
| C-56 | OpenRouter's cost sent to LangSmith on every model call, and a configuration fingerprint in every trace | *pending, batch 1* |
| C-57 | Document text masked in traces by default (`QUIZTONIC_TRACE_CONTENT=masked`); the full text is an option | *pending, batch 1* |
| C-58 | Recorded quality-bench runs mirrored into LangSmith experiments (`quiztonic quality publish`), without regeneration | *pending, batch 1* |

### API

| ID | Choice (English title) | Body |
|---|---|---|
| C-9 | Two endpoints, JSON and multipart | *pending, batch 1* |
| C-49 | Review mode on the test page: the owner's judgements, saved locally | *pending, batch 1* |

### Measurement

| ID | Choice (English title) | Body |
|---|---|---|
| C-19 | Compare series of 3 runs (`--repeat 3`) on the cost per delivered question | *pending, batch 1* |
| C-21 | Benchmark one factor at a time, under the PRD v1 guardrails; replay the verifier on stored candidates | *pending, batch 1* |
| C-25 | A frozen benchmark: one folder per major version, files pinned by SHA-256 | *pending, batch 1* |
| C-28 | Calibration of the evaluation judge | *pending, batch 1* |
| C-30 | Cheaper measurements: judge on demand, response cache | *pending, batch 1* |
| C-34 | Every bench run pins the text it read; replays and comparisons refuse a different text | *pending, batch 1* |
| C-35 | A "single LLM" baseline: one call per whole document, same options and rules | *pending, batch 1* |
| C-37 | Two benches named by what they test: the quality bench and the reading bench | *pending, batch 1* |
| C-39 | Request profiles for the quality bench (`--profile easy-single`…) | *pending, batch 1* |
| C-45 | Indicators of the "easy" definition: anchoring in every report, cited-sentence answering on demand | *pending, batch 1* |
