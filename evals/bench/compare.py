"""Compare a candidate configuration with a baseline on the same benchmark core.

Questions are regenerated on every run, so they cannot be paired one by one. The comparison
pairs documents instead (the planner is seeded, so a document gets the same zones in both
runs): per document, the candidate value minus the baseline value, each averaged over its runs.
The mean change gets a t interval with G-1 degrees of freedom and a cluster bootstrap interval.

Verdict for each rule of ``gates.regressions`` in the manifest:

* ``régression``: the change goes the wrong way past the threshold and the 95 % interval
  excludes zero; blocking unless the rule says otherwise;
* ``à confirmer``: past the threshold but the interval includes zero: add runs (at most three
  per side, decided in advance) rather than re-running until it passes;
* ``amélioration``: the same, the right way; ``stable`` otherwise.

The hard gates (citations, delivery floor, document errors) apply to the candidate alone.

Runs are comparable only with the same core, the same tier, the same request profile and the
same extracted text: two runs whose ingestion pins differ read different documents, and two runs
of different profiles asked different questions, whatever their configuration. Runs recorded
before the ingestion pin existed cannot be checked, and the report says so; runs recorded before
profiles existed ran the manifest's options, the ``mixed`` profile.
"""

import math
from dataclasses import dataclass
from typing import Literal

from evals.bench import stats
from evals.bench.manifest import BenchManifest, RegressionRule
from evals.bench.profiles import MIXED, describe
from evals.bench.run import BenchRun

Verdict = Literal["régression", "à confirmer", "amélioration", "stable", "non mesuré"]


class IncomparableRuns(Exception):
    """The runs do not measure the same thing (another core, tier, profile or extracted text)."""


@dataclass(frozen=True)
class MetricComparison:
    metric: str
    documents: int
    baseline: float
    candidate: float
    delta: float
    t_low: float
    t_high: float
    boot_low: float
    boot_high: float
    threshold: float
    verdict: Verdict
    blocking: bool


@dataclass(frozen=True)
class GateResult:
    name: str
    value: float
    limit: float
    passed: bool


@dataclass(frozen=True)
class Comparison:
    baseline_runs: list[str]
    candidate_runs: list[str]
    same_configuration: bool
    metrics: list[MetricComparison]
    gates: list[GateResult]
    # The text every run read, when all of them pinned it; else how many runs did not.
    ingestion_sha256: str | None = None
    unpinned_ingestion: int = 0
    profile: str = MIXED

    @property
    def blocking_failures(self) -> list[str]:
        failed = [g.name for g in self.gates if not g.passed]
        return failed + [m.metric for m in self.metrics if m.verdict == "régression" and m.blocking]


def document_values(runs: list[BenchRun], metric: str) -> dict[str, float]:
    """Per-document value of ``metric`` averaged over the runs that measured it."""
    sums: dict[str, list[float]] = {}
    for run in runs:
        for doc in run.report.documents:
            value: float | None
            if metric.startswith("judge_"):
                value = doc.judge.get(metric.removeprefix("judge_")) if doc.judged else None
            elif metric == "latency_s":
                value = doc.latency_s
            else:
                value = doc.metrics.get(metric)
            if value is not None and not math.isnan(value):
                sums.setdefault(doc.id, []).append(value)
    return {doc_id: sum(values) / len(values) for doc_id, values in sums.items()}


def _verdict(
    rule: RegressionRule, delta: float, low: float, high: float, threshold: float
) -> Verdict:
    worse = -delta if rule.direction == "higher" else delta
    excludes_zero = low > 0 or high < 0
    if worse >= threshold:
        return "régression" if excludes_zero else "à confirmer"
    if -worse >= threshold:
        return "amélioration" if excludes_zero else "à confirmer"
    return "stable"


