"""Judge calibration under ``quiztonic quality``: judge-calibrate (paid), judge-report (free)."""

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    DatasetOption,
    eval_settings,
    load_bench,
    offline_settings,
)
from quiztonic.cli.measure.quality import quality_app
from quiztonic.cli.tracing import LangSmithFlag, command_tracing
from quiztonic.config import ReasoningEffort
from quiztonic.observability.logging import configure_logging


@quality_app.command("judge-calibrate")
def judge_calibrate_command(
    split: Annotated[str, typer.Option(help="Reference split: dev (tuning) or test (report).")],
    dataset: DatasetOption = "bench-v1",
    budget_usd: Annotated[
        float | None, typer.Option(min=0.0, help="Spend cap (required unless --dry-run).")
    ] = None,
    clean: Annotated[int, typer.Option(min=0, help="Sound high-confidence items.")] = 20,
    wrong_key: Annotated[int, typer.Option(min=0, help="Planted wrong keys.")] = 4,
    true_distractor: Annotated[int, typer.Option(min=0, help="Planted true distractors.")] = 4,
    wrong_passage: Annotated[int, typer.Option(min=0, help="Planted shifted citations.")] = 6,
    seed: Annotated[int, typer.Option(help="Seed of the draw and of the plants.")] = 0,
    limit: Annotated[
        int | None,
        typer.Option(min=1, help="Judge only the first N items of the seeded order (paired)."),
    ] = None,
    model: Annotated[
        str | None, typer.Option(help="Judge model (default: the configured one).")
    ] = None,
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the judge.")
    ] = None,
    prompt_file: Annotated[
        Path | None, typer.Option(help="Candidate judge prompt, in the format of judge.md.")
    ] = None,
    reason: Annotated[
        str | None, typer.Option(help="Why the test split is read (required for test).")
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel judge calls.")] = 8,
    out: Annotated[
        Path | None,
        typer.Option(help="Report folder (default: evals/results/<dataset>/components)."),
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Show the sample and its estimate, call nothing.")
    ] = False,
    langsmith: LangSmithFlag = False,
) -> None:
    """Judge the verifier reference items and planted defects, score against the labels (paid)."""
    if split not in ("dev", "test"):
        raise typer.BadParameter("dev or test", param_hint="--split")
    if split == "test" and not reason and not dry_run:
        raise typer.BadParameter("say why the test split is read", param_hint="--reason")
    if not dry_run and not budget_usd:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    bench = load_bench(dataset)
    from collections import Counter

    from evals.bench.ingestion import source_of
    from evals.bench.judge_calibration import (
        COMPONENT,
        DEFAULT_CALL_USD,
        PlantedKind,
        build_pool,
        build_report,
        judge_items,
        load_reference,
        select_items,
        write_reports,
    )
    from evals.replay import read_report
    from quiztonic.config import model_family
    from quiztonic.ingestion.sources import ingest
    from quiztonic.llm.costs import CostTracker

    settings = offline_settings() if dry_run else eval_settings()
    if model is not None or reasoning is not None:
        settings = settings.model_copy(
            update={
                "models": settings.models.model_copy(
                    update={"judge": model or settings.models.judge}
                ),
                "reasoning": settings.reasoning.model_copy(update={"judge": reasoning}),
            }
        )
    judge_family = model_family(settings.models.judge)
    others = {
        model_family(m)
        for m in (settings.models.generation, settings.models.verification, settings.models.blind)
    }
    if judge_family in others:
        raise typer.BadParameter(
            f"the judge must not share a family with the generator, the verifier or the blind "
            f"solver ({judge_family})",
            param_hint="--model",
        )
    component_dir = bench.folder / "components" / COMPONENT
    items, labels = load_reference(component_dir)
    runs = {item.run for item in items}
    if len(runs) != 1:
        raise typer.BadParameter(f"the reference items come from several runs: {sorted(runs)}")
    run_path = Path("evals/results") / dataset / "runs" / f"{runs.pop()}.json"
    pool = build_pool(items, labels, read_report(run_path))
    documents = {
        doc_id: ingest(source_of(bench, bench.manifest.document(doc_id).main), settings.limits)
        for doc_id in sorted({c.document_id for c in pool if c.split == split})
    }
    plant: dict[PlantedKind, int] = {
        "wrong_key": wrong_key,
        "true_distractor": true_distractor,
        "wrong_passage": wrong_passage,
    }
    selected = select_items(
        pool,
        documents,
        split=split,
        clean=clean,
        plant=plant,
        seed=seed,
    )[:limit]
    kinds = Counter(c.kind for c in selected)
    default_judge = model is None and reasoning is None
    estimate = len(selected) * DEFAULT_CALL_USD
    composition = ", ".join(f"{k} {n}" for k, n in sorted(kinds.items()))
    typer.echo(
        f"{len(selected)} items on {split} ({composition}), judge {settings.models.judge}"
        + (f" @{settings.reasoning.judge}" if settings.reasoning.judge else "")
        + (
            f"; estimate {estimate:.2f} $ at {DEFAULT_CALL_USD} $ a call"
            if default_judge
            else "; estimate: tokens as the default judge, at this model's prices"
        )
    )
    if dry_run:
        return
    prompt = prompt_file.read_text(encoding="utf-8") if prompt_file is not None else None
    folder = out or Path("evals/results") / dataset / "components"
    configure_logging()

    async def _run() -> Path:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, calibration aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            tracker = CostTracker()
            launched, outcomes, stopped = await judge_items(
                items=selected,
                documents=documents,
                model=wiring.models.judge,
                embeddings=wiring.embeddings,
                tracker=tracker,
                budget_usd=budget_usd or 0.0,
                concurrency=concurrency,
                timeout_s=max(settings.generation.llm_timeout_s, 120.0),
                prompt=prompt,
            )
            report = build_report(
                dataset=bench.name,
                dataset_version=bench.manifest.version,
                split=split,
                reason=reason,
                model=wiring.models.judge.model_id,
                reasoning=settings.reasoning.judge,
                prompt_file=prompt_file,
                seed=seed,
                clean=clean,
                plant=plant,
                limit=limit,
                budget_usd=budget_usd or 0.0,
                tracker=tracker,
                stopped=stopped,
                items=launched,
                outcomes=outcomes,
            )
            typer.echo(
                f"{len(outcomes)} judged ({sum(o.criteria is None for o in outcomes)} without a "
                f"verdict), spent {report.spent_usd:.4f} USD"
                + (" (stopped by the budget)" if stopped else "")
            )
            return write_reports(report, folder)

    inputs = {"model": settings.models.judge, "dataset": dataset, "split": split}
    with command_tracing(langsmith, root="bench judge-calibrate", inputs=inputs):
        written = asyncio.run(_run())
    typer.echo(f"Report written: {written} (and the .json next to it)")


@quality_app.command("judge-report")
def judge_report_command(
    reports: Annotated[
        list[Path], typer.Option("--report", help="JSON of judge-calibrate (repeatable).")
    ],
) -> None:
    """Rewrite the Markdown of judge-calibrate reports from their JSON (free)."""
    import_evals()
    from evals.bench.judge_calibration import read_report, to_markdown

    for path in reports:
        markdown = path.with_suffix(".md")
        markdown.write_text(to_markdown(read_report(path)), encoding="utf-8")
        typer.echo(f"Rewritten: {markdown}")
