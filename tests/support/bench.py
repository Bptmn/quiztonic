"""Fake quality-bench documents and runs, for the comparison and report tests."""

from datetime import date
from pathlib import Path

from evals.bench.ingestion import IngestionPin, texts_digest
from evals.bench.run import BenchRun, Pins
from evals.replay import ReplayMetrics, ReplayReport
from evals.report import DocumentReport, build_report


def bench_doc(
    doc_id: str, *, delivery: float, coverage: float = 1.0, judged: int = 0
) -> DocumentReport:
    requested = 10
    delivered = round(delivery * requested)
    return DocumentReport(
        id=doc_id,
        language="fr",
        format="text",
        requested=requested,
        delivered=delivered,
        cost_by_task={"generation": 0.03},
        latency_s=40.0,
        metrics={
            "delivery_rate": delivery,
            "coverage": coverage,
            "citations_valid": 1.0,
            "first_pass_rejection_rate": 0.2,
            "cost_per_delivered_usd": 0.03 / max(delivered, 1),
        },
        judge={"key_exact": 0.9} if judged else {},
        judged=judged,
    )


def _pin(texts: dict[str, str]) -> IngestionPin:
    return IngestionPin(sha256=texts_digest(texts), texts=texts)


def bench_run(
    documents: list[DocumentReport],
    *,
    core: str = "c" * 64,
    tier: str = "dev",
    config: str = "cfg1",
    ingestion: dict[str, str] | None = None,
) -> BenchRun:
    pins = Pins(
        bench="bench-v1", version="1.0.0", manifest_sha256="m" * 64, sums_sha256="s" * 64,
        core_sha256=core, commit="0123456789abcdef", dirty=False, tier=tier,
        documents=[d.id for d in documents], config_hash=config, models={"generation": "x/y"},
        reasoning={}, prompt_versions={"generate": "v1"}, seed=12, judge=False,
        started_at="2026-12-03T10:00:00+00:00",
        ingestion=_pin(ingestion) if ingestion is not None else None,
    )  # fmt: skip
    report = build_report(
        suite="bench-v1:dev", day=date(2026, 12, 3), config_hash=config,
        models=pins.models, prompt_versions=pins.prompt_versions, documents=documents,
        judge_skipped=True,
    )  # fmt: skip
    return BenchRun(
        pins=pins, budget_usd=1.0, spent_usd=0.15, stopped_for_budget=False, report=report
    )


DOCS = ("a", "b", "c", "d", "e")


def replay_of(tmp_path: Path, source: Path) -> Path:
    metrics = ReplayMetrics(
        items=0, errors=0, invalid_outputs=0, agreement=None, reference_rejected=0,
        caught_by_code={}, missed_critical=0, extra_rejections=0, extra_by_code={},
    )  # fmt: skip
    report = ReplayReport(
        date="2026-12-04", suite="bench-v1", model="x/y", reasoning=None, sources=[source.stem],
        budget_usd=0.1, spent_usd=0.0, stopped_by_budget=False, cost_per_verification_usd=None,
        output_tokens_per_call=None, metrics=metrics, outcomes=[],
    )  # fmt: skip
    path = tmp_path / f"replay-{source.stem}.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return path
