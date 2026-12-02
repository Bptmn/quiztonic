"""Model benchmark: candidate lists and per-task configuration overrides."""

import hashlib
import json
import tomllib
from collections.abc import Awaitable, Callable, Sequence
from datetime import date
from pathlib import Path
from typing import Literal

import structlog
from pydantic import BaseModel, ConfigDict

from evals.report import MetricSpread, SuiteReport, _pct, _table, report_stem, summarize_runs
from evals.runner import CatalogCheckFailed, evaluate_configuration
from quiztonic.config import ReasoningEffort, Settings, model_family

logger = structlog.get_logger("evals.benchmark")

BenchmarkTask = Literal["generation", "verification"]


class Candidate(BaseModel):
    """One model (and optional reasoning effort) to benchmark for a task."""

    model_config = ConfigDict(extra="forbid")

    model: str
    reasoning: ReasoningEffort | None = None

    @property
    def label(self) -> str:
        return self.model if self.reasoning is None else f"{self.model}@{self.reasoning}"


def load_candidates(path: Path, task: BenchmarkTask) -> list[Candidate]:
    """Read the ``[[<task>]]`` tables of a TOML file; a missing table yields no candidate."""
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    candidates = [Candidate.model_validate(row) for row in data.get(task, [])]
    seen: set[str] = set()
    for candidate in candidates:
        if candidate.label in seen:
            raise ValueError(f"duplicate {task} candidate {candidate.label!r} in {path}")
        seen.add(candidate.label)
    return candidates


def apply_candidate(settings: Settings, task: BenchmarkTask, candidate: Candidate) -> Settings:
    """Copy ``settings`` with the task's model and reasoning effort replaced by the candidate's."""
    return settings.model_copy(
        update={
            "models": settings.models.model_copy(update={task: candidate.model}),
            "reasoning": settings.reasoning.model_copy(update={task: candidate.reasoning}),
        }
    )


def candidate_exclusion(
    settings: Settings, task: BenchmarkTask, candidate: Candidate
) -> str | None:
    """Return the reason (in French) the candidate cannot run, or ``None`` when it can."""
    overridden = apply_candidate(settings, task, candidate)
    family = model_family(candidate.model)
    if family == model_family(settings.models.judge):
        return f"même famille que le juge ({family}) : le juge ne doit pas noter son propre modèle"
    generator = model_family(overridden.models.generation)
    verifier = model_family(overridden.models.verification)
    if generator == verifier and not settings.allow_same_family:
        return (
            f"la génération et la vérification partageraient la même famille ({generator}) : "
            "la règle de familles distinctes l'interdit"
        )
    return None


COST_TARGET_USD = 0.001
"""Target cost per delivered question, in USD (PRD 0.7)."""

MIN_FAITHFULNESS = 0.95
MIN_KEY_EXACT = 0.95
MIN_DIFFICULTY_MATCHES = 0.75
DISTRACTORS_MARGIN = 0.07
MIN_DELIVERY_RATE = 0.95
MAX_LATENCY_P95_S = 90.0

RowStatus = Literal["measured", "catalog_rejected", "excluded", "budget_skipped", "failed"]


class Guardrail(BaseModel):
    """One pass/fail check; ``passed`` is ``None`` when the metric was not measured."""

    name: str
    value: float | None
    threshold: float | None
    passed: bool | None


class ConfigRow(BaseModel):
    """One benchmarked configuration (a candidate, or the reference) and its measurements."""

    label: str
    models: dict[str, str]
    reasoning: dict[str, str | None]
    status: RowStatus
    reason: str | None = None
    config_hash: str | None = None
    runs: int = 0
    report_stems: list[str] = []
    metrics: dict[str, MetricSpread] = {}
    judged: bool = False
    citations_valid_min: float | None = None
    spent_usd: float = 0.0
    guardrails: list[Guardrail] = []
    eligible: bool | None = None


class Decision(BaseModel):
    choice: str | None
    provisional: bool
    meets_cost_target: bool | None
    reason: str


class BenchmarkReport(BaseModel):
    date: str
    suite: str
    task: str
    candidates_file: str
    candidates_sha256: str
    base_models: dict[str, str]
    budget_usd: float
    spent_usd: float
    reference: ConfigRow | None
    rows: list[ConfigRow]
    decision: Decision


def summarize_config(label: str, reports: Sequence[SuiteReport]) -> ConfigRow:
    """Aggregate the repeated runs of one configuration into a measured row."""
    summary = summarize_runs(reports)
    first = reports[0]
    citations = [r.averages["citations_valid"] for r in reports if "citations_valid" in r.averages]
    return ConfigRow(
        label=label,
        models=first.models,
        reasoning=first.reasoning,
        status="measured",
        config_hash=first.config_hash,
        runs=summary.runs,
        report_stems=summary.report_stems if summary.runs > 1 else [report_stem(first)],
        metrics=summary.metrics,
        judged=any(not r.judge_skipped for r in reports),
        citations_valid_min=min(citations) if citations else None,
        spent_usd=sum(r.total_cost_usd for r in reports),
    )


