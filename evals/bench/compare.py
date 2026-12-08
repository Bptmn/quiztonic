"""Compare a candidate configuration with a baseline on the same benchmark core.

Questions are regenerated on every run, so they cannot be paired one by one. The comparison
pairs documents instead (the planner is seeded, so a document gets the same zones in both
runs): per document, the candidate value minus the baseline value, each averaged over its runs.
The mean change gets a t interval with G-1 degrees of freedom and a cluster bootstrap interval.

Verdict for each rule of ``gates.regressions`` in the manifest:

* ``regression``: the change goes the wrong way past the threshold and the 95% interval
  excludes zero; blocking unless the rule says otherwise;
* ``inconclusive``: past the threshold but the interval includes zero: add runs (at most three
  per side, decided in advance) rather than re-running until it passes;
* ``improvement``: the same, the right way; ``stable`` otherwise; ``not measured`` when fewer
  than two documents have the metric on both sides.

The hard gates (citations, delivery floor, document errors) apply to the candidate alone.

Runs are comparable only with the same core, the same tier, the same request profile and the
same extracted text: two runs whose ingestion pins differ read different documents, and two runs
of different profiles asked different questions, whatever their configuration. Runs recorded
before the ingestion pin existed cannot be checked, and the report says so; runs recorded before
profiles existed ran the manifest's options, the ``mixed`` profile.

A screening run reads a subset of its tier's documents (``evals.bench.subsets``). It compares
with runs of the same subset; with ``subset=`` every run is first restricted to that subset's
documents, so a stored full run of the tier serves as its baseline at no cost. Without it, a
subset run and a full run are refused.
"""

import math
from dataclasses import dataclass
from typing import Literal

from evals.bench import stats
from evals.bench.manifest import BenchManifest, RegressionRule
from evals.bench.profiles import MIXED, describe
from evals.bench.run import BenchRun
from evals.bench.subsets import describe as describe_subset
from evals.bench.subsets import get_subset, restrict

Verdict = Literal["regression", "inconclusive", "improvement", "stable", "not measured"]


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
    subset: str | None = None
    # Runs recorded on the whole tier and restricted to the subset's documents for this report.
    restricted_runs: int = 0

    @property
    def blocking_failures(self) -> list[str]:
        failed = [g.name for g in self.gates if not g.passed]
        return failed + [m.metric for m in self.metrics if m.verdict == "regression" and m.blocking]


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
        return "regression" if excludes_zero else "inconclusive"
    if -worse >= threshold:
        return "improvement" if excludes_zero else "inconclusive"
    return "stable"


def compare_metric(
    name: str, rule: RegressionRule, baseline: list[BenchRun], candidate: list[BenchRun]
) -> MetricComparison:
    before, after = document_values(baseline, name), document_values(candidate, name)
    shared = sorted(set(before) & set(after))
    if len(shared) < 2:
        return MetricComparison(
            name, len(shared), math.nan, math.nan, math.nan, math.nan, math.nan, math.nan,
            math.nan, math.nan, "not measured", rule.blocking,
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


def restrict_runs(runs: list[BenchRun], subset: str | None) -> tuple[list[BenchRun], int]:
    """``runs`` restricted to ``subset``'s documents, and how many were full-tier runs."""
    if subset is None:
        return runs, 0
    try:
        chosen = get_subset(subset)
        restricted = [restrict(run, chosen) for run in runs]
    except ValueError as exc:
        raise IncomparableRuns(str(exc)) from None
    return restricted, sum(1 for run in runs if run.pins.subset is None)


def compare(
    manifest: BenchManifest,
    baseline: list[BenchRun],
    candidate: list[BenchRun],
    *,
    subset: str | None = None,
) -> Comparison:
    """Paired comparison; ``subset`` first restricts every run to that subset's documents."""
    baseline, restricted_base = restrict_runs(baseline, subset)
    candidate, restricted_cand = restrict_runs(candidate, subset)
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
    subsets = {r.pins.subset for r in runs}
    if len(subsets) != 1:
        named = sorted(s for s in subsets if s is not None)
        raise IncomparableRuns(
            f"the runs read different documents: subset {', '.join(named)} and full-tier runs. "
            f"Pass --subset {named[0]} to restrict every run to that subset's documents (a "
            "stored full run then serves as the baseline)"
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
        subset=subsets.pop(),
        restricted_runs=restricted_base + restricted_cand,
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
        "# Paired comparison by document",
        "",
        f"- Baseline: {', '.join(f'`{n}`' for n in baseline_names)}",
        f"- Candidate: {', '.join(f'`{n}`' for n in candidate_names)}",
        f"- Request profile: {describe(comparison.profile)}, the same on both sides.",
    ]
    if comparison.subset is not None:
        restricted = (
            f"; {comparison.restricted_runs} full-tier run(s) restricted to its documents"
            if comparison.restricted_runs
            else ""
        )
        lines.append(
            f"- Document subset: {describe_subset(comparison.subset)}{restricted}. A screening "
            "comparison detects large effects only (docs/quality-bench.md, Screening subset)."
        )
    if comparison.unpinned_ingestion:
        total = len(comparison.baseline_runs) + len(comparison.candidate_runs)
        lines.append(
            f"- **Read text not checked**: {comparison.unpinned_ingestion} run(s) of {total} "
            "do not pin the text the ingestion extracted (runs that predate this pin). Check "
            "that no ingestion change separates them (git history of `ingestion.json`, next to "
            "the `runs/` folder)."
        )
    elif comparison.ingestion_sha256 is not None:
        lines.append(
            f"- Read text: identical on both sides (`{comparison.ingestion_sha256[:16]}`)."
        )
    if comparison.same_configuration:
        lines.append(
            "- Same configuration on both sides: the differences measure run-to-run noise, "
            "not a change."
        )
    lines += [
        "",
        "## Hard gates (candidate alone)",
        "",
        "| Gate | Value | Limit | Result |",
        "|---|---|---|---|",
    ]
    for gate in comparison.gates:
        value = f"{gate.value:.0f}" if gate.name == "document_errors" else f"{gate.value:.1%}"
        limit = f"{gate.limit:.0f}" if gate.name == "document_errors" else f"{gate.limit:.0%}"
        lines.append(f"| {gate.name} | {value} | {limit} | {'ok' if gate.passed else '**fail**'} |")
    lines += [
        "",
        "## Paired differences",
        "",
        "| Metric | Docs | Baseline | Candidate | Difference | 95% CI (t) | 95% CI (bootstrap) | "
        "Gate | Verdict |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for m in comparison.metrics:
        verdict = f"**{m.verdict}**" if m.verdict == "regression" and m.blocking else m.verdict
        lines.append(
            f"| {m.metric} | {m.documents} | {_fmt(m.metric, m.baseline)} | "
            f"{_fmt(m.metric, m.candidate)} | {_fmt_delta(m.metric, m.delta)} | "
            f"{_fmt_delta(m.metric, m.t_low)} to {_fmt_delta(m.metric, m.t_high)} | "
            f"{_fmt_delta(m.metric, m.boot_low)} to {_fmt_delta(m.metric, m.boot_high)} | "
            f"{_fmt_delta(m.metric, m.threshold).lstrip('+')} | {verdict}"
            + ("" if m.blocking else " (non-blocking)")
            + " |"
        )
    failures = comparison.blocking_failures
    lines += [
        "",
        "## Conclusion",
        "",
        (
            "**Blocking**: " + ", ".join(failures) + "."
            if failures
            else 'No blocking failure. "inconclusive" calls for more runs (at most three per '
            "side), not re-running until green."
        ),
        "",
    ]
    return "\n".join(lines)
