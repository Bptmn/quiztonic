# Model Benchmark Implementation Plan

> **Archivé** : plan livré le 2026-12-02 ; ne pas réexécuter. L'état actuel est dans DESIGN.md et docs/status.md.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A replayable `quiztonic benchmark` command (one task varied at a time, versioned candidate list, spend cap, coded decision rule) and a `quiztonic replay-verifier` command that re-verifies recorded candidates with another model.

**Architecture:** Both commands live in the root `evals` package next to the existing runner. `benchmark` loops over candidates, overrides one task's model (and optional reasoning effort) in `Settings`, reuses the eval runner for each configuration and aggregates the per-run `SuiteReport`s into one row per configuration, then applies guardrails and the decision rule. `replay-verifier` reads recorded eval JSON reports, rebuilds each document's index, renders the production verification prompt for each recorded candidate and compares the aggregated verdict with the recorded one.

**Tech Stack:** Python 3.14, Pydantic 2, typer, `tomllib` (stdlib), asyncio, structlog, existing fakes (`ScriptedStructuredModel`, `FakeEmbeddings`, `build_service`).

**Spec:** `docs/superpowers/specs/2026-12-02-model-benchmark-design.md`

## Global Constraints

- No test calls the network; use the fakes in `tests/support/`.
- Never read, print or copy `.env`. Real runs only through `uv run --env-file .env …` (controller only).
- Prompts and `generator.py` / `verifier.py` behaviour unchanged: the rendered verification messages must be byte-identical to today's.
- Family rule (F-25): generation and verification families (prefix before the first `/`) differ unless `settings.allow_same_family`; no candidate whose family equals the judge model's family.
- Guardrail thresholds (spec §5), exact values: `faithfulness >= 0.95`, `key_exact >= 0.95`, `difficulty_matches >= 0.75`, `distractors_plausible >= reference - 0.07`, `delivery_rate (mean) >= 0.95`, `latency_p95_s (mean) <= 90.0`, `citations_valid (min over runs) == 1.0`.
- Cost target constant: `COST_TARGET_USD = 0.001` per delivered question.
- Ties: two configurations whose `[min, max]` ranges of `cost_per_delivered_usd` overlap are tied on cost; tie-break by mean of judge `faithfulness` and `key_exact` (higher wins), then `difficulty_matches`, then `distractors_plausible`, then lower `latency_p95_s` mean.
- If the cheapest eligible configuration does not cost less than the reference mean, the choice is the reference (keep current configuration).
- Markdown reports in French, in the style of `evals/report.py` (use its `_table`, `_pct` helpers or equivalent); JSON with `sort_keys=True, indent=2, ensure_ascii=False`.
- mypy strict (`uv run mypy src evals`), ruff check and format clean; Conventional Commits; add files one by one (never `git add -A`); trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

- A candidate rejected by the catalog check (unknown model, unsupported effort) must be recorded as `catalog_rejected` with its errors and must not stop the other candidates. Test in Task 3.
- The spend cap must stop *before* a run that would exceed it, never mid-run, and the report must list skipped candidates as `budget_skipped`. Test in Task 3.
- A candidate with `reasoning` unset must clear an effort inherited from the environment for that task (model default), not keep it. Test in Task 1.
- Replay: a recorded candidate rejected only as `duplicate` was accepted by the verifier and must count as reference-accepted; precheck failures, timeouts, upstream errors and `verifier_output_invalid` are not replayable. Test in Task 4.
- Replay: a model error on one item is counted in `errors` and does not abort the replay. Test in Task 5.

---

### Task 1: Candidate list and configuration override

**Files:**
- Create: `evals/benchmark.py`
- Test: `tests/unit/test_benchmark.py`

