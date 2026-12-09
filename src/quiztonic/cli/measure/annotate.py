"""Reference annotation of the quality bench: annotate-items, annotate-page, agreement (free) and
annotate-llm (paid), under ``quiztonic quality``.
"""

import asyncio
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any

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
from quiztonic.config import ReasoningEffort, Settings
from quiztonic.observability.logging import configure_logging


def _texts_as_read(dataset: str, drawn: Sequence[Any], settings: Settings) -> dict[str, str]:
    """The text of each item's document as its run read it (``evals.replay.recorded_documents``):
    the citation offsets of an item point into that text, OCR pages included."""
    import_evals()
    from evals.bench.manifest import RESULTS_DIR
    from evals.replay import read_report, recorded_documents
    from evals.runner import DATASETS_DIR

    runs = [
        read_report(RESULTS_DIR / dataset / "runs" / f"{stem}.json")
        for stem in sorted({item.run for item in drawn})
    ]
    ids = sorted({item.document for item in drawn})
    read = recorded_documents(runs, ids, dataset, settings, DATASETS_DIR)
    return {doc_id: document.text for doc_id, document in read.items()}


@quality_app.command("annotate-items")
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
    bench = load_bench(dataset)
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


@quality_app.command("annotate-page")
def annotate_page_command(
    items: Annotated[Path, typer.Option(help="JSONL items from annotate-items.")],
    out: Annotated[Path, typer.Option(help="HTML page to open locally (never commit it).")],
    dataset: DatasetOption = "bench-v1",
    annotator: Annotated[
        str | None,
        typer.Option(help="Keep only this annotator's focus items (selection.yaml)."),
    ] = None,
) -> None:
    """Write the blind annotation page with the documents' text (free, local)."""
    bench = load_bench(dataset)
    from evals.bench.annotate import (
        SELECTION_FILE,
        build_page,
        focus_items,
        items_from_jsonl,
        load_selection,
    )

    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    if annotator is not None:
        component = bench.manifest.components["verifier"]
        selection = bench.folder / str(component.path) / SELECTION_FILE
        seed, subsets = load_selection(selection, [d.id for d in bench.manifest.documents])
        prefixes = {i.item.rsplit("-", 1)[0] for i in drawn}
        matching = [s for s in subsets.values() if s.prefix in prefixes]
        focus = matching[0].focus if len(matching) == 1 else None
        if focus is None or focus.annotator != annotator:
            raise typer.BadParameter(f"no focus for {annotator!r} on these items")
        drawn = focus_items(drawn, focus, seed=seed)
    texts = _texts_as_read(dataset, drawn, offline_settings())
    out.write_text(build_page(bench.name, drawn, texts), encoding="utf-8")
    typer.echo(f"Annotation page written: {out}")


@quality_app.command("agreement")
def agreement_command(
    items: Annotated[Path, typer.Option(help="JSONL items from annotate-items.")],
    labels: Annotated[
        list[Path], typer.Option(help="One or two label files exported by the page.")
    ],
) -> None:
    """Verifier scores against the labels; agreement when two label files are given (free)."""
    import_evals()
    from evals.bench.annotate import (
        agreement,
        defects_by_outcome,
        items_from_jsonl,
        verifier_scores,
    )

    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    files = [json.loads(p.read_text(encoding="utf-8")) for p in labels]
    scores = verifier_scores(drawn, files[0])
    typer.echo(
        f"Verifier on {scores.items} labelled items ({scores.defects} defects): TPR "
        f"{scores.tpr:.0%} (IC {scores.tpr_interval[0]:.0%}-{scores.tpr_interval[1]:.0%}), TNR "
        f"{scores.tnr:.0%} (IC {scores.tnr_interval[0]:.0%}-{scores.tnr_interval[1]:.0%})"
    )
    breakdown = defects_by_outcome(drawn, files[0])
    typer.echo(
        "Defects by verifier outcome: "
        + ", ".join(f"{outcome} {d}/{n}" for outcome, (n, d) in breakdown.items())
    )
    if len(files) == 2:
        a = agreement(drawn, files[0], files[1])
        typer.echo(
            f"Agreement on {a.options} option labels: {a.percent:.0%}, kappa {a.kappa:.2f}, "
            f"AC1 {a.ac1:.2f}; on {a.items} defect verdicts: {a.defect_percent:.0%}, "
            f"kappa {a.defect_kappa:.2f}"
        )


@quality_app.command("annotate-llm")
def annotate_llm_command(
    items: Annotated[Path, typer.Option(help="JSONL items from annotate-items.")],
    model: Annotated[str, typer.Option(help="Annotator model (another family than the others).")],
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap for the whole command.")],
    out: Annotated[Path, typer.Option(help="Label file, in the format the page exports.")],
    dataset: DatasetOption = "bench-v1",
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the annotator.")
    ] = None,
    concurrency: Annotated[int, typer.Option(min=1, help="Documents in parallel.")] = 4,
    retries: Annotated[
        int, typer.Option(min=0, help="Retries of a document when the provider is busy.")
    ] = 5,
    retry_wait_s: Annotated[
        float, typer.Option(min=0.0, help="Wait before a retry, times the attempt number.")
    ] = 30.0,
    langsmith: LangSmithFlag = False,
) -> None:
    """Label the items with a model, one call per whole document (paid: estimate first)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    bench = load_bench(dataset)
    from evals.bench.annotate import items_from_jsonl
    from evals.bench.annotate_llm import AnnotationRun, run_annotation
    from evals.candidates import Candidate, apply_candidate
    from quiztonic.config import model_family

    base = eval_settings()
    family = model_family(model)
    if family in {model_family(base.models.generation), model_family(base.models.verification)}:
        raise typer.BadParameter(
            f"the annotator must not share a family with the generator or the verifier ({family})",
            param_hint="--model",
        )
    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    texts = _texts_as_read(dataset, drawn, base)
    # The annotator takes the verification slot of the wiring: same client, cost tracking.
    settings = apply_candidate(base, "verification", Candidate(model=model, reasoning=reasoning))
    configure_logging()

    async def _run() -> AnnotationRun:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, annotation aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_annotation(
                benchmark=bench.name,
                items=drawn,
                texts=texts,
                model=wiring.models.verification,
                reasoning=reasoning,
                budget_usd=budget_usd,
                concurrency=concurrency,
                timeout_s=max(settings.generation.llm_timeout_s, 300.0),
                retries=retries,
                retry_wait_s=retry_wait_s,
            )

    inputs = {"model": model, "dataset": dataset, "items": items.name}
    with command_tracing(langsmith, root="quality annotate-llm", inputs=inputs):
        run = asyncio.run(_run())
    out.write_text(run.to_json(), encoding="utf-8")
    typer.echo(
        f"Labels written: {out} ({len(run.labels)}/{len(drawn)} items, "
        f"{len(run.failed)} documents failed, spent {run.spent_usd:.4f} USD)"
    )
