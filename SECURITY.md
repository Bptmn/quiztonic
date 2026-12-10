# Security policy

## Reporting a vulnerability

Please report vulnerabilities **privately**, through GitHub: on this repository, open the **Security** tab, then **Report a vulnerability**. Do not open a public issue, and do not include real documents or keys in the report.

You can expect an answer within a week. This is a personal project maintained by one person: there is no bounty, but every valid report is credited in the fix unless you prefer otherwise.

## Supported versions

Only the default branch is maintained. There are no releases with long-term support.

## Scope

In scope:

- the API and the web app at `/app` (`src/quiztonic/api/`, `web/`): authentication, request limits, error responses that could leak keys, document text or internal details;
- reading of uploaded files and web pages (`src/quiztonic/ingestion/`): crafted files that crash the server, exhaust its memory or time, or escape the archive checks; addresses that reach private networks despite the SSRF checks ([ingestion](docs/ingestion.md#web-pages));
- the quiz memory (`src/quiztonic/storage/`, `src/quiztonic/api/memory.py`): reaching the quizzes or scores of another client key, or more of a document being stored than the quotes of its questions;
- secrets: anything that could expose `OPENROUTER_API_KEY`, client keys or LangSmith keys, in logs, traces or responses.

Out of scope:

- spending the OpenRouter credit of an instance with a valid client key (rate limiting is not implemented; the spend cap is the credit limit on the OpenRouter key, see [docs/operations.md](docs/operations.md));
- prompt injection inside a document that only changes the quiz generated from that same document;
- findings that need a modified `.env` or access to the host.

## Running QuizTonic safely

- Put a credit limit on the OpenRouter key the server uses.
- Keep `compose.yaml`'s port bound to `127.0.0.1` unless a reverse proxy with TLS sits in front.
- A public demo (`QUIZTONIC_DEMO=true`) holds no secret and refuses to start with one; it writes nothing a visitor sends (scores stay in each visitor's browser) and its accepted limits are listed in [docs/decisions.md](docs/decisions.md) (C-72, C-new).
- Before exposing web page reading to other people, add an egress firewall ([ingestion](docs/ingestion.md#web-pages)), or set `QUIZTONIC_WEB__ENABLED=false`.
