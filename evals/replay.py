"""Replay recorded candidates through another verifier model and compare the verdicts."""

import asyncio
import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any, cast

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from evals.report import SuiteReport, _pct, _table
from evals.runner import DATASETS_DIR, load_manifest, source_for, tracked
from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion, Verification
from quiztonic.generation.verifier import aggregate, build_verification_messages, gather_evidence
from quiztonic.ingestion.sources import ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

VERIFIER_CODES = frozenset(
    {"faithfulness", "key_exact", "distractors_plausible", "difficulty_matches", "self_contained"}
)
_CRITICAL_CODES = frozenset({"faithfulness", "key_exact"})


class ReplayItem(BaseModel):
    source: str
    document_id: str
    difficulty: Difficulty
    type: QuestionType
    candidate: CandidateQuestion
    reference_accepted: bool
    reference_codes: list[str]


class ReplayOutcome(BaseModel):
    item_index: int
    accepted: bool | None  # None: the replay call failed
    codes: list[str]
    error: str | None


class ReplayMetrics(BaseModel):
    items: int
    errors: int
    agreement: float
    reference_rejected: int
    caught_by_code: dict[str, dict[str, int]]
    missed_critical: int
    extra_rejections: int
    extra_by_code: dict[str, int]


def _question_to_candidate(question: dict[str, Any]) -> CandidateQuestion:
    return CandidateQuestion(
        type=question["type"],
        stem=question["stem"],
        options=question["options"],
        correct_indices=question["correct_indices"],
        explanation=question["explanation"],
        citations=[
            CandidateCitation(
                passage_id=c["passage_id"],
                quote=c["quote"],
                supports_options=c["supports_options"],
            )
            for c in question["citations"]
        ],
    )


def extract_replay_items(reports: Sequence[tuple[str, SuiteReport]]) -> list[ReplayItem]:
    """Replayable candidates of recorded runs, labelled with the reference verdict."""
    items: list[ReplayItem] = []
    for source, report in reports:
        for document in report.documents:
            for slot in document.slots:
                for row in slot.history:
                    if row.candidate is None:
                        continue
                    codes = {failure["code"] for failure in row.failures}
                    verifier = sorted(codes & VERIFIER_CODES)
                    # A duplicate is judged after the verifier accepted the question.
                    if not verifier and codes != {"duplicate"}:
                        continue
                    items.append(
                        ReplayItem(
                            source=source,
                            document_id=document.id,
                            difficulty=slot.difficulty,
                            type=slot.type,
                            candidate=CandidateQuestion.model_validate(row.candidate),
                            reference_accepted=not verifier,
                            reference_codes=verifier,
                        )
                    )
            for question in document.questions:
                items.append(
                    ReplayItem(
                        source=source,
                        document_id=document.id,
                        difficulty=question["difficulty"],
                        type=question["type"],
                        candidate=_question_to_candidate(question),
                        reference_accepted=True,
                        reference_codes=[],
                    )
                )
    return items


async def replay_item(
    model: StructuredModel,
    document: Document,
    index: PassageIndex,
    item: ReplayItem,
    *,
    timeout_s: float,
    item_index: int,
) -> ReplayOutcome:
    """Verify one recorded candidate with ``model``; model failures become an error outcome."""
    candidate = item.candidate
    cited_ids = list(dict.fromkeys(c.passage_id for c in candidate.citations))
    try:
        evidence = await gather_evidence(index, document, candidate.stem, candidate.options)
        messages = build_verification_messages(
            document,
            candidate,
            cited_ids,
            evidence,
            difficulty=item.difficulty,
            question_type=item.type,
        )
        verification = await model.ainvoke(
            messages,
            Verification,
            timeout_s=timeout_s,
            tags=["task:verification", "replay"],
        )
    except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
        return ReplayOutcome(
            item_index=item_index, accepted=None, codes=[], error=type(exc).__name__
        )
    outcome = aggregate(candidate, verification)
    return ReplayOutcome(
        item_index=item_index,
        accepted=outcome.accepted,
        codes=sorted({failure.code for failure in outcome.failures}),
        error=None,
    )


