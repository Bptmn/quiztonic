# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

QuizTonic is a FastAPI + LangGraph API that turns text, Markdown or PDF into verified multiple-choice quizzes. Each question cites the passage that justifies it, and a second model, from another family, re-checks the answers before delivery. `PRD.md` covers what and why, and `DESIGN.md` covers how. They are in French, like `README.md` and the reports in `evals/results/` and `docs/research/`. Code, comments, tests and commit messages are in English.

**Start here:** `docs/STATUS.md` says where the project stands (versions, defaults, valid bench references, pending decisions); `docs/README.md` indexes every document. Work in progress is in `gh pr list` and the `claude/*` branches, never in a file.

## Writing for people and for other sessions

- **For Baptiste** (chat replies, final reports, PR descriptions, artifacts, and the summary at the top of reports in `evals/results/` and `docs/research/`), write in plain, popularized French:
  - start with what changed and what it means for the product, then what he must decide;
  - explain or drop the jargon;
  - use round numbers and few identifiers;
  - give amounts in euros as decimals (0,05 €), never in cents or bare dollars (measurement reports keep their dollars);
  - leave the full detail to the body of the report or a linked file.
- **For another Claude session** (briefs, cross-session messages, handoff notes), be as dense and precise as is useful.

## Commands

Python 3.14 with uv.

```bash
make install     # uv sync --locked, then installs the pre-commit hooks (ruff, gitleaks)
make lint        # ruff check, ruff format --check, shellcheck start_demo.sh
make format      # ruff fix and format
make typecheck   # mypy --strict on src and evals
make test        # pytest, offline (scripted models, fake embeddings, respx)
make run         # uvicorn with reload; loads .env when present
make demo        # start_demo.sh: ephemeral client key, opens /demo, readable logs (PORT=, ARGS=--no-open)
```

- **One test:** `uv run pytest tests/unit/test_pdf.py::test_name -q`.
- **Intended OpenAPI contract change:** `UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`.
- **Client key:** `uv run quiztonic hash-key` prints the key once, with its SHA-256. Only the hash goes in `QUIZTONIC_API_KEY_HASHES`.
- **Container:** `docker compose up -d --build`. Compose reads `.env`.
- **CI** (`.github/workflows/ci.yml`) runs these checks, gitleaks and `docker build`. It runs only on pull requests and on `main`, so run `make lint typecheck test` before any push to another branch.
- **Two measurement benches** (DESIGN C-25, C-37). In French docs: *banc qualité* and *banc lecture*.
  - **Quality bench** (`quiztonic quality …`, `make quality-*`): the frozen `evals/datasets/bench-v1/` generates quizzes and measures their quality (see "Benchmark" below).
  - **Reading bench** (`make reading-*`, `quiztonic reading check`): how files are read, no model, free and offline.
  - The old names (`quiztonic bench`, `make bench-*`, `make corpus`, `make corpus-check`, `make eval`) are deprecated aliases for one version. The eval suites `mini`, `fiction` and `long`, `quiztonic eval` and `quiztonic benchmark` are retired: their documents are in bench-v1's `dev` split.
- **Free offline commands:**
  - `make reading-fetch` downloads the multi-format corpus listed in `evals/datasets/corpus/`, checks the SHA-256 of each file and generates the synthetic files.
  - `make reading-check` runs that corpus through the current ingestion.
  - `make reading-bench-check` compares today's ingestion of the bench-v1 files with their recorded fingerprints.
  - `make quality-fetch`, `make quality-verify` and `make quality-estimate` cover the quality bench (see below).

### Paid commands (real OpenRouter credits)

