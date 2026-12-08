"""Plain-LLM baseline (one model reads the whole document): baseline and baseline-judge (paid,
``--dry-run`` free), baseline-compare (free), under ``quiztonic quality``.
"""

import asyncio
import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    DatasetOption,
    TierOption,
    eval_settings,
    load_bench,
    offline_settings,
)
from quiztonic.cli.measure.costs import CacheFlag, cache_summary, response_cache
from quiztonic.cli.measure.quality import quality_app
from quiztonic.observability.logging import configure_logging

BaselineModels = Annotated[
    list[str] | None,
    typer.Option(
        "--model",
        help="Model of an arm, provider/model or provider/model@effort (repeatable; default: "
        "the three arms of C-35).",
    ),
]


@quality_app.command("baseline")
def baseline_command(
    budget_usd: Annotated[
        float, typer.Option(min=0.0, help="Spend cap for the generation of every arm.")
    ] = 0.0,
    tier: TierOption = "dev",
    dataset: DatasetOption = "bench-v1",
    models: BaselineModels = None,
    dry_run: Annotated[
        bool, typer.Option(help="Print the selection and the estimate, spend nothing.")
    ] = False,
    judge_sample: Annotated[
        int, typer.Option(min=0, help="Questions per arm for baseline-judge, in the estimate.")
    ] = 40,
    concurrency: Annotated[int, typer.Option(min=1, help="Documents in parallel.")] = 4,
    timeout_s: Annotated[float, typer.Option(min=1.0, help="Timeout of one call.")] = 600.0,
    use_cache: CacheFlag = True,
) -> None:
    """Plain-LLM baseline: one call per whole document, no verification (paid; --dry-run free)."""
    if tier not in ("smoke", "dev"):
        raise typer.BadParameter(
            "the baseline runs on smoke or dev only: the test split is for milestones",
            param_hint="--tier",
        )
    bench = load_bench(dataset)
    from evals.bench import baseline as bl

    settings = offline_settings() if dry_run else eval_settings()
    arms = [bl.Arm.parse(m) for m in (models or list(bl.DEFAULT_MODELS))]
    prepared = bl.prepare(bench, tier, settings)  # offline: a missing file fails before any spend
    rows = asyncio.run(bl.fetch_catalog())
    found = {arm.label: bl.catalog_row(rows, arm.model) for arm in arms}
    estimates = [bl.estimate_arm(a, prepared, found[a.label], judge_sample) for a in arms]
    typer.echo(
        bl.estimate_markdown(estimates, tier=tier, judge_sample=judge_sample, quiztonic_judge=True)
    )
    problems = [p for a in arms if (p := bl.catalog_problem(found[a.label], a))]
    if problems:
        for problem in problems:
            typer.echo(f"Refused: {problem}", err=True)
        raise typer.Exit(code=2)
    if dry_run:
        return
    planned = sum(e.generation_usd for e in estimates)
    if budget_usd <= 0 or planned > budget_usd:
        typer.echo(
            f"Refused: generation estimate {planned:.3f} $ above the budget {budget_usd:.2f} $ "
            "(--budget-usd)",
            err=True,
        )
        raise typer.Exit(code=2)
    configure_logging()
    cache = response_cache(use_cache)
    ingestion = bl.read_pin(bench, prepared, settings)

    async def _run() -> list[Path]:
        written: list[Path] = []
        spent = 0.0
        for arm in arms:
            if cache is not None:
                cache.start_run(1)
            row = found[arm.label]
            context = row.get("context_length") if row is not None else None
            run = await bl.run_baseline(
                bench=bench,
                tier=tier,
                prepared=prepared,
                ingestion=ingestion,
                arm=arm,
                model=bl.build_model(settings, arm, cache),
                context_length=int(context) if isinstance(context, int | float) else None,
                temperature=0.7,
                budget_usd=budget_usd - spent,
                concurrency=concurrency,
                timeout_s=timeout_s,
            )
            spent += run.spent_usd
            written.append(bl.write_run(bench, run, arm))
            if run.stopped_for_budget:
                break
        return written

    for path in asyncio.run(_run()):
        typer.echo(f"Baseline written: {path} (and the .json next to it)")
    typer.echo(cache_summary(cache))