def replay_metrics(items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome]) -> ReplayMetrics:
    """Compare replay verdicts to the reference; errored items count only in ``errors``."""
    errors = 0
    agreed = 0
    reference_rejected = 0
    missed_critical = 0
    extra = 0
    total_by_code: Counter[str] = Counter()
    rejected_by_code: Counter[str] = Counter()
    extra_by_code: Counter[str] = Counter()
    for outcome in outcomes:
        if outcome.accepted is None:
            errors += 1
            continue
        item = items[outcome.item_index]
        agreed += outcome.accepted == item.reference_accepted
        if item.reference_accepted:
            if not outcome.accepted:
                extra += 1
                extra_by_code.update(outcome.codes)
            continue
        reference_rejected += 1
        if outcome.accepted and _CRITICAL_CODES & set(item.reference_codes):
            missed_critical += 1
        for code in item.reference_codes:
            total_by_code[code] += 1
            rejected_by_code[code] += not outcome.accepted
    judged = len(outcomes) - errors
    return ReplayMetrics(
        items=len(items),
        errors=errors,
        agreement=agreed / judged if judged else 0.0,
        reference_rejected=reference_rejected,
        caught_by_code={
            code: {"total": total, "rejected": rejected_by_code[code]}
            for code, total in sorted(total_by_code.items())
        },
        missed_critical=missed_critical,
        extra_rejections=extra,
        extra_by_code=dict(sorted(extra_by_code.items())),
    )


class ReplayReport(BaseModel):
    date: str
    suite: str
    model: str
    reasoning: str | None
    sources: list[str]
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cost_per_verification_usd: float | None
    output_tokens_per_call: float | None
    metrics: ReplayMetrics
    outcomes: list[ReplayOutcome]


def replay_stem(day: date, model: str, reasoning: str | None, source_stems: Sequence[str]) -> str:
    slug = model.replace("/", "-") + (f"@{reasoning}" if reasoning else "")
    digest = hashlib.sha256("\n".join(sorted(source_stems)).encode()).hexdigest()[:8]
    return f"{day.isoformat()}_replay_{slug}_{digest}"


async def run_replay(
    *,
    sources: Sequence[Path],
    suite: str,
    settings: Settings,
    model: StructuredModel,
    embeddings: TrackableEmbeddings,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    out_dir: Path,
    today: date | None = None,
    datasets_dir: Path = DATASETS_DIR,
) -> ReplayReport:
    """Replay the recorded candidates of ``sources`` through ``model`` under a spend cap.

    Items are launched while ``spent + mean cost per finished item`` fits the budget;
    in-flight items finish. The Markdown and JSON reports are written to ``out_dir``.
    """
    stems = [path.stem for path in sources]
    reports = [
        (stem, SuiteReport.model_validate_json(path.read_text(encoding="utf-8")))
        for stem, path in zip(stems, sources, strict=True)
    ]
    items = extract_replay_items(reports)
    entries = {entry.id: entry for entry in load_manifest(suite, datasets_dir)}
    unknown = sorted({item.document_id for item in items} - entries.keys())
    if unknown:
        raise ValueError(f"documents absent from the {suite!r} manifest: {', '.join(unknown)}")

    tracker = CostTracker()
    outcomes: dict[int, ReplayOutcome] = {}
    stopped = False
    finished = 0
    with tracked(tracker):
        tracked_embeddings = cast("Embeddings", embeddings.with_tracker(tracker))
        prepared: dict[str, tuple[Document, PassageIndex]] = {}
        for document_id in dict.fromkeys(item.document_id for item in items):
            document = ingest(
                source_for(entries[document_id], datasets_dir / suite), settings.limits
            )
            prepared[document_id] = (
                document,
                await PassageIndex.build(document, tracked_embeddings),
            )
        semaphore = asyncio.Semaphore(concurrency)

        async def run_one(index: int) -> None:
            nonlocal finished
            item = items[index]
            document, passage_index = prepared[item.document_id]
            try:
                outcomes[index] = await replay_item(
                    model, document, passage_index, item, timeout_s=timeout_s, item_index=index
                )
            finally:
                finished += 1
                semaphore.release()

        tasks: list[asyncio.Task[None]] = []
        for index in range(len(items)):
            await semaphore.acquire()
            spent = tracker.breakdown().total_usd
            if finished and spent + spent / finished > budget_usd:
                semaphore.release()
                stopped = True
                break
            tasks.append(asyncio.create_task(run_one(index)))
        await asyncio.gather(*tasks)

    launched = sorted(outcomes)
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("verification")
    reasoning = settings.reasoning.verification
    report = ReplayReport(
        date=(today or date.today()).isoformat(),
        suite=suite,
        model=settings.models.verification,
        reasoning=reasoning,
        sources=stems,
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        cost_per_verification_usd=usage.cost_usd / usage.calls if usage and usage.calls else None,
        output_tokens_per_call=usage.output_tokens / usage.calls if usage and usage.calls else None,
        metrics=replay_metrics(
            [items[i] for i in launched],
            [outcomes[i].model_copy(update={"item_index": n}) for n, i in enumerate(launched)],
        ),
        outcomes=[outcomes[i] for i in launched],
    )
    write_replay_reports(report, out_dir, total=len(items))
    return report