def _check(name: str, value: float | None, threshold: float | None, *, at_least: bool) -> Guardrail:
    if value is None or threshold is None:
        return Guardrail(name=name, value=value, threshold=threshold, passed=None)
    passed = value >= threshold if at_least else value <= threshold
    return Guardrail(name=name, value=value, threshold=threshold, passed=passed)


def _mean(row: ConfigRow, name: str) -> float | None:
    spread = row.metrics.get(name)
    return None if spread is None else spread.mean


def apply_guardrails(row: ConfigRow, reference: ConfigRow | None) -> ConfigRow:
    """Fill the guardrails and eligibility; ``reference`` is ``None`` for the reference itself."""
    judge = row.judged
    distractors_floor = None
    if reference is not None and reference.judged:
        reference_distractors = _mean(reference, "distractors_plausible")
        if reference_distractors is not None:
            distractors_floor = reference_distractors - DISTRACTORS_MARGIN

    def judged_value(name: str) -> float | None:
        return _mean(row, name) if judge else None

    guardrails = [
        _check("faithfulness", judged_value("faithfulness"), MIN_FAITHFULNESS, at_least=True),
        _check("key_exact", judged_value("key_exact"), MIN_KEY_EXACT, at_least=True),
        _check(
            "difficulty_matches",
            judged_value("difficulty_matches"),
            MIN_DIFFICULTY_MATCHES,
            at_least=True,
        ),
        _check(
            "distractors_plausible",
            judged_value("distractors_plausible"),
            distractors_floor,
            at_least=True,
        ),
        _check("delivery_rate", _mean(row, "delivery_rate"), MIN_DELIVERY_RATE, at_least=True),
        _check("latency_p95_s", _mean(row, "latency_p95_s"), MAX_LATENCY_P95_S, at_least=False),
        _check("citations_valid", row.citations_valid_min, 1.0, at_least=True),
    ]
    if "cost_per_delivered_usd" not in row.metrics:
        guardrails.append(
            Guardrail(name="cost_per_delivered_usd", value=None, threshold=None, passed=False)
        )
    results = [g.passed for g in guardrails]
    eligible = False if False in results else None if None in results else True
    return row.model_copy(update={"guardrails": guardrails, "eligible": eligible})


def _cost_range(row: ConfigRow) -> MetricSpread:
    return row.metrics["cost_per_delivered_usd"]


def _quality_key(row: ConfigRow) -> tuple[float, float, float, float]:
    faithfulness = _mean(row, "faithfulness") or 0.0
    key_exact = _mean(row, "key_exact") or 0.0
    return (
        (faithfulness + key_exact) / 2,
        _mean(row, "difficulty_matches") or 0.0,
        _mean(row, "distractors_plausible") or 0.0,
        -(_mean(row, "latency_p95_s") or 0.0),
    )


def _pick_best(pool: Sequence[ConfigRow]) -> ConfigRow:
    """Cheapest row, then the best quality among the rows whose cost range overlaps its own."""
    ranked = sorted(pool, key=lambda r: _cost_range(r).mean)
    cheapest = _cost_range(ranked[0])
    group = [
        r
        for r in ranked
        if _cost_range(r).min <= cheapest.max and cheapest.min <= _cost_range(r).max
    ]
    return max(group, key=_quality_key)


def _decision(
    choice: ConfigRow, *, provisional: bool, reason: str, reference: ConfigRow | None
) -> Decision:
    cost = _mean(choice, "cost_per_delivered_usd")
    return Decision(
        choice=choice.label,
        provisional=provisional,
        meets_cost_target=None if cost is None else cost <= COST_TARGET_USD,
        reason=reason,
    )


