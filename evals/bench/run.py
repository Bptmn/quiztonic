"""Quality bench, paid tier: generate on a tier, record the run with its pins, keep the history.

A run evaluates the documents of a tier (``smoke``, ``dev``, ``test`` or ``full``) with the
real models, through the per-document evaluator of ``evals.runner``, and writes
``evals/results/<bench>/runs/<date>_<tier>[-<subset>][-<profile>]_<config>[_nojudge][_rK]``
(``.json`` and ``.md``). The JSON holds the suite report and the pins that make the run
comparable: benchmark version, manifest SHA-256, core digest, request profile, document subset,
the text the ingestion extracted from each document, git commit, models, reasoning, prompt
versions, seed. One line per run goes to
``history.jsonl``; ``HISTORY.md`` is rebuilt from it.

A request profile (``evals.bench.profiles``) overrides the difficulty and type mix of every
document for the whole run; the default, ``mixed``, runs the manifest's options as they are.
A document subset (``evals.bench.subsets``) runs a fixed share of the tier's documents, for a
cheap screening run before the full tier.

Guards: the estimated cost must fit ``budget_usd`` before anything is spent, and the run stops
launching documents once the actual spend reaches it. The test split runs only with a reason
(a milestone) and at most ``test_reads_per_version`` times per benchmark version.
"""

import json
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel

from evals.bench import stats
from evals.bench.ingestion import IngestionPin, run_pin
from evals.bench.integrity import core_digest, sums_digest
from evals.bench.manifest import REPO_ROOT, RESULTS_DIR, BenchDocument, Benchmark
from evals.bench.profiles import MIXED, describe, get_profile
from evals.bench.subsets import describe as describe_subset
from evals.bench.subsets import get_subset
from evals.report import DocumentReport, SuiteReport, build_report, to_markdown
from evals.runner import ManifestEntry, config_hash, prompt_versions
from quiztonic.config import Settings
from quiztonic.llm.cache import ResponseCache

logger = structlog.get_logger("evals.bench")

# Spend per question when no earlier run of the same configuration exists: the reference
# configuration measured about 0.002 $ to 0.003 $ per delivered question on 2026-12-02
# (evals/results/BENCHMARK.md), rounded up for the long documents. The judge cost 0.024 $ a
# question in its calibration (evals/results/bench-v1/JUDGE_CALIBRATION.md, 2026-12-04).
DEFAULT_GENERATION_USD = 0.0035
DEFAULT_JUDGE_USD = 0.024


class BudgetExceeded(Exception):
    """The estimate goes past the budget the caller allowed."""


class SplitReadRefused(Exception):
    """The test split was asked without a reason or past its read budget."""


class Pins(BaseModel):
    bench: str
    version: str
    manifest_sha256: str
    sums_sha256: str | None
    core_sha256: str
    commit: str
    dirty: bool
    tier: str
    documents: list[str]
    config_hash: str
    models: dict[str, str]
    reasoning: dict[str, str | None]
    prompt_versions: dict[str, str]
    seed: int
    judge: bool
    started_at: str
    reason: str | None = None
    # Absent from the runs recorded before C-34: compare warns instead of checking.
    ingestion: IngestionPin | None = None
    # Request profile (evals.bench.profiles); runs recorded before profiles ran the manifest.
    profile: str = MIXED
    # Document subset (evals.bench.subsets); None: every document of the tier.
    subset: str | None = None


class BenchRun(BaseModel):
    """``spent_usd`` is the money spent; with the response cache, below the report's cost."""

    pins: Pins
    budget_usd: float
    spent_usd: float
    stopped_for_budget: bool
    report: SuiteReport


def document_spend(report: DocumentReport) -> float:
    """Money spent on one document: its cost minus what the response cache replayed."""
    replayed = report.cache.replayed_usd if report.cache is not None else 0.0
    return sum(report.cost_by_task.values()) + report.judge_cost_usd - replayed


@dataclass(frozen=True)
class Estimate:
    questions: int
    generation_usd: float
    judge_usd: float
    basis: str

    @property
    def total_usd(self) -> float:
        return self.generation_usd + self.judge_usd


