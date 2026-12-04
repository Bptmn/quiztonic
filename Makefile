.PHONY: install lint format typecheck test run demo eval corpus corpus-check \
	bench-fetch bench-verify bench-check bench-estimate bench-smoke bench-dev bench-test bench-compare

# Load .env into the environment when it exists: pydantic-settings reads QUIZTONIC_* and
# OPENROUTER_API_KEY from it by itself, but the LangSmith SDK only sees real variables.
# LANGSMITH_TRACING=true traces the API (one trace per quiz). The quiztonic commands below
# never trace unless given --langsmith (ARGS=--langsmith): traces cost a monthly quota.
ENV_FILE := $(if $(wildcard .env),--env-file .env)

# --locked: never rewrite uv.lock behind your back (several sessions share the checkout).
# The git hooks run ruff and gitleaks on each commit (.pre-commit-config.yaml).
install:
	uv sync --locked
	uv run pre-commit install

# Everything CI checks besides gitleaks and the Docker image: run it before any push.
.PHONY: check
check: lint typecheck test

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

# make eval ARGS="--repeat 3" (judge off, cache on); add --judge, --no-cache or --langsmith as needed.
eval:
	uv run $(ENV_FILE) quiztonic eval --suite mini $(ARGS)

# Test corpus (evals/datasets/corpus): download the listed files and check their SHA-256, then
# generate the synthetic ones. Free, no model, no .env: python -I, untrusted files as data.
corpus:
	uv run python -I evals/corpus/fetch.py
	uv run python -I evals/corpus/generate.py

# Run every corpus document through today's ingestion, compare with the manifest and write
# evals/datasets/corpus/results/ingestion_check.md (local, offline, free).
corpus-check:
	uv run python -I evals/corpus/check.py

# Frozen benchmark (evals/datasets/bench-v1, DESIGN C-25, skill .claude/skills/benchmark).
# Free: bring the downloads (release archive with RELEASE=bench-v1, else corpus copies and
# original URLs), check every file against SHA256SUMS and the manifest, check the ingestion.
bench-fetch:
	uv run quiztonic bench fetch $(if $(RELEASE),--release $(RELEASE))
	uv run quiztonic bench verify --require-downloads

bench-verify:
	uv run quiztonic bench verify

bench-check:
	uv run quiztonic bench check

# Expected spend of a tier: make bench-estimate TIER=dev ARGS="--judge --repeat 2"
bench-estimate:
	uv run quiztonic bench estimate --tier $(or $(TIER),smoke) $(ARGS)

# Paid (OpenRouter): each run checks its estimate against BUDGET (dollars) before any call.
# smoke ~0.10 $, dev ~0.55 $, test ~0.57 $ without judge. The test split also needs REASON.
bench-smoke:
	uv run $(ENV_FILE) quiztonic bench run --tier smoke --budget-usd $(or $(BUDGET),0.2) $(ARGS)

bench-dev:
	uv run $(ENV_FILE) quiztonic bench run --tier dev --budget-usd $(or $(BUDGET),1.0) $(ARGS)

bench-test:
	uv run $(ENV_FILE) quiztonic bench run --tier test --budget-usd $(or $(BUDGET),1.0) \
		--reason "$(REASON)" $(ARGS)

# make bench-compare BASE=evals/results/bench-v1/runs/<a>.json CAND=evals/results/bench-v1/runs/<b>.json
bench-compare:
	uv run quiztonic bench compare $(foreach f,$(BASE),--baseline $(f)) \
		$(foreach f,$(CAND),--candidate $(f))
