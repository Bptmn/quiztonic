import asyncio
import sys
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal, cast

import typer
from pydantic import ValidationError

from quiztonic.api.auth import generate_api_key, hash_api_key
from quiztonic.cli_costs import CacheFlag, JudgeFlag, cache_summary, response_cache
from quiztonic.cli_tracing import LangSmithFlag, command_tracing, tracing_off_by_default
from quiztonic.config import ReasoningEffort, Settings
from quiztonic.observability.logging import configure_logging


class DefectKind(StrEnum):
    """Mirrors ``evals.replay.DefectKind`` (``evals`` is importable only from the repo root)."""

    wrong_key = "wrong_key"
    true_distractor = "true_distractor"
    wrong_passage = "wrong_passage"
    uncited_true_distractor = "uncited_true_distractor"


app = typer.Typer(help="QuizTonic command line.", no_args_is_help=True)


@app.callback()
def main(ctx: typer.Context) -> None:
    """QuizTonic command line."""
    # No command traces to LangSmith unless given --langsmith, even with LANGSMITH_TRACING=true.
    tracing_off_by_default(ctx)


@app.command("hash-key")
def hash_key(
    plain: Annotated[
        bool,
        typer.Option("--plain", help="Print only the key, then its hash, one per line (scripts)."),
    ] = False,
) -> None:
    """Generate an API key and its SHA-256 hash."""
    key = generate_api_key()
    if plain:
        typer.echo(key)
        typer.echo(hash_api_key(key))
        return
    typer.echo(f"API key (give it to the client, shown only once): {key}")
    typer.echo(f"Hash: {hash_api_key(key)}")
    typer.echo("Store only the hash, in QUIZTONIC_API_KEY_HASHES (comma-separated); never the key.")


def _eval_settings() -> Settings:
    """Load settings; the evaluation does not serve HTTP, so API key hashes are optional."""
    try:
        return Settings()
    except ValidationError as exc:
        only_hashes_missing = all(
            error["loc"] == ("api_key_hashes",) and error["type"] == "missing"
            for error in exc.errors()
        )
        if not only_hashes_missing:
            raise
    return Settings(api_key_hashes=[])


def _offline_settings() -> Settings:
    """Settings for commands that call no model: the OpenRouter key may be absent."""
    try:
        return _eval_settings()
    except ValidationError as exc:
        allowed = {"OPENROUTER_API_KEY", "openrouter_api_key", "api_key_hashes"}
        if any(
            error["type"] != "missing" or str(error["loc"][0]) not in allowed
            for error in exc.errors()
        ):
            raise
    return Settings(openrouter_api_key="unused-offline", api_key_hashes=[])


@app.command("eval")
def eval_command(
    suite: Annotated[str, typer.Option(help="Evaluation suite to run ('mini' or 'fiction').")],
    out: Annotated[Path, typer.Option(help="Directory of the JSON and Markdown reports.")] = Path(
        "evals/results"
    ),
    langsmith: LangSmithFlag = False,
    judge: JudgeFlag = False,
    repeat: Annotated[
        int,
        typer.Option(
            min=1, help="Run the suite N times and add a mean/min/max summary (measures noise)."
        ),
    ] = 1,
    use_cache: CacheFlag = True,
) -> None:
    """Run an evaluation suite against the real models (costs a few cents)."""
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    from evals.runner import CatalogCheckFailed, is_benchmark, load_manifest, run_eval

    if is_benchmark(suite):
        raise typer.BadParameter(
            "a frozen benchmark runs with `quiztonic bench run`", param_hint="--suite"
        )
    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    configure_logging()
    cache = response_cache(use_cache)
    try:
        with command_tracing(langsmith):  # one trace per document when on
            report_path = asyncio.run(
                run_eval(
                    suite,
                    out,
                    _eval_settings(),
                    use_judge=judge,
                    repeat=repeat,
                    cache=cache,
                )
            )
    except CatalogCheckFailed as exc:
        typer.echo("Catalog check failed, evaluation aborted:", err=True)
        for error in exc.errors:
            typer.echo(f"  - {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Report written: {report_path} (and the .json next to it)")
    typer.echo(cache_summary(cache))


