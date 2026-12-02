.PHONY: install lint format typecheck test run demo eval corpus corpus-check

# Load .env into the environment when it exists: pydantic-settings reads QUIZTONIC_* and
# OPENROUTER_API_KEY from it by itself, but the LangSmith SDK only sees real variables.
ENV_FILE := $(if $(wildcard .env),--env-file .env)

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run shellcheck start_demo.sh

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src evals

test:
	uv run pytest -q

run:
	uv run $(ENV_FILE) uvicorn quiztonic.api.app:create_app --factory --reload --no-access-log

# One-command local demo: ephemeral client key, reload, /demo opened, live logs (start_demo.sh).
# Options: make demo PORT=8001 ARGS=--no-open
demo:
	@./start_demo.sh $(ARGS)

eval:
	uv run $(ENV_FILE) quiztonic eval --suite mini

# Test corpus (evals/datasets/corpus): download the listed files and check their SHA-256, then
# generate the synthetic ones. Free, no model, no .env: python -I, untrusted files as data.
corpus:
	uv run python -I evals/corpus/fetch.py
	uv run python -I evals/corpus/generate.py

# Run every corpus document through today's ingestion, compare with the manifest and write
# evals/datasets/corpus/results/ingestion_check.md (local, offline, free).
corpus-check:
	uv run python -I evals/corpus/check.py