**Interfaces:**
- Produces:
  - `BenchmarkTask = Literal["generation", "verification"]`
  - `class Candidate(BaseModel)`: `model: str`, `reasoning: ReasoningEffort | None = None`, property `label -> str` (`model` or `f"{model}@{reasoning}"`).
  - `load_candidates(path: Path, task: BenchmarkTask) -> list[Candidate]`: TOML file with arrays of tables `[[generation]]` / `[[verification]]`, keys `model`, optional `reasoning`; unknown keys rejected (`extra="forbid"`); missing task array → empty list; duplicate labels → `ValueError`.
  - `apply_candidate(settings: Settings, task: BenchmarkTask, candidate: Candidate) -> Settings`: copy with `models.<task> = candidate.model` and `reasoning.<task> = candidate.reasoning` (None clears it).
  - `candidate_exclusion(settings: Settings, task: BenchmarkTask, candidate: Candidate) -> str | None`: French reason when the overridden settings break the family rule or the candidate's family equals `model_family(settings.models.judge)`; else `None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_load_candidates_reads_the_task_table(tmp_path):
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n[[generation]]\nmodel = "a/x"\nreasoning = "low"\n[[verification]]\nmodel = "b/y"\n')
    assert [c.label for c in load_candidates(path, "generation")] == ["a/x", "a/x@low"]
    assert [c.label for c in load_candidates(path, "verification")] == ["b/y"]

def test_load_candidates_rejects_unknown_keys_and_duplicates(tmp_path): ...
    # extra key "temperature" -> pydantic ValidationError; same model twice without reasoning -> ValueError

def test_apply_candidate_overrides_model_and_clears_inherited_effort():
    settings = Settings(api_key_hashes=[], openrouter_api_key="k", reasoning={"generation": "high"})
    out = apply_candidate(settings, "generation", Candidate(model="deepseek/m"))
    assert out.models.generation == "deepseek/m" and out.reasoning.generation is None
    assert settings.models.generation == "anthropic/claude-haiku-5.5"  # input untouched

def test_candidate_exclusion_family_rules():
    settings = Settings(api_key_hashes=[], openrouter_api_key="k")
    assert candidate_exclusion(settings, "generation", Candidate(model="openai/z")) is not None   # same family as verifier
    assert candidate_exclusion(settings, "generation", Candidate(model="google/g")) is not None   # judge family
    assert candidate_exclusion(settings, "verification", Candidate(model="anthropic/h")) is not None
    assert candidate_exclusion(settings, "generation", Candidate(model="deepseek/m")) is None
```

- [ ] **Step 2: Run** `uv run pytest tests/unit/test_benchmark.py -q` — expect FAIL (module missing).
- [ ] **Step 3: Implement** in `evals/benchmark.py` (use `tomllib`, `model_family` from `quiztonic.config`, `ReasoningEffort` from `quiztonic.config`; `model_copy(update=…)` on nested models).
- [ ] **Step 4: Run** the tests, `uv run mypy src evals`, `uv run ruff check . && uv run ruff format --check .` — expect PASS.
- [ ] **Step 5: Commit** `feat(evals): load benchmark candidates and override one task's model`.

### Task 2: Configuration rows, guardrails and decision rule

**Files:**
- Modify: `evals/benchmark.py`
- Test: `tests/unit/test_benchmark.py`

