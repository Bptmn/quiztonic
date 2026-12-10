# REST API

The HTTP contract: endpoints, request and response, the quiz memory, RFC 9457 errors, client-key authentication, and the `/app` web app with its review mode. The live contract is served at `/docs` and `/openapi.json`, and a snapshot test guards it. For a short tour, read [API and web app](README.md#api-and-web-app) in the guide first.

> Identifiers: `F-n`, `N-n`, `Q-n`, `US-n` are in [product.md](product.md); `Dn` and `C-n` in [decisions.md](decisions.md).

## Endpoints

| Method and path | Body | Role |
|---|---|---|
| `POST /v1/quizzes` | `application/json`: `{source, options}` | Generation from text, Markdown or a web page by its address ([ingestion.md](ingestion.md#web-pages)) |
| `POST /v1/quizzes/from-file` | `multipart/form-data`: `file`, `options` (JSON) | Generation from a file: PDF, Word (DOCX), PowerPoint (PPTX), OpenDocument (ODT, ODP), EPUB book, SRT or WebVTT subtitles, PNG, JPEG or WebP image, Markdown or text ([ingestion.md](ingestion.md#upload-formats)) |
| `GET /v1/quizzes` | — (query: `limit`, `cursor`) | The stored quizzes of the key, newest first ([Quiz memory](#quiz-memory)) |
| `GET /v1/quizzes/{id}` | — | One stored quiz in full, with its attempts |
| `POST /v1/quizzes/{id}/attempts` | `application/json`: `{answers}` | Record an attempt, scored by the server |
| `DELETE /v1/quizzes/{id}`, `DELETE /v1/quizzes` | — | Delete one stored quiz, or all those of the key, with their attempts (204) |
| `GET /v1/health` | — | Liveness |
| `GET /v1/ready` | — | Configuration validated, OpenRouter catalog loaded |
| `GET /docs`, `GET /redoc`, `GET /openapi.json` | — | Documentation; the two pages load Swagger UI and ReDoc from a CDN at exact versions (`api/docs.py`) |

- **Two endpoints rather than one all-purpose multipart:** JSON stays natural for text and URLs, binary upload avoids base64 encoding (+33 %), and both return exactly the same schema *(C-9)*. In P1, flashcards will follow the same model (`/v1/flashcards`, `/v1/flashcards/from-file`).
- **Test injection:** `create_app(settings=None, *, service=None, catalog=None, store=None)` lets a test service, a test catalog monitor and a temporary quiz memory be injected; with an injected service and no `store`, the memory is off. The real wiring (httpx clients, catalog, models, embeddings) lives in `wiring.py` and is shared with the measurement CLI.
- **Body cap:** `BodyLimitMiddleware` bounds the request body by wrapping `receive`, so also for chunked bodies (without `Content-Length`): 413 `payload_too_large` beyond `max_file_mb` + 1 MiB (multipart envelope) for upload, beyond `max_chars` × 6 + 64 KiB for JSON, and beyond 64 KiB for an attempt at a stored quiz.
- **Key before body:** `ApiKeyGateMiddleware` checks the client key of a `POST` to a quiz route, an attempt route under `/v1/quizzes/` included (and to the review route, when review mode is on), before anything reads the body, and answers the same 401 `unauthorized` problem as the route's own check: without a valid key, an upload is never received (C-62, [Authentication](#authentication)).
- **Client disconnect:** once the body is read, the route waits for the server's `http.disconnect` message beside the generation. If the client closes the connection first, the quiz is cancelled at once: no further model call starts, calls in flight are abandoned, and the cost already incurred stays in the `quiz_generated` log line, logged with `cancelled: true` after a `client_disconnected` line. The access log records status 499 `client_disconnected`, a code no client receives (C-62).
- **Execution:** handlers are `async` and execution is synchronous for the client (D1). Uvicorn runs a single process and concurrency comes from asyncio. There is no rate limiting or per-key quota today (F-23, deferred to any shared instance, [decisions.md](decisions.md) D6).

## Request

```json
{
  "source": { "type": "markdown", "text": "# Photosynthèse\n..." },
  "options": {
    "count": 10,
    "difficulty": { "easy": 3, "medium": 5, "hard": 2 },
    "types": { "single": 7, "multiple": 3 },
    "focus": { "sections": ["Phase claire"] },
    "language": null,
    "seed": null
  }
}
```

- `source` is a union discriminated by `type`: `text` or `markdown` with `text`, or `url` with `url` (2,048 characters at most, [ingestion.md](ingestion.md#ssrf-guard)). A validation error names the variant in its location (`body.source.markdown.text`).
- Distributions accept counts (sum = `count`) or proportions (sum = 1, rounded by the largest-remainder method). `focus` accepts `pages: {from, to}` for a PDF or `sections: [...]` for Markdown.
- Unknown fields are refused at every level (`source`, `options`, `focus`, `pages`), including in the upload's `options` field: 422 `validation_error` that names the field without repeating its value (N-14). The OpenAPI schema declares it (`additionalProperties: false`).

## Response

200:

```json
{
  "id": "019b0a6e-5c4e-7d21-9f3a-2b8c1d4e5f60",
  "quiz": {
    "language": "fr",
    "questions": [
      {
        "id": "q-01",
        "type": "multiple",
        "difficulty": "medium",
        "stem": "Quels éléments sont produits pendant la phase claire ? (plusieurs réponses possibles)",
        "options": ["ATP", "Glucose", "NADPH", "CO2"],
        "correct_indices": [0, 2],
        "explanation": "...",
        "citations": [
          { "passage_id": "p-0012", "page": 4, "char_start": 10234, "char_end": 10391,
            "quote": "...", "origin": "text_layer", "supports_options": [0, 2] }
        ]
      }
    ]
  },
  "report": {
    "requested": 10, "delivered": 10,
    "by_type": { "single": 7, "multiple": 3 },
    "by_difficulty": { "easy": 3, "medium": 5, "hard": 2 },
    "attempts": 13, "regenerations": 3, "replacements": 0, "first_pass_rejections": 3,
    "rejections": { "citation_not_found": 1, "key_exact": 1, "blind_defensible": 1 },
    "blind_check": { "checked": 2, "rejected": 1, "failed": 0 },
    "coverage": 0.9,
    "cost": { "total_usd": 0.0222, "complete": true, "provider_billed_usd": 0.0,
              "by_task": {
                "generation": { "cost_usd": 0.0108, "input_tokens": 65000, "output_tokens": 9000,
                                "calls": 13, "estimated": false },
                "verification": { "cost_usd": 0.0101, "input_tokens": 65000, "output_tokens": 8000,
                                  "calls": 13, "estimated": false },
                "embeddings": { "cost_usd": 0.0005, "input_tokens": 25000, "output_tokens": 0,
                                "calls": 3, "estimated": false },
                "blind": { "cost_usd": 0.0008, "input_tokens": 3000, "output_tokens": 400,
                           "calls": 2, "estimated": false } } },
    "latency_ms": 41250,
    "models": { "generation": "anthropic/claude-haiku-5.5", "verification": "openai/gpt-oss-120b",
                "embeddings": "openai/text-embedding-3-small",
                "blind": "deepseek/deepseek-v4-flash-0731" },
    "seed": 81723, "partial_reason": null,
    "warnings": [], "skipped_pages": [], "damaged_pages": [], "ocr_pages": [], "ocr_failed_pages": [],
    "request_id": "req_…", "trace_id": "…"
  }
}
```

- **`id`** is the identifier the quiz memory keeps the quiz under ([Quiz memory](#quiz-memory)); `null` when the memory is off, or when this quiz could not be stored (the quiz is delivered all the same, and the log says `quiz_not_stored`).
- **`blind_check`** counts the questions sent to the blind check (`checked`), those it rejected (`rejected`, equal to `rejections.blind_defensible`) and its failed calls (`failed`); all are zero when no option stayed undeterminable.
- **Warnings** are stable codes:
  - `pages_skipped`, `text_layer_damaged`, `pages_ocr_failed`, `language_unsupported`, `credit_limit_reached`;
  - `cost_incomplete` ([models-and-costs.md](models-and-costs.md#cost-tracking));
  - `html_converted`: HTML pasted in the text field and converted ([ingestion.md](ingestion.md#pasted-html));
  - `duplicate_check_skipped`: at least one question accepted without a duplicate check, because its embeddings call expired or failed ([verification.md](verification.md#duplicates));
  - `hard_as_medium`: the targeted zone does not have two distinct passages, so the requested hard questions became medium ([retrieval.md](retrieval.md#coverage-plan)).
- **Page lists:** `skipped_pages`, `damaged_pages`, `ocr_pages` (pages read by OCR) and `ocr_failed_pages` (pages whose OCR failed or did not finish within its budget) give the numbers of the PDF pages concerned ([ingestion.md](ingestion.md#pdf)); they are empty for text.
- **Citation location:** a citation drawn from a page read by OCR carries `"origin": "ocr"`. A citation from a web page carries its address (`"url"`), `null` for any other source. A citation from subtitles (F-41) carries the instant of the cue where it starts (`"timestamp": "00:01:02.500"`), and a citation from an EPUB book the nearest title above it (`"chapter"`); both are `null` for any other source.

## Quiz memory

*F-42, C-66*. Every delivered quiz is kept, so that whoever made it can find it again, read it, retake it and delete it. The web app uses it for its "My quizzes" view ([Web app](#web-app)).

- **What is kept:** one row per quiz in a SQLite file (`QUIZTONIC_MEMORY__PATH`, [configuration.md](configuration.md)):
  - the API response, exactly as delivered: questions, options, right answers, explanations, **the quotes from the document**, and the report (costs, models, warnings, ids);
  - a title: the file name, the page address, or the first line of a pasted text, cut at 120 characters;
  - the client key's identifier (8 characters of its hash, never the key), the time, the source kind, the language, the question count, the cost;
  - each attempt: the options ticked per question, which were right, the score and the time.

  **The document itself is never kept**: no passage, no text nobody quotes, no uploaded file, no embedding (a test checks that a paragraph no question quotes is nowhere in the file).
- **Who sees what:** QuizTonic has one user per instance, so with `QUIZTONIC_MEMORY__SCOPE=instance` (the default) the whole server shares one memory: every client key and the browser session (password sign-in) see the same quizzes, and `./start.sh`'s key, new at every run, finds the earlier ones. With `key`, for a server shared by several integrators, a key reaches only the quizzes it made; another key's quiz answers 404 `quiz_not_found`, exactly as a missing one, so ids reveal nothing. There are no user accounts.
- **How long:** a quiz is deleted after `QUIZTONIC_MEMORY__RETENTION_DAYS` (90 by default; 0 keeps it until deleted), and the oldest go first beyond `QUIZTONIC_MEMORY__MAX_QUIZZES` per scope (500). Expired quizzes are hidden at once and deleted at startup and at every new quiz. A deleted quiz takes its attempts with it, and SQLite overwrites the deleted rows (`secure_delete`); the file and its folder are readable by their owner only.
- **List:** `GET /v1/quizzes?limit=50&cursor=…` (1 to 100 per page) answers `{items, next_cursor, retention_days}`; each item gives `id`, `created_at`, `title`, `source_kind` (`text`, `markdown`, `url`, `file`), `language`, `question_count`, `cost_usd`, `attempt_count`, `last_score`, `best_score`. Pass `next_cursor` back as `cursor` for the next page; it is `null` on the last one.
- **Read:** `GET /v1/quizzes/{id}` answers `{summary, result, attempts}`: the list item, the response as delivered (without `id`) and the attempts, newest first. A row stored by a QuizTonic whose response had another shape answers 404 and logs `stored_quiz_unreadable`.
- **Retake:** `POST /v1/quizzes/{id}/attempts` with `{"answers": [{"question_id": "q-01", "chosen": [0, 2]}, …]}` (50 answers at most; `chosen` holds at most 4 option indices, each from 0 to 3; unknown fields refused). The server scores each answer against the right answers (right when the ticked options are exactly the right ones) and answers 201 with `{id, created_at, score, total, answers}`; `total` is the quiz's question count, so an unanswered question counts as wrong. An answer to a question the quiz does not have, or an index outside the 4 options, is a 422 `validation_error`.
- **Delete:** `DELETE /v1/quizzes/{id}` (204, or 404 `quiz_not_found`) and `DELETE /v1/quizzes` (204, every quiz of the scope).
- **Memory off:** with `QUIZTONIC_MEMORY__ENABLED=false`, nothing is stored, `id` is `null`, and these routes answer 404 `memory_disabled`.
- **Logs:** `quiz_memory_opened` at startup (schema version, quizzes purged, scope); `quiz_not_stored` (error type only) and `stored_quiz_unreadable` (quiz id only). Never a title, a question or a quote.
- **Backup and erasure:** [operations.md](operations.md#quiz-memory).

## Errors

F-19, RFC 9457. An `application/problem+json` response with `type` (`urn:quiztonic:problem:<code>`), `title`, `status`, `detail`, `instance` (`request_id`) and a `code` extension. The OpenAPI schema declares each 4xx and 5xx response with this media type (`problems.py` corrects what FastAPI files under `application/json`), and each route declares only the errors it can return: 415 applies to upload and to an address that leads to something other than an HTML page; 502 and 504 exist only for the JSON route, which reads web pages.

| HTTP | `code` |
|---|---|
| 400 | `invalid_request` (JSON body, or the upload's `options` field, that is not parsable JSON, or a malformed multipart form; parsable but non-conforming JSON stays a 422 `validation_error`) |
| 401 | `unauthorized` (no valid key or session; also a wrong password at sign-in) |
| 403 | `cross_origin` (a change made with the browser session from a page that is not this server's own, [Browser sessions](#browser-sessions)); `demo_read_only` (making or deleting a quiz, or recording an attempt, on a [demo instance](#a-demo-instance)) |
| 404 | `not_found` (no endpoint at this path); `quiz_not_found` (no stored quiz with this id for this key: deleted, expired, never kept or another key's); `memory_disabled` (the server keeps no quizzes) |
| 405 | `method_not_allowed` (with the `Allow` header) |
| 413 | `payload_too_large` (file, ZIP-based file (DOCX, PPTX, ODT, ODP, EPUB), image or slide images beyond their caps, [ingestion.md](ingestion.md#caps), or web page beyond its size cap, [ingestion.md](ingestion.md#web-pages)), `too_many_pages` (PDF pages, slides, or pages to read by OCR beyond their cap), `document_too_long` |
| 415 | `unsupported_media_type` (format not accepted: the message names the recognized format, or says why the text is refused, then lists the accepted formats and also points text and Markdown to `POST /v1/quizzes`, [ingestion.md](ingestion.md#upload-formats); an address that leads to a PDF, with the invitation to send it as an upload, or to a file other than HTML, [ingestion.md](ingestion.md#web-pages)) |
| 422 | `validation_error`; `document_too_short` (for a web page, the message adds that a page built by JavaScript is not read and says what to send, [ingestion.md](ingestion.md#web-pages)); `url_not_allowed` (address refused by the SSRF guard, unknown name included, without saying why, or reading of web pages turned off, [ingestion.md](ingestion.md#ssrf-guard)); `pdf_no_text_layer` (no readable page, or too little text because pages have their content outside the text layer and OCR is off, read nothing or failed, or more than half of the text-bearing pages lost by OCR; the message names the pages and their cause, [ingestion.md](ingestion.md#pdf)); `pdf_unreadable`; `document_unreadable` (ZIP-based file (DOCX, PPTX, ODT, ODP, EPUB) or image damaged or truncated, DRM-protected EPUB, or package built in a way refused for security: nested archive, absolute or `..` path, DTD or entity, [ingestion.md](ingestion.md#security-of-archives-and-markup); HTML of a web page or pasted that decoding or the extractor cannot read, [ingestion.md](ingestion.md#web-pages)); `no_text_detected` (no slide of a PPTX has readable text, or an image without readable text because OCR is off, read nothing or failed, [ingestion.md](ingestion.md#upload-formats)); `focus_empty`; `no_valid_question` |
| 429 | `too_many_attempts` (sign-in: more than 5 attempts a minute from one address, or 20 in all; with `Retry-After`) |
| 502 | `url_fetch_failed` (web page: server unreachable, response other than 2xx, redirect without target or one too many, unknown compression) |
| 503 | `upstream_unavailable` (OpenRouter unreachable, or no validated question because of provider errors), `credit_limit_reached` (HTTP 402, or a 403 whose message names a key or credit limit, [models-and-costs.md](models-and-costs.md#model-port-and-implementation)) |
| 504 | `url_timeout` (web page not arrived within its total time limit, [ingestion.md](ingestion.md#web-pages)) |

- **Q-5 is settled this way:** no validated question → 422 `no_valid_question` if every attempt completed but was rejected (the content is at fault), 503 `upstream_unavailable` if most attempts failed on OpenRouter errors. A call cut by the deadline, or that did not start because the deadline had passed, is not an OpenRouter error; indexing too slow to leave time for one attempt gives a 503 ([architecture.md](architecture.md#three-level-deadline)).
- **Client values in `detail`:** a `detail` that repeats a value sent by the client (the requested sections of `focus_empty`) replaces an isolated surrogate (JSON escape `\ud800`, which UTF-8 cannot encode) with U+FFFD, as in the document text ([ingestion.md](ingestion.md#normalization)), instead of failing with a 500.
- **Unexpected errors** give a 500 `internal_error` with a generic message, logged only once (`unhandled_exception`, [operations.md](operations.md)).
- **Headers:** every response carries `X-Request-ID`. As soon as a quiz route has generated the `trace_id`, the response also carries `X-Trace-ID`, **including on error** (422, 503, 500): the integrator can cite the trace of a failure. A validation error, raised before the route, has none. With CORS, both headers are exposed to the browser (`expose_headers`).

## Authentication

F-22.

- Header `Authorization: Bearer <key>` (`HTTPBearer` scheme, visible in OpenAPI).
- **Every route needs the key (or a [browser session](#browser-sessions)) except a public list** that neither spends credit nor reads a quiz: `/v1/health`, `/v1/ready`, `/v1/session` (signing in and out), the contract (`/openapi.json`, `/docs`, `/redoc`) and the web app's shell, scripts and fonts (`/`, the `/app` screens, `/app/assets/…`, `/app/fonts/…`). Without a valid key, every other route answers the same 401 `unauthorized`, before it tells anything else (that the memory is off, that a quiz does not exist). `tests/api/test_route_access.py` reads the route table, so a route added later is covered at once.
- `QUIZTONIC_API_KEY_HASHES` holds the **SHA-256 hashes** of the keys, separated by commas: no key in clear in the configuration. `quiztonic hash-key` generates a random key and its hash.
- At startup, each hash must be a hexadecimal SHA-256 (64 characters, brought to lowercase), otherwise the configuration is refused without quoting the faulty value.
- **Checked before the body:** for the quiz routes (the attempt route included), a middleware checks the key before the body is read, so an unauthenticated client never gets its upload received or parsed; the `require_api_key` dependency checks it again for the route, gives it the key identifier and declares the scheme in OpenAPI ([Endpoints](#endpoints)).
- Verification: SHA-256 of the presented key, compared with each hash with `hmac.compare_digest`. Key identifier for logs and traces: the first 8 characters of the hash.

## Browser sessions

C-69. For a server of your own, so the web app opens with a password instead of a client key.

- **On:** set `QUIZTONIC_APP_PASSWORD` (at least 15 characters, else startup stops; [configuration.md](configuration.md#variables)). Off by default: the web app then asks for a client key, and `./start.sh` hands it one.
- **The password is never kept.** At startup the server derives its SHA-256, compared in constant time at sign-in, and a signing key by scrypt (about 128 MiB and a few tenths of a second, once): a stolen cookie gives no fast way to try passwords against its signature (`domain/sessions.py`).
- **Routes:** `GET /v1/session` tells whether the server has a password and whether this browser is signed in (public: it reveals nothing else); `POST /v1/session` with `{"password": "…"}` answers 204 and sets the cookie, 401 `unauthorized` for a wrong password, 429 `too_many_attempts` beyond 5 attempts a minute from one address or 20 in all; `DELETE /v1/session` removes the cookie from this browser.
- **The cookie** `quiztonic_session` holds `<end>.<signature>`: the end of the session, 30 days after sign-in and never extended, and an HMAC of it with the signing key. No session is stored: each request checks the signature and the end. It is `HttpOnly` (the page's script cannot read it, so a flaw in the page cannot steal it), `SameSite=Strict` (never sent with a request started by another site) and `Secure` over HTTPS, behind a TLS proxy too when it sends `X-Forwarded-Proto: https`.
- **Every protected route accepts it** in place of a key ([Authentication](#authentication)); its quizzes belong to the owner `session` in the [quiz memory](#quiz-memory), apart from those of each key unless the scope is `instance`.
- **Same origin for changes:** the browser sends the cookie by itself, and `SameSite` looks only at the site, so a page on a sibling subdomain (a public showcase on `demo.example.dev`, say) could send it to a private instance on `app.example.dev`. Every change made with the cookie (any method but GET, HEAD and OPTIONS) must therefore carry an `Origin` that names the host it was sent to, else 403 `cross_origin`. A bearer key needs no such check: the browser never adds it by itself.
- **Signing out** removes the cookie from this browser only. To end every session everywhere, change the password: the signing key changes, and every signature fails at the next request.

## Web app

`GET /app` serves the web app: a React + TypeScript app built by Vite from `web/` into `api/static/app/`, which is committed, so running QuizTonic needs Python only (C-67, [decisions.md](decisions.md); working on it: [development.md](development.md#web-app)). It is a plain client of the public endpoints with the client key, outside the OpenAPI contract.

- **Screens and addresses:** a new quiz (document and options, then the waiting screen) at `/app`; the quiz, one card at a time, at `/app/play`; its results at `/app/results`; "My quizzes" at `/app/quizzes`, and a kept quiz opened for review at `/app/quizzes/{id}` (C-63 for the cards and the results); Settings at `/app/settings`, Help at `/app/help`. The server sends the same page on each of these addresses (`PAGE_PATHS` in `api/webapp.py`), so Back, reload and links work; any other `/app/...` address is a 404. A quiz screen without a quiz in the tab (after a reload) goes back to `/app`, except a kept quiz, which reloads from the memory.
- **Assets:** `GET /app/assets/{name}` serves the build's script and stylesheet, whose names carry a content hash, cached a year (`immutable`); the page itself is revalidated (`no-cache`), so a new build reaches the browser at once. Only the files of the build are served (anything else is a 404 `not_found`).
- **Typefaces:** two under the SIL Open Font License (`api/static/fonts/`), from `GET /app/fonts/{name}`, limited to the three files the app uses and cached a week, so it needs no third-party host.
- **Content-Security-Policy:** `default-src 'self'` (the icon is a `data:` URL), no framing, no form posting elsewhere; the build has no inline script.
- **Link preview:** the page carries Open Graph and Twitter `<meta>` tags with the landing page's title, description and image (`https://quiztonic.bvelabs.dev/og.png`, an absolute URL), so a shared link to any screen shows a card. The page never loads that image, so the CSP is unchanged.
- **Keys:** `./start.sh` opens `/app#key=…`; the app reads the key from the fragment (which never reaches the server), keeps it for the tab only and removes it from the address, and shows no key box; a 401 then means that server stopped. Otherwise a key box asks for the client key, which can be remembered in the browser.
- **Settings and theme:** the header links to Settings, whose choices stay in the browser (`localStorage`), never on the server (C-74): the theme, light, dark or the device's own (the default, from `prefers-color-scheme`), and the choices a new quiz opens with (number of questions, level, several right answers, language), which "Back to the usual choices" forgets. The page applies the theme before its first render. On a demo instance, Settings offers the theme only.
- **Help:** answers to the common questions (formats, how answers are checked, missing questions, levels, what is kept, cost, where settings live; on a demo instance, that it makes no quiz), the quiz keys, and a link to open a GitHub issue.
- **Keyboard:** on a card, a letter (or its number) picks an option, Enter checks then moves on, the left and right arrows move between cards.

`GET /` redirects to `/app`. None of these routes is in the OpenAPI contract, and none exists when `QUIZTONIC_APP__ENABLED` is off. The former `/demo` addresses answer 404, with no redirect (C-71).

"My quizzes", from the header, lists the quizzes the memory kept, says how long they are kept and that the document is not, and offers for each one **Review** (the last round's answers and every correction, with its quotes), **Retake** and **Delete**, plus **Delete every quiz**; the results of a quiz offer **Retake the quiz**. Each full round (not a "Replay the misses") is sent as an attempt when its results first show ([Quiz memory](#quiz-memory)). It loads every page of the list at once (100 per call) and opens on numbers computed in the browser: quizzes made (by language), rounds played, quizzes not taken yet, the average of the best scores and how many reached 100 %, and the money spent on models; on a demo instance, the number of quizzes and questions, the model cost per quiz, and the visitor's own rounds and best score, kept in the browser. A search on titles (case and accents ignored), filters (To retake, when the last round scored under 70 %; Not taken; French; English) and a sort (newest, lowest last score, A to Z) narrow the list. With no quiz kept, it invites to make a first one; with the memory off, it says so and its link disappears.

## A demo instance

*C-72*. With `QUIZTONIC_DEMO=true` ([configuration.md](configuration.md#variables)), the instance is a public, read-only showcase; how to run one: [deployment.md](deployment.md#a-demo-instance).

- **No authentication:** every request passes, under the key identifier `demo`; the instance holds no key hash, no password and no OpenRouter key (it refuses to start with one). `GET /v1/session` answers `"demo": true`, which the web app reads.
- **Allowed:** listing and reading the stored quizzes. Nothing a visitor does is written: the web app keeps each visitor's rounds in their browser (C-new).
- **Refused with 403 `demo_read_only`:** `POST /v1/quizzes`, `POST /v1/quizzes/from-file`, `POST /v1/quizzes/{id}/attempts` (every POST is answered before the body is read), `DELETE /v1/quizzes/{id}` and `DELETE /v1/quizzes`. Review mode cannot be on, so `POST /app/reviews` does not exist.
- **Readiness:** `/v1/ready` answers `ready` without a catalog check, since a demo calls no model.
- **The memory:** reset to the committed demo quizzes at startup and every night at 03:00 UTC; the demo refuses a memory file that holds quizzes without its mark (`PRAGMA application_id`).
- **The web app** opens on "My quizzes", with a "Try a sample quiz" button on the first quiz of the list; shows a banner on every screen (a demo, scores kept in the browser, quizzes reset every night, a link to install it); hides the key box, the sign-out, the delete buttons and the trace id; opens the quotes after each answer, labelled "From the article"; keeps each round in `localStorage` and shows it in "My quizzes" and in Review; says on Settings what an installation sets there; and answers "Make my quiz" with a dialog that explains why and links to the install guide.

## Web app review mode

*C-49*. The owner judges quizzes made from their own documents, from the web app, and their judgements are kept for analysis. It complements the quality bench and does not replace it: a sample of real use that reveals defects absent from the bench, calibrates the automatic level and correctness labels set by Claude, and gives the overall feel of the difficulty. These documents are personal: they stay on the machine, outside git, the Docker image, the bench and the versioned reports.

- **Activation:** `QUIZTONIC_APP__REVIEW_DIR` ([configuration.md](configuration.md)), set by `./start.sh --review` to `.reviews/` of the main checkout (without `--review`, the script clears it for its server), shared by its worktrees; ignored by `.gitignore` and `.dockerignore`. Without this setting, or without `QUIZTONIC_APP__ENABLED`, the route does not exist (404) and the app has no review controls. With it, the page, on each of its addresses, gets `<body data-review-mode="on">`.
- **Page:**
  - A level choice (A mix, or all Easy, Medium or Hard) joins the options, in review mode or not; it fills `options.difficulty`.
  - In review mode, a card's level stays hidden until it is checked, so as not to colour the feeling.
  - On each card, once checked: a verdict per option (true, false, undeterminable) pre-filled with the claimed answer, changed options marked; the felt difficulty, not pre-filled; eight defect tags and a comment; a "Do not count this question" box.
  - One block per quiz, on the results page: four overall tags, a comment and the save button.
  - Nothing is sent before "Save review"; until then, a draft (API response, options, source, review) stays in the browser's `localStorage`. After saving, the review is locked, so as not to create a duplicate.
- **Route:** `POST /app/reviews`, outside the OpenAPI contract, client key required. Multipart: the `record` part (`ReviewSubmission`, `domain/review.py`) and the `source` part (the uploaded file or the pasted text; nothing for a web page, whose address is in `record`). The submission must cover every question of the quiz, in order, with a verdict per option; a validation error returns only the location and the message, never the submitted text. The body is bounded by `BodyLimitMiddleware` (upload cap plus 8 MiB).
- **Why the page sends the source back:** the alternative, keeping each upload in the server's memory for a few minutes under the request id, would touch the public route, would also keep the API clients' documents, and would lose everything on restart, which `--reload` causes at every change in `src/`. The page already holds the uploaded `File` or the pasted text. After a page reload, the browser has lost the `File`: the page asks to choose the file again and checks its name, its size and its SHA-256 hash, computed at generation.
- **Storage:** one folder per review, `YYYY-MM-DDTHH-MM-SS_<8 hex>/`, written aside then renamed (complete or absent):
  - `review.json` (`ReviewRecord`): source with original name, path of the copy, SHA-256 and size; requested options; full API response, report included; review; version, commit and state of the repository; non-secret settings that shape a quiz (models, reasoning, generation, OCR, caps, web);
  - `source/`: copy of the file under a sanitized name, or `text.md`.

  Folders are created with mode `0700`.
- **Logs:** the `review_saved` event gives the review id, the source type, the size, the number of questions and of counted questions, the quiz's trace and the key id; never the file name, the document, the quiz or the comments (tested).
- **Analysis:** `quiztonic reviews summary` (`cli/measure/reviews.py`, present only in a checkout, [architecture.md](architecture.md#layering-rule)), free and offline, reads `.reviews/` of the main checkout (`--dir` for another folder) and writes to the terminal only: agreement of the verdicts with the claimed answer by question type and by level (per option, per whole question, and the direction of disagreements: correct answer judged false, wrong answer judged true, undeterminable), a claimed level × felt level matrix, the count of each tag by level, overall tags, distribution of difficulty choices; `--comments` adds the comments. Nothing is written to `evals/results/`.
- **Testers' feedback**: testers run QuizTonic at home, with their own OpenRouter key ([deployment.md](deployment.md)). `quiztonic reviews summary --share` prints the same aggregates in Markdown, to paste into the repository's "Test feedback" form: versions and commits, models, type of each source (kind, and extension for a file), questions delivered over requested, median cost and duration per quiz, warning codes. It prints no stem, option, quote, file name, page address or local path; comments only with `--comments`, preceded by a reminder not to copy the document (a test checks it).
- **Sent to LangSmith** when the API traces: the review's aggregate figures, as feedback on the quiz's trace ([operations.md](operations.md)).
