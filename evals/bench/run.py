"""Quality bench, paid tier: generate on a tier, record the run with its pins, keep the history.

A run evaluates the documents of a tier (``smoke``, ``dev``, ``test`` or ``full``) with the
real models, through the per-document evaluator of ``evals.runner``, and writes
``evals/results/<bench>/runs/<date>_<tier>[-<profile>]_<config>[_nojudge][_rK].{json,md}``. The
JSON holds the suite report and the pins that make the run comparable: benchmark version,
manifest SHA-256, core digest, request profile, the text the ingestion extracted from each
document, git commit, models, reasoning, prompt versions, seed. One line per run goes to
``history.jsonl``; ``HISTORY.md`` is rebuilt from it.

A request profile (``evals.bench.profiles``) overrides the difficulty and type mix of every
document for the whole run; the default, ``mixed``, runs the manifest's options as they are.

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
    # Absent from the runs recorded before DESIGN 0.25 (C-34): compare warns instead of checking.
    ingestion: IngestionPin | None = None
    # Request profile (evals.bench.profiles); runs recorded before profiles ran the manifest.
    profile: str = MIXED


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


def estimate(
    bench: Benchmark,
    tier: str,
    *,
    judge: bool,
    settings: Settings,
    results_dir: Path = RESULTS_DIR,
    profile: str = MIXED,
) -> Estimate:
    """Expected spend of one run, from the latest run of the same configuration when any.

    A profile keeps each document's count, so it changes the price per question only: the
    latest run of the same configuration and profile sets it; without one, the latest run of
    the same configuration under another profile does, and the basis says so.
    """
    get_profile(profile)  # an unknown name fails before anything is priced
    documents = bench.manifest.documents_for(tier)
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
    tier = pins.tier if pins.profile == MIXED else f"{pins.tier}-{pins.profile}"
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
            f"IC {low:.0%}-{high:.0%}) | "
            + (f"{rejected / attempted:.0%}" if attempted else "-")
            + " | "
            + (f"{coverage:.0%}" if coverage is not None else "-")
            + " |"
        )
    return rows


def _cache_line(run: BenchRun) -> str:
    cache = run.report.cache
    if cache is None:
        return "- Cache des réponses : non utilisé (`--no-cache`), chaque appel a été payé"
    share = f" ({cache.hit_rate:.0%})" if cache.hit_rate is not None else ""
    copy = (
        " : **copie d'un run déjà enregistré, pas un nouvel échantillon**"
        if cache.calls and cache.hits == cache.calls
        else ""
    )
    return (
        f"- Cache des réponses : {cache.hits}/{cache.calls} appels de modèle rejoués{share}, "
        f"coût produit {run.report.total_cost_usd:.3f} $ pour {run.spent_usd:.3f} $ dépensés" + copy
    )


def _ingestion_line(pin: IngestionPin | None) -> str:
    if pin is None:
        return "- Ingestion : texte lu non épinglé (run antérieur à cet épinglage)"
    errors = sorted(doc for doc, value in pin.texts.items() if value.startswith("error:"))
    refused = f" ; refusés par l'ingestion : {', '.join(errors)}" if errors else ""
    return (
        f"- Ingestion : texte lu `{pin.sha256[:16]}` ({len(pin.texts)} documents{refused}) ; "
        "`compare` refuse deux runs dont le texte lu diffère"
    )


def to_bench_markdown(run: BenchRun, bench: Benchmark) -> str:
    """French Markdown: the pins, results by stratum with intervals, then the suite report."""
    pins, report = run.pins, run.report
    manifest = bench.manifest
    known = {d.id: d for d in manifest.documents}
    lines = [
        f"# Benchmark {pins.bench} {pins.version} : niveau {pins.tier}"
        + ("" if pins.profile == MIXED else f", profil {pins.profile}"),
        "",
        "## Épinglage",
        "",
        f"- Profil de requête : {describe(pins.profile)} ; `compare` et les rejeux refusent de "
        "mêler deux profils",
        f"- Manifeste : `{pins.manifest_sha256[:16]}`, cœur `{pins.core_sha256[:16]}`, "
        f"SHA256SUMS `{(pins.sums_sha256 or 'non scellé')[:16]}`",
        f"- Commit : `{pins.commit[:12]}`"
        + (" (modifications non commitées)" if pins.dirty else ""),
        f"- Configuration `{pins.config_hash}` : "
        + ", ".join(f"{task} `{model}`" for task, model in pins.models.items()),
        "- Prompts : " + ", ".join(f"{k} {v}" for k, v in pins.prompt_versions.items()),
        f"- Graine des plans : {pins.seed} ; juge : "
        + ("oui" if pins.judge else "non (désactivé par défaut, `--judge` pour l'activer)"),
        f"- Début : {pins.started_at} ; dépense {run.spent_usd:.3f} $ pour un budget de "
        f"{run.budget_usd:.2f} $" + (" (**arrêt sur budget**)" if run.stopped_for_budget else ""),
        _cache_line(run),
    ]
    lines.append(_ingestion_line(pins.ingestion))
    if pins.reason:
        lines.append(f"- Raison (lecture du test) : {pins.reason}")
    totals = report.totals
    low, high = stats.wilson(totals.delivered, totals.requested)
    lines += [
        "",
        "## Résultats par strate",
        "",
        f"Livraison globale : {totals.delivered}/{totals.requested} "
        f"({totals.delivery_rate:.1%}, IC 95 % de Wilson {low:.1%}-{high:.1%}). Les intervalles "
        "par strate ignorent la corrélation entre questions d'un même document : ils sont "
        "optimistes (docs/research/BENCHMARK_STRATEGY.md §4).",
        "",
    ]
    header = "| {} | Documents | Livrées | Rejet au 1er essai | Couverture |"
    separator = "|---|---|---|---|---|"
    for title, key in (
        ("Split", lambda i: known[i].split),
        ("Langue", lambda i: known[i].language),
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
        f"# Historique du benchmark {bench_name}",
        "",
        "Une ligne par run, la plus récente en bas ; généré depuis `history.jsonl` par "
        "`quiztonic quality run` (ne pas éditer à la main). « Réf. » marque les runs de "
        "référence. Comparer deux runs : `quiztonic quality compare`.",
        "",
        "| Date | Run | Version | Niveau | Profil | Config | Commit | Livraison | "
        "Rejet 1er essai | Couverture | Clé exacte (juge) | $/question | p95 (s) | Cache | Réf. |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        key = (row.get("judge_averages") or {}).get("key_exact")
        cost = row.get("cost_per_delivered_usd")
        hits, calls = row.get("cache_hits"), row.get("cache_calls")
        cache = f"{hits / calls:.0%}" if hits is not None and calls else "-"
        lines.append(
            f"| {row['date']} | `{row['run']}` | {row['version']} | {row['tier']} | "
            f"{row.get('profile', MIXED)} | `{row['config_hash']}` | "
            f"`{row['commit'][:8]}`{'*' if row['dirty'] else ''} | "
            f"{_percent(row['delivery_rate'])} | {_percent(row['first_pass_rejection_rate'])} | "
            f"{_percent(row['coverage'])} | {_percent(key)} | "
            + ("-" if cost is None else f"{cost:.4f}")
            + f" | {row['latency_p95_s']:.0f} | {cache} | {'oui' if row.get('reference') else ''} |"
        )
    lines += [
        "",
        "\\* modifications non commitées au moment du run.",
        "",
        "« Profil » : profil de requête du run (`--profile`). `mixed` lance les options du "
        "manifeste telles quelles ; `easy-single`, `medium-single` et `hard-single` ne demandent "
        "que des questions de ce niveau (facile, moyen, difficile), à réponse unique. Deux runs "
        "de profils différents ne se comparent pas.",
        "",
        "« Cache » : part des appels de modèle rejoués depuis le cache des réponses (DESIGN "
        "C-30), au coût et à la durée enregistrés ; 100 % veut dire que le run copie un run déjà "
        "fait, ce n'est pas un nouvel échantillon. « - » : cache non utilisé.",
        "",
        "« Clé exacte (juge) » : taux de questions livrées dont le juge confirme la clé, selon la "
        "définition du PRD §10.1 depuis le 2026-12-04 (avant, règle stricte : non comparable). "
        "Le juge est calibré pour la clé exacte et la fidélité des citations seulement : "
        "`evals/results/bench-v1/JUDGE_CALIBRATION.md`.",
        "",
    ]
    return "\n".join(lines)


def append_history(bench: Benchmark, row: dict[str, Any], results_dir: Path = RESULTS_DIR) -> None:
    path = history_path(bench, results_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    rows = read_history(bench, results_dir)
    (path.parent / "HISTORY.md").write_text(render_history(rows, bench.name), encoding="utf-8")


def mark_reference(bench: Benchmark, run_stem_: str, results_dir: Path = RESULTS_DIR) -> None:
    """Flag one run of the history as a reference (for its tier) and rebuild HISTORY.md."""
    rows = read_history(bench, results_dir)
    if not any(row["run"] == run_stem_ for row in rows):
        raise KeyError(f"no run {run_stem_} in the history")
    for row in rows:
        if row["run"] == run_stem_:
            row["reference"] = True
    path = history_path(bench, results_dir)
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
) -> list[Path]:
    """Run ``tier`` ``repeat`` times with the real services; returns the Markdown reports.

    With ``cache``, run ``k`` replays the recorded answers of run ``k`` (DESIGN C-30) and the
    budget counts only the money actually spent. ``profile`` overrides every document's
    difficulty and type mix (``evals.bench.profiles``) and is recorded in the pins.
    """
    from evals.runner import CatalogCheckFailed, _Evaluator
    from quiztonic.wiring import open_wiring

    check_test_read(bench, tier, reason, results_dir)
    planned = estimate(
        bench, tier, judge=use_judge, settings=settings, results_dir=results_dir, profile=profile
    )
    if planned.total_usd * repeat > budget_usd:
        raise BudgetExceeded(
            f"estimate {planned.total_usd * repeat:.2f} $ ({planned.basis}) above the budget "
            f"{budget_usd:.2f} $"
        )
    documents = bench.manifest.documents_for(tier)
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
        evaluate = _Evaluator(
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
