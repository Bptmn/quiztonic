"""``quiztonic bench``: the frozen benchmark (evals/bench, DESIGN C-25).

Free commands: verify, fetch, check, estimate, compare, reference, annotate-items,
annotate-page, agreement. Paid: run. Building a new version only: build-variants, record,
seal, pack. The ``evals`` package lives at the repository root, outside the installed package,
so every command imports it from the current directory.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated

import typer

bench_app = typer.Typer(
    help="Frozen benchmark: verify, run, compare, annotate.", no_args_is_help=True
)

DatasetOption = Annotated[
    str, typer.Option("--dataset", help="Benchmark folder in evals/datasets.")
]
TierOption = Annotated[
    str, typer.Option(help="Tier: smoke, dev, test or full (dev + test).", show_default=False)
]


def _evals() -> None:
    sys.path.insert(0, str(Path.cwd()))


def _bench(name: str):  # type: ignore[no-untyped-def]  # evals is imported at run time
    _evals()
    from evals.bench.manifest import Benchmark

    bench = Benchmark.load(name)
    if not bench.manifest_path.exists():
        raise typer.BadParameter(f"no benchmark {name!r}", param_hint="--dataset")
    return bench


@bench_app.command("verify")
def verify_command(
    dataset: DatasetOption = "bench-v1",
    require_downloads: Annotated[
        bool, typer.Option(help="Fail when a downloaded file is missing.")
    ] = False,
) -> None:
    """Check the folder against SHA256SUMS and the manifest (free, offline)."""
    bench = _bench(dataset)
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


@bench_app.command("fetch")
def fetch_command(
    dataset: DatasetOption = "bench-v1",
    release: Annotated[
        str | None, typer.Option(help="GitHub release tag whose archive holds the downloads.")
    ] = None,
) -> None:
    """Download the files that are not committed and check their SHA-256 (free)."""
    bench = _bench(dataset)
    from evals.bench.fetch import fetch

    outcomes = fetch(bench, release=release)
    for outcome in outcomes:
        typer.echo(f"{outcome.status:10} {outcome.path} {outcome.detail}".rstrip())
    if any(o.status == "failed" for o in outcomes):
        raise typer.Exit(code=1)


@bench_app.command("check")
def check_command(
    dataset: DatasetOption = "bench-v1",
    update: Annotated[bool, typer.Option(help="Record the current fingerprints.")] = False,
) -> None:
    """Compare today's ingestion of every runnable file with the recorded one (free)."""
    bench = _bench(dataset)
    from evals.bench import ingestion
    from quiztonic.cli import _offline_settings

    now = ingestion.current(bench, _offline_settings())
    path = ingestion.recorded_path(bench)
    if update or not path.exists():
        ingestion.write(path, now)
        typer.echo(f"Fingerprints of {len(now)} files written: {path}")
        return
    differences = ingestion.compare(json.loads(path.read_text(encoding="utf-8")), now)
    for file, change in differences:
        typer.echo(f"diff {file}: {change}")
    typer.echo(f"{len(now)} files, {len(differences)} difference(s) with {path}")
    if differences:
        typer.echo("The ingestion changed: runs on either side do not read the same text.")
        raise typer.Exit(code=1)


@bench_app.command("estimate")
def estimate_command(
    tier: TierOption,
    dataset: DatasetOption = "bench-v1",
    judge: Annotated[bool, typer.Option(help="Include the LLM judge.")] = False,
    repeat: Annotated[int, typer.Option(min=1)] = 1,
) -> None:
    """Expected cost of a run (free)."""
    bench = _bench(dataset)
    from evals.bench.run import estimate
    from quiztonic.cli import _offline_settings

    planned = estimate(bench, tier, judge=judge, settings=_offline_settings())
    typer.echo(
        f"{tier}: {planned.questions} questions x {repeat} run(s): generation "
        f"{planned.generation_usd * repeat:.2f} $, judge {planned.judge_usd * repeat:.2f} $, "
        f"total {planned.total_usd * repeat:.2f} $ ({planned.basis})"
    )


