"""``quiztonic ocr-check``: OCR of the reading bench's scans and images, measured
(docs/ingestion.md#pdf)."""

import asyncio
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    eval_settings,
)
from quiztonic.cli.tracing import LangSmithFlag, command_tracing
from quiztonic.config import ReasoningEffort
from quiztonic.observability.logging import configure_logging

ocr_app = typer.Typer()


class OcrCaseSet(StrEnum):
    """Mirrors ``evals.ocr.CaseSet``."""

    wikisource = "wikisource"
    synthetic = "synthetic"
    images = "images"
    latency = "latency"


@ocr_app.command("ocr-check")
def ocr_check_command(
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap in USD.")],
    model: Annotated[
        str | None, typer.Option(help="Vision model to measure (default: the OCR task's).")
    ] = None,
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the vision model.")
    ] = None,
    sets: Annotated[
        list[OcrCaseSet] | None,
        typer.Option("--set", help="Case set (repeat; default: wikisource and synthetic)."),
    ] = None,
    corpus_dir: Annotated[
        Path | None,
        typer.Option(help="Corpus folder holding the files of `make reading-fetch` (git-ignored)."),
    ] = None,
    case_ids: Annotated[
        list[str] | None, typer.Option("--case", help="Only this case id (repeat for several).")
    ] = None,
    side_px: Annotated[
        int | None,
        typer.Option(min=512, max=3000, help="Longest side of a rendered page, in pixels."),
    ] = None,
    quiz: Annotated[
        bool, typer.Option(help="Generate a whole quiz per case instead of the OCR alone.")
    ] = False,
    count: Annotated[int, typer.Option(min=1, help="Questions per quiz with --quiz.")] = 10,
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path(
        "evals/results/ocr"
    ),
    langsmith: LangSmithFlag = False,
) -> None:
    """Measure the OCR of PDF pages and images: error rate, cost and latency (costs real
    money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    import_evals()
    from evals.corpus.manifest import CORPUS_DIR
    from evals.ocr import (
        load_cases,
        parse_sets,
        run_ocr_check,
        run_quiz_check,
        write_quiz_report,
        write_report,
    )

    chosen = parse_sets([s.value for s in sets or (OcrCaseSet.wikisource, OcrCaseSet.synthetic)])
    try:
        cases = load_cases(chosen, corpus_dir or CORPUS_DIR)
    except FileNotFoundError as exc:
        raise typer.BadParameter(str(exc), param_hint="--corpus-dir") from None
    if case_ids:
        unknown = sorted(set(case_ids) - {case.id for case in cases})
        if unknown:
            raise typer.BadParameter(f"no case {unknown[0]!r} in these sets", param_hint="--case")
        cases = [case for case in cases if case.id in case_ids]
    configure_logging()
    settings = eval_settings()
    settings.ocr.enabled = True
    if model is not None:
        settings.models.ocr = model
    settings.reasoning.ocr = reasoning
    if side_px is not None:
        settings.ocr.side_px = side_px

    async def _run() -> Path:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:  # no response cache: latency is measured
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, OCR check aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            if quiz:
                quiz_report = await run_quiz_check(
                    cases,
                    settings=settings,
                    service=wiring.service,
                    count=count,
                    budget_usd=budget_usd,
                )
                typer.echo(
                    f"Spent {quiz_report.spent_usd:.4f} USD on {len(quiz_report.cases)} quizzes"
                )
                return write_quiz_report(quiz_report, out)
            if wiring.models.ocr is None:
                raise typer.Exit(code=1)
            report = await run_ocr_check(
                cases,
                settings=settings,
                model=wiring.models.ocr,
                budget_usd=budget_usd,
                sets=chosen,
            )
            typer.echo(f"Spent {report.spent_usd:.4f} USD on {len(report.pages)} pages")
            return write_report(report, out)

    inputs = {"model": settings.models.ocr, "sets": chosen, "quiz": quiz}
    with command_tracing(langsmith, root="ocr-check", inputs=inputs):
        written = asyncio.run(_run())
    typer.echo(f"OCR check written: {written} (and the .json)")
