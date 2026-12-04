"""Blind solver for the ``lenient_blind`` key rule (``evals.key_rules``), measured offline.

The product runs the same check in its pipeline (rule (b), ``quiztonic.generation.blind``): this
module reuses its prompt, schema, shuffle and decision, so a replay measures what production does.
A cheap model of another family sees the stem, the options (shuffled per candidate, so the
position of the key carries no signal) and the passages the verifier saw (cited passages and the
top-3 evidence per option, merged in document order), but neither the key nor the explanation.
It marks every option defensible or not. The candidate passes when no option outside the key is
defensible.

Only candidates that ``lenient`` accepts because an option was undetermined are solved: when the
verifier refuted every distractor, the rule does not call the solver.
"""

import hashlib
import json
import time
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import cast

from langchain_core.embeddings import Embeddings
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from evals.key_rules import (
    blind_candidates_from_runs,
    candidate_key,
    needs_blind,
    verdict_from_statuses,
)
from evals.replay import VERIFIER_CODES, ReplayItem, ReplayReport, _usd, run_budgeted
from evals.report import SuiteReport, _pct, _table
from evals.runner import tracked
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import QuestionType
from quiztonic.generation import blind as product
from quiztonic.generation.blind import blind_decision
from quiztonic.generation.schemas import BlindOption, BlindSolution, CandidateQuestion
from quiztonic.generation.verifier import evidence_passage_ids
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

__all__ = ["BlindOption", "BlindSolution", "blind_decision"]


class BlindItem(BaseModel):
    key: str  # evals.key_rules.candidate_key
    origin: str  # "run", "replay", or the planted defect kind
    source: str
    suite: str
    document_id: str
    type: QuestionType
    candidate: CandidateQuestion
    undetermined: list[int]  # options the verifier could not determine


class BlindOutcome(BaseModel):
    key: str
    origin: str
    source: str
    suite: str
    document_id: str
    type: QuestionType
    stem: str
    options: list[str]
    correct_indices: list[int]
    undetermined: list[int]
    defensible: list[int] | None  # original indexes; None when the call failed or was invalid
    rationales: list[str]  # by original index; empty when the call failed
    accepted: bool | None  # no option outside the key is defensible
    error: str | None
    latency_s: float | None = None  # wall time of the call; None in reports before 2026-12-04


class BlindReport(BaseModel):
    date: str
    model: str
    reasoning: str | None
    seed: int
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cost_per_call_usd: float | None
    input_tokens_per_call: float | None
    output_tokens_per_call: float | None
    outcomes: list[BlindOutcome]


def shuffled_order(key: str, seed: int, count: int) -> list[int]:
    """``order[shown] = original`` index, drawn with ``random.Random(f"{seed}:{key}")``."""
    return product.shuffled_order(f"{seed}:{key}", count)


def build_blind_messages(
    document: Document, item: BlindItem, evidence_ids: Sequence[str], order: Sequence[int]
) -> list[BaseMessage]:
    """Render the blind prompt: options in ``order``, cited and evidence passages merged."""
    candidate = item.candidate
    return product.build_blind_messages(
        document,
        question_type=item.type,
        stem=candidate.stem,
        options=candidate.options,
        order=order,
        passage_ids=[*(c.passage_id for c in candidate.citations), *evidence_ids],
    )


