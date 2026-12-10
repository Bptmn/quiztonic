# Architecture

How QuizTonic is built: its principles, the layers and their import rules, the repository tree, the path of a request, and the LangGraph graph that plans, writes, checks and replaces questions (state, runtime context, control objects, deadline, concurrency). For a short tour, read [the architecture in brief](README.md#the-architecture-in-brief) in the guide first.

> Identifiers: `F-n`, `N-n`, `Q-n` are in [product.md](product.md); `Dn` and `C-n` in [decisions.md](decisions.md).

## Principles

1. **A core independent of the transport (F-12).** All the logic lives in a Python library (`quiztonic.service`). The REST API, the measurement CLI and the future MCP server are only adapters around it.
2. **Deterministic first, the model second.** Everything code can check is checked by code before any model call: schema, literal quotes, focus, language, duplicates, coverage plan. It is cheaper, faster and reproducible.
3. **The model judges atomic facts; code aggregates.** The verifier gives a verdict per option and per criterion; code derives "exact key" and "question accepted" from them. A model is never asked to conclude by itself whether it is right.
4. **Bounded by construction.** Input caps, attempt budget, deadline, concurrency and timeouts are explicit, tested objects, not conventions.
5. **Everything is measured.** Each model call has a task, a real cost, a latency and a place in the trace. Evaluation metrics are computed on the same structures as the report returned to the integrator.

## Overview

```mermaid
flowchart LR
    subgraph Adapters
        API[FastAPI REST API]
        CLI[CLI: hash-key; measurement commands in a checkout]
        MCP[MCP server - after v1]
    end
    subgraph Core["Core: quiztonic"]
        SVC[QuizService]
        ING[Ingestion]
        IDX[In-memory index]
        GRAPH[LangGraph graph: plan, generate, verify, replace]
        REP[Quiz and report assembly]
    end
    subgraph External
        OR[OpenRouter: models and embeddings]
        LS[LangSmith: traces]
    end
    API --> SVC
    CLI --> SVC
    MCP -.-> SVC
    SVC --> ING --> IDX --> GRAPH --> REP
    GRAPH --> OR
    IDX --> OR
    SVC -.traces.-> LS
```

### Repository tree

```text
quiztonic/
├── README.md, AGENTS.md, CLAUDE.md, CONTRIBUTING.md, SECURITY.md, LICENSE (MIT)
├── pyproject.toml, uv.lock
├── Dockerfile, compose.yaml, .env.example, .dockerignore
├── Makefile                      # install, lint, typecheck, test, run, start, web-*, quality-*, reading-*
├── start.sh                      # ./start.sh or make start: asks the OpenRouter key once, opens /app ready to use
├── .pre-commit-config.yaml       # ruff, gitleaks
├── .github/workflows/ci.yml, pages.yml   # checks; landing page published to GitHub Pages
├── site/                         # landing page: index.html, its fonts and og.png, the link-preview image (C-65)
├── web/                          # the /app web app's source: React, TypeScript, Vite (C-67)
├── docs/                         # this documentation (index.md is the map)
├── src/quiztonic/
│   ├── config.py                 # Settings (pydantic-settings)
│   ├── service.py                # QuizService: the core's public entry point
│   ├── wiring.py                 # real wiring shared by the API (lifespan) and the measurement commands
│   ├── smoke.py                  # live check of the models: python -m quiztonic.smoke
│   ├── png.py                    # grayscale PNG (numpy and zlib) for OCR
│   ├── domain/                   # pure Pydantic models, no external dependency
│   │   ├── base.py               # FrozenModel, base of immutable values
│   │   ├── sources.py            # TextSource, FileSource, UrlSource: what the client sends
│   │   ├── api_keys.py           # client keys: generation, hash, verification
│   │   ├── sessions.py           # instance password: scrypt-derived key, signed session values (C-69)
│   │   ├── document.py           # Document, Page, Section, Passage
│   │   ├── options.py            # QuizOptions, distributions, focus
│   │   ├── quiz.py               # Question, Citation, Quiz
│   │   ├── report.py             # GenerationReport, CostBreakdown
│   │   ├── review.py             # web-app review records: ReviewSubmission, ReviewRecord (C-49)
│   │   ├── memory.py             # quiz memory: stored quiz, summary, attempt, scoring (F-42)
│   │   └── errors.py             # domain exceptions with a stable machine code
│   ├── ingestion/
│   │   ├── sources.py            # ingest(): source → Document; ingest_page(): web page → Document
│   │   ├── detect.py             # format of an upload, read from its content (ingestion.md)
│   │   ├── package.py            # DOCX, PPTX, ODT, ODP and EPUB archives: format, checks before any parser
│   │   ├── word.py               # DOCX read as Markdown with python-docx (F-39)
│   │   ├── powerpoint.py         # PPTX read slide by slide with python-pptx (F-39)
│   │   ├── opendocument.py       # ODT as Markdown, ODP slide by slide, with lxml (F-41)
│   │   ├── epub.py               # EPUB book as Markdown, chapters as sections (F-41)
│   │   ├── subtitles.py          # SRT and WebVTT subtitles as paragraphs of timed cues (F-41)
│   │   ├── image.py              # images as PNG pages for OCR, with Pillow (F-39, F-36)
│   │   ├── web.py                # web page read from its address, behind the SSRF guard (F-6)
│   │   ├── html.py               # main text of a web page or of pasted HTML, as Markdown (F-6)
│   │   ├── pdf.py                # pypdfium2 extraction, page by page; pages to read by OCR
│   │   ├── render.py             # image of a PDF page for OCR
│   │   ├── layout.py, lines.py   # line structure of a PDF page and of plain text
│   │   ├── normalize.py          # text normalization
│   │   ├── segment.py            # sections, passages, offsets
│   │   └── language.py           # FR/EN detection
│   ├── retrieval/
│   │   ├── embeddings.py         # OpenRouterEmbeddings (LangChain Embeddings interface)
│   │   └── index.py              # PassageIndex: numpy matrix and cosine similarity
│   ├── llm/
│   │   ├── port.py               # StructuredModel protocol
│   │   ├── openrouter.py         # ChatOpenRouter implementation, error classification
│   │   ├── upstream.py           # shared rule for OpenRouter statuses (402/403: credit limit)
│   │   ├── costs.py              # CostTracker (LangChain callback)
│   │   ├── hedge.py              # HedgedModel: hedged verification calls (C-52, C-54)
│   │   ├── cache.py              # response cache of the measurement commands (C-30), never the API
│   │   ├── catalog.py            # model validation at startup, CatalogMonitor (/v1/ready)
│   │   ├── ocr.py                # OCR of page images by a vision model (F-35)
│   │   ├── prompts.py            # loading and versioning of the templates
│   │   └── prompts/              # versioned templates (.md)
│   ├── generation/
│   │   ├── planner.py            # zones and slots (deterministic)
│   │   ├── schemas.py            # output schemas of the models
│   │   ├── generator.py          # generation node
│   │   ├── checks.py             # deterministic prechecks
│   │   ├── stems.py              # inverted stems (French and English lexicons), a precheck
│   │   ├── grid.py               # hard-question grid and its precheck (C-53)
│   │   ├── quotes.py             # quote resolution and optional extension to sentences (C-51)
│   │   ├── verifier.py           # verification node and aggregation
│   │   ├── blind.py              # blind check of undeterminable options
│   │   ├── nodes.py              # steps and routers of the slot subgraph
│   │   ├── runtime.py            # runtime context: budget, deadline, collector
│   │   ├── graph.py              # parent graph and slot subgraph
│   │   └── assemble.py           # final quiz and report
│   ├── storage/
│   │   └── quizzes.py            # QuizStore: the quiz memory in one SQLite file (F-42, C-66)
│   ├── api/
│   │   ├── app.py                # FastAPI factory, lifespan, opens the quiz memory
│   │   ├── deps.py               # FastAPI dependencies (settings, service, catalog, quiz memory)
│   │   ├── webapp.py             # web app: GET /app and its screens, assets, fonts
│   │   ├── docs.py               # /docs and /redoc with their scripts at exact versions
│   │   ├── static/app/           # its committed build (from web/, C-67)
│   │   ├── static/fonts/         # its typefaces (OFL), served at /app/fonts/ (C-63)
│   │   ├── review.py             # web app review mode: POST /app/reviews (C-49)
│   │   ├── limits.py             # BodyLimitMiddleware (request body cap)
│   │   ├── routes.py             # /v1/quizzes, /v1/quizzes/from-file, health, ready; stores each quiz
│   │   ├── memory.py             # quiz memory routes: list, read, delete, attempts (F-42)
│   │   ├── schemas.py            # API DTOs of the requests; the response is the domain QuizResult plus its id
│   │   ├── auth.py               # client key or session cookie: gate before the body, route dependency, same-origin check
│   │   ├── session.py            # browser sessions: GET/POST/DELETE /v1/session, sign-in limit (C-69)
│   │   ├── disconnect.py         # cancels a quiz whose client disconnected
│   │   ├── problems.py           # RFC 9457 errors
│   │   └── middleware.py         # request_id, access logs, 500 response
│   ├── observability/
│   │   ├── logging.py            # structlog JSON (readable on a terminal)
│   │   └── tracing.py            # LangSmith metadata, run_id
│   └── cli/
│       ├── __init__.py           # Typer: hash-key; adds the measurement commands in a checkout
│       ├── tracing.py            # LangSmith tracing of the commands: off by default, --langsmith
│       └── measure/              # measurement commands, outside the Docker image (C-25, C-37)
│           ├── quality.py, reading.py   # quality bench (quiztonic quality), reading bench (reading)
│           ├── replays.py, ocr.py       # replays of recorded questions, ocr-check
│           ├── baseline.py, judge.py, annotate.py, belebele.py   # quality-bench tooling
│           ├── reviews.py        # quiztonic reviews summary: the owner's reviews (C-49)
│           ├── costs.py          # spending of the measurements: --judge, response cache (C-30)
│           └── common.py         # options and helpers shared by the measurement commands
├── evals/
│   ├── datasets/bench-v1/        # frozen quality bench (C-25); corpus/: reading bench (C-37)
│   ├── bench/                    # quality-bench tooling: run, compare, stats, annotation, baselines
│   ├── corpus/                   # reading-bench tooling: fetch, check, synthetic files
│   ├── runner.py, judge.py, metrics.py, report.py   # runner: per-document evaluator
│   ├── replay.py, answer.py, blind.py, key_rules.py, retrieval.py, ocr.py   # replays and checks
│   ├── anchoring.py, candidates.py   # anchoring indicator, candidate questions of the replays
│   ├── benchmark/                # reports of the retired eval suites (history)
│   └── results/                  # versioned reports
└── tests/
    ├── unit/, graph/, api/
    ├── support/                  # shared test doubles and helpers: fakes.py (scripted models,
    │                             # embeddings), service.py (a QuizService from them), cli.py, and builders per area
    └── fixtures/                 # small royalty-free PDFs and texts
```

### Layering rule

`domain` depends on nothing; `ingestion`, `retrieval` and `llm` depend on `domain`; `generation` depends on those three; `service` orchestrates; `storage` (the quiz memory, F-42) depends on `domain` only; `api` depends only on `service`, `storage`, `domain` and `wiring`, the composition root that builds the real dependencies. Every layer may use `config`, `observability.logging` and `png`. Further details:

- `retrieval` may use `llm`: the embeddings adapter is a model call and shares cost tracking, the response cache and error classification;
- `storage` stays out of `service` and the graph: generation knows nothing of the quiz memory, the API stores the quiz it delivers (`api/routes.py`) and the lifespan opens the store, so the measurement commands never write to it;
- `observability.tracing` sits at the level of `service`: a trace's metadata names prompt versions and costs;
- `smoke` (live check) renders the real prompts: it sits above `generation`;
- the product command line (`cli`) has `hash-key` and `config` (check and tidy the configuration, [configuration.md](configuration.md#tidying-an-older-env)) only. The measurement commands (`cli.measure`: benches, replays, checks) measure the internal packages and may therefore use them (`generation`, `ingestion`, `llm`, `wiring`), but nothing in the product imports them. They run the code of the `evals/` folder, which the installed package does not ship: `cli` adds them only if the checkout the package is installed from (editable install, `uv sync`) contains `evals/`, never from the current directory. The Docker image therefore has only `hash-key` and `config`.

CI checks the rule with `tests/unit/test_layers.py`, which reads the imports with `ast`, without any dependency; `tests/unit/test_cli_package.py` checks that a copy of the package without `evals/` has only `hash-key`.

## Request flow

```mermaid
sequenceDiagram
    participant C as Integrator
    participant A as API
    participant S as QuizService
    participant I as Ingestion
    participant X as Index
    participant G as Graph
    participant O as OpenRouter
    C->>A: POST /v1/quizzes/from-file (file + options)
    A->>A: auth, validation, request_id, trace_id
    A->>S: generate(source, options, request_id, trace_id)
    S->>I: extraction (thread): page text, images of the pages to read
    opt pages without usable text (F-35)
        S->>O: OCR page by page ("ocr" model, in parallel, own budget)
    end
    S->>I: Document (text, pages, passages)
    S->>X: build (passage embeddings)
    X->>O: POST /embeddings (in batches)
    S->>G: ainvoke(state, context, run_id=trace_id)
    G->>G: plan (zones and slots)
    par one slot per question
        G->>O: generate ("generation" model)
        G->>G: prechecks
        G->>O: verify ("verification" model)
    end
    G->>G: replan (replacements) or finalize
    S-->>A: QuizResult (quiz + report)
    A->>A: quiz memory: store it under the key (F-42)
    A-->>C: 200 JSON (quiz, report, id)
```

The service creates the deadline when the request is received: ingestion (OCR included) and indexing use the same time budget as generation.

## The graph

Orchestration uses LangGraph 1.x.

### Structure

```mermaid
flowchart TD
    START((start)) --> plan
    plan -->|Send × slots| solve_slot
    solve_slot --> replan
    replan -->|Send × replacements| solve_slot
    replan --> finalize
    finalize --> END((end))

    subgraph solve_slot [solve_slot subgraph]
        g[generate] --> pc[precheck]
        pc -->|failure| d{attempt possible?}
        pc -->|ok| v[verify]
        v -->|accepted| acc[accept]
        v -->|key confirmed, option undeterminable| b[blind_check]
        b -->|no other defensible option| acc
        b -->|other defensible option| d
        v -->|rejected| d
        d -->|yes| g
        d -->|no| fail[give_up]
        acc -->|duplicate| d
    end
```

- **Parent graph:** `plan` → fan-out `Send("solve_slot", {"slot": s})` for each slot → `replan`. LangGraph runs `replan` only once every slot of the wave has finished. `replan` starts a wave of replacements through `Send`, or moves on to `finalize`. A wave holds at most as many slots as there are attempts left in the budget: a replacement that could not start would inflate `report.replacements`. The first failed slots, in the order of their ids, are replaced.
- **`solve_slot` subgraph:** a compiled graph used as a node. Each step (generation, precheck, verification, blind check) is a visible step in the LangSmith trace. `blind_check` runs only when the verifier confirms the key without being able to decide on at least one option ([verification.md](verification.md#blind-check)).
- **No checkpointer:** a request is a single, stateless run (D2, N-12); the quiz memory keeps the delivered quiz, outside the graph (F-42).

### State and context

| Item | Where | Content |
|---|---|---|
| Parent state | `TypedDict` | `slots_pending`, `results: Annotated[list[SlotResult], operator.add]`, `wave` |
| Slot state | `TypedDict` (`SlotState`, `nodes.py`) | `slot`, `attempt`, `candidate`, `citations`, `evidence_ids`, `undetermined`, `failures` (accumulated reasons), `history`, `feedback`, `upstream_errors`, `blind_checks`, `blind_failures`, `step_ok` (routing), `results` |
| Runtime context | `context_schema` (dataclass), passed by `graph.ainvoke(..., context=...)` | `GenerationContext` (`runtime.py`): `document`, `index`, `options`, `models` (per task), `budget`, `deadline`, `collector`, `settings`, among others (`language`, `zones`, `focus_ids`, `rng`, `first_candidates`…) |

- Objects that cannot be serialized (index, models, budget, collector) live in the context, not in the state. This is the intended use of `Runtime[Context]` in LangGraph 1.x.
- The `solve_slot` subgraph also declares the `results` key (same `operator.add` reducer): through it each slot returns its `SlotResult` to the parent graph. The subgraph's other keys stay private.
- The `CostTracker` and the trace metadata go in the configuration of `graph.ainvoke` (`callbacks`, `metadata`, `tags`, `run_id`, `max_concurrency`): LangChain propagates them to every node and every child model call.

### Control objects

In `generation/runtime.py`:

- **`AttemptBudget`:** global budget of generation attempts (default 2 × N, F-16). `try_acquire()` is called before each generation. The test and the increment are guarded by a `threading.Lock`: the graph's routers are `async` functions (run on the event loop), but a synchronous router would run in LangGraph's thread pool and make "test then increment" non-atomic. Parallel waves thus respect the budget strictly.
- **`Deadline`:** a monotonic time limit. `remaining()` decides whether to start an attempt (at least `min_attempt_s` must remain, [configuration.md](configuration.md)) and bounds the timeout of each model call.
- **`ResultCollector`:** records each question **as soon as it is accepted**, and holds duplicate detection (an asyncio lock, since it awaits an embedding). If the deadline is crossed abruptly, the partial quiz is assembled from the collector, and no accepted question is lost.

### Three-level deadline

F-16, N-8.

1. **Cooperative:** a slot does not start an attempt when the remaining time is not enough, nor when it is zero, even with `min_attempt_s` at 0; `replan` does not start a wave after the deadline.
   - **No model call starts once the deadline has passed**: neither the verification nor the blind check of a question generated too late, nor the own call of a slot whose batched call failed (C-38). The step fails as `timeout`, the candidate stays in the slot's history, and this failure does not count against the provider.
   - Each call gets as timeout the shorter of its own timeout and the remaining time: if it expires after the deadline has passed, the deadline cut it, and it does not count as a provider error either for the 422/503 choice (Q-5).
   - Only provider failures can therefore turn a quiz without any question into a 503; a quiz without any question at the deadline is a 422 `no_valid_question`, whose message says the deadline ended generation.
   - The verifier's search for evidence passages (an embeddings call) is also bounded by the remaining time.
2. **Per node:** `timeout=TimeoutPolicy(run_timeout=…)` on the nodes that call a model (LangGraph ≥ 1.2), as a safety net above the adapter's own timeout: `llm_timeout_s + 15 s` for `generate` and `verify`, `blind_timeout_s + 15 s` for `blind_check`. `build_graph(settings)` therefore receives the settings, since these timeouts are fixed at `add_node`. A `NodeTimeoutError` is caught by an `error_handler` declared in `add_node(error_handler=…)`: it counts as a failed attempt, and as a provider error for the 422/503 choice (Q-5).
3. **Safety net:** `QuizService` wraps the run in `asyncio.timeout(remaining + 5 s)`, that is the absolute deadline plus 5 s. If this net fires, the quiz is assembled from the collector with the reason `deadline_exceeded`.

**Before the graph:** building the index (embeddings calls and their retries) is bounded by the remaining time **minus `min_attempt_s`**. Finished later, it would start a graph where no attempt can start, hence a 422 `no_valid_question` that would blame the document for the provider's slowness; past this bound, the request answers 503 `upstream_unavailable`.

### Concurrency and retries

- **`max_concurrency`** (top-level configuration key at invocation) caps the graph's parallel tasks.
  - Default: 20, the size of the largest quiz (`QuizOptions.count` ≤ 20), so that the whole first wave starts at once *(C-52)*.
  - At 10, the last ten questions of a 20-question quiz waited about 26 s for a free place, and those documents had the bench's worst time in nearly half the runs ([research/latency.md](research/latency.md), §3.3.1).
  - Adjustable to OpenRouter's rate limits.
- **Hedging of stuck verifications** *(C-52, C-54; on by default at 20 s, 0 turns it off)*: with `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S` (in seconds), the verification model is wrapped in `HedgedModel` (`llm/hedge.py`).
  - A call that has not answered after this delay is sent a second time, identical; the first valid answer wins and the other request is cancelled (hedged request, Dean and Barroso, *The Tail at Scale*).
  - The copy gets the time left before `llm_timeout_s` and is not sent if less than 5 s remain.
  - A failure before the delay stays a failure (no retry); after it, the attempt fails only if both requests fail.
  - Calls marked `batch` are never hedged.
  - Only verification is hedged: about 1 % of its calls never answer before the 60 s timeout, while 99.5 % answer in under 20 s; slow writing calls are slow because they write a lot, and a copy would cost as much as the original ([research/latency.md](research/latency.md), §3.3.2).
  - Each hedge writes `hedge_fired` and `hedge_settled` to the logs, without content; the cancelled request is not counted by the `CostTracker`, like a call cut by its timeout.
- **Network retries:** `max_retries=2` at the `ChatOpenRouter` client, with backoff (N-10); embeddings are retried the same way (2 retries, backoff 0.5 s then 1 s, [retrieval.md](retrieval.md#embeddings)). No LangGraph `RetryPolicy` on the same nodes, so retries do not multiply. An invalid output is not retried by the client: it is a failed attempt that goes through the regeneration loop (N-11).