@app.command("benchmark")
def benchmark_command(
    task: Annotated[
        Literal["generation", "verification"],
        typer.Option(help="Pipeline task whose model is benchmarked."),
    ],
    candidates: Annotated[Path, typer.Option(help="TOML file listing the candidate models.")],
    budget_usd: Annotated[
        float, typer.Option(min=0.0, help="Spend cap in USD, checked before each candidate.")
    ],
    repeat: Annotated[
        int,
        typer.Option(
            min=0, help="New runs per candidate (measures noise); 0 decides from --prior only."
        ),
    ] = 1,
    judge: JudgeFlag = False,
    langsmith: LangSmithFlag = False,
    reference: Annotated[
        list[Path],
        typer.Option(help="Report JSON of the current configuration (repeat for several runs)."),
    ] = [],  # noqa: B006
    prior: Annotated[
        list[Path],
        typer.Option(
            help="Report JSON of an earlier run, merged into the candidate whose configuration "
            "hash it matches (repeat for several)."
        ),
    ] = [],  # noqa: B006
    suite: Annotated[
        str, typer.Option(help="Evaluation suite to run ('mini' or 'fiction').")
    ] = "mini",
    out: Annotated[Path, typer.Option(help="Directory of the benchmark reports.")] = Path(
        "evals/benchmark"
    ),
    use_cache: CacheFlag = True,
) -> None:
    """Benchmark candidate models for one task under a spend cap (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    import evals.benchmark as benchmark_module
    from evals.runner import is_benchmark, load_manifest

    if is_benchmark(suite):
        raise typer.BadParameter(
            "a frozen benchmark runs with `quiztonic bench run`", param_hint="--suite"
        )
    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    configure_logging()
    cache = response_cache(use_cache)
    with command_tracing(langsmith):  # one trace per document when on
        report = asyncio.run(
            benchmark_module.run_benchmark(
                suite=suite,
                task=task,
                candidates_path=candidates,
                settings=_eval_settings(),
                repeat=repeat,
                budget_usd=budget_usd,
                use_judge=judge,
                reference_paths=reference,
                prior_paths=prior,
                results_dir=Path("evals/results"),
                out_dir=out,
                cache=cache,
            )
        )
    stem = benchmark_module.benchmark_stem(report)
    decision = report.decision
    typer.echo(f"Benchmark written: {out / f'{stem}.md'} (and the .json next to it)")
    typer.echo(
        f"Decision: {decision.choice}, provisional={decision.provisional}, "
        f"meets_cost_target={decision.meets_cost_target}"
    )
    typer.echo(cache_summary(cache))


@app.command("replay-verifier")
def replay_verifier_command(
    sources: Annotated[
        list[Path],
        typer.Option("--from", help="Report JSON of a recorded run (repeat for several)."),
    ],
    model: Annotated[str, typer.Option(help="Verifier model to replay the candidates with.")],
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap in USD.")],
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the verifier.")
    ] = None,
    suite: Annotated[str, typer.Option(help="Evaluation suite of the recorded runs.")] = "mini",
    out: Annotated[Path, typer.Option(help="Directory of the replay reports.")] = Path(
        "evals/benchmark"
    ),
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel verifications.")] = 10,
    plant: Annotated[
        list[DefectKind] | None,
        typer.Option(
            "--plant",
            help="Plant this defect in accepted questions and replay only those (repeatable).",
        ),
    ] = None,
    per_kind: Annotated[int, typer.Option(min=1, help="Planted items per defect kind.")] = 50,
    seed: Annotated[int, typer.Option(help="Seed of the planted-defect draw.")] = 0,
    evidence_k: Annotated[
        int | None,
        typer.Option(min=1, help="Evidence passages retrieved per option (product default: 3)."),
    ] = None,
    full_document: Annotated[
        bool,
        typer.Option(
            "--full-document", help="Give the verifier every passage instead of retrieved evidence."
        ),
    ] = False,
    langsmith: LangSmithFlag = False,
) -> None:
    """Replay recorded candidates through another verifier model (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    if full_document and evidence_k is not None:
        raise typer.BadParameter(
            "--full-document replaces retrieved evidence", param_hint="--evidence-k"
        )
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    from evals.benchmark import Candidate, apply_candidate
    from evals.replay import report_stem, run_replay
    from evals.runner import load_manifest
    from quiztonic.generation.verifier import EVIDENCE_K

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    missing = [path for path in sources if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--from")
    configure_logging()
    settings = apply_candidate(
        _eval_settings(), "verification", Candidate(model=model, reasoning=reasoning)
    )

    async def _run() -> object:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, replay aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_replay(
                sources=sources,
                suite=suite,
                settings=settings,
                model=wiring.models.verification,
                embeddings=wiring.embeddings,
                budget_usd=budget_usd,
                concurrency=concurrency,
                timeout_s=settings.generation.llm_timeout_s,
                out_dir=out,
                plant=[kind.value for kind in plant or []],
                per_kind=per_kind,
                seed=seed,
                evidence_k=None if full_document else (evidence_k or EVIDENCE_K),
            )

    inputs = {"model": model, "suite": suite, "sources": [path.name for path in sources]}
    with command_tracing(langsmith, root="replay-verifier", inputs=inputs):
        report = asyncio.run(_run())
    from evals.replay import ReplayReport

    report = cast("ReplayReport", report)
    stem = report_stem(report)
    metrics = report.metrics
    cost = report.cost_per_verification_usd
    tokens = report.input_tokens_per_call
    agreement = "n/a" if metrics.agreement is None else f"{metrics.agreement:.1%}"
    typer.echo(f"Replay written: {out / f'{stem}.md'} (and the .json next to it)")
    typer.echo(
        f"Agreement {agreement}, errors {metrics.errors}, "
        f"invalid outputs {metrics.invalid_outputs}, missed critical {metrics.missed_critical}, "
        f"extra rejections {metrics.extra_rejections}, "
        f"cost per verification {'n/a' if cost is None else f'{cost:.6f} USD'}, "
        f"evidence {report.evidence}, "
        f"input tokens per call {'n/a' if tokens is None else f'{tokens:.0f}'}"
    )


@app.command("retrieval-check")
def retrieval_check_command(
    sources: Annotated[
        list[Path],
        typer.Option("--from", help="Report JSON of a recorded run (repeat for several)."),
    ],
    suite: Annotated[str, typer.Option(help="Evaluation suite of the recorded runs.")] = "long",
    oracle: Annotated[
        list[Path],
        typer.Option(
            help="Report JSON of a replay-verifier --full-document run of the same sources "
            "(repeat for several)."
        ),
    ] = [],  # noqa: B006
    k: Annotated[
        list[int], typer.Option("--k", min=1, help="Evidence passages per option (repeatable).")
    ] = [3, 5, 8],  # noqa: B006
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path("evals/benchmark"),
) -> None:
    """Measure the evidence recall of recorded questions (embeddings only, a fraction of a cent)."""
    sys.path.insert(0, str(Path.cwd()))
    from evals.retrieval import retrieval_stem, run_retrieval_check
    from evals.runner import load_manifest

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    missing = [path for path in [*sources, *oracle] if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--from/--oracle")
    configure_logging()
    settings = _eval_settings()

    async def _run() -> object:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, retrieval check aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_retrieval_check(
                sources=sources,
                suite=suite,
                settings=settings,
                embeddings=wiring.embeddings,
                out_dir=out,
                oracle=oracle,
                ks=sorted(set(k)),
            )

    report = asyncio.run(_run())
    from datetime import date

    from evals.retrieval import RetrievalReport

    report = cast("RetrievalReport", report)
    stem = retrieval_stem(date.fromisoformat(report.date), report.suite, report.sources)
    typer.echo(f"Retrieval check written: {out / f'{stem}.md'} (and the .json next to it)")
    typer.echo(f"{report.questions} questions, embeddings cost {report.spent_usd:.6f} USD")


@app.command("answer-check")
def answer_check_command(
    sources: Annotated[
        list[Path],
        typer.Option("--from", help="Report JSON of a recorded run (repeat for several)."),
    ],
    model: Annotated[str, typer.Option(help="Model that answers the delivered questions.")],
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap in USD.")],
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the model.")
    ] = None,
    suite: Annotated[str, typer.Option(help="Evaluation suite of the recorded runs.")] = "mini",
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path("evals/benchmark"),
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel calls.")] = 10,
    seed: Annotated[int, typer.Option(help="Seed of the option shuffle.")] = 0,
    langsmith: LangSmithFlag = False,
) -> None:
    """Measure whether delivered questions can be guessed (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    sys.path.insert(0, str(Path.cwd()))
    from evals.answer import report_stem, run_answer_check
    from evals.benchmark import Candidate, apply_candidate
    from evals.runner import load_manifest

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    missing = [path for path in sources if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--from")
    configure_logging()
    # The answering model is the verification-task model of these settings, so the catalog
    # check below covers the model id given on the command line.
    settings = apply_candidate(
        _eval_settings(), "verification", Candidate(model=model, reasoning=reasoning)
    )

    async def _run() -> object:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, answer check aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_answer_check(
                sources=sources,
                suite=suite,
                settings=settings,
                model=wiring.models.verification,
                budget_usd=budget_usd,
                concurrency=concurrency,
                timeout_s=settings.generation.llm_timeout_s,
                out_dir=out,
                seed=seed,
            )

    inputs = {"model": model, "suite": suite, "sources": [path.name for path in sources]}
    with command_tracing(langsmith, root="answer-check", inputs=inputs):
        report = asyncio.run(_run())
    from evals.answer import AnswerReport

    report = cast("AnswerReport", report)
    metrics = report.metrics
    cost = report.cost_per_call_usd
    only = metrics.options_only.accuracy
    typer.echo(f"Answer check written: {out / f'{report_stem(report)}.md'} (and the .json)")
    typer.echo(
        f"Options only {'n/a' if only is None else f'{only:.1%}'} over "
        f"{metrics.options_only.total} calls, errors {metrics.errors}, "
        f"hard multi-passage solved with one passage {metrics.single_passage_solved}"
        f"/{metrics.single_passage_questions}, "
        f"cost per call {'n/a' if cost is None else f'{cost:.6f} USD'}"
    )


class OcrCaseSet(StrEnum):
    """Mirrors ``evals.ocr.CaseSet``."""

    wikisource = "wikisource"
    synthetic = "synthetic"
    latency = "latency"


@app.command("ocr-check")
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
        typer.Option(help="Corpus folder holding the files of `make corpus` (git-ignored)."),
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
    """Measure the OCR of PDF pages: error rate, cost and latency (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    sys.path.insert(0, str(Path.cwd()))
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
    settings = _eval_settings()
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


@app.command("key-rules")
def key_rules_command(
    runs: Annotated[
        list[Path],
        typer.Option("--runs", help="Report JSON of a recorded run (repeat for several)."),
    ] = [],  # noqa: B006
    replays: Annotated[
        list[Path],
        typer.Option("--replay", help="Report JSON of a replay-verifier run (repeatable)."),
    ] = [],  # noqa: B006
    blind: Annotated[
        list[Path],
        typer.Option("--blind", help="Report JSON of a blind-solve run (repeatable)."),
    ] = [],  # noqa: B006
    escalate: Annotated[
        list[str],
        typer.Option(
            "--escalate",
            help="TOP3.json=FULL.json: a top-3 replay and a whole-document replay of the same "
            "candidates, to simulate escalation (repeatable).",
        ),
    ] = [],  # noqa: B006
    whole: Annotated[
        list[Path],
        typer.Option(
            "--whole",
            help="Whole-document replay of run candidates, for escalation on runs (repeatable).",
        ),
    ] = [],  # noqa: B006
    results_dir: Annotated[
        Path, typer.Option(help="Directory of the run reports replays refer to.")
    ] = Path("evals/results"),
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path("evals/benchmark"),
) -> None:
    """Compare key rules for undetermined options on recorded verdicts (offline, free)."""
    if not runs and not replays and not escalate:
        raise typer.BadParameter(
            "give at least one --runs, --replay or --escalate", param_hint="--runs"
        )
    pairs: list[tuple[Path, Path]] = []
    for value in escalate:
        top3_path, sep, full_path = value.partition("=")
        if not sep:
            raise typer.BadParameter(
                f"expected TOP3.json=FULL.json: {value}", param_hint="--escalate"
            )
        pairs.append((Path(top3_path), Path(full_path)))
    paired = [path for pair in pairs for path in pair]
    missing = [path for path in [*runs, *replays, *blind, *whole, *paired] if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--runs/--replay/--blind")
    sys.path.insert(0, str(Path.cwd()))
    from datetime import date

    from evals.blind import BlindReport, blind_verdicts
    from evals.key_rules import build_key_rules_report, group_runs, load_replays, write_key_rules
    from evals.runner import DATASETS_DIR

    settings = _offline_settings()
    blind_reports = [BlindReport.model_validate_json(p.read_text(encoding="utf-8")) for p in blind]
    costs = [r.cost_per_call_usd for r in blind_reports if r.cost_per_call_usd is not None]
    loaded = {
        stem: (report, items)
        for stem, report, items in load_replays(
            list(dict.fromkeys([*paired, *whole])), results_dir, settings, DATASETS_DIR
        )
    }
    report = build_key_rules_report(
        group_runs(runs),
        load_replays(replays, results_dir, settings, DATASETS_DIR),
        blind_verdicts(blind_reports),
        blind_model=blind_reports[-1].model if blind_reports else None,
        blind_cost_per_call_usd=sum(costs) / len(costs) if costs else 0.0,
        day=date.today().isoformat(),
        escalations=[
            (f"{top3.stem} + {full.stem}", loaded[top3.stem], loaded[full.stem])
            for top3, full in pairs
        ],
        whole=[loaded[path.stem] for path in whole],
    )
    path = write_key_rules(report, out)
    typer.echo(f"Key rules written: {path} (and the .json next to it)")


@app.command("blind-solve")
def blind_solve_command(
    model: Annotated[str, typer.Option(help="Blind solver model (another family).")],
    budget_usd: Annotated[float, typer.Option(min=0.0, help="Spend cap in USD.")],
    runs: Annotated[
        list[Path],
        typer.Option("--runs", help="Report JSON of a recorded run (repeat for several)."),
    ] = [],  # noqa: B006
    replays: Annotated[
        list[Path],
        typer.Option("--replay", help="Report JSON of a replay-verifier run (repeatable)."),
    ] = [],  # noqa: B006
    reasoning: Annotated[
        ReasoningEffort | None, typer.Option(help="Reasoning effort of the solver.")
    ] = None,
    seed: Annotated[int, typer.Option(help="Seed of the option shuffle.")] = 0,
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel calls.")] = 10,
    results_dir: Annotated[
        Path, typer.Option(help="Directory of the run reports replays refer to.")
    ] = Path("evals/results"),
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path("evals/benchmark"),
    all_planted: Annotated[
        list[DefectKind] | None,
        typer.Option(
            "--all-planted",
            help="Also solve every replayed item planted with this defect, whatever its verdict "
            "(repeatable): measures the solver's own recall.",
        ),
    ] = None,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Count the candidates to solve and spend nothing.")
    ] = False,
    langsmith: LangSmithFlag = False,
) -> None:
    """Ask a blind solver about candidates rejected only for undetermined options (paid)."""
    if not runs and not replays:
        raise typer.BadParameter("give at least one --runs or --replay", param_hint="--runs")
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    missing = [path for path in [*runs, *replays] if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--runs/--replay")
    sys.path.insert(0, str(Path.cwd()))
    from collections import Counter

    from evals.blind import items_from_replay, items_from_runs, run_blind, unique_items
    from evals.key_rules import group_runs, load_replays
    from evals.replay import ingest_documents
    from evals.runner import DATASETS_DIR
    from quiztonic.config import model_family

    configure_logging()
    base = _offline_settings() if dry_run else _eval_settings()
    family = model_family(model)
    taken = {model_family(base.models.generation), model_family(base.models.verification)}
    if family in taken:
        raise typer.BadParameter(
            f"the solver must not share a family with the generator or the verifier ({family})",
            param_hint="--model",
        )
    grouped = group_runs(runs)
    items = [item for reports in grouped.values() for item in items_from_runs(reports)]
    for _, report, replayed in load_replays(replays, results_dir, base, DATASETS_DIR):
        items += items_from_replay(report, replayed, [k.value for k in all_planted or []])
    items = unique_items(items)
    counts = Counter(f"{item.suite}/{item.origin}" for item in items)
    typer.echo(
        f"{len(items)} candidates to solve: "
        + ", ".join(f"{key} {n}" for key, n in sorted(counts.items()))
    )
    if dry_run:
        return
    documents = {}
    for suite in dict.fromkeys(item.suite for item in items):
        ids = [item.document_id for item in items if item.suite == suite]
        for document_id, document in ingest_documents(ids, suite, base, DATASETS_DIR).items():
            documents[(suite, document_id)] = document
    settings = base.model_copy(
        update={
            "models": base.models.model_copy(update={"blind": model}),
            "reasoning": base.reasoning.model_copy(update={"blind": reasoning}),
        }
    )

    async def _run() -> object:
        from quiztonic.wiring import open_wiring

        async with open_wiring(settings) as wiring:
            check = await wiring.catalog.current()
            if not check.ok:
                typer.echo("Catalog check failed, blind solve aborted:", err=True)
                for error in check.errors:
                    typer.echo(f"  - {error}", err=True)
                raise typer.Exit(code=1)
            return await run_blind(
                items=items,
                documents=documents,
                model=wiring.models.blind,
                embeddings=wiring.embeddings,
                reasoning=reasoning,
                budget_usd=budget_usd,
                concurrency=concurrency,
                timeout_s=settings.generation.blind_timeout_s,
                seed=seed,
                out_dir=out,
            )

    from evals.blind import BlindReport, blind_stem

    with command_tracing(langsmith, root="blind-solve", inputs={"model": model}):
        solved = cast("BlindReport", asyncio.run(_run()))
    judged = [o for o in solved.outcomes if o.accepted is not None]
    cost = solved.cost_per_call_usd
    typer.echo(f"Blind solve written: {out / f'{blind_stem(solved)}.md'} (and the .json)")
    typer.echo(
        f"Judged {len(judged)}/{len(solved.outcomes)}, accepted "
        f"{sum(bool(o.accepted) for o in judged)}, spent {solved.spent_usd:.4f} USD, "
        f"cost per call {'n/a' if cost is None else f'{cost:.6f} USD'}"
    )


def _register_bench() -> None:
    from quiztonic.cli_bench import bench_app

    app.add_typer(bench_app, name="bench")


_register_bench()