async def solve_item(
    model: StructuredModel,
    document: Document,
    index: PassageIndex,
    item: BlindItem,
    *,
    seed: int,
    timeout_s: float,
) -> BlindOutcome:
    candidate = item.candidate
    identity = {
        "key": item.key,
        "origin": item.origin,
        "source": item.source,
        "suite": item.suite,
        "document_id": item.document_id,
        "type": item.type,
        "stem": candidate.stem,
        "options": candidate.options,
        "correct_indices": candidate.correct_indices,
        "undetermined": item.undetermined,
    }
    order = shuffled_order(item.key, seed, len(candidate.options))
    started = time.perf_counter()
    try:
        evidence_ids = await evidence_passage_ids(
            index, document, candidate.stem, candidate.options
        )
        solution = await model.ainvoke(
            build_blind_messages(document, item, evidence_ids, order),
            BlindSolution,
            timeout_s=timeout_s,
            tags=["task:blind", "blind"],
        )
    except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
        return BlindOutcome(
            **identity, defensible=None, rationales=[], accepted=None, error=type(exc).__name__
        )
    latency_s = round(time.perf_counter() - started, 3)
    try:
        verdict = product.read_solution(solution, order)
    except ModelOutputError:
        return BlindOutcome(
            **identity,
            defensible=None,
            rationales=[],
            accepted=None,
            error="invalid_indexes",
            latency_s=latency_s,
        )
    return BlindOutcome(
        **identity,
        defensible=list(verdict.defensible),
        rationales=list(verdict.rationales),
        accepted=blind_decision(verdict.defensible, candidate.correct_indices),
        error=None,
        latency_s=latency_s,
    )


async def run_blind(
    *,
    items: Sequence[BlindItem],
    documents: dict[tuple[str, str], Document],
    model: StructuredModel,
    embeddings: TrackableEmbeddings,
    reasoning: str | None,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    seed: int,
    out_dir: Path,
    today: date | None = None,
) -> BlindReport:
    """Solve ``items`` under a spend cap; ``documents`` is keyed by (suite, document id)."""
    tracker = CostTracker()
    outcomes: dict[int, BlindOutcome] = {}
    with tracked(tracker):
        tracked_embeddings = cast("Embeddings", embeddings.with_tracker(tracker))
        indexes: dict[tuple[str, str], PassageIndex] = {}
        for pair in dict.fromkeys((item.suite, item.document_id) for item in items):
            indexes[pair] = await PassageIndex.build(documents[pair], tracked_embeddings)

        async def run_one(position: int) -> None:
            item = items[position]
            pair = (item.suite, item.document_id)
            outcomes[position] = await solve_item(
                model, documents[pair], indexes[pair], item, seed=seed, timeout_s=timeout_s
            )

        stopped = await run_budgeted(
            len(items), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
        )
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("blind")
    calls = usage.calls if usage else 0
    report = BlindReport(
        date=(today or date.today()).isoformat(),
        model=model.model_id,
        reasoning=reasoning,
        seed=seed,
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        cost_per_call_usd=usage.cost_usd / calls if usage and calls else None,
        input_tokens_per_call=usage.input_tokens / calls if usage and calls else None,
        output_tokens_per_call=usage.output_tokens / calls if usage and calls else None,
        outcomes=[outcomes[i] for i in sorted(outcomes)],
    )
    write_blind_reports(report, out_dir)
    return report


def items_from_runs(reports: Sequence[tuple[str, SuiteReport]]) -> list[BlindItem]:
    """Recorded attempts rejected only for undetermined options."""
    suites = {source: report.suite for source, report in reports}
    return [
        BlindItem(
            key=candidate_key(document_id, candidate),
            origin="run",
            source=source,
            suite=suites[source],
            document_id=document_id,
            type=question_type,
            candidate=candidate,
            undetermined=undetermined,
        )
        for source, document_id, question_type, candidate, undetermined in (
            blind_candidates_from_runs(reports)
        )
    ]


def items_from_replay(
    report: ReplayReport, items: Sequence[ReplayItem], all_planted: Sequence[str] = ()
) -> list[BlindItem]:
    """Replayed items whose only blocking verdict is an undetermined option.

    Items planted with a kind in ``all_planted`` are taken whatever their verdict, to measure how
    often the solver itself finds the planted defect.
    """
    found = []
    for outcome in report.outcomes:
        if outcome.accepted is None or not outcome.option_verdicts:
            continue
        item = items[outcome.item_index]
        statuses = {v.index: v.status for v in outcome.option_verdicts}
        verdict = verdict_from_statuses(item.candidate.correct_indices, statuses)
        forced = item.defect is not None and item.defect in all_planted
        others = set(outcome.codes) & (VERIFIER_CODES - {"key_exact"})
        if not forced and (others or not needs_blind(verdict)):
            continue
        found.append(
            BlindItem(
                key=candidate_key(item.document_id, item.candidate),
                origin=item.defect or "replay",
                source=item.source,
                suite=report.suite,
                document_id=item.document_id,
                type=item.type,
                candidate=item.candidate,
                undetermined=sorted(verdict.undetermined),
            )
        )
    return found