- **Quality bench runs:** `make quality-smoke`, `make quality-dev`, `make quality-test` (`quiztonic quality run`, always with `--budget-usd`). Options through `ARGS=`: `--judge`, `--repeat N`, `--no-cache`, `--langsmith`.
- **Other paid commands:** `quiztonic replay-verifier` (`--plant wrong_key|true_distractor|wrong_passage` measures planted defects) and `quiztonic answer-check`.
- **Reports:** written to `evals/results/` and versioned.
- **LangSmith traces are off by default** for every `quiztonic` command, even with `LANGSMITH_TRACING=true` from `.env` (DESIGN §14, C-29). Pass `--langsmith` only when a trace is needed, on a small run: it gives one trace per document for quality bench runs, one per command for replays. `quiztonic quality publish RUN... --yes` mirrors a recorded run into a LangSmith experiment (free, no generation, one long-lived trace per document): references and milestone runs only. The API keeps tracing per `LANGSMITH_TRACING`, one trace per quiz.
- **Before running any of them:** estimate the total cost of the whole task and state it. Ask Baptiste before the task as a whole goes above about 1 $.
- **Judge off by default** (DESIGN C-30): `quality run` calls it only with `--judge` (~0.024 $ a question, ~4.4 $ on `dev`). Use it for a change that can move answer correctness, or for a version's milestone run.
- **Response cache** (DESIGN C-30): `quality run` replays identical model calls from `.cache/quiztonic/llm.sqlite` in the main checkout (shared by worktrees), at their recorded cost and duration, so reports keep the product cost and latency and also show the money actually spent and the hit rate. Run `k` of `--repeat` replays only run `k`: `--repeat 2` after a single run pays for run 2 only. A run at 100 % hits is a copy, not a new sample. `--no-cache` pays every call.
- **Cheapest measurement first** (measures 3 and 5):

  | Change | Measure |
  |---|---|
  | Verifier rules, key rules, judge, metrics, reports | Replay the saved questions: `replay-verifier`, `key-rules`, `blind-solve`, `answer-check` on stored bench-v1 runs (`--suite bench-v1` is the default; cents) |
  | Verifier model or prompt | Replay first; then a new run, where the cache replays every first generation and only verification is paid |
  | Generation model, prompt or settings | New run: `smoke` (~0.08 $) first, then one `dev` (~0.55 $); a second `dev` run only if the first is `à confirmer` |

  Compare with a stored baseline of the same core and tier (`evals/results/bench-v1/runs/`, listed in `HISTORY.md`, `Réf.` marks references). Reports of the retired eval suites in `evals/results/*.md` are history only. Never re-run a baseline that already exists for that code.

## Secrets, git and dependencies

- **`.env` holds real keys.** Never read, print, copy or edit it; `.claude/settings.json` denies Claude's file tools on it. Commands that need it load it themselves: `make run`, `make quality-*`, `uv run --env-file .env …`.
- **Several Claude sessions can share this checkout.**
  - Stage files one by one, never with `git add -A` or `git add .`.
  - Leave alone the files another session is changing.
- **Commits:** the author email is `184835227+Bptmn@users.noreply.github.com`. Messages follow `type(scope): summary` (see `git log`).
- **Pushing:** never push to `main` or `master`, and never force-push. `main` changes only through a pull request.
- **Dependencies:** ask before adding one. Permissive licenses only, no GPL or AGPL.
  - LangGraph 1.x and langchain-openrouter change quickly: check their current docs before using an API.
- **Eval and test documents:**
  - Allowed licences: CC0, CC BY, public domain, and Licence Ouverte (Etalab) 1.0 or 2.0.
  - CC BY-SA is allowed for data files only (documents, transcriptions), never for code. Files derived from a CC BY-SA text stay CC BY-SA.
  - Refused: NC, ND, GPL, AGPL, and any unknown or custom licence (such as a HAL "author's permission").
  - Record the licence and the attribution in the dataset manifest and in its `LICENSE.md`.
  - Never the user's personal documents.

## Architecture

**Request flow** (DESIGN §3): `api/routes.py` → `QuizService.generate` (`service.py`) → ingestion → passage index → LangGraph graph → assembled quiz with a `GenerationReport` (cost, coverage, warnings).

