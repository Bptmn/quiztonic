# Contributing to QuizTonic

Thanks for your interest. QuizTonic is a personal portfolio project, maintained by one person: issues and small pull requests are welcome, and large changes are best discussed in an issue first.

**Just trying QuizTonic?** The [install guide](docs/deployment.md#on-your-computer) explains how to run it with your own OpenRouter key and how to send feedback without sharing your documents.

## Languages

- **Code, comments, tests, commit messages, pull request titles**: English.
- **Documentation** (`docs/`, measurement reports): English. Write new ones in English. Issues and pull request descriptions: English preferred.

## Setup and checks

Python 3.14 with [uv](https://docs.astral.sh/uv/).

```bash
make install               # uv sync --locked, then the pre-commit hooks (ruff, gitleaks)
make lint typecheck test   # ruff, shellcheck, mypy --strict, pytest
```

The tests never call the network: models are scripted (`tests/support/fakes.py`), embeddings are deterministic fakes, OpenRouter HTTP is mocked with `respx`. A pull request must pass the same checks in CI, plus gitleaks and a Docker build.

- One test: `uv run pytest tests/unit/test_pdf.py::test_name -q`.
- An intended change to the API contract: `UPDATE_SNAPSHOT=1 uv run pytest tests/api/test_openapi_contract.py`.

## Rules that matter

- **No paid calls in tests.** Commands that spend OpenRouter credits (`make quality-*`, `quiztonic replay-verifier`, …) are for measurements, with your own key: they are listed in [AGENTS.md](AGENTS.md), and the cost of a bench run in [docs/quality-bench.md](docs/quality-bench.md#splits-and-tiers).
- **Never commit secrets or personal documents.** `.env` stays local; gitleaks runs on every commit and in CI.
- **Layering** ([docs/index.md](docs/index.md#the-architecture-in-brief)): `domain` depends on nothing; `ingestion`, `retrieval` and `llm` depend on `domain`; `generation` on those. `tests/unit/test_layers.py` enforces it.
- **Behaviour changes** update the part's reference page ([docs/index.md](docs/index.md) says which), [docs/decisions.md](docs/decisions.md) for a new lasting choice, and [docs/status.md](docs/status.md) when a default or a reference moves.
- **The quality bench is frozen** (`evals/datasets/bench-v1/`): never edit it; a change to its data is a new version (see its `README.md`).
- **Dependencies**: permissive licences only (MIT, BSD, Apache-2.0, ISC, MPL-2.0 unmodified…), no GPL or AGPL. Say why in the pull request.
- **Test and benchmark documents**: CC0, CC BY, public domain, Licence Ouverte; CC BY-SA for data files only; never NC, ND, GPL or unknown licences. Record the licence and attribution in the dataset's `LICENSE.md`.

## Commits and pull requests

- Commit messages and pull request titles follow `type(scope): summary` (`feat`, `fix`, `docs`, `test`, `build`, `ci`, `perf`, `refactor`), as in `git log`.
- Open pull requests against `development`; `main` is updated from it. Keep them small and focused; fill in the template.
- The project is developed with coding agents: [AGENTS.md](AGENTS.md) holds the working rules every agent follows (imported by `CLAUDE.md` for Claude Code), and they apply to human contributors too.

## Reporting

- Bugs: the bug report form. Include the `request_id` shown in the error, never the document.
- Vulnerabilities: privately, see [SECURITY.md](SECURITY.md).

By contributing, you agree that your contribution is licensed under the [MIT licence](LICENSE).