**Interfaces:**
- Consumes: `SuiteReport`, `MetricSpread`, `summarize_runs`, `report_stem` from `evals/report.py`; `Candidate` (Task 1).
- Produces:
  - `RowStatus = Literal["measured", "catalog_rejected", "excluded", "budget_skipped", "failed"]`
  - `class Guardrail(BaseModel)`: `name: str`, `value: float | None`, `threshold: float | None`, `passed: bool | None` (None = not measured).
  - `class ConfigRow(BaseModel)`: `label: str`, `models: dict[str, str]`, `reasoning: dict[str, str | None]`, `status: RowStatus`, `reason: str | None = None`, `config_hash: str | None = None`, `runs: int = 0`, `report_stems: list[str] = []`, `metrics: dict[str, MetricSpread] = {}`, `judged: bool = False`, `citations_valid_min: float | None = None`, `spent_usd: float = 0.0`, `guardrails: list[Guardrail] = []`, `eligible: bool | None = None`.
  - `summarize_config(label: str, reports: Sequence[SuiteReport]) -> ConfigRow`: `status="measured"`, metrics from `summarize_runs(reports).metrics`, `judged = any(not r.judge_skipped for r in reports)`, `citations_valid_min = min(r.averages["citations_valid"] …)` over reports that have it, `spent_usd = sum(r.total_cost_usd)`, `report_stems` like `summarize_runs` (single run: `report_stem(r)`).
  - `apply_guardrails(row: ConfigRow, reference: ConfigRow | None) -> ConfigRow`: fills `guardrails` (Global Constraints thresholds; judge metrics read from `row.metrics[name].mean` when `row.judged`, else `passed=None`; distractors threshold `reference.metrics["distractors_plausible"].mean - 0.07` when the reference is judged, else `None`) and `eligible` (`False` if any `passed is False`, `None` if any `None`, else `True`).
  - `class Decision(BaseModel)`: `choice: str | None`, `provisional: bool`, `meets_cost_target: bool | None`, `reason: str` (French).
  - `decide(rows: Sequence[ConfigRow], reference: ConfigRow | None) -> Decision`: per Global Constraints. Uses rows with `eligible is True`; if none but some `eligible is None`, ranks those and returns `provisional=True`. Keeps the reference (`choice=reference.label`) when the best row's mean cost is not below the reference mean. `meets_cost_target` compares the chosen mean with `COST_TARGET_USD`.
  - `class BenchmarkReport(BaseModel)`: `date`, `suite`, `task`, `candidates_file`, `candidates_sha256: str` (first 8 hex), `base_models: dict[str, str]`, `budget_usd: float`, `spent_usd: float`, `reference: ConfigRow | None`, `rows: list[ConfigRow]`, `decision: Decision`.
  - `benchmark_to_json(report) -> str`, `benchmark_to_markdown(report) -> str` (table sorted by mean cost per delivered question; columns: configuration, statut, coût / question (moyenne, min–max), livraison, rejet 1re passe, tentatives / question, p95, fidélité, clé, difficulté, distracteurs, éligible; then the decision paragraph and the cost target), `benchmark_stem(report) -> str` = `f"{date}_{task}_{candidates_sha256}"`.

- [ ] **Step 1: Write failing tests** using a helper `_report(cost_per_q, delivery, p95, judge=None, citations=1.0, total_cost=0.1)` that builds a minimal `SuiteReport` via `build_report` with one fake `DocumentReport` (or `SuiteReport.model_validate` on a dict) — tests:
  - `test_summarize_config_aggregates_runs`: 3 reports with costs 0.0010/0.0012/0.0014 → `metrics["cost_per_delivered_usd"].mean == pytest.approx(0.0012)`, `runs == 3`, `spent_usd == pytest.approx(0.3)`.
  - `test_guardrails_unmeasured_without_judge`: unjudged row → judge guardrails `passed is None`, `eligible is None`; delivery 0.90 → `eligible is False`.
  - `test_guardrails_distractors_relative_to_reference`: reference distractors 0.80; row 0.74 → pass (≥ 0.73); row 0.72 → fail.
  - `test_guardrails_citations_must_all_be_valid`: `citations_valid_min = 0.98` → fail.
  - `test_decide_picks_cheapest_eligible`, `test_decide_tie_breaks_on_quality_when_ranges_overlap`, `test_decide_keeps_reference_when_nothing_is_cheaper`, `test_decide_is_provisional_without_judge`, `test_decide_reports_cost_target` (0.0009 → True, 0.0015 → False).
  - `test_benchmark_markdown_lists_rows_by_cost` (row order in the table, decision text present, "non mesuré" for skipped rows).
- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Implement** in `evals/benchmark.py`.
- [ ] **Step 4: Run** tests, mypy, ruff — expect PASS.
- [ ] **Step 5: Commit** `feat(evals): benchmark rows, guardrails and decision rule`.