def bench_results_dir(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> Path:
    return results_dir / bench.name


def history_path(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> Path:
    return bench_results_dir(bench, results_dir) / "history.jsonl"


def read_history(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> list[dict[str, Any]]:
    path = history_path(bench, results_dir)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def git_state(repo: Path = REPO_ROOT) -> tuple[str, bool]:
    """Current commit and whether tracked files differ from it (``unknown`` outside git)."""
    try:
        commit = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "-C", str(repo), "rev-parse", "HEAD"],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        status = subprocess.run(  # noqa: S603
            ["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except OSError, subprocess.CalledProcessError:
        return "unknown", True
    return commit, bool(status.strip())


def entry_for(bench: Benchmark, document: BenchDocument, profile: str = MIXED) -> ManifestEntry:
    """The runner's view of a benchmark document (its main file only), under ``profile``."""
    return ManifestEntry(
        id=document.id,
        path=document.main.path,
        format=document.main.format,  # runnable formats only (validated by the manifest)
        language=document.language,
        license=document.license,
        source_url=document.source_url,
        options=get_profile(profile).apply(document.options),
    )


def tier_documents(bench: Benchmark, tier: str, subset: str | None = None) -> list[BenchDocument]:
    """The documents a run of ``tier`` reads: all of them, or ``subset``'s (``ValueError``)."""
    if subset is None:
        return bench.manifest.documents_for(tier)
    return get_subset(subset).select(bench, tier)


def estimate(
    bench: Benchmark,
    tier: str,
    *,
    judge: bool,
    settings: Settings,
    results_dir: Path = RESULTS_DIR,
    profile: str = MIXED,
    subset: str | None = None,
) -> Estimate:
    """Expected spend of one run, from the latest run of the same configuration when any.

    A profile keeps each document's count, so it changes the price per question only: the
    latest run of the same configuration and profile sets it; without one, the latest run of
    the same configuration under another profile does, and the basis says so. A subset prices
    its own documents at the same rate per question.
    """
    get_profile(profile)  # an unknown name fails before anything is priced
    documents = tier_documents(bench, tier, subset)
    questions = sum(d.options.count for d in documents)
    digest = config_hash(settings)
    measured = [
        row
        for row in read_history(bench, results_dir)
        if row["config_hash"] == digest and row.get("delivered")
    ]
    same = [row for row in measured if row.get("profile", MIXED) == profile]
    if same or measured:
        last = (same or measured)[-1]
        per_question = last["generation_cost_usd"] / last["delivered"]
        basis = f"run {last['run']} ({per_question:.4f} $/question)"
        if not same:
            basis += f", profile {last.get('profile', MIXED)}: no run of {digest} as {profile} yet"
    else:
        per_question = DEFAULT_GENERATION_USD
        basis = f"default {DEFAULT_GENERATION_USD} $/question (no earlier run of {digest})"
    return Estimate(
        questions=questions,
        generation_usd=questions * per_question,
        judge_usd=questions * DEFAULT_JUDGE_USD if judge else 0.0,
        basis=basis,
    )


def split_reads(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> int:
    """Runs that read the test split for the current benchmark version."""
    version = bench.manifest.version
    return sum(
        1
        for row in read_history(bench, results_dir)
        if row["version"] == version and row["tier"] in ("test", "full")
    )


def check_test_read(
    bench: Benchmark, tier: str, reason: str | None, results_dir: Path = RESULTS_DIR
) -> None:
    if tier not in ("test", "full"):
        return
    if not reason:
        raise SplitReadRefused("the test split runs only at a milestone: give --reason")
    allowed = bench.manifest.test_reads_per_version
    done = split_reads(bench, results_dir)
    if done >= allowed:
        raise SplitReadRefused(
            f"{done} test reads already for {bench.name} {bench.manifest.version} (limit "
            f"{allowed}): freeze a new version with fresh test documents (README, Versions)"
        )


def run_stem(pins: Pins, day: date, run: int | None) -> str:
    tier = pins.tier if pins.subset is None else f"{pins.tier}-{pins.subset}"
    if pins.profile != MIXED:
        tier += f"-{pins.profile}"
    stem = f"{day.isoformat()}_{tier}_{pins.config_hash}"
    if not pins.judge:
        stem += "_nojudge"
    if run is not None:
        stem += f"_r{run}"
    return stem


def _rate(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _strata_rows(documents: list[DocumentReport], by: Callable[[str], str]) -> list[str]:
    groups: dict[str, list[DocumentReport]] = {}
    for doc in documents:
        groups.setdefault(by(doc.id), []).append(doc)
    rows = []
    for key in sorted(groups):
        docs = groups[key]
        requested = sum(d.requested for d in docs)
        delivered = sum(d.delivered for d in docs)
        low, high = stats.wilson(delivered, requested)
        rejected = sum(d.first_pass_rejections for d in docs)
        attempted = sum(
            1 for d in docs for s in d.slots if s.replacement_of is None and s.attempts > 0
        )
        coverage = _rate([d.metrics["coverage"] for d in docs if "coverage" in d.metrics])
        rows.append(
            f"| {key} | {len(docs)} | {delivered}/{requested} ({delivered / requested:.0%}, "
            f"CI {low:.0%}-{high:.0%}) | "
            + (f"{rejected / attempted:.0%}" if attempted else "-")
            + " | "
            + (f"{coverage:.0%}" if coverage is not None else "-")
            + " |"
        )
    return rows


def _cache_line(run: BenchRun) -> str:
    cache = run.report.cache
    if cache is None:
        return "- Response cache: not used (`--no-cache`), every call was paid"
    share = f" ({cache.hit_rate:.0%})" if cache.hit_rate is not None else ""
    copy = (
        ": **copy of a run already recorded, not a new sample**"
        if cache.calls and cache.hits == cache.calls
        else ""
    )
    return (
        f"- Response cache: {cache.hits}/{cache.calls} model calls replayed{share}, "
        f"product cost {run.report.total_cost_usd:.3f} $ for {run.spent_usd:.3f} $ spent" + copy
    )


def _ingestion_line(pin: IngestionPin | None) -> str:
    if pin is None:
        return "- Ingestion: read text not pinned (run predates this pin)"
    errors = sorted(doc for doc, value in pin.texts.items() if value.startswith("error:"))
    refused = f"; refused by the ingestion: {', '.join(errors)}" if errors else ""
    return (
        f"- Ingestion: read text `{pin.sha256[:16]}` ({len(pin.texts)} documents{refused}); "
        "`compare` refuses two runs whose read text differs"
    )


def to_bench_markdown(run: BenchRun, bench: Benchmark) -> str:
    """Markdown: the pins, results by stratum with intervals, then the suite report."""
    pins, report = run.pins, run.report
    manifest = bench.manifest
    known = {d.id: d for d in manifest.documents}
    lines = [
        f"# Benchmark {pins.bench} {pins.version}: tier {pins.tier}"
        + ("" if pins.subset is None else f", subset {pins.subset}")
        + ("" if pins.profile == MIXED else f", profile {pins.profile}"),
        "",
        "## Pins",
        "",
        f"- Request profile: {describe(pins.profile)}; `compare` and replays refuse to mix two "
        "profiles",
        f"- Document subset: {describe_subset(pins.subset)}"
        + ("" if pins.subset is None else "; `compare` needs `--subset` to pair it with full runs"),
        f"- Manifest: `{pins.manifest_sha256[:16]}`, core `{pins.core_sha256[:16]}`, "
        f"SHA256SUMS `{(pins.sums_sha256 or 'unsealed')[:16]}`",
        f"- Commit: `{pins.commit[:12]}`" + (" (uncommitted changes)" if pins.dirty else ""),
        f"- Configuration `{pins.config_hash}`: "
        + ", ".join(f"{task} `{model}`" for task, model in pins.models.items()),
        "- Prompts: " + ", ".join(f"{k} {v}" for k, v in pins.prompt_versions.items()),
        f"- Plan seed: {pins.seed}; judge: "
        + ("yes" if pins.judge else "no (off by default, `--judge` turns it on)"),
        f"- Started: {pins.started_at}; spent {run.spent_usd:.3f} $ of a budget of "
        f"{run.budget_usd:.2f} $" + (" (**stopped on budget**)" if run.stopped_for_budget else ""),
        _cache_line(run),
    ]
    lines.append(_ingestion_line(pins.ingestion))
    if pins.reason:
        lines.append(f"- Reason (test read): {pins.reason}")
    totals = report.totals
    low, high = stats.wilson(totals.delivered, totals.requested)
    lines += [
        "",
        "## Results by stratum",
        "",
        f"Overall delivery: {totals.delivered}/{totals.requested} "
        f"({totals.delivery_rate:.1%}, Wilson 95% CI {low:.1%}-{high:.1%}). The per-stratum "
        "intervals ignore the correlation between questions of the same document: they are "
        "optimistic (docs/research/benchmark-strategy.md §4).",
        "",
    ]
    header = "| {} | Documents | Delivered | First-attempt rejection | Coverage |"
    separator = "|---|---|---|---|---|"
    for title, key in (
        ("Split", lambda i: known[i].split),
        ("Language", lambda i: known[i].language),
        ("Contamination", lambda i: known[i].contamination),
        ("Genre", lambda i: known[i].genre),
    ):
        lines += [header.format(title), separator, *_strata_rows(report.documents, key), ""]
    return "\n".join(lines) + "\n" + to_markdown(report)


def history_row(run: BenchRun, stem: str, reference: bool = False) -> dict[str, Any]:
    report = run.report
    averages = report.averages
    return {
        "run": stem,
        "date": report.date,
        "bench": run.pins.bench,
        "version": run.pins.version,
        "manifest": run.pins.manifest_sha256[:12],
        "core": run.pins.core_sha256[:12],
        "ingestion": run.pins.ingestion.sha256[:12] if run.pins.ingestion is not None else None,
        "tier": run.pins.tier,
        "profile": run.pins.profile,
        "subset": run.pins.subset,
        "commit": run.pins.commit[:12],
        "dirty": run.pins.dirty,
        "config_hash": run.pins.config_hash,
        "models": run.pins.models,
        "prompts": run.pins.prompt_versions,
        "judge": run.pins.judge,
        "requested": report.totals.requested,
        "delivered": report.totals.delivered,
        "delivery_rate": report.totals.delivery_rate,
        "first_pass_rejection_rate": averages.get("first_pass_rejection_rate"),
        "coverage": averages.get("coverage"),
        "citations_valid": averages.get("citations_valid"),
        "generation_cost_usd": report.generation_cost_usd,
        "judge_cost_usd": report.judge_cost_usd,
        "spent_usd": run.spent_usd,
        "cache_hits": report.cache.hits if report.cache is not None else None,
        "cache_calls": report.cache.calls if report.cache is not None else None,
        "cost_per_delivered_usd": report.totals.cost_per_delivered_usd,
        "latency_p95_s": report.latency_p95_s,
        "judge_averages": report.judge_averages,
        "errors": sum(1 for d in report.documents if d.error),
        "stopped_for_budget": run.stopped_for_budget,
        "reason": run.pins.reason,
        "reference": reference,
    }


def _percent(value: float | None) -> str:
    return "-" if value is None else f"{value:.1%}"


def render_history(rows: list[dict[str, Any]], bench_name: str) -> str:
    lines = [
        f"# Benchmark history {bench_name}",
        "",
        "One row per run, the most recent at the bottom; generated from `history.jsonl` by "
        '`quiztonic quality run` (do not edit by hand). "Ref." marks the reference runs. '
        "Compare two runs: `quiztonic quality compare`.",
        "",
        "| Date | Run | Version | Tier | Profile | Config | Commit | Delivery | "
        "First-attempt rejection | Coverage | Exact key (judge) | $/question | p95 (s) | Cache | "
        "Ref. |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        key = (row.get("judge_averages") or {}).get("key_exact")
        cost = row.get("cost_per_delivered_usd")
        hits, calls = row.get("cache_hits"), row.get("cache_calls")
        cache = f"{hits / calls:.0%}" if hits is not None and calls else "-"
        tier = row["tier"] if not row.get("subset") else f"{row['tier']} ({row['subset']})"
        lines.append(
            f"| {row['date']} | `{row['run']}` | {row['version']} | {tier} | "
            f"{row.get('profile', MIXED)} | `{row['config_hash']}` | "
            f"`{row['commit'][:8]}`{'*' if row['dirty'] else ''} | "
            f"{_percent(row['delivery_rate'])} | {_percent(row['first_pass_rejection_rate'])} | "
            f"{_percent(row['coverage'])} | {_percent(key)} | "
            + ("-" if cost is None else f"{cost:.4f}")
            + f" | {row['latency_p95_s']:.0f} | {cache} | {'yes' if row.get('reference') else ''} |"
        )
    lines += [
        "",
        "\\* uncommitted changes at the time of the run.",
        "",
        "\"Profile\": the run's request profile (`--profile`). `mixed` runs the manifest's "
        "options as they are; `easy-single`, `medium-single` and `hard-single` ask only for "
        "single-answer questions of that level (easy, medium, hard). Two runs of different "
        "profiles do not compare.",
        "",
        '"Tier": `dev (screen)` marks a screening run on a fixed subset of the tier\'s documents '
        "(`--subset`, stage 1 before a full run); `compare --subset` pairs it with full runs "
        "restricted to the same documents.",
        "",
        '"Cache": share of model calls replayed from the response cache (C-30), at '
        "their recorded cost and duration; 100% means the run copies a run already made, not a "
        'new sample. "-": cache not used.',
        "",
        '"Exact key (judge)": rate of delivered questions whose key the judge confirms, per '
        "the product definition (docs/product.md#101-definitions) since 2026-12-04 (before, strict "
        "rule: not comparable). The "
        "judge is calibrated for exact key and citation faithfulness only: "
        "`evals/results/bench-v1/JUDGE_CALIBRATION.md`.",
        "",
    ]
    return "\n".join(lines)


def append_history(bench: Benchmark, row: dict[str, Any], results_dir: Path = RESULTS_DIR) -> None:
    """Add a run to the history and rebuild HISTORY.md. A run already listed (the same run
    recorded again, or brought twice by two merged branches) is replaced, keeping its reference
    flag, so each run appears once."""
    rows = read_history(bench, results_dir)
    previous = [old for old in rows if old["run"] == row["run"]]
    if previous:
        row = {
            **row,
            "reference": row.get("reference", False) or previous[0].get("reference", False),
        }
    _write_history(bench, [*(old for old in rows if old["run"] != row["run"]), row], results_dir)


def mark_reference(bench: Benchmark, run_stem_: str, results_dir: Path = RESULTS_DIR) -> None:
    """Flag one run of the history as a reference (for its tier) and rebuild HISTORY.md."""
    rows = read_history(bench, results_dir)
    if not any(row["run"] == run_stem_ for row in rows):
        raise KeyError(f"no run {run_stem_} in the history")
    for row in rows:
        if row["run"] == run_stem_:
            row["reference"] = True
    _write_history(bench, rows, results_dir)


def _write_history(
    bench: Benchmark, rows: list[dict[str, Any]], results_dir: Path = RESULTS_DIR
) -> None:
    path = history_path(bench, results_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )
    (path.parent / "HISTORY.md").write_text(render_history(rows, bench.name), encoding="utf-8")


def unique_stem(bench: Benchmark, stem: str, results_dir: Path = RESULTS_DIR) -> str:
    """``stem``, or ``stem-2``, ``stem-3``... when a run of that name already exists."""
    out = bench_results_dir(bench, results_dir) / "runs"
    candidate, n = stem, 1
    while (out / f"{candidate}.json").exists():
        n += 1
        candidate = f"{stem}-{n}"
    return candidate


def write_run(bench: Benchmark, run: BenchRun, stem: str, results_dir: Path = RESULTS_DIR) -> Path:
    out = bench_results_dir(bench, results_dir) / "runs"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stem}.json").write_text(run.model_dump_json(indent=1), encoding="utf-8")
    markdown = out / f"{stem}.md"
    markdown.write_text(to_bench_markdown(run, bench), encoding="utf-8")
    return markdown


async def run_tier(
    bench: Benchmark,
    tier: str,
    settings: Settings,
    *,
    budget_usd: float,
    use_judge: bool,
    repeat: int = 1,
    reason: str | None = None,
    results_dir: Path = RESULTS_DIR,
    cache: ResponseCache | None = None,
    profile: str = MIXED,
    subset: str | None = None,
) -> list[Path]:
    """Run ``tier`` ``repeat`` times with the real services; returns the Markdown reports.

    With ``cache``, run ``k`` replays the recorded answers of run ``k`` (C-30) and the
    budget counts only the money actually spent. ``profile`` overrides every document's
    difficulty and type mix (``evals.bench.profiles``) and is recorded in the pins; ``subset``
    runs only that subset's documents (``evals.bench.subsets``) and is recorded too.
    """
    from evals.runner import CatalogCheckFailed, Evaluator
    from quiztonic.wiring import open_wiring

    check_test_read(bench, tier, reason, results_dir)
    planned = estimate(
        bench,
        tier,
        judge=use_judge,
        settings=settings,
        results_dir=results_dir,
        profile=profile,
        subset=subset,
    )
    if planned.total_usd * repeat > budget_usd:
        raise BudgetExceeded(
            f"estimate {planned.total_usd * repeat:.2f} $ ({planned.basis}) above the budget "
            f"{budget_usd:.2f} $"
        )
    documents = tier_documents(bench, tier, subset)
    entries = [entry_for(bench, d, profile) for d in documents]
    read = run_pin(bench, documents, settings)  # offline; a missing file fails before any spend
    commit, dirty = git_state()
    sealed = (bench.folder / "SHA256SUMS").exists()
    written: list[Path] = []
    spent_total = 0.0
    async with open_wiring(settings, cache=cache) as wiring:
        check = await wiring.catalog.current()
        if not check.ok:
            raise CatalogCheckFailed(check.errors)
        evaluate = Evaluator(
            service=wiring.service,
            judge=wiring.models.judge if use_judge else None,
            settings=settings,
            embeddings=wiring.embeddings,
            suite_dir=bench.folder,
            cache=cache,
        )
        for k in range(1, repeat + 1):
            if cache is not None:
                cache.start_run(k)
            pins = Pins(
                bench=bench.name,
                version=bench.manifest.version,
                manifest_sha256=bench.manifest_digest,
                sums_sha256=sums_digest(bench.folder) if sealed else None,
                core_sha256=core_digest(bench),
                commit=commit,
                dirty=dirty,
                tier=tier,
                documents=[d.id for d in documents],
                config_hash=config_hash(settings),
                models=settings.models.model_dump(),
                reasoning=settings.reasoning.model_dump(),
                prompt_versions=prompt_versions(),
                seed=bench.manifest.default_seed,
                judge=use_judge,
                started_at=datetime.now(UTC).isoformat(timespec="seconds"),
                reason=reason,
                ingestion=read,
                profile=profile,
                subset=subset,
            )
            reports: list[DocumentReport] = []
            stopped = False
            spent = 0.0
            for entry in entries:
                if spent_total + spent >= budget_usd:
                    stopped = True
                    logger.warning("bench_stopped_for_budget", spent=spent, tier=tier)
                    break
                started = time.monotonic()
                report = await evaluate(entry)
                reports.append(report)
                spent += document_spend(report)
                logger.info(
                    "bench_document_done",
                    document=entry.id,
                    delivered=report.delivered,
                    requested=report.requested,
                    seconds=round(time.monotonic() - started, 1),
                    spent_usd=round(spent_total + spent, 4),
                )
            spent_total += spent
            suite = build_report(
                suite=f"{bench.name}:{tier}",
                day=date.today(),
                config_hash=pins.config_hash,
                models=pins.models,
                prompt_versions=pins.prompt_versions,
                documents=reports,
                judge_skipped=not use_judge,
                reasoning=pins.reasoning,
            )
            run = BenchRun(
                pins=pins,
                budget_usd=budget_usd,
                spent_usd=spent,
                stopped_for_budget=stopped,
                report=suite,
            )
            stem = unique_stem(
                bench, run_stem(pins, date.today(), k if repeat > 1 else None), results_dir
            )
            written.append(write_run(bench, run, stem, results_dir))
            append_history(bench, history_row(run, stem), results_dir)
            if stopped:
                break
    return written


def load_run(path: Path) -> BenchRun:
    return BenchRun.model_validate_json(path.read_text(encoding="utf-8"))