def unique_items(items: Sequence[BlindItem]) -> list[BlindItem]:
    """One item per candidate key, the first one kept."""
    unique: dict[str, BlindItem] = {}
    for item in items:
        unique.setdefault(item.key, item)
    return list(unique.values())


def blind_stem(report: BlindReport) -> str:
    slug = report.model.replace("/", "-") + (f"@{report.reasoning}" if report.reasoning else "")
    keys = "\n".join(sorted(o.key for o in report.outcomes))
    digest = hashlib.sha256(keys.encode()).hexdigest()[:8]
    return f"{report.date}_blind_{slug}_{digest}"


def write_blind_reports(report: BlindReport, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = blind_stem(report)
    payload = json.dumps(
        report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False
    )
    (out_dir / f"{stem}.json").write_text(payload + "\n", encoding="utf-8")
    path = out_dir / f"{stem}.md"
    path.write_text(blind_to_markdown(report), encoding="utf-8")
    return path


def blind_verdicts(reports: Sequence[BlindReport]) -> dict[str, bool]:
    """Candidate key -> accepted, for judged outcomes (a later report wins)."""
    return {
        outcome.key: outcome.accepted
        for report in reports
        for outcome in report.outcomes
        if outcome.accepted is not None
    }


def blind_decisions(reports: Sequence[BlindReport]) -> dict[str, bool | None]:
    """Candidate key -> accepted, or ``None`` when every recorded call for it failed.

    Unlike ``blind_verdicts``, failed calls are kept: in the product a failed blind call fails
    the attempt. A judged outcome wins over a failure; among judged ones, a later report wins.
    """
    decisions: dict[str, bool | None] = {}
    for report in reports:
        for outcome in report.outcomes:
            if outcome.accepted is not None or outcome.key not in decisions:
                decisions[outcome.key] = outcome.accepted
    return decisions


def blind_to_markdown(report: BlindReport) -> str:
    judged = [o for o in report.outcomes if o.accepted is not None]
    by_origin: dict[str, list[BlindOutcome]] = {}
    for outcome in judged:
        by_origin.setdefault(outcome.origin, []).append(outcome)
    errors = len(report.outcomes) - len(judged)
    lines = [
        "# Solveur à l'aveugle",
        "",
        f"- Date : {report.date}",
        f"- Modèle : `{report.model}`",
        f"- Raisonnement : {report.reasoning or 'défaut du modèle'}",
        f"- Graine du mélange des options : {report.seed}",
        f"- Appels : {len(report.outcomes)} (erreurs ou sorties invalides : {errors})",
        f"- Coût total : {_usd(report.spent_usd)}",
        f"- Coût par appel : {_usd(report.cost_per_call_usd)}",
        f"- Plafond : {report.budget_usd:.4f} $ ("
        + ("atteint, interrompu" if report.stopped_by_budget else "non atteint")
        + ")",
        "",
        "Une question passe quand aucune option hors de la clé n'est défendable.",
        "",
        *_table(
            ["Origine", "Jugées", "Acceptées", "Clé jugée défendable"],
            [
                [
                    f"`{origin}`",
                    str(len(rows)),
                    f"{sum(bool(o.accepted) for o in rows)} "
                    f"({_pct(sum(bool(o.accepted) for o in rows) / len(rows))})",
                    str(sum(set(o.correct_indices) <= set(o.defensible or []) for o in rows)),
                ]
                for origin, rows in sorted(by_origin.items())
            ],
        ),
    ]
    return "\n".join(lines)
