# Security policy

## Reporting a vulnerability

Please report vulnerabilities **privately**, through GitHub: on this repository, open the **Security** tab, then **Report a vulnerability**. Do not open a public issue, and do not include real documents or keys in the report.

You can expect an answer within a week. This is a personal project maintained by one person: there is no bounty, but every valid report is credited in the fix unless you prefer otherwise.

*En français : signalez une faille en privé, par l'onglet **Security** puis **Report a vulnerability**, jamais par une issue publique.*

## Supported versions

Only the default branch is maintained. There are no releases with long-term support.

## Scope

In scope:

- the API and the `/demo` page (`src/quiztonic/api/`): authentication, request limits, error responses that could leak keys, document text or internal details;
- reading of uploaded files and web pages (`src/quiztonic/ingestion/`): crafted files that crash the server, exhaust its memory or time, or escape the archive checks; addresses that reach private networks despite the SSRF checks (DESIGN §4.8);
- secrets: anything that could expose `OPENROUTER_API_KEY`, client keys or LangSmith keys, in logs, traces or responses.

Out of scope:

- spending the OpenRouter credit of an instance with a valid client key (rate limiting is not implemented; the spend cap is the credit limit on the OpenRouter key, see `docs/EXPLOITATION.md`);
- prompt injection inside a document that only changes the quiz generated from that same document;
- findings that need a modified `.env` or access to the host.

## Running QuizTonic safely

- Put a credit limit on the OpenRouter key the server uses.
- Keep `compose.yaml`'s port bound to `127.0.0.1` unless a reverse proxy with TLS sits in front.
- Before exposing web page reading to other people, add an egress firewall (DESIGN §4.8), or set `QUIZTONIC_WEB__ENABLED=false`.