**Layering** (DESIGN §2, enforced by `tests/unit/test_layers.py`: a new top-level module needs a layer there)
- `domain` depends on nothing. `ingestion`, `retrieval` and `llm` depend on `domain`, and `generation` on those three.
- `service` orchestrates; `wiring` builds the real dependencies; `api` uses `service`, `domain` and `wiring`.
- `cli` (the product CLI) has `hash-key` only. The measurement commands live in `cli/measure/` and are added only when the checkout holds `evals/`, so the Docker image has none of them (`tests/unit/test_cli_package.py`).
- The API request DTOs (`api/schemas.py`) are separate from the domain models; the success response reuses the domain `QuizResult`, and the OpenAPI snapshot test guards that contract.

**Wiring:** `wiring.py` builds the real dependencies once (httpx clients, model catalog, models per task, embeddings). The API lifespan and the measurement commands share them. `create_app(settings=None, *, service=None, catalog=None)` takes fakes in tests.

**Ingestion:** `ingestion/sources.py` → `normalize.py` (NFKC) → `segment.py` → `language.py` (FR/EN).
- Markdown headings delimit sections.
- Passages are 1,200 characters with 150 of overlap, and never cross a section boundary.
- Offsets are absolute in `Document.text`, and citations resolve against them.
- PDFs are read page by page with pypdfium2 (`pdf.py`). A page without a usable text layer (scan, vector text, figure) goes to OCR by a vision model (F-35, DESIGN §4.2); a page OCR cannot read is skipped, and the report names it.

**Index:** `retrieval/index.py` `PassageIndex` is a numpy matrix with cosine similarity, built per request and never persisted. It has three uses:
- related passages for hard questions;
- evidence for each option, for the verifier;
- duplicate detection (cosine ≥ 0.92).

**Graph** (`generation/graph.py`)
- The parent graph runs `plan`, then one `Send("solve_slot")` per slot, then `replan` (replacement waves), then finalize.
- `solve_slot` is a subgraph: generate → deterministic prechecks (`checks.py`) → LLM verification (`verifier.py`) → blind check of undetermined options (`blind_check`, C-26) → accept, or regeneration on failure.
- With `QUIZTONIC_GENERATION__BATCH_SIZE` > 1 (default 1), `plan` writes the first attempts of the initial wave in one call per group of neighbouring slots; each slot still runs its own checks and verification. The generation system prompt is identical for every slot of a document, so it carries a prompt-cache breakpoint (`PROMPT_CACHE`, on by default; C-38).
- The plan (`planner.py`) is deterministic and seeded: N equal-size zones for N questions. This is what guarantees coverage, and it does not use retrieval.
- Objects that cannot be serialized (document, index, models, budget, deadline, collector) live in the LangGraph runtime context (`GenerationContext`, passed through `context_schema`), not in the state.
- The collector records each question as soon as it is accepted, so a deadline yields a partial quiz without losing accepted questions.

**Models** (`llm/`)
- Models are routed per task: `QUIZTONIC_MODELS__GENERATION`, `__VERIFICATION`, `__BLIND`, `__OCR`, `__EMBEDDINGS` and `__JUDGE` (the judge serves the measurements only).
- Generation and verification must come from different model families, unless `QUIZTONIC_ALLOW_SAME_FAMILY` is set.
- `CostTracker` is a LangChain callback, one per request, that adds up the cost per `task:*` tag. A cost is never a silent zero: when the provider omits it, it is estimated and flagged as estimated.
- Prompts are versioned Markdown files in `llm/prompts/`.
- `uv run python -m quiztonic.smoke` checks the configured models live (paid, a few cents).

**Errors:** domain exceptions carry a stable machine code (`domain/errors.py`) and become RFC 9457 problems (`api/problems.py`). Any exception from a model call is turned into a domain error.

**Logs:**
- structlog writes JSON, or aligned console lines on a terminal (`QUIZTONIC_LOG_FORMAT`).
- Every line carries `request_id` and `trace_id`.
- Logs never contain document content or keys, and tests check this.

## Tests

- **Test doubles:** `tests/support/fakes.py` provides scripted structured models and deterministic `FakeEmbeddings`. `tests/support/service.py` builds a `QuizService` from them.
- **Test folders:**
  - `tests/graph/` drives the graph with scripts.
  - `tests/api/` goes through `httpx.ASGITransport`, with no server and no port.
