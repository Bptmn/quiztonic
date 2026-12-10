# Configuration

Every setting QuizTonic reads, its default and its effect, and where settings come from. `src/quiztonic/config.py` is the code and holds every default. For a short tour, read [Configuration](README.md#configuration) in the guide first; the default models are in [models-and-costs.md](models-and-costs.md#routing-per-task) and the measured configuration in [status.md](status.md#default-configuration).

> Identifiers: `F-n` are in [product.md](product.md); `Dn` and `C-n` in [decisions.md](decisions.md).

## Secrets and settings

Two kinds of values, kept in two places (C-68):

- **Secrets** go in `.env` (or the environment): `OPENROUTER_API_KEY`, `QUIZTONIC_API_KEY_HASHES`, `QUIZTONIC_APP_PASSWORD` and the `LANGSMITH_*` variables. `.env.example` lists them and nothing else. `./start.sh` writes a `.env` holding only the OpenRouter key, readable by its owner only.
- **Settings** all have a working default in `config.py`. Leave them alone, or change the few you need in an optional `quiztonic.toml` ([settings file](#settings-file)).

A setting written in `.env` still works (any `QUIZTONIC_*` variable does), but it hides every later change of that default: a value in `.env` beats the code. `quiztonic config migrate` tidies such a `.env` ([tidying an older .env](#tidying-an-older-env)).

## Where a value comes from

The first source that sets a value wins:

1. arguments given in code (tests, the measurement commands);
2. environment variables (`QUIZTONIC_*`, `OPENROUTER_API_KEY`);
3. `.env` in the working directory;
4. the settings file, `quiztonic.toml`;
5. the default in `config.py`.

`start.sh` relies on rung 2: it hands its server the hash of a throwaway key through the environment, which replaces the hashes of `.env` for that server only. uv's `--env-file` never overrides a variable already in the environment either.

## Settings file

`quiztonic.toml`, in the working directory, read when present; absent by default, and ignored by git and Docker. `QUIZTONIC_CONFIG_FILE` (environment, or `.env` when uv loads it) names another path, which must then exist; set empty, no file is read. Top-level settings come first, then one table per group (`[models]`, `[reasoning]`, `[generation]`, `[limits]`, `[ocr]`, `[web]`, `[app]`, `[memory]`), with the names of the table below in lower case:

```toml
log_format = "json"
[models]
generation = "mistralai/mistral-small-2603"
[generation]
deadline_s = 90
```

- **Stricter than the environment:** an unknown name stops startup, a misspelled table (`[modles]`) included.
- **No secrets:** `openrouter_api_key`, `api_key_hashes` or `app_password` in the file stops startup, with a message that names the key and never its value. The file is the one people copy, share and paste into an issue, while `.env` stays private (readable by its owner only); a warning would scroll by in the logs while the key sat in a file meant to be shared.
- **Docker:** mount it read-only at `/app/quiztonic.toml`; the lines are in `compose.yaml`, commented ([operations.md](operations.md#in-a-container)).

## Tidying an older .env

A `.env` copied whole from the former `.env.example` sets some forty settings to the defaults of its day. `uv run quiztonic config check` lists, by name only and never with a value:

- lines that repeat the current default, which can go;
- settings of your own, which would better live in `quiztonic.toml`;
- settings that stay: a value that overrides `quiztonic.toml`, or one TOML cannot hold (an empty reasoning effort, which TOML has no word for);
- settings under a former name (see [Rules](#rules)), to rename;
- names no setting has, or values a setting refuses, to fix by hand.

`uv run quiztonic config migrate` shows the same list and, on a yes, removes the first kind, moves the second to a new `quiztonic.toml` and renames the former names, after a backup of `.env` (`.env.backup-<time>`, readable by its owner only). It never rewrites an existing `quiztonic.toml`, which may hold comments: settings to move are then listed for you to copy. Secrets and other tools' variables are never touched. `./start.sh` runs it after installing the dependencies, and asks first.

`quiztonic config get memory.path …` prints what a person set for each setting (environment, then `.env`, then the settings file), an empty line for a default; `start.sh` reads the quiz memory's settings this way, so the shell repeats no default.

## Rules

- `pydantic-settings`, prefix `QUIZTONIC_`, nesting by `__`. The standard names of third-party tools are kept.
- **Unknown names under a known group stop startup**: `QUIZTONIC_MODELS__GENERATON` stops it instead of leaving the default in place. Each settings group refuses unknown keys (`extra="forbid"`, the pydantic-settings mechanism for nested models), in the environment, `.env` and the settings file.
- **A misspelled group name** in the environment or `.env` (`QUIZTONIC_MODLES__GENERATION`), like any unknown top-level name, matches no field and stays ignored, as pydantic-settings documents; the settings file refuses it.
- **Former names stop startup with their new name:** `QUIZTONIC_DEMO_ENABLED` is now `QUIZTONIC_APP__ENABLED` and `QUIZTONIC_DEMO__REVIEW_DIR` is now `QUIZTONIC_APP__REVIEW_DIR` (`RENAMED_SETTINGS` in `config.py`, C-71); in the settings file, `demo_enabled` and a `[demo]` table are refused the same way (`demo = true` is the [demo flag](#variables), C-72). `quiztonic config migrate` renames them in `.env` (or removes or moves them, as any other line).
- Tests check that the table below lists every setting of `config.py`, and only those, with the code's defaults (`tests/unit/test_configuration_doc.py`), that every setting but the OpenRouter key has a default and that `.env.example` holds only secrets (`tests/unit/test_config_file.py`).

## Variables

| Variable (in `quiztonic.toml`: lower case, in the group's table) | Default | Role |
|---|---|---|
| `OPENROUTER_API_KEY` | — (required) | OpenRouter key; a demo instance (`QUIZTONIC_DEMO=true`) must have none |
| `QUIZTONIC_API_KEY_HASHES` | empty | Hashes of the client keys, comma-separated ([api.md](api.md#authentication)); empty, no key works |
| `QUIZTONIC_APP_PASSWORD` | empty | Instance password: the web app opens a sign-in screen and keeps a 30-day session in a cookie ([api.md](api.md#browser-sessions), C-69); at least 15 characters, else startup stops. Empty, the web app asks for a client key |
| `QUIZTONIC_DEMO` | `false` | The public demo instance ([deployment.md](deployment.md#a-demo-instance), C-72): open to anyone, read-only, its memory reset to the committed demo quizzes at startup and every night at 03:00 UTC. Only `true` or `false`, else startup stops; with `true`, startup also stops if any secret is set (`OPENROUTER_API_KEY`, `QUIZTONIC_API_KEY_HASHES`, `QUIZTONIC_APP_PASSWORD`, a LangSmith key), if the quiz memory or the web app is off, or if review mode is on |
| `QUIZTONIC_MODELS__GENERATION`, `__VERIFICATION`, `__EMBEDDINGS`, `__JUDGE`, `__BLIND`, `__OCR` | see [models-and-costs.md](models-and-costs.md#routing-per-task) | Routing per task |
| `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE`, `__OCR` | empty | OpenRouter reasoning effort (`none` … `max`), validated against the catalog; empty, the model's own default applies. `low` clearly lowers question acceptance with the current models ([`evals/results/COST.md`](../evals/results/COST.md)): change it only after a measurement |
| `QUIZTONIC_REASONING__BLIND` | `low` | Reasoning effort of the blind check, the one measured in [`evals/results/UNDETERMINED.md`](../evals/results/UNDETERMINED.md); empty, the model's own default |
| `QUIZTONIC_OCR__ENABLED` | `true` | OCR of PDF pages without usable text (F-35, [ingestion.md](ingestion.md#ocr-of-pages-without-usable-text)); `false` falls back to extracting the text layer only, and the OCR model is no longer checked at startup |
| `QUIZTONIC_OCR__BUDGET_S`, `__MAX_CONCURRENCY`, `__SIDE_PX`, `__MAX_OUTPUT_TOKENS` | `25`, `10`, `1754`, `8000` | Time budget of the whole OCR phase (bounded by the deadline), pages in parallel, longest side of a rendered page in pixels (512 to 3,000), maximum output of one call |
| `QUIZTONIC_ALLOW_SAME_FAMILY` | `false` | D7 exemption (also covers the blind solver's family) |
| `QUIZTONIC_OPENROUTER_DATA_COLLECTION` / `QUIZTONIC_OPENROUTER_ZDR` | `deny` / `false` | Data policy ([models-and-costs.md](models-and-costs.md#data-policy)) |
| `QUIZTONIC_GENERATION__DEADLINE_S` | `120` | Server deadline |
| `QUIZTONIC_GENERATION__ATTEMPT_BUDGET_FACTOR` | `2.0` | Budget = factor × N |
| `QUIZTONIC_GENERATION__MAX_REGENERATIONS` | `2` | Per question |
| `QUIZTONIC_GENERATION__MAX_CONCURRENCY` | `20` | Parallel tasks of the graph: the whole first wave of the largest quiz (C-52, [architecture.md](architecture.md#concurrency-and-retries)) |
| `QUIZTONIC_GENERATION__LLM_TIMEOUT_S` | `60` | Timeout of a generation or verification call, also bounded by the deadline |
| `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S` | `20` | Delay after which a verification without an answer is sent a second time; 0 = never (C-52, C-54, [architecture.md](architecture.md#concurrency-and-retries)) |
| `QUIZTONIC_GENERATION__MIN_ATTEMPT_S` | `15` | Minimum remaining time to start an attempt ([architecture.md](architecture.md#control-objects)) |
| `QUIZTONIC_GENERATION__BLIND_TIMEOUT_S` | `60` | Timeout of a blind-solver call ([verification.md](verification.md#blind-check)), also bounded by the deadline |
| `QUIZTONIC_GENERATION__PROMPT_CACHE` | `true` | Marks the generation system prompt as a provider cache point (C-38, [generation.md](generation.md#prompt-cache-and-batched-generation)) |
| `QUIZTONIC_GENERATION__BATCH_SIZE` | `1` | Above 1, the first attempts of the initial wave are written in groups of this size, one call per group (C-38, [generation.md](generation.md#prompt-cache-and-batched-generation)); 1 to 10 |
| `QUIZTONIC_GENERATION__EASY_DISTRACTORS` | `false` | Adds to the generation prompt the rule of wrong answers taken from the document for easy questions (C-43, [generation.md](generation.md#easy-distractors)) |
| `QUIZTONIC_GENERATION__KEY_LENGTH_CHECK` | `false` | `length_cue` precheck: refuses a single-answer question whose correct answer is clearly the longest (C-43, [verification.md](verification.md#deterministic-prechecks)) |
| `QUIZTONIC_GENERATION__QUOTE_FAITHFULNESS` | `false` | The verifier judges faithfulness (a) on the quotes alone, what the learner sees, instead of the whole passages (C-50, [verification.md](verification.md#faithfulness-judged-on-quotes-only)) |
| `QUIZTONIC_GENERATION__QUOTE_EXTENSION` | `off` | Widens each resolved quote to its whole sentences (`sentence`), to those and the next one (`sentence_next`), or to the next one only after a cut quote and never over layout (`sentence_cut`), within the passage's section and 600 characters (C-51, [verification.md](verification.md#quotes-extended-to-whole-sentences)) |
| `QUIZTONIC_GENERATION__HARD_GRID` | `false` | Hard questions start with a grid (two facts, their combination, the role of each wrong answer) in their structured output, reread by the `hard_grid` precheck (C-53, [generation.md](generation.md#hard-question-grid), [verification.md](verification.md#deterministic-prechecks)) |
| `QUIZTONIC_GENERATION__DECIDING_QUOTES` | `true` | Adds to the generation prompt the rule of quotes that establish each part of the correct answer: the words that decide, in whole sentences (C-55, [generation.md](generation.md#deciding-quotes)) |
| `QUIZTONIC_GENERATION__GUESS_RESISTANCE` | `false` | Adds to the generation prompt the guess-resistance rule: the passages, not knowledge of the subject, decide the answer, and no wrong answer is false by general knowledge alone (C-61, [generation.md](generation.md#guess-resistance)) |
| `QUIZTONIC_LIMITS__MAX_FILE_MB`, `__MAX_PAGES`, `__MAX_CHARS`, `__MIN_CHARS`, `__MAX_OCR_PAGES` | `20`, `100`, `250000`, `500`, `30` | Caps ([ingestion.md](ingestion.md#caps)) |
| `QUIZTONIC_LIMITS__MAX_ARCHIVE_ENTRIES`, `__MAX_ARCHIVE_MB`, `__MAX_ARCHIVE_RATIO` | `2000`, `100`, `100` | Caps of a ZIP-based file (DOCX, PPTX, ODT, ODP, EPUB): entries, uncompressed megabytes, compression ratio of an entry over 1 MiB ([ingestion.md](ingestion.md#caps), [ingestion.md](ingestion.md#upload-formats)) |
| `QUIZTONIC_WEB__ENABLED`, `__MAX_MB`, `__TIMEOUT_S`, `__MAX_REDIRECTS` | `true`, `5`, `10`, `3` | Web pages by address (F-6, [ingestion.md](ingestion.md#web-pages)): switch (`false`: 422 `url_not_allowed`), megabytes read after decompression (1 to 20), total time limit in seconds (60 at most), redirects followed (0 to 10) |
| `QUIZTONIC_CORS_ORIGINS` | empty | CORS (F-12) |
| `QUIZTONIC_APP__ENABLED` | `true` | The web app at `GET /app` (and the redirect of `/`); off, the server is the API alone |
| `QUIZTONIC_APP__REVIEW_DIR` | empty | Review mode of the web app (C-49, [api.md](api.md#web-app-review-mode)): folder where `POST /app/reviews` saves the reviews; empty, the route does not exist. `./start.sh --review` sets it to `.reviews/` of the main checkout; without `--review`, `start.sh` clears it for its server |
| `QUIZTONIC_MEMORY__ENABLED` | `true` | Quiz memory (F-42, C-66, [api.md](api.md#quiz-memory)): every delivered quiz is kept for its client key; `false` keeps nothing, and the memory routes answer 404 `memory_disabled` |
| `QUIZTONIC_MEMORY__PATH` | `data/quiztonic.sqlite` | The SQLite file, relative to the working directory unless absolute; its folder is created readable by its owner only. `./start.sh` uses `data/` of the main checkout, the Docker image `/app/data/quiztonic.sqlite` in a volume |
| `QUIZTONIC_MEMORY__SCOPE` | `instance` | `instance`: one memory for the whole server, whatever key or browser session made the quiz (one user per instance); `key`: each client key sees only its own quizzes, for a server shared by several integrators |
| `QUIZTONIC_MEMORY__RETENTION_DAYS`, `__MAX_QUIZZES` | `90`, `500` | Days a quiz is kept (0: until deleted); quizzes kept per scope (one key, or the whole server), the oldest deleted first |
| `QUIZTONIC_LOG_FORMAT` | `auto` | Log rendering: `auto` (readable lines if stdout is a terminal, JSON otherwise), `console` or `json` ([operations.md](operations.md)) |
| `QUIZTONIC_TRACE_CONTENT` | `masked` | Document text in LangSmith traces: `masked` (structure, verdicts, codes, numbers and costs only) or `full` (F-31, [operations.md](operations.md)) |
| `QUIZTONIC_ADDRESS` | `127.0.0.1:8000` | Read by `compose.yaml`, not by the app: the address of the machine that leads to the container's port 8000. `127.0.0.1:` lets Docker pick a free port, for several instances on one server behind its proxy ([deployment.md](deployment.md#with-dokploy)); never `0.0.0.0`, which would open the API to the network without HTTPS. `.env` only |
| `QUIZTONIC_CONFIG_FILE` | `quiztonic.toml` | Path of the [settings file](#settings-file); empty, no file is read. Environment or `.env` only |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT` | — | Tracing (EU region possible; the key must belong to the endpoint's region). Read by the LangSmith SDK from the environment only: `.env`, never the settings file |

## Bounds and loading

- **Bounds checked at startup:** durations and the budget factor > 0, concurrency and caps ≥ 1 (`MEMORY__MAX_QUIZZES` included), `MEMORY__RETENTION_DAYS`, `MAX_REGENERATIONS`, `MIN_ATTEMPT_S`, `MIN_CHARS` and `VERIFICATION_HEDGE_S` ≥ 0, `MIN_CHARS` ≤ `MAX_CHARS`, `OCR__MAX_OUTPUT_TOKENS` ≥ 256; the other ranges (`BATCH_SIZE`, `OCR__SIDE_PX`, `WEB__*`) are given in their rows.
- **Loading `.env`:** the LangSmith SDK reads only environment variables: outside Docker, `.env` is loaded by `uv run --env-file .env` (targets `make run`, `make start` and `make quality-*`).
