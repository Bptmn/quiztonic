"""Belebele calibration of the verifier: belebele-sample and belebele-labels (free), belebele
(paid), under ``quiztonic quality``.
"""

import asyncio
import json
from pathlib import Path
from typing import Annotated

import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    DatasetOption,
    eval_settings,
    load_bench,
)
from quiztonic.cli.measure.quality import quality_app
from quiztonic.cli.tracing import LangSmithFlag, command_tracing
from quiztonic.config import ReasoningEffort
from quiztonic.observability.logging import configure_logging


@quality_app.command("belebele-sample")
def belebele_sample_command(
    source_dir: Annotated[
        Path, typer.Option(help="Folder with the downloaded fra_Latn.jsonl and eng_Latn.jsonl.")
    ],
    out: Annotated[Path, typer.Option(help="JSONL file of the sampled items.")],
    pairs: Annotated[int, typer.Option(min=1, help="Questions per language.")] = 100,
    seed: Annotated[int, typer.Option(help="Seed of the draw.")] = 0,
) -> None:
    """Draw the Belebele sample from the pinned source files (free; checks their SHA-256)."""
    import_evals()
    from evals.bench.belebele import (
        LANGUAGES,
        SOURCE_FILES,
        BelebeleItem,
        Language,
        items_to_jsonl,
        parse_source,
        sample_pairs,
        source_url,
    )
    from evals.bench.manifest import sha256_file

    sources: dict[Language, list[BelebeleItem]] = {}
    for language in LANGUAGES:
        name, digest = SOURCE_FILES[language]
        local = source_dir / Path(name).name
        if not local.is_file():
            raise typer.BadParameter(
                f"missing {local.name}: download {source_url(language)}", param_hint="--source-dir"
            )
        if sha256_file(local) != digest:
            raise typer.BadParameter(
                f"{local.name} is not the pinned revision (SHA-256 differs)",
                param_hint="--source-dir",
            )
        sources[language] = parse_source(local.read_text(encoding="utf-8"), language)
    try:
        items = sample_pairs(sources, pairs=pairs, seed=seed)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--pairs") from None
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    typer.echo(f"{len(items)} items ({pairs} per language) written: {out}")


@quality_app.command("belebele")
def belebele_command(
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap for the whole command.")],
    dataset: DatasetOption = "bench-v1",
    model: Annotated[
        str | None, typer.Option(help="Verifier model (default: the configured one).")
    ] = None,
    reasoning: Annotated[
        ReasoningEffort | None,
        typer.Option(help="Reasoning effort of the verifier (with --model)."),
    ] = None,
    pairs: Annotated[
        int | None, typer.Option(min=1, help="Only the first N questions per language.")
    ] = None,
    out: Annotated[
        Path | None,
        typer.Option(help="Report folder (default: evals/results/<dataset>/components)."),
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel verifications.")] = 10,
    langsmith: LangSmithFlag = False,
) -> None:
    """Verify the Belebele sample, clean and with a wrong key (paid: ~0.0004 $ a verification)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    bench = load_bench(dataset)
    from evals.bench.belebele import (
        COMPONENT,
        ITEMS_FILE,
        BelebeleReport,
        items_from_jsonl,
        report_stem,
        run_belebele,
    )
    from evals.bench.manifest import sha256_file
    from evals.candidates import Candidate, apply_candidate

    component = bench.manifest.components.get(COMPONENT)
    if component is None or component.path is None:
        raise typer.BadParameter(f"{dataset} has no {COMPONENT} component", param_hint="--dataset")
    path = bench.folder / component.path / ITEMS_FILE
    items = items_from_jsonl(path.read_text(encoding="utf-8"))
    if pairs is not None:
        kept = set(sorted({item.pair for item in items})[:pairs])
        items = [item for item in items if item.pair in kept]
    settings = eval_settings()
    if model is not None:
        settings = apply_candidate(
            settings, "verification", Candidate(model=model, reasoning=reasoning)
        )
    elif reasoning is not None:
        raise typer.BadParameter("needs --model", param_hint="--reasoning")
    folder = out or Path("evals/results") / dataset / "components"
    configure_logging()

    async def _run() -> BelebeleReport:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, run aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_belebele(
                items=items,
                items_sha256=sha256_file(path),
                dataset=bench.name,
                dataset_version=bench.manifest.version,
                settings=settings,
                model=wiring.models.verification,
                budget_usd=budget_usd,
                concurrency=concurrency,
                timeout_s=settings.generation.llm_timeout_s,
                out_dir=folder,
            )

    inputs = {"model": settings.models.verification, "dataset": dataset}
    with command_tracing(langsmith, root="quality belebele", inputs=inputs):
        report = asyncio.run(_run())
    clean, planted = report.counts["clean"]["all"], report.counts["wrong_key"]["all"]
    typer.echo(f"Report written: {folder / report_stem(report)}.md (and the .json next to it)")
    typer.echo(
        f"Clean: key confirmed {clean.key_strict}/{clean.judged} (rule b: "
        f"{clean.key_lenient}); wrong key detected {planted.judged - planted.key_strict}/"
        f"{planted.judged} (rule b: {planted.judged - planted.key_lenient}); "
        f"spent {report.spent_usd:.4f} USD"
    )


@quality_app.command("belebele-labels")
def belebele_labels_command(
    labels: Annotated[Path, typer.Option(help="Label file (page format) on the Belebele items.")],
    dataset: DatasetOption = "bench-v1",
    out: Annotated[
        Path | None,
        typer.Option(help="Report folder (default: evals/results/<dataset>/components)."),
    ] = None,
) -> None:
    """Score an annotator's labels against the human key of Belebele (free)."""
    bench = load_bench(dataset)
    from evals.bench.belebele import COMPONENT, ITEMS_FILE, inverted_pairs, items_from_jsonl
    from evals.bench.belebele_labels import build_label_report, write_label_reports
    from evals.bench.manifest import sha256_file

    component = bench.manifest.components.get(COMPONENT)
    if component is None or component.path is None:
        raise typer.BadParameter(f"{dataset} has no {COMPONENT} component", param_hint="--dataset")
    path = bench.folder / component.path / ITEMS_FILE
    items = items_from_jsonl(path.read_text(encoding="utf-8"))
    try:
        report = build_label_report(
            dataset=bench.name,
            dataset_version=bench.manifest.version,
            items=items,
            items_sha256=sha256_file(path),
            inverted=inverted_pairs(items),
            label_file=json.loads(labels.read_text(encoding="utf-8")),
        )
    except (ValueError, KeyError) as exc:
        raise typer.BadParameter(str(exc), param_hint="--labels") from exc
    markdown = write_label_reports(report, out or Path("evals/results") / dataset / "components")
    both = report.counts["all"]
    typer.echo(f"Report written: {markdown} (and the .json next to it)")
    typer.echo(
        f"Right answer {both.answer_correct}/{both.answered}; affirmative items seen sound "
        f"{report.counts['affirmative'].sound}/{report.counts['affirmative'].labelled}"
    )
