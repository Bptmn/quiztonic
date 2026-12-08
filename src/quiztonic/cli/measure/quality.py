"""``quiztonic quality``: the quality bench, the frozen ``evals/datasets/bench-v1`` (C-25,
C-37). Free: verify, fetch, estimate, compare, reference. Paid: run (always with
``--budget-usd``). Building a new version only: build-variants, record, seal, pack. The other
commands of ``quality`` live in annotate, belebele, judge and baseline.

``quiztonic bench`` is its former name, kept as a hidden, deprecated alias for one version.
"""

import asyncio
import os
from pathlib import Path
from typing import Annotated

import httpx
import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    DatasetOption,
    ProfileName,
    ProfileOption,
    SubsetName,
    SubsetOption,
    TierOption,
    eval_settings,
    load_bench,
    offline_settings,
)
from quiztonic.cli.measure.costs import CacheFlag, cache_summary, response_cache
from quiztonic.cli.tracing import LangSmithFlag, command_tracing
from quiztonic.observability.logging import configure_logging

DEFAULT_LANGSMITH_ENDPOINT = "https://api.smith.langchain.com"  # the SDK's default (US region)
quality_app = typer.Typer(
    help="Quality bench (frozen bench-v1): generate quizzes and measure them.",
    no_args_is_help=True,
)


@quality_app.command("verify")
def verify_command(
    dataset: DatasetOption = "bench-v1",
    require_downloads: Annotated[
        bool, typer.Option(help="Fail when a downloaded file is missing.")
    ] = False,
) -> None:
    """Check the folder against SHA256SUMS and the manifest (free, offline)."""
    bench = load_bench(dataset)
    from evals.bench.integrity import core_digest, verify

    problems = verify(bench, require_downloads=require_downloads)
    for problem in problems:
        mark = "FAIL" if problem.blocking else "warn"
        typer.echo(f"{mark} {problem.path}: {problem.message}")
    manifest = bench.manifest
    typer.echo(
        f"{bench.name} {manifest.version}: {len(manifest.documents)} documents, core "
        f"{core_digest(bench)[:16]}, manifest {bench.manifest_digest[:16]}"
    )
    if any(p.blocking for p in problems):
        raise typer.Exit(code=1)


@quality_app.command("fetch")
def fetch_command(
    dataset: DatasetOption = "bench-v1",
    release: Annotated[
        str | None, typer.Option(help="GitHub release tag whose archive holds the downloads.")
    ] = None,
) -> None:
    """Download the files that are not committed and check their SHA-256 (free)."""
    bench = load_bench(dataset)
    from evals.bench.fetch import fetch

    outcomes = fetch(bench, release=release)
    for outcome in outcomes:
        typer.echo(f"{outcome.status:10} {outcome.path} {outcome.detail}".rstrip())
    if any(o.status == "failed" for o in outcomes):
        raise typer.Exit(code=1)


