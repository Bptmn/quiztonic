import asyncio
import sys
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal, cast

import typer
from pydantic import ValidationError

from quiztonic.api.auth import generate_api_key, hash_api_key
from quiztonic.config import ReasoningEffort, Settings
from quiztonic.observability.logging import configure_logging


class DefectKind(StrEnum):
    """Mirrors ``evals.replay.DefectKind`` (``evals`` is importable only from the repo root)."""

    wrong_key = "wrong_key"
    true_distractor = "true_distractor"
    wrong_passage = "wrong_passage"


app = typer.Typer(help="QuizTonic command line.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """QuizTonic command line."""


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


@app.command("eval")
def eval_command(
    suite: Annotated[str, typer.Option(help="Evaluation suite to run ('mini' or 'fiction').")],
    out: Annotated[Path, typer.Option(help="Directory of the JSON and Markdown reports.")] = Path(
        "evals/results"
    ),
    no_langsmith: Annotated[
        bool, typer.Option("--no-langsmith", help="Do not send a LangSmith experiment.")
    ] = False,
    no_judge: Annotated[
        bool, typer.Option("--no-judge", help="Skip the LLM judge (cheaper tuning runs).")
    ] = False,
    repeat: Annotated[
        int,
        typer.Option(
            min=1, help="Run the suite N times and add a mean/min/max summary (measures noise)."
        ),
    ] = 1,
) -> None:
    """Run an evaluation suite against the real models (costs a few cents)."""
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    from evals.runner import CatalogCheckFailed, load_manifest, run_eval

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    configure_logging()
    try:
        report_path = asyncio.run(
            run_eval(
                suite,
                out,
                _eval_settings(),
                use_langsmith=not no_langsmith,
                use_judge=not no_judge,
                repeat=repeat,
            )
        )
    except CatalogCheckFailed as exc:
        typer.echo("Catalog check failed, evaluation aborted:", err=True)
        for error in exc.errors:
            typer.echo(f"  - {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Report written: {report_path} (and the .json next to it)")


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
    no_judge: Annotated[bool, typer.Option("--no-judge", help="Skip the LLM judge.")] = False,
    no_langsmith: Annotated[
        bool, typer.Option("--no-langsmith", help="Do not send LangSmith experiments.")
    ] = False,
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
) -> None:
    """Benchmark candidate models for one task under a spend cap (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    import evals.benchmark as benchmark_module
    from evals.runner import load_manifest

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    configure_logging()
    report = asyncio.run(
        benchmark_module.run_benchmark(
            suite=suite,
            task=task,
            candidates_path=candidates,
            settings=_eval_settings(),
            repeat=repeat,
            budget_usd=budget_usd,
            use_judge=not no_judge,
            use_langsmith=not no_langsmith,
            reference_paths=reference,
            prior_paths=prior,
            results_dir=Path("evals/results"),
            out_dir=out,
        )
    )
    stem = benchmark_module.benchmark_stem(report)
    decision = report.decision
    typer.echo(f"Benchmark written: {out / f'{stem}.md'} (and the .json next to it)")
    typer.echo(
        f"Decision: {decision.choice}, provisional={decision.provisional}, "
        f"meets_cost_target={decision.meets_cost_target}"
    )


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