@quality_app.command("baseline-judge")
def baseline_judge_command(
    source: Annotated[
        Path, typer.Option("--from", help="Run JSON: a baseline or a recorded QuizTonic run.")
    ],
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap.")],
    sample: Annotated[int, typer.Option(min=1, help="Questions to judge.")] = 40,
    seed: Annotated[int, typer.Option(help="Seed of the sample.")] = 0,
    dataset: DatasetOption = "bench-v1",
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel calls.")] = 8,
    use_cache: CacheFlag = True,
) -> None:
    """Grade a reproducible sample of a run's questions with the calibrated judge (paid)."""
    bench = load_bench(dataset)
    from evals.bench import baseline as bl
    from evals.bench.ingestion import source_of
    from evals.replay import read_report
    from quiztonic.ingestion.sources import ingest

    planned = sample * bl.JUDGE_USD_PER_QUESTION
    if planned > budget_usd:
        typer.echo(
            f"Refused: estimate {planned:.2f} $ above the budget {budget_usd:.2f} $", err=True
        )
        raise typer.Exit(code=2)
    settings = eval_settings()
    report = read_report(source)
    documents = {
        d.id: ingest(source_of(bench, bench.manifest.document(d.id).main), settings.limits)
        for d in report.documents
        if d.questions
    }
    configure_logging()
    cache = response_cache(use_cache)

    async def _run() -> object:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings, cache=cache) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, judge aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await bl.judge_sample(
                source=source,
                documents=documents,
                judge=wiring.models.judge,
                embeddings=wiring.embeddings,
                size=sample,
                seed=seed,
                budget_usd=budget_usd,
                concurrency=concurrency,
            )

    result = cast("Any", asyncio.run(_run()))
    out = bl.baseline_dir(bench) / f"{source.stem}_judge{sample}_s{seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(result.model_dump_json(indent=1), encoding="utf-8")
    for criterion in ("key_exact", "faithfulness"):
        ok, n = result.rate(criterion)
        typer.echo(f"{criterion}: {ok}/{n}")
    typer.echo(f"Judge sample written: {out} ({result.spent_usd:.4f} $)")
    typer.echo(cache_summary(cache))


@quality_app.command("baseline-compare")
def baseline_compare_command(
    runs: Annotated[
        list[Path], typer.Option("--run", help="Run JSON, QuizTonic or baseline (repeatable).")
    ],
    judged: Annotated[
        list[Path] | None, typer.Option("--judge", help="baseline-judge JSON (repeatable).")
    ] = None,
    answers: Annotated[
        list[Path] | None, typer.Option("--answers", help="answer-check JSON (repeatable).")
    ] = None,
    out: Annotated[Path | None, typer.Option(help="Write the Markdown table here.")] = None,
) -> None:
    """Side-by-side table of QuizTonic and the plain-LLM baselines (free)."""
    import_evals()
    from evals.bench import baseline as bl
    from evals.bench.run import load_run
    from evals.bench.subsets import check_one_subset, run_subsets
    from evals.replay import check_one_profile, run_profiles

    try:  # the baselines use the manifest's options and full tiers: mixed profile, no subset
        check_one_profile(run_profiles(runs))
        check_one_subset(run_subsets(runs))
    except ValueError as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(code=2) from None
    summaries = []
    for path in runs:
        raw = json.loads(path.read_text(encoding="utf-8"))
        run = bl.BaselineRun.model_validate(raw) if "grading" in raw else load_run(path)
        summaries.append(bl.summarize(run, path.stem))
    samples = {}
    for path in judged or []:
        sample = bl.JudgeSample.model_validate_json(path.read_text(encoding="utf-8"))
        samples[sample.source] = sample
    accuracy = {}
    for path in answers or []:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for name in raw["sources"]:
            accuracy[name] = raw["metrics"]["options_only"]["accuracy"]
    markdown = bl.to_markdown(summaries, samples, accuracy)
    if out is not None:
        out.write_text(markdown, encoding="utf-8")
        typer.echo(f"Comparison written: {out}")
    else:
        typer.echo(markdown)