- **OpenRouter HTTP:** mocked with `respx`.
- **PDF fixtures:** generated by `tests/fixtures/make_pdfs.py`.
- **CLI tests:** read the command tree with `tests/support/cli.py` (`command_names`, `option_names`) or compare `plain(result.output)`; never parse Typer's rich `--help`, whose boxes and wrapping follow the terminal (CI forces a styled one). Patch a measurement command's settings with `patch_measure_settings`.

## Benchmark

Quality decisions (prompts, models, verifier, generation settings) rest on the quality bench, the frozen benchmark `evals/datasets/bench-v1/` (DESIGN C-25, C-37). The folder keeps its `bench-v1` name: runs, history and fingerprints reference it. To compare models, run the bench once per configuration (`QUIZTONIC_MODELS__<TASK>=… quiztonic quality run`) and compare the runs. The project skill `.claude/skills/benchmark` gives the procedure; its datasheet is `evals/datasets/bench-v1/README.md`.

- **Never edit a frozen folder**, and never update a pin in `tests/unit/test_bench_freeze.py` to make a test pass. A change to the data is a new version: MINOR or PATCH for additions and docs, a new `bench-v<N>` folder for anything a run measures.
- **The `test` split is for milestones:** at most 3 reads per version, each with `--reason`. Tune on `dev`.
- **Compare with `quiztonic quality compare`:** only runs with the same core and tier. Report the interval and the number of runs. Never conclude on a gap of a few points from a single run.
- **Replays read what the run read:** each run keeps, per document, the fingerprint of its text and the OCR transcripts (`DocumentReport.reading`); replays rebuild the same document and refuse a different one. A refusal means the ingestion changed since the run, or the run predates recorded readings and used OCR: replay a newer run, never work around it.
- **When the ingestion changes,** `make reading-bench-check` shows what moved in bench-v1 and `make reading-check` what moved in the corpus. Record the bench-v1 fingerprints with `uv run quiztonic reading check --update` and mention it in the PR.
- **New benchmark documents:** licences as in "Eval and test documents" above, recorded in the version's `LICENSE.md`. The CC BY-SA (data files only) and Licence Ouverte files that bench-v1 inherits from the corpus fit that policy.

## Docs and decisions

- **Identifiers:**
  - `F-n` for functional and `N-n` for non-functional requirements, and `D-n` for product decisions, all in the PRD;
  - `C-n` for design choices, in DESIGN §22;
  - `Q-n` for open questions.
- **Behavior changes:** update `DESIGN.md`, and `PRD.md` if a requirement moves. Bump the version in the header and add a row to the version history at the end of the file. Update `docs/STATUS.md` when the versions, the defaults, a bench reference or a pending decision change.
- **Measurements and their conclusions:** in `evals/results/*.md` (`COST.md`, `BENCHMARK.md`, `TUNING.md`), `evals/results/bench-v1/` (runs, `HISTORY.md`) and `docs/research/`; `evals/results/README.md` lists them. Each conclusion document opens with a status line (`> **État au …**`): keep it true.

## Recurring mistakes

Each happened at least twice; the rule is what prevents it.

- **DESIGN versions and `C-n` collide between parallel sessions.** On a branch, write `0.next` and `C-new`; give the real numbers in the last commit, after merging `origin/feat/mvp`, then search for leftover markers.
- **Pushing again while CI is red.** After each push, wait for the checks (`gh pr checks --watch`) and fix them before the next push.
- **gitleaks false positives** on measurement reports: never name a field `key`, `token` or `secret` unless it is one. The pre-commit hook (installed by `make install`) and CI run gitleaks; check a new report type before pushing it.
- **LangSmith left on by accident** (about 4 800 traces, quota gone): every new entry point that calls a model runs untraced unless `--langsmith`, with a test (`tests/unit/test_cli_tracing.py`).
- **PR titles:** English, in the commit format `type(scope): summary` (the title becomes the merge commit); the description is in French, for Baptiste.
