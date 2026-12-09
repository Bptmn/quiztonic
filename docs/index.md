# Index

The agents' map of the project: what each documentation page is for, how the code is laid out, and where to look for a given task. An agent reads this page first, then opens only the pages its task needs. A person starts from the [guide](README.md), which explains each part and links to its page.

## The documentation

Two tiers, with the same names:

- **The guide**, [`docs/README.md`](README.md), written for a person: each part explained in a few lines, with links to its reference page.
- **The reference pages**, one per part, exhaustive on purpose: every mechanism, setting, measurement and reason, because agents do better with the details a classic developer documentation leaves out.

Each fact lives on one page; other pages link to it rather than repeat it.

| Page | What it is for | Open it to |
|---|---|---|
| [README.md](README.md) | The guide: the whole project for a person, one section per part, each linking to its reference page | Get the big picture, or the summary of a part |
| [index.md](index.md) | This map | Find the page or the folder a task needs |
| [status.md](status.md) | Where the project stands: versions, what is shipped, default configuration, valid bench references, pending decisions | Know the current defaults and references before changing or measuring anything |
| [decisions.md](decisions.md) | Every lasting choice with its reason and rejected alternatives: product decisions (`Dn`), design choices (`C-n`), repository decisions | Know why something is so, or record a new choice |
| [product.md](product.md) | Requirements (`F-n`, `N-n`), users, success metrics, open questions (`Q-n`), phases | Check what a feature must do, or the target a measurement is read against |
| [architecture.md](architecture.md) | Principles, layers and their import rules, repository tree, request flow, the LangGraph graph (state, context, deadline, concurrency) | Place a module, follow a request, change the graph |
| [ingestion.md](ingestion.md) | Every input format, PDF text layer and OCR routing, normalization, sections and passages, language, caps, web pages and their SSRF guard | Add or fix a format, change a cap |
| [retrieval.md](retrieval.md) | Embeddings, the per-request passage index, the three uses of search, the coverage plan | Change the index, duplicate detection or the planner |
| [generation.md](generation.md) | Generator input and output schema, difficulty levels, prompts, generation settings | Change a prompt, a level or a generation setting |
| [verification.md](verification.md) | Deterministic prechecks, the LLM verifier, aggregation in code, blind check, duplicates, assembly | Change a check, a verifier rule or the assembly |
| [models-and-costs.md](models-and-costs.md) | Model port, routing per task, catalog validation, data policy, cost tracking, cost and latency figures | Change a model, a provider setting, cost accounting |
| [api.md](api.md) | Endpoints, request and response, the quiz memory, RFC 9457 errors, client keys, the `/demo` web app and its review mode | Add or change a route, an error code, what is stored, what the web app calls |
| [configuration.md](configuration.md) | Every `QUIZTONIC_*` variable, its default and its effect | Add or change a setting |
| [operations.md](operations.md) | Running the service: start, client keys and rotation, OpenRouter spend cap, LangSmith traces, logs, limits, response cache, updates | Run, deploy or observe the service |
| [development.md](development.md) | Tests and their doubles, CI, tooling, working on the web app, dependencies, P1 anchor points, build order, early risks | Run the checks, change the web app, add a dependency, write a test |
| [quality-bench.md](quality-bench.md) | The quality bench and the reading bench: why frozen, splits, tiers, metrics, how to read and compare a run, commands, reference results, limits | Measure a change, compare runs, read a report |
| [glossary.md](glossary.md) | The project's terms (passage, zone, slot, verifier, bench…) | Name a concept the way the code does |
| [history.md](history.md) | The changelog: version history of the former PRD and DESIGN, the MVP review | Know when and why a behaviour changed |
| [OPEN_SOURCE.md](OPEN_SOURCE.md) | Making the repository public and getting it tried: the publication decisions, blockers, security checks before opening, the GitHub settings left to the maintainer | Prepare or check the publication, or anything a public repository changes |
| [tester-guide.md](tester-guide.md) | Step-by-step guide for a non-developer: OpenRouter key, run the demo, review mode, send feedback without sharing documents | Try QuizTonic, or send someone the link |
| [research/*.md](research/) | Studies, each opening with a status line: formats, OCR, benchmark strategy, guessability, cost levers, quality phase, difficulty levels, citations, latency, LangSmith… | Know what was tried, measured and concluded on a topic |
| [archive/](archive/) | The project reviews of 2026-12-04 and 2026-12-08, and the publication audit once the repository is public (until then [OPEN_SOURCE.md](OPEN_SOURCE.md), still in use): history only, never re-executed | Trace an old decision back to its work |

Outside `docs/`:

- `README.md`: the project for a visitor (what it does, how it works, how quality is measured, quick start, security, documentation). `SECURITY.md`: reporting a vulnerability. `CONTRIBUTING.md`: what an issue and a pull request need.
- `AGENTS.md`: how any coding agent works on the repository: commands, architecture rules, conventions, Git, paid commands. `CLAUDE.md` imports it for Claude Code. `.claude/skills/benchmark/`: the measurement procedure, a project skill.
- `evals/datasets/bench-v1/README.md`: the quality bench's datasheet (frozen; release 1.2.1 translated its docs). `evals/datasets/corpus/README.md`: the reading bench's corpus.
- `evals/results/`: measurement reports, generated by the measurement commands, and the conclusion documents (`COST.md`, `BENCHMARK.md`, `TUNING.md`, `bench-v1/HISTORY.md`…), indexed by `evals/results/README.md`.
- `.env.example`: the secrets a user sets, nothing else; every other setting has its default in `config.py` and can be changed in an optional `quiztonic.toml` ([configuration.md](configuration.md#settings-file)). `compose.yaml` and `Dockerfile`: the container. `start.sh`: `make demo`.
- `site/`: the landing page, published by `.github/workflows/pages.yml` (C-65).
- `web/`: the source of the `/demo` web app (React, TypeScript, Vite); its build is committed in `src/quiztonic/api/static/app/` ([development.md](development.md#web-app)).

## The architecture in brief

- **Request flow:** `api/routes.py` → `QuizService.generate` (`service.py`) → ingestion → passage index → LangGraph graph → assembled quiz with a `GenerationReport` (cost, coverage, warnings).
- **Layers** (checked by `tests/unit/test_layers.py`): `domain` depends on nothing; `ingestion`, `retrieval` and `llm` depend on `domain`; `generation` on those three; `service` orchestrates; `storage` (the quiz memory) depends on `domain` only; `wiring` builds the real dependencies; `api` uses `service`, `storage`, `domain` and `wiring`. A new top-level module needs a layer there.
- **The graph:** `plan` (N equal zones for N questions, deterministic and seeded) → one `Send("solve_slot")` per slot (generate → prechecks → verify → blind check → accept or regenerate) → `replan` (replacement waves) → finalize. Objects that cannot be serialized live in the LangGraph runtime context (`GenerationContext`), not in the state.
- **Models** are routed per task through OpenRouter; generation and verification must come from different families.
- **The product CLI** has `hash-key` and `config` only; the measurement commands live in `cli/measure/` and exist only in a checkout that holds `evals/`, so the Docker image has none.

## Layout

```
src/quiztonic/
  domain/        models and errors shared by every layer: sources, Document, passages, options,
                 Quiz, GenerationReport, review records, stored quizzes and attempts (memory.py),
                 client keys (api_keys.py), stable error
                 codes (errors.py)
  ingestion/     sources.py (entry), detect.py (format by content), ooxml.py (ZIP-based files:
                 checks before any parser), one reader per format (pdf, word, powerpoint,
                 opendocument, epub, subtitles, image, html, web), normalize.py (NFKC), layout.py and lines.py (line structure), segment.py
                 (sections and passages), language.py (FR/EN), render.py (pages to images for OCR)
  retrieval/     embeddings.py (OpenRouter embeddings adapter), index.py (PassageIndex)
  llm/           port.py (StructuredModel), openrouter.py, upstream.py (OpenRouter statuses,
                 credit limit), catalog.py (startup validation), costs.py (CostTracker), hedge.py
                 (hedged verification calls), ocr.py, cache.py (response cache for measurements),
                 prompts.py and prompts/ (versioned Markdown prompts; rules/ and verify/ fragments)
  generation/    graph.py (parent graph and solve_slot), nodes.py, planner.py, generator.py,
                 checks.py (deterministic prechecks), verifier.py, blind.py, quotes.py, grid.py,
                 assemble.py, runtime.py (budget, deadline, collector), schemas.py
  observability/ logging.py (structlog, request and trace ids), tracing.py (LangSmith)
  storage/       quizzes.py (QuizStore: the quiz memory in one SQLite file)
  api/           app.py (create_app), deps.py, routes.py, memory.py (quiz memory routes),
                 schemas.py (request DTOs), auth.py (client keys), limits.py, middleware.py,
                 problems.py (RFC 9457), demo.py and static/ (/demo: the web app's build, fonts),
                 review.py (review mode)
  cli/           product CLI (hash-key); tracing.py (--langsmith); measure/ the measurement
                 commands, added only when the checkout holds evals/
  service.py     QuizService: ingestion → index → graph → quiz
  wiring.py      builds the real dependencies once (httpx clients, catalog, models, embeddings)
  config.py      every QUIZTONIC_* setting (pydantic-settings)
  smoke.py       live check of the configured models (paid, a few cents)
  png.py         grayscale PNG encoder for OCR (usable by every layer)
evals/           measurement code: bench/ (quality bench: run, compare, stats, manifest,
                 annotation, judge calibration, baselines), corpus/ (reading bench), runner.py
                 (per-document evaluator), report.py, metrics.py, replay.py, answer.py, blind.py,
                 key_rules.py, judge.py, ocr.py, retrieval.py, anchoring.py, candidates.py;
                 benchmark/ (reports of the retired eval suites)
  datasets/      bench-v1/ (frozen quality bench), corpus/ (reading bench files)
  results/       reports and conclusion documents (versioned)
tests/           unit/, graph/ (scripted graph runs), api/ (httpx.ASGITransport, OpenAPI snapshot),
                 support/ (fakes.py, service.py, cli.py, tracing.py, office.py, open_formats.py,
                 timing.py), fixtures/ (make_pdfs.py)
web/             the /demo web app: src/ (App.tsx, views/, lib/, api/ with the generated schema.ts,
                 test/), package.json and package-lock.json, vite.config.ts; built into api/static/app/
docs/            this documentation; research/ (studies, with their scripts/, prompts/,
                 fixtures/ and results/), archive/ (history)
.github/         workflows/ci.yml (lint, types, tests, web app, gitleaks, docker build), issue and PR
                 templates, dependabot.yml
.claude/         settings.json (denies the agent's file tools on .env), skills/benchmark/
```

## Where to look, by task

| Task | Open |
|---|---|
| Change a prompt, a model or a generation setting | `generation.md`, `models-and-costs.md` (default models), [status.md](status.md) (measured configuration), then measure: `quality-bench.md` and the `benchmark` skill |
| Add an input format | `ingestion.md`, `tests/fixtures/`, then `make reading-check` |
| Add an API route or error | `api.md`, `domain/errors.py`, then refresh the OpenAPI snapshot |
| Add a setting | `config.py` (with its default), `configuration.md` (its row and default) |
| Change the web app | `development.md` (web app), `api.md` (demo page), `web/`, then `make web-check web-build` |
| Record a design choice | [decisions.md](decisions.md) (new `C-n`; write `C-new` on a branch) |
| Understand a measurement | `evals/results/README.md`, `quality-bench.md` |
