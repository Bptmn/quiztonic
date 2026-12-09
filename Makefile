.PHONY: install lint format typecheck test run start web-install web-dev web-check web-build \
	reading-fetch reading-check reading-bench-check \
	quality-fetch quality-verify quality-estimate quality-smoke quality-screen quality-dev quality-test \
	quality-compare quality-publish

# Load .env into the environment when it exists: pydantic-settings reads QUIZTONIC_* and
# OPENROUTER_API_KEY from it by itself, but the LangSmith SDK only sees real variables.
# LANGSMITH_TRACING=true traces the API (one trace per quiz). The quiztonic commands below
# never trace unless given --langsmith (ARGS=--langsmith): traces cost a monthly quota.
ENV_FILE := $(if $(wildcard .env),--env-file .env)

# --locked: never rewrite uv.lock behind your back (local runs must match CI exactly).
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
	uv run shellcheck start.sh

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy src evals tests/support

test:
	uv run pytest -q

run:
	uv run $(ENV_FILE) uvicorn quiztonic.api.app:create_app --factory --reload --no-access-log

# One-command local start (start.sh), the app as a user gets it: OpenRouter key asked once, /app opened ready.
# Options: make start PORT=8001 ARGS="--review --dev --no-open"
start:
	@./start.sh $(ARGS)

# The web app (web/, C-67): React + TypeScript built by Vite into src/quiztonic/api/static/app/,
# which is committed, so running QuizTonic needs uv only. Node is needed to change the app.
web-install:
	cd web && npm ci

# Vite serves the app with live reload at http://localhost:5173/app; run `make run` beside it
# for the API (calls to /v1 go to port 8000).
web-dev:
	cd web && npm run dev

# What CI checks for web/: the typed client matches the OpenAPI snapshot, types, lint, tests.
web-check:
	cd web && npm run gen:api && npm run typecheck && npm run lint && npm test

# Rebuild the committed app after a change to web/ (CI fails if it differs from the source).
web-build:
	cd web && npm run build

# Two measurement benches (C-25, C-37):
# - reading bench: how files are read, no model, free and offline;
# - quality bench: the frozen bench-v1 generates quizzes and measures them.

# Reading bench, multi-format corpus (evals/datasets/corpus): download the listed files and check
# their SHA-256, then generate the synthetic ones. No model, no .env: python -I, files as data.
reading-fetch:
	uv run python -I evals/corpus/fetch.py
	uv run python -I evals/corpus/generate.py

# Run every corpus document through today's ingestion, compare with the manifest and write
# evals/datasets/corpus/results/ingestion_check.md (local, offline, free).
reading-check:
	uv run python -I evals/corpus/check.py

# Reading bench, quality bench files: compare today's ingestion of every bench-v1 file with the
# recorded fingerprints (evals/results/bench-v1/ingestion.json; ARGS=--update records them).
reading-bench-check:
	uv run quiztonic reading check $(ARGS)

# Quality bench (evals/datasets/bench-v1, skill .claude/skills/benchmark). Free: bring the
# downloads (release archive with RELEASE=bench-v1, else corpus copies and original URLs),
# check every file against SHA256SUMS and the manifest.
quality-fetch:
	uv run quiztonic quality fetch $(if $(RELEASE),--release $(RELEASE))
	uv run quiztonic quality verify --require-downloads

quality-verify:
	uv run quiztonic quality verify

# Expected spend of a tier: make quality-estimate TIER=dev ARGS="--judge --repeat 2"
# (add --profile easy-single to price a run of easy single-answer questions only).
quality-estimate:
	uv run quiztonic quality estimate --tier $(or $(TIER),smoke) $(ARGS)

# Paid (OpenRouter): each run checks its estimate against BUDGET (dollars) before any call.
# smoke ~0.08 $, screen ~0.16 $, dev ~0.55 $, test ~0.55 $ without judge. The test split also
# needs REASON. screen runs 6 dev documents (stage 1 before a full dev run, C-60).
# ARGS: --judge, --repeat N, --no-cache, --langsmith, --profile easy-single (every question
# easy, single answer; default mixed, the manifest's options). Compare runs of one profile only.
quality-smoke:
	uv run $(ENV_FILE) quiztonic quality run --tier smoke --budget-usd $(or $(BUDGET),0.2) $(ARGS)

quality-screen:
	uv run $(ENV_FILE) quiztonic quality run --tier dev --subset screen \
		--budget-usd $(or $(BUDGET),0.4) $(ARGS)

quality-dev:
	uv run $(ENV_FILE) quiztonic quality run --tier dev --budget-usd $(or $(BUDGET),1.0) $(ARGS)

quality-test:
	uv run $(ENV_FILE) quiztonic quality run --tier test --budget-usd $(or $(BUDGET),1.0) \
		--reason "$(REASON)" $(ARGS)

# make quality-compare BASE=evals/results/bench-v1/runs/<a>.json CAND=evals/results/bench-v1/runs/<b>.json
# A screening run against a stored full dev run: add SUBSET=screen (restricts both sides).
quality-compare:
	uv run quiztonic quality compare $(foreach f,$(BASE),--baseline $(f)) \
		$(foreach f,$(CAND),--candidate $(f)) $(if $(SUBSET),--subset $(SUBSET))

# Mirror recorded runs into LangSmith experiments, nothing generated (free; one long-lived trace
# per document): make quality-publish RUN="evals/results/bench-v1/runs/<a>.json ..." ARGS=--yes
quality-publish:
	uv run $(ENV_FILE) quiztonic quality publish $(RUN) $(ARGS)