@quality_app.command("estimate")
def estimate_command(
    tier: TierOption,
    dataset: DatasetOption = "bench-v1",
    judge: Annotated[bool, typer.Option(help="Include the LLM judge.")] = False,
    repeat: Annotated[int, typer.Option(min=1)] = 1,
    profile: ProfileOption = ProfileName.mixed,
    subset: SubsetOption = None,
) -> None:
    """Expected cost of a run (free)."""
    bench = load_bench(dataset)
    from evals.bench.run import estimate

    chosen = subset.value if subset is not None else None
    try:
        planned = estimate(
            bench,
            tier,
            judge=judge,
            settings=offline_settings(),
            profile=profile.value,
            subset=chosen,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--subset") from None
    label = tier if chosen is None else f"{tier}, subset {chosen}"
    typer.echo(
        f"{label} ({profile.value}): {planned.questions} questions x {repeat} run(s): generation "
        f"{planned.generation_usd * repeat:.2f} $, judge {planned.judge_usd * repeat:.2f} $, "
        f"total {planned.total_usd * repeat:.2f} $ ({planned.basis})"
    )


@quality_app.command("run")
def run_command(
    tier: TierOption,
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap for the whole command.")],
    dataset: DatasetOption = "bench-v1",
    judge: Annotated[bool, typer.Option(help="Run the LLM judge (~0.024 $ a question).")] = False,
    repeat: Annotated[int, typer.Option(min=1, help="Independent runs (noise, pairing).")] = 1,
    reason: Annotated[
        str | None, typer.Option(help="Milestone that justifies reading the test split.")
    ] = None,
    langsmith: LangSmithFlag = False,
    use_cache: CacheFlag = True,
    profile: ProfileOption = ProfileName.mixed,
    subset: SubsetOption = None,
) -> None:
    """Run a tier against the real models and record it (paid: estimate first)."""
    bench = load_bench(dataset)
    from evals.bench.run import BudgetExceeded, SplitReadRefused, run_tier, tier_documents
    from evals.runner import CatalogCheckFailed

    chosen = subset.value if subset is not None else None
    try:
        tier_documents(bench, tier, chosen)  # a subset of another tier fails before any spend
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--subset") from None
    configure_logging()
    cache = response_cache(use_cache)
    try:
        with command_tracing(langsmith):  # one trace per document when on
            written = asyncio.run(
                run_tier(
                    bench,
                    tier,
                    eval_settings(),
                    budget_usd=budget_usd,
                    use_judge=judge,
                    repeat=repeat,
                    reason=reason,
                    cache=cache,
                    profile=profile.value,
                    subset=chosen,
                )
            )
    except (BudgetExceeded, SplitReadRefused) as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(code=2) from None
    except CatalogCheckFailed as exc:
        typer.echo("Catalog check failed, run aborted:", err=True)
        for error in exc.errors:
            typer.echo(f"  - {error}", err=True)
        raise typer.Exit(code=1) from None
    for path in written:
        typer.echo(f"Run written: {path} (and the .json next to it)")
    typer.echo(cache_summary(cache))


@quality_app.command("compare")
def compare_command(
    baseline: Annotated[list[Path], typer.Option(help="Run JSON of the baseline (repeatable).")],
    candidate: Annotated[list[Path], typer.Option(help="Run JSON of the candidate (repeatable).")],
    dataset: DatasetOption = "bench-v1",
    out: Annotated[Path | None, typer.Option(help="Write the Markdown report here.")] = None,
    subset: Annotated[
        SubsetName | None,
        typer.Option(
            "--subset",
            help="Restrict every run to this subset's documents first: a stored full dev run "
            "then serves as the baseline of a screening run.",
            show_default=False,
        ),
    ] = None,
) -> None:
    """Paired comparison by document with intervals and the manifest's gates (free)."""
    bench = load_bench(dataset)
    from evals.bench.compare import IncomparableRuns, compare, to_markdown
    from evals.bench.run import load_run

    try:
        result = compare(
            bench.manifest,
            [load_run(p) for p in baseline],
            [load_run(p) for p in candidate],
            subset=subset.value if subset is not None else None,
        )
    except IncomparableRuns as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(code=2) from None
    if result.unpinned_ingestion:
        typer.echo(
            f"Warning: {result.unpinned_ingestion} run(s) predate the ingestion pin, so nothing "
            "checks that both sides read the same text: make sure no ingestion change "
            f"separates them (git log -- evals/results/{bench.name}/ingestion.json).",
            err=True,
        )
    markdown = to_markdown(result, [p.stem for p in baseline], [p.stem for p in candidate])
    if out is not None:
        out.write_text(markdown, encoding="utf-8")
        typer.echo(f"Comparison written: {out}")
    else:
        typer.echo(markdown)
    if result.blocking_failures:
        raise typer.Exit(code=1)


@quality_app.command("publish")
def publish_command(
    runs: Annotated[list[Path], typer.Argument(help="Run JSON files, one experiment each.")],
    yes: Annotated[
        bool, typer.Option("--yes", help="Send them; without it, only show what would be sent.")
    ] = False,
) -> None:
    """Mirror recorded runs into LangSmith experiments, without generating anything (free).

    Each document becomes one row, and each row one long-lived LangSmith trace. A run whose
    experiment name already exists in LangSmith is refused.
    """
    import_evals()
    from evals.bench.publish import UPLOAD_PATH, dataset_name, experiment_body, experiment_url
    from evals.bench.run import load_run

    bodies = [(path, experiment_body(load_run(path), path)) for path in runs]
    for _, body in bodies:
        typer.echo(
            f"{body['experiment_name']}: {len(body['results'])} rows (= long-lived traces) into "
            f"dataset {body['dataset_name']}"
        )
    total = sum(len(body["results"]) for _, body in bodies)
    if not yes:
        typer.echo(f"Dry run: {total} traces would be sent. Add --yes to send them.")
        return
    api_key = os.environ.get("LANGSMITH_API_KEY")
    if not api_key:
        raise typer.BadParameter(
            "needs LANGSMITH_API_KEY in the environment (uv run --env-file .env, or make "
            "quality-publish, loads it from .env)",
            param_hint="--yes",
        )
    api_url = os.environ.get("LANGSMITH_ENDPOINT") or DEFAULT_LANGSMITH_ENDPOINT
    headers = {"x-api-key": api_key}
    with httpx.Client(base_url=api_url, headers=headers, timeout=60.0) as client:
        for path, body in bodies:
            name = body["experiment_name"]
            existing = client.get("/api/v1/sessions", params={"name": name})
            existing.raise_for_status()
            if existing.json():
                typer.echo(f"Refused: experiment {name} already exists in LangSmith", err=True)
                raise typer.Exit(code=2)
            response = client.post(UPLOAD_PATH, json=body)
            if response.is_error:
                typer.echo(
                    f"LangSmith refused {path.name} (HTTP {response.status_code}): "
                    f"{response.text[:300]}",
                    err=True,
                )
                raise typer.Exit(code=1)
            typer.echo(f"{name}: {experiment_url(api_url, response.json())}")
    typer.echo(f"Sent {total} traces to dataset {dataset_name(load_run(runs[0]))}.")


@quality_app.command("reference")
def reference_command(
    run: Annotated[str, typer.Argument(help="Run name (file stem) to mark as a reference.")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Mark a recorded run as a reference in the history (free)."""
    bench = load_bench(dataset)
    from evals.bench.run import mark_reference

    mark_reference(bench, run)
    typer.echo(f"{run} marked as a reference")


@quality_app.command("build-variants")
def build_variants_command(dataset: DatasetOption) -> None:
    """New version only: generate the format variants and record their hashes."""
    bench = load_bench(dataset)
    from evals.bench.integrity import record
    from evals.bench.variants import build_all

    written = build_all(bench)
    updated = record(type(bench)(bench.folder))
    typer.echo(f"{len(written)} files generated, {len(updated)} hashes recorded")


@quality_app.command("record")
def record_command(dataset: DatasetOption) -> None:
    """New version only: write the SHA-256 and size of every present file in the manifest."""
    bench = load_bench(dataset)
    from evals.bench.integrity import record

    typer.echo(f"{len(record(bench))} hashes recorded")


@quality_app.command("seal")
def seal_command(dataset: DatasetOption) -> None:
    """New version only: write SHA256SUMS and print the digests to pin in the freeze test."""
    bench = load_bench(dataset)
    from evals.bench.integrity import core_digest, seal

    digest = seal(bench)
    typer.echo(f"SHA256SUMS {digest}")
    typer.echo(f"core       {core_digest(bench)}")
    typer.echo("Pin both in tests/unit/test_bench_freeze.py and add the CHANGELOG entry.")


@quality_app.command("pack")
def pack_command(
    out: Annotated[Path, typer.Option(help="Directory of the release archive.")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Archive the downloaded files for a GitHub release asset (free)."""
    bench = load_bench(dataset)
    from evals.bench.fetch import pack

    typer.echo(f"Archive written: {pack(bench, out)}")
