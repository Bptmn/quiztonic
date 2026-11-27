.PHONY: install lint format typecheck test run eval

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
	uv run uvicorn quiztonic.api.app:create_app --factory --reload

eval:
	uv run quiztonic eval --suite mini