@bench_app.command("run")
def run_command(
    tier: TierOption,
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap for the whole command.")],
    dataset: DatasetOption = "bench-v1",
    judge: Annotated[bool, typer.Option(help="Run the LLM judge (not calibrated yet).")] = False,
    repeat: Annotated[int, typer.Option(min=1, help="Independent runs (noise, pairing).")] = 1,
    reason: Annotated[
        str | None, typer.Option(help="Milestone that justifies reading the test split.")
    ] = None,
    no_langsmith: Annotated[
        bool, typer.Option("--no-langsmith", help="Do not send a LangSmith experiment.")
    ] = False,
) -> None:
    """Run a tier against the real models and record it (paid: estimate first)."""
    bench = _bench(dataset)
    from evals.bench.run import BudgetExceeded, SplitReadRefused, run_tier
    from evals.runner import CatalogCheckFailed
    from quiztonic.cli import _eval_settings
    from quiztonic.observability.logging import configure_logging

    configure_logging()
    try:
        written = asyncio.run(
            run_tier(
                bench,
                tier,
                _eval_settings(),
                budget_usd=budget_usd,
                use_judge=judge,
                use_langsmith=not no_langsmith,
                repeat=repeat,
                reason=reason,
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


@bench_app.command("compare")
def compare_command(
    baseline: Annotated[list[Path], typer.Option(help="Run JSON of the baseline (repeatable).")],
    candidate: Annotated[list[Path], typer.Option(help="Run JSON of the candidate (repeatable).")],
    dataset: DatasetOption = "bench-v1",
    out: Annotated[Path | None, typer.Option(help="Write the Markdown report here.")] = None,
) -> None:
    """Paired comparison by document with intervals and the manifest's gates (free)."""
    bench = _bench(dataset)
    from evals.bench.compare import IncomparableRuns, compare, to_markdown
    from evals.bench.run import load_run

    try:
        result = compare(
            bench.manifest, [load_run(p) for p in baseline], [load_run(p) for p in candidate]
        )
    except IncomparableRuns as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(code=2) from None
    markdown = to_markdown(result, [p.stem for p in baseline], [p.stem for p in candidate])
    if out is not None:
        out.write_text(markdown, encoding="utf-8")
        typer.echo(f"Comparison written: {out}")
    else:
        typer.echo(markdown)
    if result.blocking_failures:
        raise typer.Exit(code=1)


@bench_app.command("reference")
def reference_command(
    run: Annotated[str, typer.Argument(help="Run name (file stem) to mark as a reference.")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Mark a recorded run as a reference in the history (free)."""
    bench = _bench(dataset)
    from evals.bench.run import mark_reference

    mark_reference(bench, run)
    typer.echo(f"{run} marked as a reference")


@bench_app.command("annotate-items")
def annotate_items_command(
    runs: Annotated[list[Path], typer.Option("--run", help="Run JSON to draw from (repeatable).")],
    out: Annotated[Path, typer.Option(help="JSONL file of the drawn items.")],
    dataset: DatasetOption = "bench-v1",
    subset: Annotated[
        str, typer.Option(help="Subset of components/verifier/selection.yaml (human, llm).")
    ] = "human",
    count: Annotated[
        int | None, typer.Option(min=2, help="Override the subset's count (tests only).")
    ] = None,
) -> None:
    """Draw candidate questions for annotation from the documents of one subset (free)."""
    bench = _bench(dataset)
    from evals.bench.annotate import SELECTION_FILE, items_to_jsonl, load_selection, select_items
    from evals.bench.run import load_run

    component = bench.manifest.components["verifier"]
    selection = bench.folder / str(component.path) / SELECTION_FILE
    splits = {d.id: d.split for d in bench.manifest.documents}
    seed, subsets = load_selection(selection, splits)
    if subset not in subsets:
        raise typer.BadParameter(f"unknown subset {subset!r}: {', '.join(subsets)}")
    chosen = subsets[subset]
    items = select_items(
        {p.stem: load_run(p) for p in runs},
        splits,
        count=count or chosen.count,
        seed=seed,
        documents=chosen.documents,
        prefix=chosen.prefix,
    )
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    rejected = sum(not i.accepted for i in items)
    typer.echo(
        f"{len(items)} items for {', '.join(chosen.annotators)} "
        f"({rejected} rejected by the verifier) written: {out}"
    )


@bench_app.command("annotate-page")
def annotate_page_command(
    items: Annotated[Path, typer.Option(help="JSONL items from annotate-items.")],
    out: Annotated[Path, typer.Option(help="HTML page to open locally (never commit it).")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Write the blind annotation page with the documents' text (free, local)."""
    bench = _bench(dataset)
    from evals.bench.annotate import build_page, items_from_jsonl
    from evals.bench.ingestion import source_of
    from quiztonic.cli import _offline_settings
    from quiztonic.ingestion.sources import ingest

    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    settings = _offline_settings()
    texts = {}
    for doc_id in sorted({i.document for i in drawn}):
        document = bench.manifest.document(doc_id)
        texts[doc_id] = ingest(source_of(bench, document.main), settings.limits).text
    out.write_text(build_page(bench.name, drawn, texts), encoding="utf-8")
    typer.echo(f"Annotation page written: {out}")


@bench_app.command("agreement")
def agreement_command(
    items: Annotated[Path, typer.Option(help="JSONL items from annotate-items.")],
    labels: Annotated[
        list[Path], typer.Option(help="One or two label files exported by the page.")
    ],
) -> None:
    """Verifier scores against the labels; agreement when two label files are given (free)."""
    _evals()
    from evals.bench.annotate import agreement, items_from_jsonl, verifier_scores

    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    files = [json.loads(p.read_text(encoding="utf-8")) for p in labels]
    scores = verifier_scores(drawn, files[0])
    typer.echo(
        f"Verifier on {scores.items} labelled items ({scores.defects} defects): TPR "
        f"{scores.tpr:.0%} (IC {scores.tpr_interval[0]:.0%}-{scores.tpr_interval[1]:.0%}), TNR "
        f"{scores.tnr:.0%} (IC {scores.tnr_interval[0]:.0%}-{scores.tnr_interval[1]:.0%})"
    )
    if len(files) == 2:
        a = agreement(drawn, files[0], files[1])
        typer.echo(
            f"Agreement on {a.options} option labels: {a.percent:.0%}, kappa {a.kappa:.2f}, "
            f"AC1 {a.ac1:.2f}; on {a.items} defect verdicts: {a.defect_percent:.0%}, "
            f"kappa {a.defect_kappa:.2f}"
        )


@bench_app.command("build-variants")
def build_variants_command(dataset: DatasetOption) -> None:
    """New version only: generate the format variants and record their hashes."""
    bench = _bench(dataset)
    from evals.bench.integrity import record
    from evals.bench.variants import build_all

    written = build_all(bench)
    updated = record(type(bench)(bench.folder))
    typer.echo(f"{len(written)} files generated, {len(updated)} hashes recorded")


@bench_app.command("record")
def record_command(dataset: DatasetOption) -> None:
    """New version only: write the SHA-256 and size of every present file in the manifest."""
    bench = _bench(dataset)
    from evals.bench.integrity import record

    typer.echo(f"{len(record(bench))} hashes recorded")


@bench_app.command("seal")
def seal_command(dataset: DatasetOption) -> None:
    """New version only: write SHA256SUMS and print the digests to pin in the freeze test."""
    bench = _bench(dataset)
    from evals.bench.integrity import core_digest, seal

    digest = seal(bench)
    typer.echo(f"SHA256SUMS {digest}")
    typer.echo(f"core       {core_digest(bench)}")
    typer.echo("Pin both in tests/unit/test_bench_freeze.py and add the CHANGELOG entry.")


@bench_app.command("pack")
def pack_command(
    out: Annotated[Path, typer.Option(help="Directory of the release archive.")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Archive the downloaded files for a GitHub release asset (free)."""
    bench = _bench(dataset)
    from evals.bench.fetch import pack

    typer.echo(f"Archive written: {pack(bench, out)}")
