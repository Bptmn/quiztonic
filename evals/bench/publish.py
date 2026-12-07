"""Mirror a recorded quality-bench run into a LangSmith experiment (docs/quality-bench.md).

Nothing is generated again: the experiment is built from the run's JSON and sent in one call to
LangSmith's ``POST /api/v1/datasets/upload-experiment``, which the SDK does not wrap. The bench
stays the measure; the experiment only shows it in LangSmith's comparison view.

- One row per document, with a row id derived from the bench and the document: every run of a
  tier lands on the same examples, so the comparison view lines them up.
- The dataset is "externally managed" (created by the endpoint), one per bench and tier:
  ``quiztonic-bench-v1-dev``. The endpoint refuses a dataset it did not create.
- Inputs name the document, never its text. Outputs are the delivered questions, as the
  versioned report already holds them (the bench documents are openly licensed).
- Scores: the document's metrics and judge scores, plus its counts, at most 4 decimals (the
  endpoint's limit), so dollar amounts are sent in thousandths (``cost_musd``). The endpoint
  takes no tokens or cost fields: cost goes in as a score, token counts as run metadata.
- Each row counts as one long-lived LangSmith trace (400-day retention).
"""

import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from evals.bench.run import BenchRun
from evals.report import DocumentReport

UPLOAD_PATH = "/api/v1/datasets/upload-experiment"
# Fixed namespace: the same bench document always gets the same row id.
_ROW_IDS = uuid.UUID("0b6f4d2e-8a71-4c3b-9e15-7d2a6c9f3e48")
_DECIMALS = 4  # the most LangSmith accepts in a score
_COUNTS = ("requested", "delivered", "attempts", "regenerations", "replacements")


def dataset_name(run: BenchRun) -> str:
    return f"quiztonic-{run.pins.bench}-{run.pins.tier}"


def experiment_name(path: Path) -> str:
    """The run file's name: unique, and the one HISTORY.md and the reports already use."""
    return path.stem


def row_id(run: BenchRun, document_id: str) -> str:
    return str(uuid.uuid5(_ROW_IDS, f"{run.pins.bench}:{document_id}"))


def _feedback(values: dict[str, float | None]) -> list[dict[str, Any]]:
    """LangSmith scores: at most 4 decimals, so dollar amounts go in thousandths (``_musd``)."""
    scores: list[dict[str, Any]] = []
    for name, value in sorted(values.items()):
        if value is None:
            continue
        if name.endswith("_usd"):
            name, value = f"{name.removesuffix('_usd')}_musd", value * 1000
        scores.append({"key": name, "score": round(value, _DECIMALS)})
    return scores


def _scores(document: DocumentReport) -> list[dict[str, Any]]:
    values: dict[str, float | None] = {
        **document.metrics,
        **{f"judge_{name}": score for name, score in document.judge.items()},
        **{name: float(getattr(document, name)) for name in _COUNTS},
        "first_pass_rejections": float(document.first_pass_rejections),
    }
    return _feedback(values)


def _question(question: dict[str, Any]) -> dict[str, Any]:
    keep = ("id", "type", "difficulty", "stem", "options", "correct_indices")
    return {name: question[name] for name in keep if name in question}


def _row(run: BenchRun, document: DocumentReport, start: datetime) -> dict[str, Any]:
    end = start + timedelta(seconds=max(document.latency_s, 0.001))
    row: dict[str, Any] = {
        "row_id": row_id(run, document.id),
        "inputs": {
            "document": document.id,
            "language": document.language,
            "format": document.format,
            "requested": document.requested,
        },
        "actual_outputs": {
            "delivered": document.delivered,
            "partial_reason": document.partial_reason,
            "questions": [_question(question) for question in document.questions],
        },
        "evaluation_scores": _scores(document),
        "start_time": start.isoformat(),
        "end_time": end.isoformat(),
        "run_name": "quiz_generation",
        "run_metadata": {
            "config_hash": run.pins.config_hash,
            "rejections": document.rejections,
            "cost_by_task": document.cost_by_task,
            "usage_by_task": document.usage_by_task,
        },
    }
    if document.error is not None:
        row["error"] = document.error
    return row


def experiment_body(run: BenchRun, path: Path) -> dict[str, Any]:
    """The upload request for one recorded run.

    The run keeps no per-document start time: rows are laid end to end from the run's start,
    each as long as its document's latency, so the latencies LangSmith shows are the run's.
    """
    started = datetime.fromisoformat(run.pins.started_at)
    rows: list[dict[str, Any]] = []
    cursor = started
    for document in run.report.documents:
        row = _row(run, document, cursor)
        rows.append(row)
        cursor = datetime.fromisoformat(row["end_time"])
    report = run.report
    summary: dict[str, float | None] = {
        **report.averages,
        **{f"judge_{name}": score for name, score in report.judge_averages.items()},
        "delivery_rate_total": report.totals.delivery_rate,
        "cost_per_delivered_usd_total": report.totals.cost_per_delivered_usd,
        "latency_p50_s": report.latency_p50_s,
        "latency_p95_s": report.latency_p95_s,
        "total_cost_usd": report.total_cost_usd,
    }
    pins = run.pins
    return {
        "experiment_name": experiment_name(path),
        "experiment_description": (
            f"Mirror of the quality-bench run {path.name} ({pins.bench} {pins.version}, tier "
            f"{pins.tier}, config {pins.config_hash}). Nothing was generated again: the "
            "versioned report in evals/results/ is the measure."
        ),
        "experiment_start_time": started.isoformat(),
        "experiment_end_time": (cursor + timedelta(seconds=1)).isoformat(),
        "dataset_name": dataset_name(run),
        "dataset_description": (
            f"QuizTonic quality bench {pins.bench}, tier {pins.tier}: one example per document "
            "(externally managed, mirrored from evals/results/)."
        ),
        "experiment_metadata": {
            "run_file": path.name,
            "config_hash": pins.config_hash,
            "bench": pins.bench,
            "bench_version": pins.version,
            "core_sha256": pins.core_sha256,
            "tier": pins.tier,
            "profile": pins.profile,
            "commit": pins.commit,
            "dirty": pins.dirty,
            "models": pins.models,
            "reasoning": pins.reasoning,
            "prompt_versions": pins.prompt_versions,
            "seed": pins.seed,
            "judge": pins.judge,
            "spent_usd": run.spent_usd,
            "stopped_for_budget": run.stopped_for_budget,
        },
        "summary_experiment_scores": _feedback(summary),
        "results": rows,
    }


def web_origin(api_url: str) -> str:
    """The LangSmith web app behind an API endpoint: ``eu.api.smith…`` serves ``eu.smith…``."""
    return api_url.rstrip("/").replace("://api.", "://").replace(".api.", ".")


def experiment_url(api_url: str, response: dict[str, Any]) -> str:
    """The comparison view of the uploaded experiment, from the endpoint's response."""
    dataset = response["dataset"]
    experiment = response["experiment"]
    return (
        f"{web_origin(api_url)}/o/{dataset['tenant_id']}/datasets/{dataset['id']}"
        f"/compare?selectedSessions={experiment['id']}"
    )
