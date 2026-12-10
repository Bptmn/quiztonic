# Development

How QuizTonic is built and checked: the test strategy and its doubles, tooling, CI and delivery, the dependencies with their licences, and where the features not built yet would plug in. For a short tour, read [Development](README.md#development) in the guide first; the day-to-day commands are in [AGENTS.md](../AGENTS.md#commands) and [CONTRIBUTING.md](../CONTRIBUTING.md).

> Identifiers: `F-n`, `N-n`, `Q-n`, `US-n` are in [product.md](product.md); `C-n` in [decisions.md](decisions.md).

## Tests

N-22.

| Level | Target | Tools |
|---|---|---|
| Unit | normalization, segmentation and offsets, citation resolution, planner (zones, distributions, seed), prechecks, verdict aggregation, budget and deadline, costs, key hashes, RFC 9457 errors | pytest |
| Graph | scripted scenarios: all accepted; failure then regeneration; final failure then replacement; duplicate; budget exhausted; deadline reached (partial delivery); provider error (503) | pytest-asyncio, `ScriptedStructuredModel` |
| Ingestion | small fixture PDFs (text, mixed, no text, encrypted, corrupted) | versioned fixtures |
| API | auth, validation, errors, response contract | httpx `AsyncClient` + `ASGITransport` |
| Contract | versioned snapshot of `openapi.json`; CI fails if it differs from the generated schema (F-18) | pytest |
| Network | embeddings adapter, cost present or absent; reading of web pages ([ingestion.md](ingestion.md#web-pages)): the corpus's 33 URLs to refuse (`files/web/ssrf_urls.txt`), redirects, DNS rebinding, connection to the checked address, compression and gzip bomb, timeouts; extraction without any network access | respx (`using="httpcore"` for web pages), fake httpcore transport, injected resolver |
| Benchmark | data freeze (`SHA256SUMS`, core), licences, splits, ingestion fingerprint of the committed files; statistics, comparison, annotation, variants on a temporary benchmark | pytest, `tests/unit/test_bench_*.py` |
| Documentation | every relative link and `#anchor` in the repository's Markdown resolves (`test_docs_links.py`, GitHub-style heading slugs; frozen datasets and other worktrees skipped); the variables table of [configuration.md](configuration.md) lists every setting of `config.py`, and only those (`test_configuration_doc.py`) | pytest, standard library only |

Tests call no real model. Measurement, which does, is a separate paid command ([quality-bench.md](quality-bench.md)); a smoke evaluation in CI (N-6) is not built.

## Tooling, CI and delivery

- **Tools:** **uv** for the environment and the lockfile; **ruff** for lint and formatting; **ShellCheck** (package `shellcheck-py`, version pinned by `uv.lock`) for `start.sh`; **mypy** in strict mode with the Pydantic plugin; **pytest** with pytest-asyncio.
- **pre-commit:** ruff, gitleaks.
- **GitHub Actions** (`ci.yml`): install with `uv sync --locked`, ruff, ShellCheck, mypy (`src evals tests/support`, like the Makefile), the fakes tied to the real model and embeddings interfaces by a conformance check in `tests/support/fakes.py`, pytest, OpenAPI snapshot check, the web app's checks and committed build (job `web`, [Web app](#web-app)), gitleaks, Docker image build. Read-only token (`permissions: contents: read`); triggered on pull requests and on `push` to `main` (default branch, where pull requests land until the public launch) and `development` (the integration branch from the launch on, C-70), without double runs on work branches; in-progress runs are cancelled for pull requests only, so every commit on `development` and `main` keeps a result. In P1: dependency vulnerability audit and smoke eval.
- **Docker:** multi-stage build on `python:3.14-slim` with uv, final image without build tools, non-root user, `HEALTHCHECK` on `/v1/health`. `compose.yaml` loads `.env`.
- **Public opening:** an egress firewall is required before exposing the reading of web pages ([ingestion.md](ingestion.md#deployment-requirement-before-any-public-opening)), or `QUIZTONIC_WEB__ENABLED=false`.
- **Local start (US-16):**

```bash
git clone … && cd quiztonic
cp .env.example .env    # fill in OPENROUTER_API_KEY and a key hash
docker compose up
```

## Web app

The web app (`/app`, [api.md](api.md#web-app)) lives in `web/`: React and TypeScript, built by Vite (C-67). Its build goes into `src/quiztonic/api/static/app/` and is **committed**, so a user runs QuizTonic with uv only, without Node, and the Docker image needs no Node either (`.dockerignore` leaves `web/` out). Node is needed only to change the app; its version is in `web/.node-version`.

```bash
make web-install   # npm ci in web/
make run           # the API on port 8000, with the real models of .env: each quiz spends OpenRouter credit
make web-dev       # beside it: the app with live reload at http://localhost:5173/app
make web-check     # typed client regenerated, typecheck, lint, tests (what CI runs)
make web-build     # rebuild the committed app; commit src/quiztonic/api/static/app/ with the change
```

- **Layout:** `src/App.tsx` holds the state and the screens; `src/views/` one file per screen (setup, waiting, quiz, results, My quizzes); `src/components/` the shared widgets (citation, problem box, segmented control); `src/lib/` the logic without React (router, options, session, review mode, formatting); `src/api/` the calls.
- **Typed client:** `src/api/schema.ts` is generated from `tests/api/openapi.snapshot.json` by `npm run gen:api` (openapi-typescript); after an intended contract change, update the snapshot first, then regenerate. CI fails if the committed file differs.
- **Tests:** `src/test/` with Vitest, jsdom and Testing Library; `fetch` is replaced by a scripted handler (`mockFetch`), so the tests need no server. What the server does with the page (addresses, assets, CSP, review-mode signal) is tested in `tests/api/test_webapp.py`.
- **Style:** the "Carnet" look (C-63) in `src/styles.css`, with the same palette and typefaces as the landing page in `site/` (`tests/unit/test_site.py`).
- **Committed build:** CI rebuilds it and fails when it differs from the committed one, so every change to `web/` (dependency bumps included) comes with its rebuilt app. The same source and lockfile give the same files, byte for byte, and each asset's name carries a hash of its content, so a stale build shows up as a diff.
- **Demo GIF:** `site/demo.gif`, shown in `README.md` and on the landing page, is a slideshow of nine still frames recorded by `uv run scripts/record_demo.py` (Google Chrome on the machine, the OpenRouter key of `.env`). It runs the app on a temporary memory filled with the demo quizzes, makes one real 5-question quiz from a CC0 bench document (about $0.02, untraced) and plays it; re-record it after a visible change to these screens. Playwright and Pillow are declared in the script itself for `uv run`, outside the project's dependencies.

## Dependencies

The version constraints are in `pyproject.toml` and the exact versions in `uv.lock`, which Dependabot keeps current; this table gives what each package is for and its licence, checked when it was added.

| Package | Licence | Role |
|---|---|---|
| langchain-core | MIT | messages, callbacks |
| langgraph | MIT | orchestration |
| langchain-openrouter | MIT | chat models; still 0.x, so the minor version is pinned |
| langchain-text-splitters | MIT | splitting |
| langsmith | MIT | traces |
| fastapi | MIT | API |
| python-multipart | Apache-2.0 | upload |
| uvicorn | BSD-3 | ASGI server |
| pydantic / pydantic-settings | MIT | models, configuration |
| pypdfium2 | BSD-3 / Apache-2.0 | PDF |
| py3langid | BSD-3 | language |
| httpx | BSD-3 | embeddings and catalog client |
| numpy | BSD-3 | similarity |
| structlog | MIT / Apache-2.0 | logs |
| typer | MIT | CLI |
| openrouter | Apache-2.0 | OpenRouter SDK under langchain-openrouter; its error classes are classified ([models-and-costs.md](models-and-costs.md#model-port-and-implementation)) |
| pyyaml | MIT | bench and corpus manifests |
| python-docx | MIT | DOCX (F-39, C-23) |
| python-pptx | MIT | PPTX (F-39, C-23); pulls in lxml (BSD-3) and XlsxWriter (BSD-2), which the code does not use directly, and Pillow |
| Pillow | MIT-CMU | Slide images to read by OCR (F-39, C-40) and uploaded images (F-36, C-41); 13.0.0 fixes the flaws published in October and November 2026 (JPEG, FlashPix and TIFF buffer overflows, quadratic-time EXIF) |
| trafilatura | Apache-2.0 | Main text of a web page or of pasted HTML (F-6, C-42); pulls in 8 new packages, all permissive: courlan (Apache-2.0), htmldate (Apache-2.0), dateparser (BSD-3), python-dateutil (BSD-3), pytz (MIT), regex (Apache-2.0 and CNRI-Python), tzdata (Apache-2.0), tzlocal (MIT); and lxml, urllib3 (MIT), certifi (MPL-2.0) and charset-normalizer, already present. Only `extract` is used: never its urllib3 client |
| httpcore | BSD-3 | Reading of web pages, with a transport that connects only to checked addresses (F-6, C-42); already present under httpx, declared as a direct dependency |
| charset-normalizer | MIT | Encoding of a web page that does not declare it (F-6); already present, declared as a direct dependency |
| *Dev.* pytest, pytest-asyncio, respx, mypy, ruff, pre-commit, reportlab (BSD, test PDFs), types-pyyaml (Apache-2.0), shellcheck-py (ShellCheck, GPL-3.0, a lint tool only, absent from the image) | MIT / Apache / BSD / GPL-3.0 (lint only) | development only |

The web app's dependencies (React, Vite, TypeScript, openapi-typescript and their tooling) are in `web/package.json`. Only React and React DOM (MIT) reach the shipped build; the build tools are permissive (MIT, Apache-2.0, ISC, BSD), apart from lightningcss under MPL-2.0, a CSS tool Vite runs at build time, and the CC-BY-4.0 browser data of caniuse-lite. They are needed only to change the app ([Web app](#web-app)).

The `langchain` package (agents) is not needed: the project uses neither `create_agent` nor middleware. No AGPL dependency.

## Anchor points for features not built yet

Where each planned feature would plug in, so that building it does not reshape the code ([product.md](product.md) for each requirement).

| Requirement | Anchor |
|---|---|
| Flashcards (F-29) | the planner, the slots and the loop are generic; only the output schema, the prechecks and the criteria change |
| Rate limiting (F-23) | dedicated middleware, in-memory counters per key hash, concurrency semaphores |
| Fallback (F-27) | ChatOpenRouter's `model_kwargs={"models": [...]}`, validated at startup with the family rule |
| Progress and UI (F-33) | `get_stream_writer()` in the nodes; exposing `astream(stream_mode="custom")` will be enough |