def decide(rows: Sequence[ConfigRow], reference: ConfigRow | None) -> Decision:
    """Pick the cheapest configuration that passes every guardrail, else keep the reference."""
    measured = [r for r in rows if r.status == "measured" and "cost_per_delivered_usd" in r.metrics]
    pool = [r for r in measured if r.eligible is True]
    provisional = False
    if not pool:
        pool = [r for r in measured if r.eligible is None]
        provisional = True
    if not pool:
        reason = "Aucune configuration ne respecte tous les garde-fous."
        if reference is None:
            return Decision(choice=None, provisional=False, meets_cost_target=None, reason=reason)
        return _decision(
            reference,
            provisional=False,
            reason=f"{reason} La configuration actuelle `{reference.label}` est conservée.",
            reference=reference,
        )
    best = _pick_best(pool)
    best_cost = _cost_range(best).mean
    reference_cost = _mean(reference, "cost_per_delivered_usd") if reference else None
    note = " Décision provisoire : les critères du juge ne sont pas mesurés." if provisional else ""
    if reference is not None and reference_cost is not None and best_cost >= reference_cost:
        return _decision(
            reference,
            provisional=provisional,
            reason=(
                f"Aucune configuration éligible ne coûte moins que la référence "
                f"(`{best.label}` : {best_cost:.4f} $ contre {reference_cost:.4f} $ par question)."
                f" La configuration actuelle `{reference.label}` est conservée.{note}"
            ),
            reference=reference,
        )
    return _decision(
        best,
        provisional=provisional,
        reason=(
            f"`{best.label}` est la configuration éligible la moins chère "
            f"({best_cost:.4f} $ par question livrée).{note}"
        ),
        reference=reference,
    )


def benchmark_stem(report: BenchmarkReport) -> str:
    return f"{report.date}_{report.task}_{report.candidates_sha256}"


def benchmark_to_json(report: BenchmarkReport) -> str:
    return (
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
    )


_NOT_MEASURED = "non mesuré"


def _fmt(row: ConfigRow, name: str, *, judge: bool = False, pct: bool = True) -> str:
    spread = row.metrics.get(name)
    if spread is None or (judge and not row.judged):
        return _NOT_MEASURED
    return _pct(spread.mean) if pct else f"{spread.mean:.1f}"


def _eligibility(row: ConfigRow) -> str:
    if row.status != "measured":
        return "non"
    return {True: "oui", False: "non", None: "non évalué"}[row.eligible]


def _markdown_row(row: ConfigRow, *, is_reference: bool = False) -> list[str]:
    label = f"`{row.label}`"
    if row.status != "measured":
        status = row.status if row.reason is None else f"{row.status} ({row.reason})"
        return [label, status, *[_NOT_MEASURED] * 9, _eligibility(row)]
    cost = row.metrics.get("cost_per_delivered_usd")
    cost_cell = (
        _NOT_MEASURED if cost is None else f"{cost.mean:.5f} $ ({cost.min:.5f} - {cost.max:.5f})"
    )
    return [
        label,
        f"mesuré ({row.runs} passes)",
        cost_cell,
        _fmt(row, "delivery_rate"),
        _fmt(row, "first_pass_rejection_rate"),
        (
            _NOT_MEASURED
            if "attempts_per_delivered" not in row.metrics
            else f"{row.metrics['attempts_per_delivered'].mean:.2f}"
        ),
        "-" if "latency_p95_s" not in row.metrics else f"{row.metrics['latency_p95_s'].mean:.1f} s",
        _fmt(row, "faithfulness", judge=True),
        _fmt(row, "key_exact", judge=True),
        _fmt(row, "difficulty_matches", judge=True),
        _fmt(row, "distractors_plausible", judge=True),
        "référence" if is_reference else _eligibility(row),
    ]


def _sort_cost(row: ConfigRow) -> float:
    spread = row.metrics.get("cost_per_delivered_usd") if row.status == "measured" else None
    return float("inf") if spread is None else spread.mean


def benchmark_to_markdown(report: BenchmarkReport) -> str:
    decision = report.decision
    lines = [
        f"# Benchmark de modèles QuizTonic, tâche `{report.task}`, suite `{report.suite}`",
        "",
        f"- Date : {report.date}",
        f"- Candidats : `{report.candidates_file}` (empreinte `{report.candidates_sha256}`)",
        "- Modèles de base : "
        + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.base_models.items())),
        f"- Budget : {report.spent_usd:.4f} $ dépensés sur {report.budget_usd:.2f} $",
        "",
        "## Configurations (triées par coût moyen par question livrée)",
        "",
    ]
    ordered = sorted(
        [*([report.reference] if report.reference else []), *report.rows], key=_sort_cost
    )
    lines += _table(
        [
            "Configuration",
            "Statut",
            "Coût / question (moyenne, min - max)",
            "Livraison",
            "Rejet 1re passe",
            "Tentatives / question",
            "p95",
            "Fidélité",
            "Clé",
            "Difficulté",
            "Distracteurs",
            "Éligible",
        ],
        [_markdown_row(r, is_reference=r is report.reference) for r in ordered],
    )
    lines += [
        "## Décision",
        "",
        decision.reason,
        "",
        f"Choix : `{decision.choice}`" if decision.choice else "Choix : aucun",
        "",
    ]
    if decision.meets_cost_target is not None:
        verdict = "atteint" if decision.meets_cost_target else "non atteint"
        lines += [f"Objectif de coût ({COST_TARGET_USD} $ par question livrée) : {verdict}.", ""]
    return "\n".join(lines)


