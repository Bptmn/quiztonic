# Development

How QuizTonic is built and checked: the test strategy and its doubles, tooling, CI and delivery, the dependencies with their licences, the anchor points left for P1 features, the order the MVP was built in, and the early risks with what was found. For a short tour, read [Development](README.md#development) in the guide first; the day-to-day commands are in [AGENTS.md](../AGENTS.md#commands) and [CONTRIBUTING.md](../CONTRIBUTING.md).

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

Tests call no real model. Evaluation, which does, is a separate command (smoke eval in CI in P1, N-6).

## Tooling, CI and delivery

- **Tools:** **uv** for the environment and the lockfile; **ruff** for lint and formatting; **ShellCheck** (package `shellcheck-py`, version pinned by `uv.lock`) for `start.sh`; **mypy** in strict mode with the Pydantic plugin; **pytest** with pytest-asyncio.
- **pre-commit:** ruff, gitleaks.
- **GitHub Actions** (`ci.yml`): install with `uv sync --locked`, ruff, ShellCheck, mypy (`src evals tests/support`, like the Makefile), the fakes tied to the real model and embeddings interfaces by a conformance check in `tests/support/fakes.py`, pytest, OpenAPI snapshot check, the web app's checks and committed build (job `web`, [Web app](#web-app)), gitleaks, Docker image build. Read-only token (`permissions: contents: read`); triggered on pull requests and on `push` to `feat/mvp` (integration branch) and `main`, without double runs on work branches; in-progress runs are cancelled for pull requests only, so every default-branch commit keeps a result. In P1: dependency vulnerability audit and smoke eval.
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
make run           # the API on port 8000 (scripted models: see tests/support/service.py)
make web-dev       # beside it: the app with live reload at http://localhost:5173/app
make web-check     # typed client regenerated, typecheck, lint, tests (what CI runs)
make web-build     # rebuild the committed app; commit src/quiztonic/api/static/app/ with the change
```

- **Layout:** `src/App.tsx` holds the state and the screens; `src/views/` one file per screen (setup, waiting, quiz, results, My quizzes); `src/lib/` the logic without React (router, options, session, review mode, formatting); `src/api/` the calls.
- **Typed client:** `src/api/schema.ts` is generated from `tests/api/openapi.snapshot.json` by `npm run gen:api` (openapi-typescript); after an intended contract change, update the snapshot first, then regenerate. CI fails if the committed file differs.
- **Tests:** `src/test/` with Vitest, jsdom and Testing Library; `fetch` is replaced by a scripted handler (`mockFetch`), so the tests need no server. What the server does with the page (addresses, assets, CSP, review-mode signal) is tested in `tests/api/test_webapp.py`.
- **Style:** the "Carnet" look (C-63) in `src/styles.css`, with the same palette and typefaces as the landing page in `site/` (`tests/unit/test_site.py`).
- **Committed build:** CI rebuilds it and fails when it differs from the committed one, so every change to `web/` (dependency bumps included) comes with its rebuilt app. The build is reproducible: the file names carry a content hash.

## Dependencies

Checked on 2026-11-27, completed on 2026-12-04.

| Package | Version | Licence | Role |
|---|---|---|---|
| langchain-core | 1.8.5 | MIT | messages, callbacks |
| langgraph | 1.2.24 | MIT | orchestration |
| langchain-openrouter | 0.3.0 (minor pinned) | MIT | chat models |
| langchain-text-splitters | 1.2.0 | MIT | splitting |
| langsmith | 0.16.2 | MIT | traces |
| fastapi | 0.165.0 | MIT | API |
| python-multipart | 0.0.34 | Apache-2.0 | upload |
| uvicorn | 0.54.0 | BSD-3 | ASGI server |
| pydantic / pydantic-settings | 2.14.4 / 2.16.3 | MIT | models, configuration |
| pypdfium2 | 5.15.2 | BSD-3 / Apache-2.0 | PDF |
| py3langid | 0.4.0 | BSD-3 | language |
| httpx | 0.29.0 | BSD-3 | embeddings and catalog client |
| numpy | latest | BSD-3 | similarity |
| structlog | 26.1.0 | MIT / Apache-2.0 | logs |
| typer | 0.29.3 | MIT | CLI |
| openrouter | 1.3.211 | Apache-2.0 | OpenRouter SDK under langchain-openrouter; its error classes are classified ([models-and-costs.md](models-and-costs.md#model-port-and-implementation)) |
| pyyaml | 6.0.4 | MIT | bench and corpus manifests |
| python-docx | 1.2.0 | MIT | DOCX (F-39, C-23) |
| python-pptx | 1.0.2 | MIT | PPTX (F-39, C-23); pulls in lxml 6.2.1 (BSD-3) and XlsxWriter 3.3.5 (BSD-2), which the code does not use directly, and Pillow |
| Pillow | 13.0.0 (`>=13.0.0`) | MIT-CMU | Slide images to read by OCR (F-39, C-40) and uploaded images (F-36, C-41); 13.0.0 fixes the flaws published in October and November 2026 (JPEG, FlashPix and TIFF buffer overflows, quadratic-time EXIF) |
| trafilatura | 2.4.0 (`>=2.4.0,<3`) | Apache-2.0 | Main text of a web page or of pasted HTML (F-6, C-42); pulls in 8 new packages, all permissive: courlan 1.5.0 (Apache-2.0), htmldate 1.11.0 (Apache-2.0), dateparser 1.5.1 (BSD-3), python-dateutil 4.0.0 (BSD-3), pytz 2026.6 (MIT), regex 2026.12.2 (Apache-2.0 and CNRI-Python), tzdata 2026.6 (Apache-2.0), tzlocal 5.4.5 (MIT); and lxml, urllib3 2.8.0 (MIT), certifi 2026.11.20 (MPL-2.0) and charset-normalizer, already present. Only `extract` is used: never its urllib3 client |
| httpcore | 1.0.9 (`>=1.0.9,<2`) | BSD-3 | Reading of web pages, with a transport that connects only to checked addresses (F-6, C-42); already present under httpx, declared as a direct dependency |
| charset-normalizer | 3.5.3 (`>=3.5,<4`) | MIT | Encoding of a web page that does not declare it (F-6); already present, declared as a direct dependency |
| *Dev.* pytest 9.2.0, pytest-asyncio 1.5.0, respx 0.23.1, mypy 2.4.1, ruff, pre-commit 4.7.0, reportlab 5.1.2 (BSD, test PDFs), types-pyyaml 6.0.12 (Apache-2.0), shellcheck-py 0.11.0.1 (ShellCheck 0.11.0, GPL-3.0, a lint tool only, absent from the image) | | MIT / Apache / BSD | |

The `langchain` package (agents) is not needed: the project uses neither `create_agent` nor middleware. No AGPL dependency.

## P1 anchor points

| Requirement | Anchor planned from the MVP |
|---|---|
| Images (F-36) | delivered ([ingestion.md](ingestion.md#images)): a PNG, JPEG or WebP image is a page read by the same `transcribe_pages`, counted in the cap of pages to OCR |
| DOCX, PPTX, text upload (F-39, F-40) | delivered ([ingestion.md](ingestion.md#upload-formats)), slides of images included (read by OCR) |
| Subtitles, EPUB, OpenDocument (F-41, P2) | delivered ([ingestion.md](ingestion.md#upload-formats)); image slides of an ODP skipped and reported, without OCR |
| Web URL (F-6) | delivered ([ingestion.md](ingestion.md#web-pages)): `UrlSource` in the sum type; httpcore with a transport that connects only to checked addresses, at each redirect; trafilatura for the main text, which also serves pasted HTML |
| Flashcards (F-29) | the planner, the slots and the loop are generic; only the output schema, the prechecks and the criteria change |
| Rate limiting (F-23) | dedicated middleware, in-memory counters per key hash, concurrency semaphores |
| Fallback (F-27) | ChatOpenRouter's `model_kwargs={"models": [...]}`, validated at startup with the family rule |
| Benchmark (F-38) | one quality-bench run per model configuration, compared by `quality compare` (C-37) |
| Progress and UI (F-33) | `get_stream_writer()` in the nodes; exposing `astream(stream_mode="custom")` will be enough |

## MVP build order

Each step ended with green tests and a commit.

1. **Skeleton:** pyproject (uv), `src/` structure, configuration, CI, pre-commit, Dockerfile, `/v1/health`.
2. **Domain:** Pydantic models, errors, Problem Details, authentication.
3. **Ingestion:** text, Markdown, PDF, normalization, segmentation, language, caps.
4. **Index:** embeddings adapter, `PassageIndex`, `CostTracker`.
5. **Planner** and prechecks (purely deterministic, tested thoroughly).
6. **Model access:** port, ChatOpenRouter implementation, catalog and validation, prompts.
7. **Graph:** slot subgraph, parent graph, budget, deadline, collector, report assembly; scripted tests.
8. **Service and API:** `QuizService`, endpoints, traces and logs, OpenAPI snapshot.
9. **Minimal evaluation:** `mini` set, judge, reports; first reference measurement.
10. **Getting-started README** and check of the MVP exit criteria (product requirements, formerly [product §10.2](product.md#102-mvp-exit-criteria), [product.md](product.md)).

The detailed implementation plan, step by step with its tests, was to be written from the design document.

## Early risks

| Risk | Impact | Planned check |
|---|---|---|
| Strict structured output uneven across OpenRouter models | lost attempts, skewed benchmark | manual integration test per candidate model from step 6; fallback to `function_calling` if needed, flagged in the catalog. **Finding (task 9): strict `json_schema` accepted by the three MVP models, no fallback needed** |
| No `usage.cost` in embeddings responses | incomplete cost | checked at step 4; fallback to the flagged estimate ([retrieval.md](retrieval.md#embeddings)). **Finding: embeddings cost negligible ($0.0005 for the 4 quizzes of the `mini` suite)** |
| Quoted extracts slightly reworded by the generator | `citation_not_found` rejections in series | measured from the first trials; stronger instruction, if needed a controlled tolerance (minimal edit distance) recorded in the product requirements. **Finding: `citation_not_found` rare (1 rejection out of 72 attempts in the reference, 0 in the final measurement), no tolerance needed** |
| Latency of replacement waves | p95 above 90 s | measured by the minimal evaluation; lever C-8. **Finding: p95 from 84 to 114 s depending on the configuration (114 s for the reference, 109 s then 84 s in tuning); about 15 s per attempt, and a document goes over 90 s as soon as a slot fails several times and then its replacement too. The target is not met reliably; lever C-8 to consider in iteration 1** |
| Badly ordered PDF text (columns, headers) | incoherent passages | multi-column fixtures; normalization improvement in iteration 1 |
| Misleading PDF text layer | pages lost or wrong text without a signal | **Finding (formats study, 2026-12-02): a Markdown course printed to PDF from macOS has its text drawn as outlines (193 characters over 9 pages); a `/Rotate` page outputs its lines upside down; a font without ToUnicode silently loses its accents.** The last two cases and the explanation of the first were delivered; vector text waits for OCR (F-35) |
| Difficulty and distractor rejections dominant | low delivery, cost and latency up | **Finding (task 12b): first-pass rejection of 47.5 % (tuning target 35 %, missed). Main reasons: `difficulty_matches` (14) then `distractors_plausible` (11). Main cause: the product's "easy" and "medium" definitions overlap (Q-13); the verifier that sees the whole rubric classifies instead of verifying (C-12). Judge not calibrated, unexplained gap on distractors (80.6 %). Finding of 2026-12-01 (3 runs, [`evals/results/COST.md`](../evals/results/COST.md)): first-pass rejection of 33.5 % (22.5 to 42.5 % depending on the run). Hard questions have the highest first-pass rejection rate (13 out of 27, against 16 out of 54 for medium ones) and concentrate 25 of the 37 difficulty rejections, because the answer fits in a single passage despite two citations. The model-independent levers tested gained nothing beyond noise (C-20); the remaining lever is the choice of models (F-38)** |
| `langchain-openrouter` package in 0.x | breaking changes | minor version pinned, integration tests at update time |
