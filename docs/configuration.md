# Configuration

Every setting QuizTonic reads, its default and its effect, and how settings are validated and loaded. `.env.example` lists what a user sets, one comment each; `src/quiztonic/config.py` is the code. For a short tour, read [Configuration](README.md#configuration) in the guide first; the default models are in [models-and-costs.md](models-and-costs.md#routing-per-task) and the measured configuration in [status.md](status.md#default-configuration).

> Identifiers: `F-n` are in [product.md](product.md); `Dn` and `C-n` in [decisions.md](decisions.md).

## Rules

- `pydantic-settings`, prefix `QUIZTONIC_`, nesting by `__`. The standard names of third-party tools are kept.
- **Unknown names under a known group stop startup**: `QUIZTONIC_MODELS__GENERATON` stops it instead of leaving the default in place. Each settings group refuses unknown keys (`extra="forbid"`, the pydantic-settings mechanism for nested models), in the environment as in `.env`.
- **A misspelled group name** (`QUIZTONIC_MODLES__GENERATION`), like any unknown top-level name, matches no field and stays ignored, as pydantic-settings documents.
- Tests check that each line of `.env.example` names a real setting (`tests/unit/test_config.py`) and that the table below lists every setting of `config.py`, and only those (`tests/unit/test_configuration_doc.py`).

## Variables

| Variable | Default | Role |
|---|---|---|
| `OPENROUTER_API_KEY` | — (required) | OpenRouter key |
| `QUIZTONIC_API_KEY_HASHES` | — (required) | Hashes of the client keys ([api.md](api.md#authentication)) |
| `QUIZTONIC_MODELS__GENERATION`, `__VERIFICATION`, `__EMBEDDINGS`, `__JUDGE`, `__BLIND`, `__OCR` | see [models-and-costs.md](models-and-costs.md#routing-per-task) | Routing per task |
| `QUIZTONIC_REASONING__GENERATION`, `__VERIFICATION`, `__JUDGE`, `__BLIND`, `__OCR` | empty (the model's default), except `__BLIND`: `low` | OpenRouter reasoning effort (`none` … `max`), validated against the catalog; an empty value falls back to the model's default |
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
| `QUIZTONIC_DEMO_ENABLED` | `true` | Test page `GET /demo` (and redirect of `/`) |
| `QUIZTONIC_DEMO__REVIEW_DIR` | empty | Review mode of the test page (C-49, [api.md](api.md#demo-page-review-mode)): folder where `POST /demo/reviews` saves the reviews; empty, the route does not exist. `./start.sh --review` sets it to `.reviews/` of the main checkout; without `--review`, `start.sh` clears it for its server |
| `QUIZTONIC_MEMORY__ENABLED` | `true` | Quiz memory (F-42, C-66, [api.md](api.md#quiz-memory)): every delivered quiz is kept for its client key; `false` keeps nothing, and the memory routes answer 404 `memory_disabled` |
| `QUIZTONIC_MEMORY__PATH` | `data/quiztonic.sqlite` | The SQLite file, relative to the working directory unless absolute; its folder is created readable by its owner only. `./start.sh` uses `data/` of the main checkout, the Docker image `/app/data/quiztonic.sqlite` in a volume |
| `QUIZTONIC_MEMORY__SCOPE` | `key` | `key`: each client key sees only its own quizzes; `instance`: every key of the server sees them all, for one user whose key changes at every start (`./start.sh` sets it) |
| `QUIZTONIC_MEMORY__RETENTION_DAYS`, `__MAX_QUIZZES` | `90`, `500` | Days a quiz is kept (0: until deleted); quizzes kept per scope (one key, or the whole server), the oldest deleted first |
| `QUIZTONIC_LOG_FORMAT` | `auto` | Log rendering: `auto` (readable lines if stdout is a terminal, JSON otherwise), `console` or `json` ([operations.md](operations.md)) |
| `QUIZTONIC_TRACE_CONTENT` | `masked` | Document text in LangSmith traces: `masked` (structure, verdicts, codes, numbers and costs only) or `full` (F-31, [operations.md](operations.md)) |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT` | — | Tracing (EU region possible; the key must belong to the endpoint's region) |

## Bounds and loading

- **Bounds checked at startup:** durations and the budget factor > 0, concurrency and caps ≥ 1 (`MEMORY__MAX_QUIZZES` included), `MEMORY__RETENTION_DAYS`, `MAX_REGENERATIONS`, `MIN_ATTEMPT_S`, `MIN_CHARS` and `VERIFICATION_HEDGE_S` ≥ 0, `MIN_CHARS` ≤ `MAX_CHARS`, `OCR__MAX_OUTPUT_TOKENS` ≥ 256; the other ranges (`BATCH_SIZE`, `OCR__SIDE_PX`, `WEB__*`) are given in their rows.
- **Loading `.env`:** the LangSmith SDK reads only environment variables: outside Docker, `.env` is loaded by `uv run --env-file .env` (targets `make run`, `make demo` and `make quality-*`).
- **Precedence:** a variable already present in the environment wins over `.env`, in uv as in pydantic-settings: `start.sh` uses this to replace the key hashes with that of an ephemeral key.