def write_replay_reports(report: ReplayReport, out_dir: Path, *, total: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = replay_stem(
        date.fromisoformat(report.date), report.model, report.reasoning, report.sources
    )
    (out_dir / f"{stem}.json").write_text(replay_to_json(report), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(replay_to_markdown(report, total=total), encoding="utf-8")


def replay_to_json(report: ReplayReport) -> str:
    return (
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
    )


def _usd(value: float | None) -> str:
    return "n/d" if value is None else f"{value:.6f} $"


def replay_to_markdown(report: ReplayReport, *, total: int) -> str:
    metrics = report.metrics
    lines = [
        f"# Rejeu du vérificateur, suite `{report.suite}`",
        "",
        f"- Date : {report.date}",
        f"- Modèle : `{report.model}`",
        f"- Raisonnement : {report.reasoning or 'défaut du modèle'}",
        "- Sources : " + ", ".join(f"`{s}`" for s in report.sources),
        f"- Éléments rejoués : {len(report.outcomes)} / {total}",
        f"- Erreurs : {metrics.errors}",
        f"- Accord avec la référence : {_pct(metrics.agreement)}",
        f"- Rejets critiques manqués : {metrics.missed_critical}",
        f"- Rejets en plus : {metrics.extra_rejections}",
        f"- Coût total : {_usd(report.spent_usd)}",
        f"- Coût par vérification : {_usd(report.cost_per_verification_usd)}",
        "- Tokens de sortie par appel : "
        + (
            "n/d"
            if report.output_tokens_per_call is None
            else f"{report.output_tokens_per_call:.0f}"
        ),
        f"- Plafond : {report.budget_usd:.4f} $ ("
        + ("atteint, rejeu interrompu" if report.stopped_by_budget else "non atteint")
        + ")",
        "",
        "## Rejets de référence par motif",
        "",
        *_table(
            ["Motif", "Rejets de référence", "Rattrapés"],
            [
                [f"`{code}`", str(c["total"]), str(c["rejected"])]
                for code, c in metrics.caught_by_code.items()
            ],
        ),
    ]
    if metrics.extra_by_code:
        lines += [
            "## Rejets en plus par motif",
            "",
            *_table(
                ["Motif", "Rejets"], [[f"`{k}`", str(v)] for k, v in metrics.extra_by_code.items()]
            ),
        ]
    return "\n".join(lines)
