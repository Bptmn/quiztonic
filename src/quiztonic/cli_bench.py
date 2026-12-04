"""``quiztonic quality`` and ``quiztonic reading``: the two measurement benches (DESIGN C-25, C-37).

``quality`` is the quality bench, the frozen ``evals/datasets/bench-v1`` that generates quizzes
and measures them. Free commands: verify, fetch, estimate, compare, reference, annotate-items,
annotate-page, agreement, belebele-sample, belebele-labels, judge-report, baseline-compare,
baseline --dry-run. Paid: run, belebele, annotate-llm, judge-calibrate, baseline,
baseline-judge. Building a new version only: build-variants, record, seal, pack.

``reading`` is the reading bench, files only and no model: ``reading check`` compares today's
ingestion of the quality bench's files with the recorded fingerprints. The multi-format corpus
half of the reading bench runs from the Makefile (``make reading-fetch``, ``make
reading-check``), under ``python -I``.

``quiztonic bench`` is the former name of ``quality`` (with ``check``), kept as a hidden,
deprecated alias for one version. The ``evals`` package lives at the repository root, outside
the installed package, so every command imports it from the current directory.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Annotated, Any, cast

import typer

from quiztonic.cli_costs import CacheFlag, cache_summary, response_cache
from quiztonic.cli_tracing import LangSmithFlag, command_tracing
from quiztonic.config import ReasoningEffort

quality_app = typer.Typer(
    help="Quality bench (frozen bench-v1): generate quizzes and measure them.",
    no_args_is_help=True,
)
reading_app = typer.Typer(
    help="Reading bench: how files are read, no model (corpus: make reading-check).",
    no_args_is_help=True,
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


@quality_app.command("verify")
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


@quality_app.command("fetch")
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


@reading_app.command("check")
@quality_app.command("check", hidden=True)  # `quiztonic bench check` before C-37
def check_command(
    dataset: DatasetOption = "bench-v1",
    update: Annotated[bool, typer.Option(help="Record the current fingerprints.")] = False,
) -> None:
    """Compare today's ingestion of the quality bench's files with the recorded one (free)."""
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


@quality_app.command("estimate")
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
) -> None:
    """Run a tier against the real models and record it (paid: estimate first)."""
    bench = _bench(dataset)
    from evals.bench.run import BudgetExceeded, SplitReadRefused, run_tier
    from evals.runner import CatalogCheckFailed
    from quiztonic.cli import _eval_settings
    from quiztonic.observability.logging import configure_logging

    configure_logging()
    cache = response_cache(use_cache)
    try:
        with command_tracing(langsmith):  # one trace per document when on
            written = asyncio.run(
                run_tier(
                    bench,
                    tier,
                    _eval_settings(),
                    budget_usd=budget_usd,
                    use_judge=judge,
                    repeat=repeat,
                    reason=reason,
                    cache=cache,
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


@quality_app.command("reference")
def reference_command(
    run: Annotated[str, typer.Argument(help="Run name (file stem) to mark as a reference.")],
    dataset: DatasetOption = "bench-v1",
) -> None:
    """Mark a recorded run as a reference in the history (free)."""
    bench = _bench(dataset)
    from evals.bench.run import mark_reference

    mark_reference(bench, run)
    typer.echo(f"{run} marked as a reference")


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
    bench = _bench(dataset)
    from evals.bench.annotate import (
        SELECTION_FILE,
        build_page,
        focus_items,
        items_from_jsonl,
        load_selection,
    )
    from evals.bench.ingestion import source_of
    from quiztonic.cli import _offline_settings
    from quiztonic.ingestion.sources import ingest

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
    settings = _offline_settings()
    texts = {}
    for doc_id in sorted({i.document for i in drawn}):
        document = bench.manifest.document(doc_id)
        texts[doc_id] = ingest(source_of(bench, document.main), settings.limits).text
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
    _evals()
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
    bench = _bench(dataset)
    from evals.bench.annotate import items_from_jsonl
    from evals.bench.annotate_llm import AnnotationRun, run_annotation
    from evals.bench.ingestion import source_of
    from evals.candidates import Candidate, apply_candidate
    from quiztonic.cli import _eval_settings
    from quiztonic.config import model_family
    from quiztonic.ingestion.sources import ingest
    from quiztonic.observability.logging import configure_logging

    base = _eval_settings()
    family = model_family(model)
    if family in {model_family(base.models.generation), model_family(base.models.verification)}:
        raise typer.BadParameter(
            f"the annotator must not share a family with the generator or the verifier ({family})",
            param_hint="--model",
        )
    drawn = items_from_jsonl(items.read_text(encoding="utf-8"))
    texts = {}
    for doc_id in sorted({i.document for i in drawn}):
        document = bench.manifest.document(doc_id)
        texts[doc_id] = ingest(source_of(bench, document.main), base.limits).text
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
    with command_tracing(langsmith, root="bench annotate-llm", inputs=inputs):
        run = asyncio.run(_run())
    out.write_text(run.to_json(), encoding="utf-8")
    typer.echo(
        f"Labels written: {out} ({len(run.labels)}/{len(drawn)} items, "
        f"{len(run.failed)} documents failed, spent {run.spent_usd:.4f} USD)"
    )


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
    _evals()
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
    bench = _bench(dataset)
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
    from quiztonic.cli import _eval_settings
    from quiztonic.observability.logging import configure_logging

    component = bench.manifest.components.get(COMPONENT)
    if component is None or component.path is None:
        raise typer.BadParameter(f"{dataset} has no {COMPONENT} component", param_hint="--dataset")
    path = bench.folder / component.path / ITEMS_FILE
    items = items_from_jsonl(path.read_text(encoding="utf-8"))
    if pairs is not None:
        kept = set(sorted({item.pair for item in items})[:pairs])
        items = [item for item in items if item.pair in kept]
    settings = _eval_settings()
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
    with command_tracing(langsmith, root="bench belebele", inputs=inputs):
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
    bench = _bench(dataset)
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
    bench = _bench(dataset)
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
    from quiztonic.cli import _eval_settings, _offline_settings
    from quiztonic.config import model_family
    from quiztonic.ingestion.sources import ingest
    from quiztonic.llm.costs import CostTracker
    from quiztonic.observability.logging import configure_logging

    settings = _offline_settings() if dry_run else _eval_settings()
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
    _evals()
    from evals.bench.judge_calibration import read_report, to_markdown

    for path in reports:
        markdown = path.with_suffix(".md")
        markdown.write_text(to_markdown(read_report(path)), encoding="utf-8")
        typer.echo(f"Rewritten: {markdown}")


BaselineModels = Annotated[
    list[str] | None,
    typer.Option(
        "--model",
        help="Model of an arm, provider/model or provider/model@effort (repeatable; default: "
        "the three arms of DESIGN C-35).",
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
    bench = _bench(dataset)
    from evals.bench import baseline as bl
    from quiztonic.cli import _eval_settings, _offline_settings
    from quiztonic.observability.logging import configure_logging

    settings = _offline_settings() if dry_run else _eval_settings()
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
    bench = _bench(dataset)
    from evals.bench import baseline as bl
    from evals.bench.ingestion import source_of
    from evals.replay import read_report
    from quiztonic.cli import _eval_settings
    from quiztonic.ingestion.sources import ingest
    from quiztonic.observability.logging import configure_logging

    planned = sample * bl.JUDGE_USD_PER_QUESTION
    if planned > budget_usd:
        typer.echo(
            f"Refused: estimate {planned:.2f} $ above the budget {budget_usd:.2f} $", err=True
        )
        raise typer.Exit(code=2)
    settings = _eval_settings()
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
    _evals()
    from evals.bench import baseline as bl
    from evals.bench.run import load_run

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


@quality_app.command("build-variants")
def build_variants_command(dataset: DatasetOption) -> None:
    """New version only: generate the format variants and record their hashes."""
    bench = _bench(dataset)
    from evals.bench.integrity import record
    from evals.bench.variants import build_all

    written = build_all(bench)
    updated = record(type(bench)(bench.folder))
    typer.echo(f"{len(written)} files generated, {len(updated)} hashes recorded")


@quality_app.command("record")
def record_command(dataset: DatasetOption) -> None:
    """New version only: write the SHA-256 and size of every present file in the manifest."""
    bench = _bench(dataset)
    from evals.bench.integrity import record

    typer.echo(f"{len(record(bench))} hashes recorded")


@quality_app.command("seal")
def seal_command(dataset: DatasetOption) -> None:
    """New version only: write SHA256SUMS and print the digests to pin in the freeze test."""
    bench = _bench(dataset)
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
    bench = _bench(dataset)
    from evals.bench.fetch import pack

    typer.echo(f"Archive written: {pack(bench, out)}")