def compare_metric(
    name: str, rule: RegressionRule, baseline: list[BenchRun], candidate: list[BenchRun]
) -> MetricComparison:
    before, after = document_values(baseline, name), document_values(candidate, name)
    shared = sorted(set(before) & set(after))
    if len(shared) < 2:
        return MetricComparison(
            name, len(shared), math.nan, math.nan, math.nan, math.nan, math.nan, math.nan,
            math.nan, math.nan, "non mesuré", rule.blocking,
        )  # fmt: skip
    deltas = [after[d] - before[d] for d in shared]
    mean_before = sum(before[d] for d in shared) / len(shared)
    mean_after = sum(after[d] for d in shared) / len(shared)
    delta, t_low, t_high = stats.mean_ci(deltas)
    boot_low, boot_high = stats.bootstrap_ci(deltas)
    threshold = (
        rule.threshold if rule.threshold is not None else (rule.relative or 0) * abs(mean_before)
    )
    # The verdict needs both intervals to exclude zero (their union): the t interval assumes
    # normal deltas, the bootstrap is too narrow with few documents.
    low, high = min(t_low, boot_low), max(t_high, boot_high)
    return MetricComparison(
        name, len(shared), mean_before, mean_after, delta, t_low, t_high, boot_low, boot_high,
        threshold, _verdict(rule, delta, low, high, threshold), rule.blocking,
    )  # fmt: skip


def hard_gates(manifest: BenchManifest, candidate: list[BenchRun]) -> list[GateResult]:
    gates = manifest.gates
    citations = [
        doc.metrics["citations_valid"]
        for run in candidate
        for doc in run.report.documents
        if "citations_valid" in doc.metrics
    ]
    requested = sum(run.report.totals.requested for run in candidate)
    delivered = sum(run.report.totals.delivered for run in candidate)
    errors = max((sum(1 for d in run.report.documents if d.error) for run in candidate), default=0)
    delivery = delivered / requested if requested else math.nan
    lowest = min(citations, default=math.nan)
    return [
        GateResult(
            "citations_valid",
            lowest,
            gates.citations_valid_min,
            bool(citations) and lowest >= gates.citations_valid_min,
        ),
        GateResult(
            "delivery_rate",
            delivery,
            gates.delivery_rate_min,
            requested > 0 and delivery >= gates.delivery_rate_min,
        ),
        GateResult(
            "document_errors",
            errors,
            gates.max_document_errors,
            errors <= gates.max_document_errors,
        ),
    ]


def check_ingestion(runs: list[BenchRun]) -> tuple[str | None, int]:
    """The text digest shared by every run (or ``None``) and the count of runs without a pin.

    Raises :class:`IncomparableRuns` when two pinned runs read different text.
    """
    pins = [r.pins.ingestion for r in runs if r.pins.ingestion is not None]
    digests = {pin.sha256 for pin in pins}
    if len(digests) > 1:
        documents = sorted({doc for pin in pins for doc in pin.texts})
        changed = [d for d in documents if len({pin.texts.get(d) for pin in pins}) > 1]
        more = f" and {len(changed) - 5} more" if len(changed) > 5 else ""
        raise IncomparableRuns(
            f"the runs read different text: the ingestion changed between them for "
            f"{len(changed)} document(s) ({', '.join(changed[:5])}{more}). Compare runs on the "
            "same side of an ingestion change: a baseline recorded before it needs a new run "
            "on the current code (make reading-bench-check shows what moved)"
        )
    unpinned = len(runs) - len(pins)
    return (digests.pop() if digests and not unpinned else None), unpinned


def compare(
    manifest: BenchManifest, baseline: list[BenchRun], candidate: list[BenchRun]
) -> Comparison:
    runs = baseline + candidate
    cores = {r.pins.core_sha256 for r in runs}
    if len(cores) != 1:
        raise IncomparableRuns(
            "the runs measure different benchmark cores: bridge the versions by replaying the "
            "reference configuration on both (README, Versions)"
        )
    tiers = {r.pins.tier for r in runs}
    if len(tiers) != 1:
        raise IncomparableRuns(f"the runs cover different tiers: {sorted(tiers)}")
    profiles = {r.pins.profile for r in runs}
    if len(profiles) != 1:
        raise IncomparableRuns(
            f"the runs ask different questions: request profiles {sorted(profiles)}. Compare "
            "runs of one profile; a baseline for another profile needs its own run (--profile)"
        )
    ingestion_sha256, unpinned = check_ingestion(runs)
    configs = {r.pins.config_hash for r in baseline}, {r.pins.config_hash for r in candidate}
    metrics = [
        compare_metric(name, rule, baseline, candidate)
        for name, rule in manifest.gates.regressions.items()
    ]
    return Comparison(
        baseline_runs=[r.pins.started_at for r in baseline],
        candidate_runs=[r.pins.started_at for r in candidate],
        same_configuration=configs[0] == configs[1],
        metrics=metrics,
        gates=hard_gates(manifest, candidate),
        ingestion_sha256=ingestion_sha256,
        unpinned_ingestion=unpinned,
        profile=profiles.pop(),
    )