REFERENCE_LABEL = "référence"


def _unmeasured(
    settings: Settings,
    task: BenchmarkTask,
    candidate: Candidate,
    status: RowStatus,
    reason: str,
) -> ConfigRow:
    overridden = apply_candidate(settings, task, candidate)
    return ConfigRow(
        label=candidate.label,
        models=overridden.models.model_dump(),
        reasoning=overridden.reasoning.model_dump(),
        status=status,
        reason=reason,
    )


def _file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def _write_benchmark(report: BenchmarkReport, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = benchmark_stem(report)
    (out_dir / f"{stem}.json").write_text(benchmark_to_json(report), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(benchmark_to_markdown(report), encoding="utf-8")


async def run_benchmark(
    *,
    suite: str,
    task: BenchmarkTask,
    candidates_path: Path,
    settings: Settings,
    repeat: int,
    budget_usd: float,
    use_judge: bool,
    use_langsmith: bool,
    reference_paths: Sequence[Path],
    results_dir: Path,
    out_dir: Path,
    today: date | None = None,
    evaluate: Callable[..., Awaitable[list[SuiteReport]]] | None = None,
) -> BenchmarkReport:
    """Measure each candidate of ``task`` under a spend cap and write the benchmark report.

    The cap is checked before each candidate: the run stops when the spend so far plus the
    cost of the last measured candidate would exceed ``budget_usd``; every remaining
    candidate is then ``budget_skipped``. A candidate whose catalog check fails is
    ``catalog_rejected``; any other error marks it ``failed`` and the loop continues.
    """
    run = evaluate or evaluate_configuration
    candidates_sha256 = _file_digest(candidates_path)
    candidates = load_candidates(candidates_path, task)
    reference: ConfigRow | None = None
    if reference_paths:
        reference_reports = [
            SuiteReport.model_validate_json(path.read_text(encoding="utf-8"))
            for path in reference_paths
        ]
        reference = apply_guardrails(summarize_config(REFERENCE_LABEL, reference_reports), None)

    rows: list[ConfigRow] = []
    spent = 0.0
    last_spend: float | None = None
    stopped = False
    for candidate in candidates:
        exclusion = candidate_exclusion(settings, task, candidate)
        if exclusion is not None:
            row = _unmeasured(settings, task, candidate, "excluded", exclusion)
        else:
            if not stopped and last_spend is not None and spent + last_spend > budget_usd:
                stopped = True
            if stopped:
                row = _unmeasured(
                    settings,
                    task,
                    candidate,
                    "budget_skipped",
                    f"budget de {budget_usd:.2f} $ atteint ({spent:.4f} $ dépensés)",
                )
            else:
                row = await _measure(
                    run, suite, settings, task, candidate, results_dir, reference,
                    use_langsmith=use_langsmith, use_judge=use_judge, repeat=repeat,
                )  # fmt: skip
                if row.status == "measured":
                    spent += row.spent_usd
                    last_spend = row.spent_usd
        logger.info(
            "benchmark_candidate_done",
            label=row.label,
            status=row.status,
            spent_usd=row.spent_usd,
        )
        rows.append(row)

    report = BenchmarkReport(
        date=(today or date.today()).isoformat(),
        suite=suite,
        task=task,
        candidates_file=str(candidates_path),
        candidates_sha256=candidates_sha256,
        base_models=settings.models.model_dump(),
        budget_usd=budget_usd,
        spent_usd=sum(row.spent_usd for row in rows),
        reference=reference,
        rows=rows,
        decision=decide(rows, reference),
    )
    _write_benchmark(report, out_dir)
    return report


async def _measure(
    run: Callable[..., Awaitable[list[SuiteReport]]],
    suite: str,
    settings: Settings,
    task: BenchmarkTask,
    candidate: Candidate,
    results_dir: Path,
    reference: ConfigRow | None,
    *,
    use_langsmith: bool,
    use_judge: bool,
    repeat: int,
) -> ConfigRow:
    try:
        reports = await run(
            suite,
            results_dir,
            apply_candidate(settings, task, candidate),
            use_langsmith=use_langsmith,
            use_judge=use_judge,
            repeat=repeat,
        )
    except CatalogCheckFailed as exc:
        return _unmeasured(
            settings, task, candidate, "catalog_rejected", "; ".join(exc.errors) or "catalogue"
        )
    except Exception as exc:  # one failing candidate must not lose the others' measurements
        return _unmeasured(
            settings, task, candidate, "failed", f"échec de l'évaluation ({type(exc).__name__})"
        )
    return apply_guardrails(summarize_config(candidate.label, reports), reference)