### Task 3: Benchmark loop and `quiztonic benchmark` command

**Files:**
- Modify: `evals/runner.py`, `evals/benchmark.py`, `src/quiztonic/cli.py`
- Test: `tests/unit/test_benchmark.py`, `tests/unit/test_eval_runner.py`

**Interfaces:**
- Consumes: Tasks 1–2; `run_eval` internals.
- Produces:
  - `evals/runner.py`: `async def evaluate_configuration(suite, out_dir, settings, *, use_langsmith, use_judge=True, repeat=1) -> list[SuiteReport]` (body of today's `run_eval` minus the return path: wiring, catalog check raising `CatalogCheckFailed`, per-run reports and, when `repeat > 1`, the `_xN` summary files). `run_eval` keeps its signature and return value and delegates to it.
  - `evals/benchmark.py`: `async def run_benchmark(*, suite: str, task: BenchmarkTask, candidates_path: Path, settings: Settings, repeat: int, budget_usd: float, use_judge: bool, use_langsmith: bool, reference_paths: Sequence[Path], results_dir: Path, out_dir: Path, today: date | None = None, evaluate: Callable[..., Awaitable[list[SuiteReport]]] | None = None) -> BenchmarkReport` — `evaluate` defaults to `evaluate_configuration` (injection point for tests). For each candidate in file order: exclusion → `status="excluded"`; spend check before each candidate: stop when `spent + last_candidate_spend > budget_usd` (no estimate before the first) → remaining rows `budget_skipped`; `CatalogCheckFailed` → `catalog_rejected` with `reason` = joined errors; any other exception → `failed` with the exception type, loop continues. Reference row = `summarize_config("référence", reports loaded from reference_paths)` with `SuiteReport.model_validate_json`, or `None` when none given. Applies guardrails and `decide`, writes `out_dir/<stem>.{json,md}` and returns the report.
  - CLI `quiztonic benchmark --task {generation|verification} --candidates PATH --budget-usd FLOAT (required, > 0) [--repeat N=1] [--no-judge] [--no-langsmith] [--reference PATH ...] [--suite mini] [--out evals/benchmark]`; per-run reports go to `evals/results`; prints the Markdown path and the decision line.
- [ ] **Step 1: Write failing tests** with a fake `evaluate` returning canned `SuiteReport`s per model id (read `settings.models.<task>`):
  - `test_run_benchmark_measures_each_candidate_in_order` (rows labels and statuses, files written under `out_dir`).
  - `test_run_benchmark_records_catalog_rejection_and_continues`.
  - `test_run_benchmark_stops_before_exceeding_the_budget` (each run costs 0.4, budget 1.0 → 2 measured, third `budget_skipped`).
  - `test_run_benchmark_excludes_same_family_candidates_without_running_them` (fake evaluate never called for them).
  - `test_run_benchmark_reads_reference_reports` (reference row from JSON files written with `to_json`).
  - In `test_eval_runner.py`: `test_run_eval_delegates_to_evaluate_configuration` (monkeypatched `evaluate_configuration` → `run_eval` returns the same path as before for `repeat=1` and `repeat=3`).
  - `test_benchmark_cli_requires_a_budget` and `test_benchmark_cli_passes_options` (monkeypatch `evals.benchmark.run_benchmark`, `typer.testing.CliRunner`).
- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full suite `uv run pytest -q`, mypy, ruff — expect PASS (all existing tests still green).
- [ ] **Step 5: Commit** `feat(evals): quiztonic benchmark command with spend cap`.

### Task 4: Replay core

**Files:**
- Modify: `src/quiztonic/generation/verifier.py`
- Create: `evals/replay.py`
- Test: `tests/unit/test_replay.py`, existing `tests/graph/test_evidence.py` stays green

**Interfaces:**
- Produces:
  - `verifier.py`: `build_verification_messages(document: Document, candidate: CandidateQuestion, cited_passage_ids: Sequence[str], evidence: Sequence[str], *, difficulty: Difficulty, question_type: QuestionType) -> list[BaseMessage]` — exactly today's `render("verification", …)` call; `verify_candidate` uses it (behaviour unchanged).
  - `evals/replay.py`:
    - `VERIFIER_CODES = frozenset({"faithfulness", "key_exact", "distractors_plausible", "difficulty_matches", "self_contained"})`
    - `class ReplayItem(BaseModel)`: `source: str` (report file stem), `document_id: str`, `difficulty: Difficulty`, `type: QuestionType`, `candidate: CandidateQuestion`, `reference_accepted: bool`, `reference_codes: list[str]`.
    - `extract_replay_items(reports: Sequence[tuple[str, SuiteReport]]) -> list[ReplayItem]`: rejected history rows with a candidate whose failure codes intersect `VERIFIER_CODES` → `reference_accepted=False`, `reference_codes` = sorted verifier codes; rows whose only code is `duplicate` → accepted; other rows skipped; delivered `questions` → accepted (convert `Question` dict to `CandidateQuestion`: citations → `CandidateCitation(passage_id, quote, supports_options)`); slot difficulty/type from the `SlotRecord`, question difficulty/type from the question.
    - `class ReplayOutcome(BaseModel)`: `item_index: int`, `accepted: bool | None` (None = error), `codes: list[str]`, `error: str | None`.
    - `async def replay_item(model: StructuredModel, document: Document, index: PassageIndex, item: ReplayItem, *, timeout_s: float, item_index: int) -> ReplayOutcome`: `gather_evidence` + `build_verification_messages` (cited ids = candidate citation passage ids, de-duplicated in order) + `model.ainvoke(..., Verification, timeout_s=..., tags=["task:verification", "replay"])` + `aggregate`; `ModelOutputError`, `TimeoutError` and `QuizTonicError` → outcome with `error=type name`.
    - `class ReplayMetrics(BaseModel)`: `items`, `errors`, `agreement` (share of non-error items with `accepted == reference_accepted`), `reference_rejected`, `caught_by_code: dict[str, dict[str, int]]` (per reference code: `{"total", "rejected"}`), `missed_critical` (reference rejected with `faithfulness` or `key_exact`, candidate accepted), `extra_rejections` (reference accepted, candidate rejected), `extra_by_code: dict[str, int]`.
    - `replay_metrics(items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome]) -> ReplayMetrics`.
- [ ] **Step 1: Write failing tests:**
  - `test_build_verification_messages_matches_verify_candidate` (render through `verify_candidate` with a `ScriptedStructuredModel` capturing messages vs direct call: equal contents).
  - `test_extract_replay_items_labels` (one report dict with: verifier-rejected row, duplicate-only row, `citation_not_found` row, `timeout` row with `candidate=None`, one delivered question → 3 items with the right labels and codes).
  - `test_replay_item_aggregates_the_verdict` and `test_replay_item_counts_model_errors` (`FakeEmbeddings`, a small `Document` from `ingest(TextSource(...))`, `PassageIndex.build`).
  - `test_replay_metrics_counts_agreement_missed_and_extra`.
- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** full suite, mypy, ruff — expect PASS.
- [ ] **Step 5: Commit** `feat(evals): replay recorded candidates through a verifier`.

### Task 5: `quiztonic replay-verifier` command

**Files:**
- Modify: `evals/replay.py`, `src/quiztonic/cli.py`
- Test: `tests/unit/test_replay.py`

**Interfaces:**
- Consumes: Task 4; `load_manifest`, `_source` (or a public twin), `ingest`, `PassageIndex.build`, `CostTracker`, `_tracked` from `evals/runner.py` (rename to public `tracked` if imported across modules), `build_model_set`, `check_catalog`.
- Produces:
  - `class ReplayReport(BaseModel)`: `date`, `suite`, `model`, `reasoning: str | None`, `sources: list[str]`, `budget_usd`, `spent_usd`, `stopped_by_budget: bool`, `cost_per_verification_usd: float | None`, `output_tokens_per_call: float | None`, `metrics: ReplayMetrics`, `outcomes: list[ReplayOutcome]`.
  - `async def run_replay(*, sources: Sequence[Path], suite: str, settings: Settings, model: StructuredModel, embeddings: TrackableEmbeddings, budget_usd: float, concurrency: int, timeout_s: float, out_dir: Path, today: date | None = None, datasets_dir: Path = DATASETS_DIR) -> ReplayReport`: one ingest + index per document id of the manifest; items replayed with an `asyncio.Semaphore(concurrency)`; before launching an item, stop launching when `spent + mean cost per finished item > budget_usd` (`stopped_by_budget=True`, unlaunched items absent from `outcomes`); metrics over launched items; writes `out_dir/{date}_replay_{slug}_{sha8}.{json,md}` where `slug` = model id with `/` → `-` plus `@effort`, `sha8` = SHA-256 of the sorted source stems.
  - CLI `quiztonic replay-verifier --from PATH (repeatable, required) --model ID [--reasoning EFFORT] --budget-usd FLOAT (required) [--suite mini] [--out evals/benchmark] [--concurrency 10]`: builds settings with `models.verification = model`, `reasoning.verification = effort`, runs `check_catalog` (exit 1 with the errors on failure), builds the verification model and embeddings like `open_wiring`, prints the Markdown path and the agreement line.
  - French Markdown: agreement, errors, missed critical, extra rejections, per-code table, cost per verification, output tokens per call.
- [ ] **Step 1: Write failing tests** (fakes, `tmp_path` datasets like `test_eval_runner.datasets`):
  - `test_run_replay_writes_reports_and_metrics`.
  - `test_run_replay_keeps_going_after_a_model_error`.
  - `test_run_replay_stops_launching_at_the_budget` (concurrency 1, fake cost per call via `CostedModel` from `tests/support/service.py`).
  - `test_replay_cli_requires_from_model_and_budget` (CliRunner).
- [ ] **Step 2: Run** — expect FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** full suite, mypy, ruff — expect PASS.
- [ ] **Step 5: Commit** `feat(evals): quiztonic replay-verifier command`.

### Task 6: Candidate files and documentation

**Files:**
- Create: `evals/benchmark/2026-12-02_generation_stage2.toml`
- Modify: `DESIGN.md` (§15 commands paragraph, new decision C-21, changelog 0.9 and header), `README.md` (one paragraph under "Premières mesures" pointing to `evals/results/BENCHMARK.md` and the two commands)
- Test: `tests/unit/test_benchmark.py`

- [ ] **Step 1: Write the failing test** `test_shipped_candidate_files_are_valid`: every `evals/benchmark/*.toml` loads for both tasks and no generation candidate is excluded under default settings.
- [ ] **Step 2: Create** the stage-2 file with these generation candidates, in this order, no `reasoning`: `deepseek/deepseek-v4.1-flash-1017`, `deepseek/deepseek-v4-flash-0731`, `upstage/solar-mini4`, `upstage/solar-mini-4-5`, `mistralai/mistral-small-3.2-24b-instruct`, `inclusionai/ling-3.0-flash`, `nvidia/nemotron-3-nano-30b-a3b`, `thinkingmachines/inkling-2-mini`.
- [ ] **Step 3: Docs.** DESIGN §15: `quiztonic benchmark` and `quiztonic replay-verifier` (purpose, outputs, spend cap). C-21: "Benchmark un facteur à la fois, coût par question livrée sous garde-fous PRD v1, rejeu du vérifieur sur les candidats enregistrés" vs alternatives "protocole manuel ; expériences LangSmith seules" with the reason from spec §4. Changelog row 0.9 dated 2026-12-02; header version 0.9 with the `0.8 → 0.9` note.
- [ ] **Step 4: Run** full suite, mypy, ruff — expect PASS.
- [ ] **Step 5: Commit** `docs: document the benchmark and replay commands (DESIGN 0.9)`.
