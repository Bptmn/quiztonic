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
from evals.runner import CatalogCheckFailed, config_hash, evaluate_configuration, prompt_versions
from quiztonic.config import ReasoningEffort, Settings, model_family
from quiztonic.llm.cache import ResponseCache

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
    if settings.allow_same_family:
        return None
    if generator == verifier:
        return (
            f"la génération et la vérification partageraient la même famille ({generator}) : "
            "la règle de familles distinctes l'interdit"
        )
    blind = model_family(overridden.models.blind)
    if blind in {generator, verifier}:
        return (
            f"même famille que le solveur à l'aveugle ({blind}) : la règle de familles distinctes "
            "l'interdit (changez QUIZTONIC_MODELS__BLIND pour ce banc)"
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
JUDGE_GUARDRAILS = ("faithfulness", "key_exact", "difficulty_matches", "distractors_plausible")
NO_RUN_REASON = "aucun run"

RowStatus = Literal["measured", "catalog_rejected", "excluded", "budget_skipped", "failed"]


class Guardrail(BaseModel):
    """One pass/fail check; ``passed`` is ``None`` when the metric was not measured."""

    name: str
    value: float | None
    threshold: float | None
    passed: bool | None


class ConfigRow(BaseModel):
    """One benchmarked configuration (a candidate, or the reference) and its measurements.

    ``runs`` counts every summarised run, ``prior_runs`` those loaded from earlier reports.
    ``spent_usd`` counts only the new runs (priors are already paid), or the estimate charged
    to a candidate whose evaluation failed.
    """

    label: str
    models: dict[str, str]
    reasoning: dict[str, str | None]
    status: RowStatus
    reason: str | None = None
    config_hash: str | None = None
    runs: int = 0
    prior_runs: int = 0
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
    spent_includes_estimates: bool = False
    use_judge: bool
    repeat: int
    prompt_versions: dict[str, str] = {}
    reference_prompt_versions: dict[str, str] | None = None
    reference: ConfigRow | None
    rows: list[ConfigRow]
    decision: Decision


def _run_stems(reports: Sequence[SuiteReport]) -> list[str]:
    """The stems ``evaluate_configuration`` gives to the reports of one evaluation."""
    if len(reports) == 1:
        return [report_stem(reports[0])]
    return [report_stem(r, k) for k, r in enumerate(reports, start=1)]


def summarize_config(
    label: str,
    reports: Sequence[SuiteReport],
    *,
    priors: Sequence[SuiteReport] = (),
    report_stems: Sequence[str] | None = None,
) -> ConfigRow:
    """Aggregate the runs of one configuration into a measured row.

    ``priors`` are earlier runs of the same configuration: they join the metrics but not
    ``spent_usd`` (already paid). The judge metrics come from the judged runs only.
    ``report_stems`` defaults to the stems an evaluation of all the runs would write.
    """
    runs = [*priors, *reports]
    summary = summarize_runs(runs)
    first = runs[0]
    citations = [r.averages["citations_valid"] for r in runs if "citations_valid" in r.averages]
    return ConfigRow(
        label=label,
        models=first.models,
        reasoning=first.reasoning,
        status="measured",
        config_hash=first.config_hash,
        runs=summary.runs,
        prior_runs=len(priors),
        report_stems=list(report_stems) if report_stems is not None else _run_stems(runs),
        metrics=summary.metrics,
        judged=any(not r.judge_skipped for r in runs),
        citations_valid_min=min(citations) if citations else None,
        spent_usd=sum(r.spent_usd for r in reports),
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
    """Fill the guardrails and eligibility; ``reference`` is ``None`` for the reference itself.

    Two thresholds follow the reference: the distractors floor (its rate minus the judge
    noise) and the latency ceiling, ``max(90 s, its p95)``, since the current configuration
    itself misses the PRD latency target. The reference row keeps the plain 90 s.
    """
    judge = row.judged
    distractors_floor = None
    latency_ceiling = MAX_LATENCY_P95_S
    if reference is not None:
        reference_latency = _mean(reference, "latency_p95_s")
        if reference_latency is not None:
            latency_ceiling = max(MAX_LATENCY_P95_S, reference_latency)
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
        _check("latency_p95_s", _mean(row, "latency_p95_s"), latency_ceiling, at_least=False),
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


def _pick_best(pool: Sequence[ConfigRow]) -> tuple[ConfigRow, ConfigRow]:
    """The cheapest row, and the best quality among the rows whose cost range overlaps its own.

    Returns ``(best, cheapest)``.
    """
    ranked = sorted(pool, key=lambda r: _cost_range(r).mean)
    cheapest = _cost_range(ranked[0])
    group = [
        r
        for r in ranked
        if _cost_range(r).min <= cheapest.max and cheapest.min <= _cost_range(r).max
    ]
    return max(group, key=_quality_key), ranked[0]


def _provisional_note(row: ConfigRow, reference: ConfigRow | None) -> str:
    """Say which judge criteria are unmeasured, for the candidate and for the reference."""
    candidate = [
        g.name if g.value is None else f"{g.name} (pas de seuil : référence absente ou non jugée)"
        for g in row.guardrails
        if g.name in JUDGE_GUARDRAILS and g.passed is None
    ]
    if reference is None:
        about_reference = "aucune référence"
    else:
        missing = [
            name
            for name in JUDGE_GUARDRAILS
            if not reference.judged or name not in reference.metrics
        ]
        about_reference = (
            f"pour la référence : {', '.join(missing)}" if missing else "la référence est jugée"
        )
    return (
        f" Décision provisoire, critères du juge non mesurés pour `{row.label}` : "
        f"{', '.join(candidate) or 'aucun'} ; {about_reference}."
    )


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
    """Pick the cheapest configuration that passes every guardrail, else keep the reference.

    Without an eligible row, the rows with only unmeasured guardrails make a provisional pool.
    When the reference has a cost, the rows that do not cost less leave the pool before the
    cheapest row and its tie group are picked; an empty pool keeps the reference.
    """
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
    reference_cost = _mean(reference, "cost_per_delivered_usd") if reference else None
    if reference is not None and reference_cost is not None:
        cheaper = [r for r in pool if _cost_range(r).mean < reference_cost]
        if not cheaper:
            cheapest = min(pool, key=lambda r: _cost_range(r).mean)
            note = _provisional_note(cheapest, reference) if provisional else ""
            return _decision(
                reference,
                provisional=provisional,
                reason=(
                    f"Aucune configuration éligible ne coûte moins que la référence "
                    f"(`{cheapest.label}` : {_cost_range(cheapest).mean:.4f} $ contre "
                    f"{reference_cost:.4f} $ par question). "
                    f"La configuration actuelle `{reference.label}` est conservée.{note}"
                ),
                reference=reference,
            )
        pool = cheaper
    best, cheapest = _pick_best(pool)
    best_cost = _cost_range(best).mean
    note = _provisional_note(best, reference) if provisional else ""
    if best is cheapest:
        reason = (
            f"`{best.label}` est la configuration éligible la moins chère "
            f"({best_cost:.4f} $ par question livrée).{note}"
        )
    else:
        reason = (
            f"`{best.label}` l'emporte sur la qualité : son coût ({best_cost:.4f} $ par question "
            f"livrée) est à égalité avec celui de `{cheapest.label}` "
            f"({_cost_range(cheapest).mean:.4f} $), leurs étendues sur les runs se chevauchant."
            f"{note}"
        )
    return _decision(best, provisional=provisional, reason=reason, reference=reference)


def benchmark_stem(report: BenchmarkReport) -> str:
    """``<date>_<task>_<candidates sha8>[_nojudge]_x<repeat>``: distinct runs never overwrite."""
    nojudge = "" if report.use_judge else "_nojudge"
    return f"{report.date}_{report.task}_{report.candidates_sha256}{nojudge}_x{report.repeat}"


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


def _guardrail_summary(row: ConfigRow) -> str:
    """Failed guardrails, unmeasured ones and those without a threshold, else ``tous respectés``."""
    if not row.guardrails:
        return "non évalué"
    groups = (
        ("échec", [g.name for g in row.guardrails if g.passed is False]),
        ("non mesuré", [g.name for g in row.guardrails if g.passed is None and g.value is None]),
        (
            "sans seuil",
            [g.name for g in row.guardrails if g.passed is None and g.value is not None],
        ),
    )
    return " ; ".join(f"{label} : {', '.join(names)}" for label, names in groups if names) or (
        "tous respectés"
    )


def _eligibility(row: ConfigRow) -> str:
    if row.status != "measured":
        return "non"
    return {True: "oui", False: "non", None: "non évalué"}[row.eligible]


def _markdown_row(row: ConfigRow, *, is_reference: bool = False) -> list[str]:
    label = f"`{row.label}`"
    if row.status != "measured":
        status = row.status if row.reason is None else f"{row.status} ({row.reason})"
        return [label, status, *[_NOT_MEASURED] * 10, _eligibility(row)]
    cost = row.metrics.get("cost_per_delivered_usd")
    cost_cell = (
        _NOT_MEASURED if cost is None else f"{cost.mean:.5f} $ ({cost.min:.5f} - {cost.max:.5f})"
    )
    priors = ""
    if row.prior_runs:
        priors = f", dont {row.prior_runs} antérieure{'s' if row.prior_runs > 1 else ''}"
    return [
        label,
        f"mesuré ({row.runs} passes{priors})",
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
        _guardrail_summary(row),
        "référence" if is_reference else _eligibility(row),
    ]


def _sort_cost(row: ConfigRow) -> float:
    spread = row.metrics.get("cost_per_delivered_usd") if row.status == "measured" else None
    return float("inf") if spread is None else spread.mean


def _reference_lines(report: BenchmarkReport) -> list[str]:
    reference = report.reference
    if reference is None:
        return ["- Référence : aucune"]
    lines = [
        f"- Référence : configuration `{reference.config_hash or 'n/d'}`, "
        + ", ".join(f"{k} = `{v}`" for k, v in sorted(reference.models.items()))
        + f", {reference.runs} passes ("
        + ", ".join(f"`{stem}`" for stem in reference.report_stems)
        + ")"
    ]
    theirs = report.reference_prompt_versions
    if theirs is not None and theirs != report.prompt_versions:
        ours = report.prompt_versions
        differing = sorted(k for k in theirs.keys() | ours.keys() if theirs.get(k) != ours.get(k))
        lines.append(
            "- **Attention** : les prompts de la référence diffèrent des prompts actuels ("
            + ", ".join(
                f"{k} : `{theirs.get(k, '-')}` contre `{ours.get(k, '-')}`" for k in differing
            )
            + ") ; ses mesures ne sont pas strictement comparables à celles des candidats."
        )
    return lines


def benchmark_to_markdown(report: BenchmarkReport) -> str:
    decision = report.decision
    estimates = (
        " (y compris une estimation pour chaque candidat en échec après une première mesure)"
        if report.spent_includes_estimates
        else ""
    )
    judge = "oui" if report.use_judge else "non (désactivé par défaut, `--judge` pour l'activer)"
    lines = [
        f"# Benchmark de modèles QuizTonic, tâche `{report.task}`, suite `{report.suite}`",
        "",
        f"- Date : {report.date}",
        f"- Candidats : `{report.candidates_file}` (empreinte `{report.candidates_sha256}`)",
        "- Modèles de base : "
        + ", ".join(f"{k} = `{v}`" for k, v in sorted(report.base_models.items())),
        *_reference_lines(report),
        f"- Nouvelles passes par candidat : {report.repeat}, juge : {judge}",
        f"- Budget : {report.spent_usd:.4f} $ dépensés sur {report.budget_usd:.2f} ${estimates}",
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
            "Garde-fous",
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


def _load_report(path: Path) -> SuiteReport:
    return SuiteReport.model_validate_json(path.read_text(encoding="utf-8"))


def _load_reference(
    paths: Sequence[Path], current_prompts: dict[str, str]
) -> tuple[ConfigRow | None, dict[str, str] | None]:
    """The guarded reference row and its prompt versions; refuses mixed configurations."""
    if not paths:
        return None, None
    reports = [_load_report(path) for path in paths]
    hashes = sorted({report.config_hash for report in reports})
    if len(hashes) > 1:
        raise ValueError(f"reference reports mix several configurations: {', '.join(hashes)}")
    prompts = reports[0].prompt_versions
    if prompts != current_prompts:
        logger.warning(
            "benchmark_reference_prompts_differ", reference=prompts, current=current_prompts
        )
    row = summarize_config(REFERENCE_LABEL, reports, report_stems=[path.stem for path in paths])
    return apply_guardrails(row, None), prompts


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
    prior_paths: Sequence[Path] = (),
    today: date | None = None,
    evaluate: Callable[..., Awaitable[list[SuiteReport]]] | None = None,
    cache: ResponseCache | None = None,
) -> BenchmarkReport:
    """Measure each candidate of ``task`` under a spend cap and write the benchmark report.

    The reference reports must share one configuration hash (``ValueError`` otherwise, before
    any spend). Each prior report whose configuration hash matches a candidate's (models,
    reasoning and prompt versions) joins that candidate's ``repeat`` new runs; with
    ``repeat=0`` the candidates are decided from their priors only, and a candidate without
    any run is ``failed``. Priors are already paid and never count in the spend.

    The cap is checked before each candidate: the run stops when the spend so far plus the
    cost of the last measured candidate would exceed ``budget_usd``; every remaining
    candidate is then ``budget_skipped``. A candidate whose catalog check fails is
    ``catalog_rejected``; any other error marks it ``failed``, charges it the cost of the last
    measured candidate as an estimate (none before the first measurement), and the loop
    continues.
    """
    run = evaluate or evaluate_configuration
    current_prompts = prompt_versions()
    reference, reference_prompts = _load_reference(reference_paths, current_prompts)
    priors = [(path.stem, _load_report(path)) for path in prior_paths]
    candidates_sha256 = _file_digest(candidates_path)
    candidates = load_candidates(candidates_path, task)

    rows: list[ConfigRow] = []
    spent = 0.0
    last_spend: float | None = None
    estimated = False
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
                digest = config_hash(apply_candidate(settings, task, candidate))
                row, estimate_used = await _measure(
                    run, suite, settings, task, candidate, results_dir, reference,
                    priors=[(stem, r) for stem, r in priors if r.config_hash == digest],
                    estimate=last_spend,
                    use_langsmith=use_langsmith, use_judge=use_judge, repeat=repeat, cache=cache,
                )  # fmt: skip
                spent += row.spent_usd
                estimated = estimated or estimate_used
                if row.status == "measured" and row.runs > row.prior_runs:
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
        spent_includes_estimates=estimated,
        use_judge=use_judge,
        repeat=repeat,
        prompt_versions=current_prompts,
        reference_prompt_versions=reference_prompts,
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
    priors: Sequence[tuple[str, SuiteReport]],
    estimate: float | None,
    use_langsmith: bool,
    use_judge: bool,
    repeat: int,
    cache: ResponseCache | None = None,
) -> tuple[ConfigRow, bool]:
    """Run the candidate ``repeat`` times and summarise the new runs with its ``priors``.

    Returns the row and whether its ``spent_usd`` is ``estimate`` (a failed evaluation).
    """
    reports: list[SuiteReport] = []
    if repeat > 0:
        try:
            reports = await run(
                suite,
                results_dir,
                apply_candidate(settings, task, candidate),
                use_langsmith=use_langsmith,
                use_judge=use_judge,
                repeat=repeat,
                cache=cache,
            )
        except CatalogCheckFailed as exc:
            reason = "; ".join(exc.errors) or "catalogue"
            return _unmeasured(settings, task, candidate, "catalog_rejected", reason), False
        except Exception as exc:  # one failing candidate must not lose the others' measurements
            reason = f"échec de l'évaluation ({type(exc).__name__})"
            if estimate is None:
                return _unmeasured(settings, task, candidate, "failed", reason), False
            reason += f" ; dépense estimée à {estimate:.4f} $ (coût du dernier candidat mesuré)"
            row = _unmeasured(settings, task, candidate, "failed", reason)
            return row.model_copy(update={"spent_usd": estimate}), True
    if not reports and not priors:
        return _unmeasured(settings, task, candidate, "failed", NO_RUN_REASON), False
    row = summarize_config(
        candidate.label,
        reports,
        priors=[report for _, report in priors],
        report_stems=[stem for stem, _ in priors] + _run_stems(reports),
    )
    return apply_guardrails(row, reference), False
