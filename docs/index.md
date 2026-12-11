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
| [api.md](api.md) | Endpoints, request and response, the quiz memory, RFC 9457 errors, client keys, the `/app` web app and its review mode | Add or change a route, an error code, what is stored, what the web app calls |
| [configuration.md](configuration.md) | Every `QUIZTONIC_*` variable, its default and its effect | Add or change a setting |
| [operations.md](operations.md) | Running the service: start, client keys and rotation, OpenRouter spend cap, LangSmith traces, logs, limits, response cache, updates | Run, deploy or observe the service |
| [development.md](development.md) | Tests and their doubles, CI, tooling, working on the web app, dependencies, anchor points for features not built yet | Run the checks, change the web app, add a dependency, write a test |
| [quality-bench.md](quality-bench.md) | The quality bench and the reading bench: why frozen, splits, tiers, metrics, how to read and compare a run, commands, reference results, limits | Measure a change, compare runs, read a report |
| [glossary.md](glossary.md) | The project's terms (passage, zone, slot, verifier, bench…) | Name a concept the way the code does |
| [history.md](history.md) | The changelog: version history of the former PRD and DESIGN, the MVP review, the project reviews | Know when and why a behaviour changed |
| [deployment.md](deployment.md) | Step-by-step install: on your computer for a non-developer (OpenRouter key, run the app, review mode, send feedback without sharing documents), then on a server (Docker Compose behind an HTTPS proxy, password, backups, updates, Dokploy) | Try QuizTonic, send someone the link, or install your own instance |
| [research/*.md](research/) | Studies, each opening with a status line: formats, OCR, benchmark strategy, guessability, cost levers, quality phase, difficulty levels, citations, latency, LangSmith… | Know what was tried, measured and concluded on a topic |

Outside `docs/`:

- `README.md`: the project for a visitor (what it does, how it works, how quality is measured, quick start, security, documentation). `EVALUATION.md`: the evaluation for a visitor, in two minutes (question, method, three results and their chart, limits), drawn from the recorded reports. `SECURITY.md`: reporting a vulnerability. `CONTRIBUTING.md`: what an issue and a pull request need. `CHANGELOG.md`: the app's releases.
- `AGENTS.md`: how any coding agent works on the repository: commands, architecture rules, conventions, Git, paid commands. `CLAUDE.md` imports it for Claude Code. `.claude/skills/benchmark/`: the measurement procedure, a project skill.
- `evals/datasets/bench-v1/README.md`: the quality bench's datasheet (frozen; release 1.2.1 translated its docs). `evals/datasets/corpus/README.md`: the reading bench's corpus.
- `evals/results/`: measurement reports, generated by the measurement commands, and the conclusion documents (`COST.md`, `BENCHMARK.md`, `TUNING.md`, `bench-v1/HISTORY.md`…), indexed by `evals/results/README.md`.
- `.env.example`: the secrets a user sets, nothing else; every other setting has its default in `config.py` and can be changed in an optional `quiztonic.toml` ([configuration.md](configuration.md#settings-file)). `compose.yaml` and `Dockerfile`: the container. `start.sh`: `make start`.
- `site/`: the landing page, published by `.github/workflows/pages.yml` (C-65).
- `web/`: the source of the `/app` web app (React, TypeScript, Vite); its build is committed in `src/quiztonic/api/static/app/` ([development.md](development.md#web-app)).

## The architecture in brief

- **Request flow:** `api/routes.py` → `QuizService.generate` (`service.py`) → ingestion → passage index → LangGraph graph → assembled quiz with a `GenerationReport` (cost, coverage, warnings).
- **Layers** (checked by `tests/unit/test_layers.py`): `domain` depends on nothing; `ingestion`, `retrieval` and `llm` depend on `domain`; `generation` on those three; `service` orchestrates; `storage` (the quiz memory) depends on `domain` only; `wiring` builds the real dependencies; `api` uses `service`, `storage`, `domain` and `wiring`. A new top-level module needs a layer there.
- **The graph:** `plan` (N equal zones for N questions, deterministic and seeded) → one `Send("solve_slot")` per slot (generate → prechecks → verify → blind check → accept or regenerate) → `replan` (replacement waves) → finalize. Objects that cannot be serialized live in the LangGraph runtime context (`GenerationContext`), not in the state.
- **Models** are routed per task through OpenRouter; generation and verification must come from different families.
- **The product CLI** has `hash-key` and `config` only; the measurement commands live in `cli/measure/` and exist only in a checkout that holds `evals/`, so the Docker image has none.

## Layout

The full tree, file by file, is in [architecture.md](architecture.md#repository-tree); one line per folder here:

| Folder | What it holds |
|---|---|
| `src/quiztonic/` | The product, one package per layer: `domain`, `ingestion`, `retrieval`, `llm`, `generation`, `storage`, `observability`, `api`, `cli` (with `cli/measure/`, the measurement commands), plus `service.py`, `wiring.py`, `config.py` |
| `src/quiztonic/api/static/app/` | The committed build of the web app |
| `evals/` | Measurement code (`bench/` the quality bench, `corpus/` the reading bench), `datasets/` (frozen `bench-v1/`, `corpus/`) and `results/` (versioned reports) |
| `tests/` | `unit/`, `graph/` (scripted graph runs), `api/` (ASGI transport, OpenAPI snapshot), `support/` (shared fakes and helpers), `fixtures/` |
| `web/` | The source of the web app (React, TypeScript, Vite) |
| `site/` | The landing page, published on GitHub Pages |
| `docs/` | This documentation; `research/` holds the studies with their scripts, prompts, fixtures and raw results |
| `.github/` | `workflows/` (`ci.yml`, `pages.yml`), issue and pull request templates, `dependabot.yml` |
| `.claude/` | `settings.json` (denies the agents' file tools on `.env`), `skills/benchmark/` |

## Where to look, by task

| Task | Open |
|---|---|
| Change a prompt, a model or a generation setting | `generation.md`, `models-and-costs.md` (default models), [status.md](status.md) (measured configuration), then measure: `quality-bench.md` and the `benchmark` skill |
| Add an input format | `ingestion.md`, `tests/fixtures/`, then `make reading-check` |
| Add an API route or error | `api.md`, `domain/errors.py`, then refresh the OpenAPI snapshot |
| Add a setting | `config.py` (with its default), `configuration.md` (its row and default) |
| Change the web app | `development.md` (web app), `api.md` (web app), `web/`, then `make web-check web-build` |
| Record a design choice | [decisions.md](decisions.md) (new `C-n`; write `C-new` on a branch) |
| Understand a measurement | `evals/results/README.md`, `quality-bench.md` |
