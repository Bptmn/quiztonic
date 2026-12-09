# Operations

How to run QuizTonic day to day and what it records about itself: starting it, managing client keys, capping the spend, the models it checks, LangSmith traces, logs, limits, the response cache, updates and deployment. Technical terms are in the [glossary](glossary.md); each setting is detailed in [configuration](configuration.md). Guide section: [Running it](README.md#running-it).

> **In short**
>
> - **Start:** `make run` or `make start` locally, `docker compose up -d --build` in a container, then check `curl http://localhost:8000/v1/ready`.
> - **Client keys:** `uv run quiztonic hash-key`; only the hash goes in `QUIZTONIC_API_KEY_HASHES`, and any change to the list needs a restart.
> - **Money:** the only protection of the bill is the credit limit set on the OpenRouter key; once it is reached, the API answers 503 `credit_limit_reached`.
> - **Traces and logs:** one LangSmith trace per quiz when `LANGSMITH_TRACING=true`, and logs that never hold document text or keys.
> - **State:** the only state is the quiz memory, one SQLite file of delivered quizzes and scores, never documents ([Quiz memory](#quiz-memory)); no production hosting is chosen yet (Q-1).

Amounts are in US dollars, as OpenRouter bills them and the repository records them.

## 1. Starting

First: copy `.env.example` to `.env`, then set `OPENROUTER_API_KEY`, and `QUIZTONIC_APP_PASSWORD` for the web app on a server ([section 2](#a-password-for-the-web-app)) or `QUIZTONIC_API_KEY_HASHES` for integrators (section 2); `make start` needs the OpenRouter key only, and asks for it. Every other setting has a default in the code; to change one, write it in an optional `quiztonic.toml` ([configuration.md](configuration.md#settings-file)). A `.env` copied from an older `.env.example` repeats every default and hides their later changes: `uv run quiztonic config migrate` tidies it, after a backup ([configuration.md](configuration.md#tidying-an-older-env)).

### Locally

| Command | What it does |
|---|---|
| `make run` | Starts the server on <http://localhost:8000>, reloaded on every code change. Loads `.env` when present. |
| `make start` | Runs `./start.sh`: the app as a user gets it (no review mode, no reload), with a **throwaway client key** the web app receives when it opens, and readable logs. Ctrl+C stops everything, and the throwaway key then stops working. |

`make start` options:

- `make start PORT=8001` for another port.
- `ARGS=--no-open` to not open the browser.
- `ARGS=--review` for the review mode ([C-49](decisions.md), [C-64](decisions.md)), `ARGS=--dev` to reload on every change to `src/`; both together: `ARGS="--review --dev"`.
- `READY_TIMEOUT` for the wait for the server (60 s by default).
- `NO_COLOR=1` to remove colours.
- If the port is already taken, for example by the container, the script says so and suggests `docker compose down`.

### In a container

```bash
docker compose up -d --build
curl http://localhost:8000/v1/ready   # {"status":"ready"} when all is well
```

- **What Compose reads:** `compose.yaml` loads the whole `.env` file into the container, including the `LANGSMITH_*` variables.
- **Settings file:** to use your `quiztonic.toml` in the container, uncomment its line in `compose.yaml`, which mounts it read-only at `/app/quiztonic.toml`. The image never contains it (`.dockerignore`). Leave the line commented when the file does not exist: Docker would create an empty folder in its place.
- **Access:** the port is open on your machine only (`127.0.0.1:8000`), because the API spends the credit of its OpenRouter key. To serve other machines, `compose.yaml` recommends a reverse proxy with TLS in front (a server that receives requests over HTTPS and forwards them), rather than opening the port to every address.
- **Least privilege:** the container's file system is read-only except the quiz memory volume and a 256 MB `/tmp` in memory, where large uploads are spooled; it keeps no Linux capability and cannot gain privileges (`compose.yaml`).
- **Image:** a non-root user, a single server process.
- **Stop:** `docker compose down`.

### `/v1/health` and `/v1/ready`

Neither route needs a key, and neither calls a model (F-20).

| Route | Answers | What it checks |
|---|---|---|
| `GET /v1/health` | 200 `{"status":"ok","version":…}` as long as the process runs | Only that the server is alive. Docker polls it every 30 s (3 failures in a row: container marked unhealthy). It does not appear in the access log. |
| `GET /v1/ready` | 200 `{"status":"ready"}`, or 503 `upstream_unavailable` | That OpenRouter's public catalog confirms the configured models ([models and costs](models-and-costs.md)). |

`/v1/ready` fails when:

- OpenRouter is unreachable (the server still starts);
- a configured model is not in the catalog, **including the judge model**, which the API never calls;
- a model cannot return a structured answer (`structured_outputs`);
- the OCR model does not read images, when OCR is on;
- a requested reasoning effort (`QUIZTONIC_REASONING__*`) is not offered by the model;
- the embeddings model is missing or has no readable price.

The public answer only says that the check fails. **The reasons are in the server log**, in the `catalog_check_failed` event. While it fails, the check is redone at most once a minute, on each call to `/v1/ready`.

Good to know:

- **Docker only looks at `/v1/health`:** a healthy container can have a failing catalog. Query `/v1/ready` after each start.
- **`/v1/ready` does not block quizzes:** the generation routes stay open even when it fails.
- **`/v1/ready` does not test the OpenRouter key**, since the catalog is public. A wrong key only shows at the first quiz, which fails. To test it right away: `uv run --env-file .env python -m quiztonic.smoke`, which makes one small real call per model, for a few thousandths of a dollar.

Some errors prevent the server from starting: `OPENROUTER_API_KEY` missing, a hash that is not 64 hexadecimal characters, an instance password under 15 characters, a broken family rule (section 4), a setting out of its bounds. The error message never repeats the faulty value.

## 2. Client keys

A **client key** is the secret an integrator sends in the `Authorization: Bearer <key>` header. QuizTonic keeps only its SHA-256 **hash** (a 64-character string computed from the key, from which the key cannot be recovered). Logs and traces show only its first 8 characters, the key id ([API](api.md), F-22).

### Creating a key

```bash
uv run quiztonic hash-key
```

The command prints the key **once**, then its hash. Give the key to the client; put **only the hash** in `.env`, several hashes separated by commas:

```dotenv
QUIZTONIC_API_KEY_HASHES=<hash-1>,<hash-2>
```

The same command exists in the Docker image, beside `quiztonic config`: these two are the commands of the installed package.

### Changing a key (rotation)

The repository describes no rotation procedure. This one follows from how it works: the list accepts several hashes, and it is read only when the server starts.

1. Create the new key: `uv run quiztonic hash-key`.
2. Add its hash to the list, **without removing the old one**: `QUIZTONIC_API_KEY_HASHES=<old>,<new>`.
3. Restart: `docker compose up -d --build`, or stop and restart `make run`. Both keys work.
4. Give the new key to the client. To know when it is in use, follow the key id (`api_key_id`) in the `quiz_generated` log event.
5. Remove the old hash and restart. The old key then gets a 401.

A lost key cannot be recovered: only the hash is kept. For a compromised key, remove its hash and restart.

### A password for the web app

On a server of your own (Dokploy, a VPS), the web app is easier with a password than with a key to paste: set `QUIZTONIC_APP_PASSWORD` (at least 15 characters) in `.env` or in the platform's environment variables, and restart. The web app then opens on a sign-in screen; once signed in, the browser keeps a session for 30 days, in a cookie the page's scripts cannot read ([api.md](api.md#browser-sessions), C-69). Nothing to run on the server: no command, no hash.

- **Ending every session** (a lost laptop, a password seen): change the password and restart.
- **Behind a TLS proxy** (Traefik in Dokploy), the cookie is marked `Secure` when the proxy sends `X-Forwarded-Proto: https`, as Traefik does. The sign-in limit then counts every attempt from the proxy's address: 5 a minute for everyone, which suits a server with one user.
- **Keys still work** beside the password, for integrators and scripts.

### If there are neither keys nor a password

With no hash in `QUIZTONIC_API_KEY_HASHES` and no `QUIZTONIC_APP_PASSWORD`, the server starts but writes the `no_client_keys` warning at startup, and **every quiz request is refused** (401 `unauthorized`). `/v1/health`, `/v1/ready`, `/docs` and the web app's pages stay reachable.

`make start` replaces, for its own server only, the hashes from `.env` with the hash of its throwaway key: a variable already in the environment wins over `.env`.

## 3. OpenRouter key and spend cap

`OPENROUTER_API_KEY` is the only provider key: it pays for every model.

**Set a credit limit on this key**, in the OpenRouter account ([README](../README.md), prerequisites). It is today the only protection of the bill: there is no budget per client key (D6) and no rate limit (F-23, planned before any public instance). A client key can therefore start as many quizzes as it wants. For the public instance, the product reference asks for a monthly limit (N-25).

### When the limit is reached

OpenRouter answers 402, or 403 with a key-limit message. QuizTonic stops the whole request at once, without retrying ([verification](verification.md), [C-13](decisions.md)):

- **no question accepted:** HTTP 503, code `credit_limit_reached`;
- **some questions accepted:** HTTP 200, partial quiz, with `report.partial_reason` set to `credit_limit_reached` and the warning of the same name.

Not to be confused with 503 `upstream_unavailable`: OpenRouter unreachable, or most attempts failing on provider errors ([API](api.md)).

### Where to read each quiz's cost

- **In each response**, in the `report.cost` field:
  - `total_usd`: the real cost, in dollars, as OpenRouter returns it;
  - `by_task`: the detail per task (generation, verification, embeddings, blind check, OCR), with tokens and number of calls;
  - `complete`: `false` if at least one call did not return its cost, which is then never silently counted as zero (F-26);
  - `provider_billed_usd`: the part billed directly by a provider, when a model goes through your own provider key on OpenRouter ([models and costs](models-and-costs.md)).
- **In the log:** the `quiz_generated` event gives the cost, the duration and the questions delivered out of requested.
- **In LangSmith**, when tracing is on: in the metadata of the quiz's trace (section 5).

Order of magnitude: about $0.02 for a 10-question quiz (about $0.002 per delivered question, [status](status.md)), plus about $0.0015 per page read by OCR ([models and costs](models-and-costs.md)), so about $0.045 for 30 pages.

## 4. Models

Each task has its model, named by its OpenRouter id (`provider/model`); the default of each is in the [routing table](models-and-costs.md#routing-per-task):

| Variable | Role |
|---|---|
| `QUIZTONIC_MODELS__GENERATION` | Writes the questions |
| `QUIZTONIC_MODELS__VERIFICATION` | Re-checks each question |
| `QUIZTONIC_MODELS__BLIND` | Blind check of undeterminable options |
| `QUIZTONIC_MODELS__EMBEDDINGS` | Passage search, duplicates |
| `QUIZTONIC_MODELS__OCR` | Reads PDF pages without a usable text layer |
| `QUIZTONIC_MODELS__JUDGE` | Measurements only: the API never calls it, but the catalog checks it |

- **Reasoning effort:** `QUIZTONIC_REASONING__<TASK>`, empty by default (the model's default), except the blind check, set to `low`. `low` clearly lowers question acceptance with the current models ([configuration.md](configuration.md#variables)): do not change it without a measurement.
- **Family rule** (D7, F-25): a model's family is what precedes the `/` of its id. The verifier must come from another family than the generator, and the blind check from a family different from both. Otherwise **the server refuses to start**. The override `QUIZTONIC_ALLOW_SAME_FAMILY=true` exists, but it removes the guarantee of an independent second opinion.
- **Startup check:** the server checks each model in OpenRouter's catalog (list in section 1). After a model change, restart and look at `/v1/ready`.
- **Data policy:** by default, OpenRouter excludes providers that keep or reuse data (`QUIZTONIC_OPENROUTER_DATA_COLLECTION=deny`). `QUIZTONIC_OPENROUTER_ZDR=true` further restricts to providers that keep nothing.
- **Prompt cache** (`QUIZTONIC_GENERATION__PROMPT_CACHE`, on by default): the writing instructions are the same for every question of a document, and Anthropic bills them ten times cheaper once it has seen them. About 15 % less on the cost per question; other providers ignore the marker ([generation](generation.md), [C-38](decisions.md)).
- **Batched generation** (`QUIZTONIC_GENERATION__BATCH_SIZE`, 1 by default, from 1 to 10): above 1, the first questions are written in groups, one call per group; each question keeps its checks and its verification. At 2, the gain on top of the cache stays within measurement noise; at 4, one quiz went past the 120 s deadline.
- **Changing a default model** is measured first on the quality bench, which is paid: see [the quality bench](quality-bench.md).

## 5. LangSmith traces

A **trace** is the record of a quiz in LangSmith: each step and each model call, with its cost and duration.

### What an operator needs

- **The API** traces according to `LANGSMITH_TRACING`. With `true`, each quiz gives **exactly one trace**, failures included. Its id, the `trace_id`, is returned in the `X-Trace-ID` header and in `report.trace_id`. The catalog check, `/v1/ready` and embeddings send nothing.
- **The `quiztonic` commands** (measurement benches, replays) never trace by default, even with `LANGSMITH_TRACING=true`. Trace one with `--langsmith`, for example `make quality-smoke ARGS=--langsmith`. Such a trace can hold thousands of calls: keep it for a small run.
- **Quota:** the free plan gives about 5,000 traces a month, and one replay can use thousands: hence the measurement tools untraced by default ([C-29](decisions.md)).
- **Cost:** each model call carries the cost billed by OpenRouter, and the embeddings cost is on the trace itself. LangSmith therefore shows the quiz's real cost, the same as `report.cost`.
- **Filtering:** each trace carries `config_hash`, the configuration hash that names quality-bench runs: filter the quizzes of a measured configuration with `metadata.config_hash:<hash>` (for example the one of a run in `evals/results/bench-v1/runs/`), slow quizzes with `metadata.latency_s:>90`.
- **Retention:** 14 days on the free plan.
- **Configuration:** `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT`. The key must belong to the endpoint's region: a key created in the EU region is refused (401) by the US endpoint, and the other way round.
- **Outside Docker**, LangSmith reads only real environment variables: load `.env` with `uv run --env-file .env …`. `make run`, `make start` and `make quality-*` do it. With Docker, Compose does it.
- **Privacy:** by default (`QUIZTONIC_TRACE_CONTENT=masked`), a trace holds no document text. It keeps steps, models, verdicts, rejection codes, passage numbers, tokens and costs; every other text (prompts, quotes, questions, rationales) becomes its length, for example `<masked: 1200 chars>`. With `QUIZTONIC_TRACE_CONTENT=full`, prompts (hence document excerpts) and model answers are sent whole: keep it for your own documents, to debug. With `LANGSMITH_TRACING=false`, nothing goes to LangSmith.

### One trace per quiz, and nothing else (C-29)

- **API** (`make run`, `make start`, Docker): one generation gives exactly one root run, `quiz_generation`, whose `run_id` is the `trace_id`. Everything else is inside it: ingestion, indexing, the graph, and every model call (generation, verification, blind check, regenerations, replacement waves), including when the generation fails. The startup catalog check, `/v1/ready` and embeddings are plain HTTP requests: they send no run. Tests check this offline, with an in-memory LangSmith client and test models called through a LangChain runnable like the OpenRouter adapter (`tests/unit/test_tracing.py`, `tests/api/test_tracing.py`).
- **CLI:** the Typer root callback opens `tracing_context(enabled=False)` for the whole command (`quiztonic/cli/tracing.py`): LangChain's automatic tracer reads this context before the environment, and the SDK's cache would make an environment variable set at startup unreliable. `--langsmith` turns tracing back on for the command and requires `LANGSMITH_API_KEY` (otherwise a usage error); `--no-langsmith` is accepted and does nothing. Commands concerned: `quality run`, `replay-verifier`, `answer-check`, `ocr-check`, `blind-solve`, `quality judge-calibrate`, `quality annotate-llm` and `quality belebele`; `retrieval-check` only calls embeddings, which produce no run. The `python -m quiztonic.smoke` diagnostic never traces.
- **With `--langsmith`:** one trace per document for quality-bench runs (`eval_document`, which holds `quiz_generation` and a `judge` run with the judge's calls); one trace per command for replays and annotations (root named after the command, inputs reduced to the model and file names).

### Root run and metadata

- The root run is a `QuizService` method decorated `@traceable(name="quiz_generation")`, called with `langsmith_extra={"run_id": trace_id}`.
- The `trace_id` is a UUID v7 (`uuid.uuid7()`, native in Python 3.14, recommended by LangSmith) generated by the API: it can be returned to the integrator without waiting for LangSmith.
- The LangGraph graph runs as a child of this run, and the real cost is added to the root run's metadata through `get_current_run_tree()` at the end of generation.
- Metadata (N-18): `request_id`, `api_key_id`, `document_fingerprint`, options, models, `seed`, application version, prompt version (hash of the template file), difficulty rubric version (`rubric_version()`, shared by the generator, verifier and judge prompts) and reasoning settings per task (`reasoning`, C-17).
- Also the quality-bench configuration hash (`config_hash`, computed by `observability/tracing.py` and reused by `evals/runner.py`, which names the bench runs) and, at the end of generation, numbers to filter and chart (`delivery_rate`, `latency_s`, `first_pass_rejections`): LangSmith compares numbers only in metadata.
- `config_hash` also goes through the graph's LangChain configuration (`graph_config`), which passes it to every child run, model calls included: LangSmith itself does not copy the root run's metadata to its children.

### Structure

- Ingestion (with an `ocr` child run when pages go through vision, which holds their model calls and summarizes only the numbers of the pages read, empty and failed) and indexing (`@traceable` functions), then `plan`, and one subtree per slot (`generate` → `precheck` → `verify`…) with the model calls.
- The ingestion and indexing runs hide their inputs and summarize their outputs (`process_outputs`: source type, sizes, language and fingerprint; number of passages and vector dimension): the full document text never appears there.

### Cost in LangSmith (C-56)

- Each model call carries the cost billed by OpenRouter in `usage_metadata.total_cost` (`CostedChatOpenRouter`, a subclass of `ChatOpenRouter` that keeps its serialization id, hence the response-cache keys, C-30). LangSmith takes this cost as is.
- Without it, LangSmith shows a zero cost: `ChatOpenRouter` leaves the cost in `response_metadata`, which LangSmith does not read, and LangSmith's price table does not recognize OpenRouter ids (`anthropic/claude-haiku-5.5` versus `claude-haiku-5-5`).
- Embeddings, plain HTTP requests without a run, put their cost in the root run's `usage_metadata.total_cost`: the trace's sum equals the report's cost, except a cost estimated for lack of a provider answer.
- The root run's `cost` metadata stays the breakdown per task (C-7).

### Masking (F-31, C-57)

- `QUIZTONIC_TRACE_CONTENT`: `masked` by default, `full` to send everything.
- In masked mode, `open_wiring` (API lifespan and measurement commands) installs `MaskingClient` as the process's default LangSmith client (`install_trace_masking`, `observability/tracing.py`): a `langsmith.Client` whose `hide_inputs` and `hide_outputs` go through `mask_content`.
- Every run without an explicit client lands there: the `@traceable` roots and the LangChain model calls, whose tracer takes its parent's client.
- `mask_content` keeps keys, numbers, booleans and `None`, strings under a structure key (`type`, `role`, `name`, `id`, `model`, `status`, `difficulty`, `language`, `origin`, `fingerprint`, keys ending in `_id`, `_ids`, `_code`, `_reason`, `_type`…) and values of the pipeline's vocabulary (difficulties, question types, verdicts, failure codes, text origins, languages, graph node names); any other string becomes `<masked: N chars>`. Objects are read field by field, never serialized.
- Run errors are masked too (`mask_error`, through the SDK's `_hide_run_error` hook, on run creation and update): a parser error quotes the model's answer, hence the document. Only the exception class names and the length remain, for example `<masked: OutputParserException, ModelOutputError; 2400 chars>`.
- Kept: structure, verdicts (`passed`, each option's status and index, evidence passages), tokens, costs. Dropped: prompts, quotes, questions, rationales.
- Metadata is not masked: it never holds text (N-19).
- A client of another class already installed (the tests' recorder) is left alone.
- Tested offline: a LangChain call reaches the installed client with no client named anywhere, and no sentence of the document appears in any run of a masked quiz (`tests/unit/test_trace_masking.py`).

### Reviews in LangSmith

- When the API traces (`LANGSMITH_TRACING=true`), saving a web-app review (C-49) also sends its aggregate figures as feedback on the quiz's trace (`review_scores`, `domain/review.py`): questions reviewed, share of questions and of options agreeing with the claimed answer, claimed answers judged false, distractors judged true, undeterminable options, tag counts, felt-level agreement.
- Numbers only: no comment, no text.
- `extend_trace_retention=False`, since the SDK default would move the trace to long retention, billed as an extended trace.
- Feedback ids derive from the review and the figure (a second send replaces); `session_id` is the tracing project's id; two attempts at most.
- The `.reviews/` folder stays the reference: a failed send only logs a warning (`review_feedback_failed`). Nothing is sent when the API does not trace.
- Testers' feedback never goes there: they run the repository locally, with their own keys.

## 6. Logs

The server writes its logs to standard output. With Docker, read them with `docker compose logs -f api`.

- **Format:** structlog. `QUIZTONIC_LOG_FORMAT=auto` (default) gives aligned, coloured lines when stdout is a terminal, as structlog's documentation recommends, and JSON elsewhere (Docker, files, collectors); `console` or `json` forces one or the other. `NO_COLOR=1` removes colours. `make start` (`start.sh`) forces `console`, for a log read in the terminal.
- **Correlation:** every line carries the `request_id` (bound by the middleware, also returned on every response in the `X-Request-ID` header), then the `trace_id` (bound by the quiz route as soon as it is generated), through `contextvars`: every later line of the request, access log included, carries both. When a client reports a problem, ask for one of these two ids: they are also on error responses.
- **Access log:** Uvicorn runs with `--no-access-log`; the JSON access log is the application's. `/v1/health`, polled by the healthcheck every 30 s, is left out.
- **Errors 500:** logged only once, in JSON with both ids. The request middleware logs it and answers itself, instead of letting it rise to `ServerErrorMiddleware`, which Starlette always re-raises and Uvicorn would write a second time as plain text.
- **Never content nor keys:** no document text, no key, which the tests check (N-19). A failed model call keeps only the error type.
- **Diagnosing a partial quiz without a trace:** one event per request (`quiz_generated`), one per OCR phase (`ocr_finished`) and one per finished slot (`slot_finished`), detailed below.

| Event | What it says |
|---|---|
| `request` | One line per request: method, path, status, duration (`/v1/health` excluded); a request cancelled before its answer (server shutdown) has no status and `cancelled: true`; a quiz whose client disconnected has status 499 |
| `client_disconnected` | The client closed the connection during its quiz, which is cancelled ([api.md](api.md#endpoints)) |
| `quiz_generated` | One per quiz: status, latency, cost, questions delivered and requested, key id; a cancelled quiz has no status and `cancelled: true` |
| `slot_finished` | One per question attempted: id, zone, difficulty, type, replacement of, status, attempts, failure codes, provider errors |
| `ocr_finished`, `ocr_page_failed`, `ocr_budget_exhausted` | Reading pages by OCR: pages sent, read, empty, failed, budget, duration, cost; `ocr_page_failed` per failed page with its code; budget exhausted |
| `web_page_fetched`, `web_page_refused`, `web_page_failed`, `web_page_timeout` | Reading a web page: site name only (never the rest of the address), redirects, size, duration; refusal by DNS or the address check |
| `catalog_check_failed` | Why `/v1/ready` fails |
| `no_client_keys` | No client key configured |
| `model_call_failed` | A failed model call (error type only) |
| `review_feedback_failed` | A web-app review's figures could not be sent to LangSmith (section 5) |

The repository provides no log collector and no retention period.

## 7. Limits

Each can be changed in `quiztonic.toml` (`[limits]`, `[web]`) or by its environment variable; the defaults come from `src/quiztonic/config.py`. The product reference plans to adjust them after measurement (Q-7).

| Limit | Setting | Default | Beyond |
|---|---|---|---|
| File size | `QUIZTONIC_LIMITS__MAX_FILE_MB` | 20 MB | 413 `payload_too_large` |
| Pages of a PDF | `QUIZTONIC_LIMITS__MAX_PAGES` | 100 | 413 `too_many_pages` |
| Extracted characters | `QUIZTONIC_LIMITS__MAX_CHARS` | 250,000 | 413 `document_too_long` |
| Minimum text | `QUIZTONIC_LIMITS__MIN_CHARS` | 500 | 422 `document_too_short` |
| Pages to read by OCR | `QUIZTONIC_LIMITS__MAX_OCR_PAGES` | 30 | 413 `too_many_pages`, before any paid call |
| Request deadline | `QUIZTONIC_GENERATION__DEADLINE_S` | 120 s | Partial quiz (`deadline_exceeded`), or an error if no question is accepted |
| Attempts per quiz | `QUIZTONIC_GENERATION__ATTEMPT_BUDGET_FACTOR` | 2 × the number of questions | Partial quiz (`budget_exhausted`) |
| Regenerations per question | `QUIZTONIC_GENERATION__MAX_REGENERATIONS` | 2 | The question is replaced |
| Questions processed in parallel | `QUIZTONIC_GENERATION__MAX_CONCURRENCY` | 20 (every question of the largest quiz) | The next ones wait |
| Timeout of a generation or verification call | `QUIZTONIC_GENERATION__LLM_TIMEOUT_S` | 60 s | Attempt failed |
| Hedging an unanswered verification | `QUIZTONIC_GENERATION__VERIFICATION_HEDGE_S` | 20 s (0 = never) | The verification is sent a second time; the first answer wins |
| Blind-check timeout | `QUIZTONIC_GENERATION__BLIND_TIMEOUT_S` | 60 s | Attempt failed |
| Minimum time for an attempt | `QUIZTONIC_GENERATION__MIN_ATTEMPT_S` | 15 s | No new attempt |
| OCR time budget | `QUIZTONIC_OCR__BUDGET_S` | 25 s, within the deadline | Remaining pages reported as failed (`ocr_failed_pages`) |
| Web page size, after decompression | `QUIZTONIC_WEB__MAX_MB` | 5 MB | 413 `payload_too_large` |
| Time to read a web page, redirects included | `QUIZTONIC_WEB__TIMEOUT_S` | 10 s | 504 `url_timeout` |
| Redirects of a web page | `QUIZTONIC_WEB__MAX_REDIRECTS` | 3 | 502 `url_fetch_failed` |

- **Request body:** cut as soon as it exceeds its limit, before any reading (413 `payload_too_large`). For a file, the maximum size plus 1 MiB; for JSON, 6 bytes per allowed character plus 64 KiB, so about 1.6 MB by default; for an attempt at a stored quiz, 64 KiB.
- **Number of questions:** from 1 to 20 per quiz, 10 by default (F-7).
- **Deadline:** it starts when the request is received; reading the document, OCR included, uses the same time as generation. A hosting platform must therefore let an HTTP request last more than 120 s, with a margin ([product](product.md)).
- **OCR:** `QUIZTONIC_OCR__ENABLED=false` turns it off. Only the PDF text layer is then read, and a PDF with too little of it gets a 422 `pdf_no_text_layer`. The other settings (`__MAX_CONCURRENCY`, `__SIDE_PX`, `__MAX_OUTPUT_TOKENS`) are in [configuration.md](configuration.md#variables).
- **Web pages:** `QUIZTONIC_WEB__ENABLED=false` turns off reading pages by their address (422 `url_not_allowed`). The server reads only pages of the public web: an address leading to a private machine, the loopback or the cloud metadata service is refused, including after a redirect ([ingestion](ingestion.md)).

## 8. Response cache

The **response cache** keeps the answers of model calls already paid for by measurements, so that a re-run measurement replays them instead of paying again ([C-30](decisions.md)).

- **Who uses it:** the measurement commands only (`quiztonic quality run`, hence `make quality-*`, as well as `quality baseline` and `quality baseline-judge`). **Never the API:** a real quiz always calls the models.
- **Where it is:** `.cache/quiztonic/llm.sqlite`, at the root of the main checkout, shared by all its worktrees. Git ignores it.
- **What it replays:** the answer, the original cost and the original duration. Reports thus keep the product cost and show beside it the money actually spent and the share of replayed calls. A run at 100 % replayed is a copy, not a new measurement.
- **Bypassing it for one run:** `--no-cache` (for example `make quality-dev ARGS=--no-cache`) pays every call.

### Purging it

The repository has no purge command, and does not say when to purge. An answer is replayed only for a strictly identical call (same model, same messages, same parameters), and a change of the cache format discards old entries on its own: purging mostly frees space.

The cache is an SQLite database, sometimes with two companion files (`-wal`, `-shm`). To empty it, while no measurement runs, delete them from the root of the main checkout (not from a worktree):

```bash
rm .cache/quiztonic/llm.sqlite*
```

The deletion is permanent. The file is recreated empty at the next run.

**What a purge costs:** no result is lost, since reports are in git. But the following runs pay all their calls again, at the costs of [the tiers](quality-bench.md#splits-and-tiers); `make quality-estimate TIER=dev` gives the current estimate. The saving the cache offered also disappears: after a change of the verifier alone, a re-run paid only for verification.

## 9. Updates, backup and deployment

### What holds state

| Item | State | Backup |
|---|---|---|
| The API | No document, no plain key, and the passage index lives for one request (D2, N-12). A restart loses nothing but what the quiz memory keeps on disk. | Nothing to back up |
| Quiz memory | One SQLite file: delivered quizzes (with their quotes, never the document) and attempts, per client key (F-42) | [Quiz memory](#quiz-memory) |
| `.env` | The secrets: OpenRouter key, client key hashes, LangSmith key. Never in git. | The repository provides nothing |
| `quiztonic.toml` | Optional settings that differ from the defaults, no secret. Never in git. | Copy it with your configuration |
| Response cache | A local file, rebuilt by paying the calls again (section 8) | Optional |
| Measurement results | `evals/results/`, versioned in git: the only source of truth | Git |
| Downloaded quality-bench documents | Ignored by git; `make quality-fetch` downloads them again and checks their hashes, and the GitHub release `bench-v1` keeps a copy | If the repository is recreated, copy this release again ([the quality bench](quality-bench.md)) |
| LangSmith traces | Kept 14 days on the free plan | None |

### Quiz memory

The quizzes the API delivered and the attempts at them, in one SQLite file (F-42, [api.md](api.md#quiz-memory)): `data/quiztonic.sqlite` in the main checkout with `./start.sh`, the `quiztonic-data` volume (`/app/data`) with `docker compose`. Git and the Docker build context ignore `data/`.

- **What it holds:** each quiz as delivered, its quotes from the document included, a title (file name, page address or first line of a pasted text), the client key's identifier, and each attempt's answers and score. Never the document, never a key.
- **How long:** 90 days, 500 quizzes per scope ([configuration.md](configuration.md)); purged at startup and at every new quiz.
- **Backup:** copy the file while the server is stopped, or use SQLite's online backup while it runs (it copies a consistent state, write-ahead log included):

  ```bash
  uv run python -c "import sqlite3; sqlite3.connect('data/quiztonic.sqlite').backup(sqlite3.connect('backup.sqlite'))"
  ```

  In the container: the same command with `docker compose exec api python -c "…"` on `/app/data/…`, then `docker compose cp api:/app/data/backup.sqlite .`.
- **Erasing it:** `DELETE /v1/quizzes` (or "Delete every quiz" in the web app) for one key's quizzes; for everything, stop the server and delete the file with its `-wal` and `-shm` companions, or `docker compose down -v` (which deletes the volume).
- **Schema changes:** the file carries its schema version; a newer QuizTonic migrates it at startup, and an older one refuses a file newer than itself instead of damaging it.

### Updating

The repository describes no procedure to update an instance. With its commands: fetch the new code, then `make install` (without Docker) or `docker compose up -d --build` (the image is rebuilt). New defaults reach you as long as neither `.env` nor `quiztonic.toml` sets those settings: run `uv run quiztonic config check` to find lines of `.env` that repeat an old default, then check `/v1/ready`.

### Deploying a shared instance: not decided yet

Installing a personal instance, for one user behind a password, is a step-by-step procedure in [deployment.md](deployment.md#on-a-server). This section is about opening one instance to several testers. The public demo is not one: it generates nothing and holds no secret ([deployment.md](deployment.md#a-demo-instance)).

No production target is chosen, and none is needed while testers run QuizTonic on their own machine with their own key (decided on 2026-12-07, [decisions.md](decisions.md)). The hosting platform is an open question (Q-1): it must let a request last longer than the deadline, cost $20 a month at most, and preferably be in the EU.

If a shared instance opens one day (N-25), this is what it needs first. Two of these are code not written yet: the rate limit per key (F-23) and reading files in an isolated process with bounded resources and no network (N-14); the future rate-limit counters will be in memory, hence a single instance.

| # | Requirement | Why | How | Who | Effort |
|---|---|---|---|---|---|
| H1 | **Rate and concurrency limit** ([F-23](product.md)) | Without it, a key can start as many quizzes as it wants: only the credit limit stops the spending. | Code: 10 requests per minute and 2 concurrent quizzes per key, 4 in total (product reference values); 429 with `Retry-After`; in-memory counters, single instance. | Claude (dedicated session) | ½ day |
| H2 | **Per-key quota** ([N-25](product.md), "low-quota demo keys") | Cap each tester, for example 30 quizzes a day, so a single one does not drain the budget. | Code: one daily counter per key, in memory (reset on restart, acceptable for a few testers); 429 `quota_exceeded`. Can go in the same PR as H1. | Claude | 2 h |
| H3 | **Egress firewall, or web pages turned off** ([ingestion.md](ingestion.md)) | The code checks are a first line of defence. On a shared server, the container sees the other services on the same Docker network. | To start, `QUIZTONIC_WEB__ENABLED=false`. Later, `DOCKER-USER` (iptables) rules on the container's subnet: refuse private ranges, loopback, link-local and 169.254.169.254, and allow only ports 80 and 443 outbound. | The maintainer (server), with instructions from Claude | 0 (off) or 1 h |
| H4 | **Dedicated OpenRouter key with a cap** | Keep the instance's spending apart from the measurements'. | New key on openrouter.ai, a limit of about $12 a month for example, monthly reset if the account offers it. | The maintainer | 5 min |
| H5 | **One client key per tester** | Be able to cut off one person and read their usage. | `uv run quiztonic hash-key` once per tester; the key is sent over a private channel; changing the list requires a restart. | The maintainer | 10 min |
| H6 | **HTTPS and proxy timeouts** | The key travels in the `Authorization` header. A quiz can last up to 120 s. | Traefik (Dokploy) with a Let's Encrypt certificate. **Caution:** if the domain goes through Cloudflare's proxy, it cuts at 100 s. Then a DNS-only subdomain is needed, or a deadline lowered to 90 s. | The maintainer | 30 min |
| H7 | **Review mode off** | It copies each uploaded document to the server's disk ([C-49](decisions.md)), acceptable on the maintainer's machine, not on a shared instance. | Do not set `QUIZTONIC_APP__REVIEW_DIR` (off by default; only `./start.sh --review` sets it). | The maintainer | 0 |
| H8 | **LangSmith traces** | A trace holds the prompts, hence excerpts of the testers' documents, kept 14 days, and the maintainer can read them. | `LANGSMITH_TRACING=false` on the instance. If the LangSmith session proposes collecting feedback, explicit consent in the page and the input masking planned by [F-31](product.md) will be needed. | LangSmith session | — |
| H9 | **Note to testers** | They must know where their documents go. | A few lines in the invitation message, or at the top of `/app`: documents sent to OpenRouter then to the model providers (no retention or training, by policy); QuizTonic keeps the quizzes (with their quotes) and scores on the machine that runs it, never the documents; no confidential documents or other people's personal data; whom to write to to have something removed. | Claude (text), the maintainer (sending) | 30 min |
| H10 | **Container limits and logs** | On a shared server, a large document must not starve the neighbours. | 2 GB memory limit and 1 to 2 CPUs; Docker log rotation (`max-size`, `max-file`). | The maintainer | 15 min |

**Later, if the trial widens:** HTTP security headers set by the proxy (CSP, HSTS, `X-Content-Type-Options`), `uvicorn --proxy-headers` for the real client address in the logs, restricting OpenRouter to providers with zero retention (`QUIZTONIC_OPENROUTER_ZDR=true`, to test with the default models), a tester feedback page without a copy of the document.

#### Minimal deployment considered

```text
tester's browser ── HTTPS ──▶ Traefik (Let's Encrypt) ──▶ quiztonic:8000 container
                                                            │  Docker network of its own
                                                            │  2 GB, 1-2 CPU, no root rights
                                                            └─▶ egress: OpenRouter only at first
                                                                (web pages off)
```

- **Variables:** `OPENROUTER_API_KEY` (the dedicated key from H4); `QUIZTONIC_API_KEY_HASHES` (one fingerprint per tester); `QUIZTONIC_WEB__ENABLED=false`; `LANGSMITH_TRACING=false`; `QUIZTONIC_APP__ENABLED=true` (testers use `/app`); `QUIZTONIC_LOG_FORMAT=json`.
- **Check after deployment:** `/v1/ready` answers 200; a request without a key gets 401; a submitted URL gets 422 `url_not_allowed`; a test quiz succeeds and its cost appears in the report.

| Option | Cost | For | Against |
|---|---|---|---|
| **The existing Dokploy server** (simplest) | $0 extra | Already in place, Traefik and certificates are managed, deployment from the GitHub repository | Shared host: the egress firewall (H3) and resource limits (H10) matter more |
| Small dedicated VPS (Hetzner, OVH, Scaleway…) | about $6 a month | Full isolation, firewall simple to set up | One more server to keep up to date |
| Managed service (Fly.io, Render, Railway, Cloud Run…) | $0 to about $12 a month | No server to manage | Maximum request duration to check for each (120 s; [Q-1](product.md)), and egress firewall often impossible: web pages to leave off |