def _fmt(metric: str, value: float) -> str:
    if math.isnan(value):
        return "-"
    if metric == "cost_per_delivered_usd":
        return f"{value:.4f} $"
    if metric == "latency_s":
        return f"{value:.1f} s"
    return f"{value:.1%}"


def _fmt_delta(metric: str, value: float) -> str:
    if math.isnan(value) or math.isinf(value):
        return "-"
    if metric == "cost_per_delivered_usd":
        return f"{value:+.4f} $"
    if metric == "latency_s":
        return f"{value:+.1f} s"
    return f"{value * 100:+.1f} pt"


def to_markdown(
    comparison: Comparison, baseline_names: list[str], candidate_names: list[str]
) -> str:
    lines = [
        "# Comparaison appariée par document",
        "",
        f"- Référence : {', '.join(f'`{n}`' for n in baseline_names)}",
        f"- Candidat : {', '.join(f'`{n}`' for n in candidate_names)}",
        f"- Profil de requête : {describe(comparison.profile)}, le même des deux côtés.",
    ]
    if comparison.unpinned_ingestion:
        total = len(comparison.baseline_runs) + len(comparison.candidate_runs)
        lines.append(
            f"- **Texte lu non vérifié** : {comparison.unpinned_ingestion} run(s) sur {total} "
            "n'épinglent pas le texte extrait par l'ingestion (runs antérieurs à cet "
            "épinglage). Vérifier qu'aucun changement d'ingestion ne les sépare (historique "
            "git d'`ingestion.json`, à côté du dossier `runs/`)."
        )
    elif comparison.ingestion_sha256 is not None:
        lines.append(
            f"- Texte lu : identique des deux côtés (`{comparison.ingestion_sha256[:16]}`)."
        )
    if comparison.same_configuration:
        lines.append(
            "- Même configuration des deux côtés : les écarts mesurent le bruit d'un run à "
            "l'autre, pas un changement."
        )
    lines += [
        "",
        "## Seuils durs (candidat seul)",
        "",
        "| Seuil | Valeur | Limite | Résultat |",
        "|---|---|---|---|",
    ]
    for gate in comparison.gates:
        value = f"{gate.value:.0f}" if gate.name == "document_errors" else f"{gate.value:.1%}"
        limit = f"{gate.limit:.0f}" if gate.name == "document_errors" else f"{gate.limit:.0%}"
        lines.append(
            f"| {gate.name} | {value} | {limit} | {'ok' if gate.passed else '**échec**'} |"
        )
    lines += [
        "",
        "## Écarts appariés",
        "",
        "| Métrique | Docs | Référence | Candidat | Écart | IC 95 % (t) | IC 95 % (bootstrap) | "
        "Seuil | Verdict |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for m in comparison.metrics:
        verdict = f"**{m.verdict}**" if m.verdict == "régression" and m.blocking else m.verdict
        lines.append(
            f"| {m.metric} | {m.documents} | {_fmt(m.metric, m.baseline)} | "
            f"{_fmt(m.metric, m.candidate)} | {_fmt_delta(m.metric, m.delta)} | "
            f"{_fmt_delta(m.metric, m.t_low)} à {_fmt_delta(m.metric, m.t_high)} | "
            f"{_fmt_delta(m.metric, m.boot_low)} à {_fmt_delta(m.metric, m.boot_high)} | "
            f"{_fmt_delta(m.metric, m.threshold).lstrip('+')} | {verdict}"
            + ("" if m.blocking else " (non bloquant)")
            + " |"
        )
    failures = comparison.blocking_failures
    lines += [
        "",
        "## Conclusion",
        "",
        (
            "**Bloquant** : " + ", ".join(failures) + "."
            if failures
            else "Aucun échec bloquant. « à confirmer » demande des runs supplémentaires "
            "(trois au plus par côté), pas une relance jusqu'au vert."
        ),
        "",
    ]
    return "\n".join(lines)
