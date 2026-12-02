"""Replay recorded candidates through another verifier model and compare the verdicts."""

from collections import Counter
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel

from evals.report import SuiteReport
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion, Verification
from quiztonic.generation.verifier import aggregate, build_verification_messages, gather_evidence
from quiztonic.llm.port import ModelOutputError, StructuredModel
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
