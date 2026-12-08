"""Replays and checks on stored runs: replay-verifier, retrieval-check, answer-check, key-rules,
blind-solve, plus the hidden stubs of the retired ``eval`` and ``benchmark`` (C-37).
"""

import asyncio
from enum import StrEnum
from pathlib import Path
from typing import Annotated, cast

import typer

from quiztonic.cli.measure import import_evals
from quiztonic.cli.measure.common import (
    SUITE_HELP,
    eval_settings,
    offline_settings,
)
from quiztonic.cli.tracing import LangSmithFlag, command_tracing
from quiztonic.config import ReasoningEffort
from quiztonic.observability.logging import configure_logging

replay_app = typer.Typer()


class DefectKind(StrEnum):
    """Mirrors ``evals.replay.DefectKind`` (``evals`` is imported only when a command runs)."""

    wrong_key = "wrong_key"
    true_distractor = "true_distractor"
    wrong_passage = "wrong_passage"
    uncited_true_distractor = "uncited_true_distractor"


class Difficulty(StrEnum):
    """Mirrors ``quiztonic.domain.options.Difficulty`` for Typer."""

    easy = "easy"
    medium = "medium"
    hard = "hard"


class AnswerCondition(StrEnum):
    """Mirrors ``evals.answer.Condition`` (``evals`` is imported only when a command runs)."""

    options_only = "options_only"
    single_passage = "single_passage"
    cited_sentence = "cited_sentence"
    cited_passages = "cited_passages"
    retrieved_passage = "retrieved_passage"


def refuse_mixed_profiles(
    runs: list[Path], replays: list[Path] | None = None, results_dir: Path = Path("evals/results")
) -> None:
    """Exit 2 before any spend when the runs (and the runs the replays read) do not share one
    request profile (``evals.bench.profiles``) and one document subset (``evals.bench.subsets``):
    they asked different questions, or of different documents."""
    from evals.key_rules import check_inputs_profile

    try:
        check_inputs_profile(runs, replays or [], results_dir)
    except ValueError as exc:
        typer.echo(f"Refused: {exc}", err=True)
        raise typer.Exit(code=2) from None


RETIRED_EVAL = (
    "`quiztonic eval` is retired: the eval suites mini, fiction and long now live in the quality "
    "bench (bench-v1, C-37). Run `quiztonic quality run --tier smoke --budget-usd 0.2` "
    "(or `make quality-smoke`); `--judge`, `--repeat`, `--no-cache` and `--langsmith` work there."
)


RETIRED_BENCHMARK = (
    "`quiztonic benchmark` is retired with the eval suites (C-37). To compare models, run "
    "the quality bench once per configuration (QUIZTONIC_MODELS__GENERATION=... quiztonic quality "
    "run --tier dev --budget-usd 1) and compare the runs with `quiztonic quality compare`."
)


# Hidden stubs for one version: they say where the command went instead of "No such command".
@replay_app.command(
    "eval",
    hidden=True,
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
)
def eval_command() -> None:
    """Retired (C-37): use ``quiztonic quality run --tier smoke``."""
    typer.echo(RETIRED_EVAL, err=True)
    raise typer.Exit(code=2)


@replay_app.command(
    "benchmark",
    hidden=True,
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
)
def benchmark_command() -> None:
    """Retired (C-37): run the quality bench per model, then ``quality compare``."""
    typer.echo(RETIRED_BENCHMARK, err=True)
    raise typer.Exit(code=2)


