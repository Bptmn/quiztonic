.PHONY: install lint format typecheck test run eval

# Load .env into the environment when it exists: pydantic-settings reads QUIZTONIC_* and
# OPENROUTER_API_KEY from it by itself, but the LangSmith SDK only sees real variables.
ENV_FILE := $(if $(wildcard .env),--env-file .env)

install:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src evals

test:
	uv run pytest -q

run:
	uv run $(ENV_FILE) uvicorn quiztonic.api.app:create_app --factory --reload --no-access-log

eval:
	uv run $(ENV_FILE) quiztonic eval --suite mini