@replay_app.command("replay-verifier")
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
    suite: Annotated[str, typer.Option(help=SUITE_HELP)] = "bench-v1",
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
    quote_faithfulness: Annotated[
        bool,
        typer.Option(
            "--quote-faithfulness",
            help="Judge faithfulness on the quotes alone (C-50).",
        ),
    ] = False,
    delivered_only: Annotated[
        bool,
        typer.Option("--delivered-only", help="Replay only the delivered questions."),
    ] = False,
    difficulty: Annotated[
        list[Difficulty] | None,
        typer.Option(help="Replay only the questions of this difficulty (repeatable)."),
    ] = None,
    langsmith: LangSmithFlag = False,
) -> None:
    """Replay recorded candidates through another verifier model (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    if full_document and evidence_k is not None:
        raise typer.BadParameter(
            "--full-document replaces retrieved evidence", param_hint="--evidence-k"
        )
    import_evals()
    from evals.candidates import Candidate, apply_candidate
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
    refuse_mixed_profiles(sources)
    configure_logging()
    settings = apply_candidate(
        eval_settings(), "verification", Candidate(model=model, reasoning=reasoning)
    )
    if quote_faithfulness:
        generation = settings.generation.model_copy(update={"quote_faithfulness": True})
        settings = settings.model_copy(update={"generation": generation})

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
                delivered_only=delivered_only,
                difficulties=[level.value for level in difficulty or []],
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


@replay_app.command("retrieval-check")
def retrieval_check_command(
    sources: Annotated[
        list[Path],
        typer.Option("--from", help="Report JSON of a recorded run (repeat for several)."),
    ],
    suite: Annotated[str, typer.Option(help=SUITE_HELP)] = "bench-v1",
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
    import_evals()
    from evals.retrieval import retrieval_stem, run_retrieval_check
    from evals.runner import load_manifest

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    missing = [path for path in [*sources, *oracle] if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--from/--oracle")
    refuse_mixed_profiles(sources)
    configure_logging()
    settings = eval_settings()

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


@replay_app.command("answer-check")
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
    suite: Annotated[str, typer.Option(help=SUITE_HELP)] = "bench-v1",
    out: Annotated[Path, typer.Option(help="Directory of the reports.")] = Path("evals/benchmark"),
    concurrency: Annotated[int, typer.Option(min=1, help="Parallel calls.")] = 10,
    seed: Annotated[int, typer.Option(help="Seed of the option shuffle.")] = 0,
    condition: Annotated[
        list[AnswerCondition] | None,
        typer.Option(
            "--condition",
            help="What the model sees (repeatable). Default: options_only and single_passage; "
            "cited_sentence gives every question its quotes only; cited_passages gives hard "
            "questions all their cited passages (necessity, with single_passage); "
            "retrieved_passage gives every question the passage closest to its stem (level "
            "order).",
        ),
    ] = None,
    langsmith: LangSmithFlag = False,
) -> None:
    """Measure whether delivered questions can be guessed (costs real money)."""
    if budget_usd <= 0:
        raise typer.BadParameter("must be greater than 0", param_hint="--budget-usd")
    import_evals()
    from evals.answer import DEFAULT_CONDITIONS, Condition, report_stem, run_answer_check
    from evals.candidates import Candidate, apply_candidate
    from evals.runner import load_manifest

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    missing = [path for path in sources if not path.is_file()]
    if missing:
        raise typer.BadParameter(f"not a file: {missing[0]}", param_hint="--from")
    refuse_mixed_profiles(sources)
    configure_logging()
    # The answering model is the verification-task model of these settings, so the catalog
    # check below covers the model id given on the command line.
    settings = apply_candidate(
        eval_settings(), "verification", Candidate(model=model, reasoning=reasoning)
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
                conditions=conditions,
                embeddings=wiring.embeddings,
            )

    conditions = cast(
        "list[Condition]", [c.value for c in condition] if condition else list(DEFAULT_CONDITIONS)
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
        f"cited sentence only {metrics.cited_sentence.correct}/{metrics.cited_sentence.total}, "
        f"cost per call {'n/a' if cost is None else f'{cost:.6f} USD'}"
    )


@replay_app.command("key-rules")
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
    import_evals()
    from datetime import date

    from evals.blind import BlindReport, blind_verdicts
    from evals.key_rules import build_key_rules_report, group_runs, load_replays, write_key_rules
    from evals.runner import DATASETS_DIR

    refuse_mixed_profiles(runs, list(dict.fromkeys([*replays, *paired, *whole])), results_dir)
    settings = offline_settings()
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


@replay_app.command("blind-solve")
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
    import_evals()
    from collections import Counter

    from evals.blind import items_from_replay, items_from_runs, run_blind, unique_items
    from evals.key_rules import group_runs, load_replays, replay_sources
    from evals.replay import read_reports, recorded_documents
    from evals.runner import DATASETS_DIR
    from quiztonic.config import model_family

    refuse_mixed_profiles(runs, replays, results_dir)
    configure_logging()
    base = offline_settings() if dry_run else eval_settings()
    family = model_family(model)
    taken = {model_family(base.models.generation), model_family(base.models.verification)}
    if family in taken:
        raise typer.BadParameter(
            f"the solver must not share a family with the generator or the verifier ({family})",
            param_hint="--model",
        )
    grouped = group_runs(runs)
    items = [item for reports in grouped.values() for item in items_from_runs(reports)]
    # The runs behind every item, by suite: the documents are read as these runs read them.
    suite_runs = {suite: [run for _, run in reports] for suite, reports in grouped.items()}
    for _, report, replayed in load_replays(replays, results_dir, base, DATASETS_DIR):
        items += items_from_replay(report, replayed, [k.value for k in all_planted or []])
        _, sources = read_reports(replay_sources(report, results_dir))
        suite_runs.setdefault(report.suite, []).extend(run for _, run in sources)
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
        read = recorded_documents(suite_runs.get(suite, []), ids, suite, base, DATASETS_DIR)
        for document_id, document in read.items():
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
