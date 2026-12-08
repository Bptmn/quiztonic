"""Final assembly: accepted questions to a quiz, slot results to a generation report
(docs/verification.md#assembly).

Questions and the attempt count come from the run context (collector and budget), so that a
quiz can still be assembled after a hard timeout, when the graph returned no ``results``.
"""

import random
from collections import Counter
from collections.abc import Sequence
from typing import Literal

from quiztonic.domain.errors import CreditLimitReached, NoValidQuestion, UpstreamUnavailable
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.domain.quiz import Citation, Question, Quiz
from quiztonic.domain.report import (
    BlindCheckReport,
    CostBreakdown,
    GenerationReport,
    PartialReason,
    QuizResult,
)
from quiztonic.generation.planner import coverage_at_n
from quiztonic.generation.runtime import AcceptedQuestion, GenerationContext, SlotResult

# Appended to a multiple-answer stem, in the quiz language, so that the learner knows.
MULTIPLE_SUFFIX: dict[Literal["fr", "en"], str] = {
    "fr": " (plusieurs réponses possibles)",
    "en": " (select all that apply)",
}
CREDIT_LIMIT_WARNING = "credit_limit_reached"
# Some question was accepted without the duplicate check, whose embeddings call failed
# (C-44, docs/verification.md#duplicates).
DUPLICATE_CHECK_WARNING = "duplicate_check_skipped"
_DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")
_TYPES: tuple[QuestionType, ...] = ("single", "multiple")


def _shuffle_options(
    accepted: AcceptedQuestion, seed: int
) -> tuple[list[str], list[int], list[Citation]]:
    """Options, key and citations after the seeded per-slot shuffle (supports follow)."""
    candidate = accepted.candidate
    order = list(range(len(candidate.options)))
    # Reproducible, not security-sensitive: same seed and slot give the same order.
    random.Random(f"{seed}:options:{accepted.slot.id}").shuffle(order)  # noqa: S311
    new_index = {old: new for new, old in enumerate(order)}

    def remap(indices: Sequence[int]) -> list[int]:
        return sorted(new_index[i] for i in indices)

    citations = [
        c.model_copy(update={"supports_options": remap(c.supports_options)})
        for c in accepted.citations
    ]
    return [candidate.options[i] for i in order], remap(candidate.correct_indices), citations


def _question(
    number: int, accepted: AcceptedQuestion, language: Literal["fr", "en"], seed: int
) -> Question:
    candidate = accepted.candidate
    options, correct_indices, citations = _shuffle_options(accepted, seed)
    stem = candidate.stem
    if accepted.slot.type == "multiple" and not stem.endswith(MULTIPLE_SUFFIX[language]):
        stem += MULTIPLE_SUFFIX[language]
    return Question(
        id=f"q-{number:02d}",
        type=accepted.slot.type,
        difficulty=accepted.slot.difficulty,
        stem=stem,
        options=options,
        correct_indices=correct_indices,
        explanation=candidate.explanation,
        citations=citations,
    )


def _first_attempt_failed(result: SlotResult) -> bool:
    return result.attempts > 1 or (result.attempts == 1 and result.status == "failed")


def _out_of_time(ctx: GenerationContext) -> bool:
    """The deadline has passed, or too little time is left for another attempt."""
    return ctx.deadline.expired() or ctx.deadline.remaining() < ctx.settings.min_attempt_s


def _models_used(ctx: GenerationContext) -> dict[str, str]:
    """The model of each task; the OCR model only when some page went through OCR."""
    models = {
        "generation": ctx.models.generation.model_id,
        "verification": ctx.models.verification.model_id,
        "blind": ctx.models.blind.model_id,
        "embeddings": ctx.embeddings_model_id,
    }
    stats = ctx.document.stats
    if ctx.models.ocr is not None and (stats.ocr_pages or stats.ocr_failed_pages):
        models["ocr"] = ctx.models.ocr.model_id
    return models


def assemble(
    ctx: GenerationContext,
    results: Sequence[SlotResult],
    *,
    cost: CostBreakdown,
    latency_ms: int,
    request_id: str,
    trace_id: str,
    warnings: list[str],
) -> QuizResult:
    """Build the quiz and its report.

    Questions follow the document: they are ordered by their first citation, and their options
    are shuffled with the seed so that the key's position carries no signal.

    When nothing was delivered, raises ``CreditLimitReached`` if a credit limit was hit, else
    ``UpstreamUnavailable`` if more than half of the attempts hit an upstream error or a model
    timeout, else ``NoValidQuestion`` (including after a hard timeout, where ``results`` is
    empty). A partial quiz cut short by a credit limit carries the ``credit_limit_reached``
    warning.
    """
    attempts = ctx.budget.used
    seed = ctx.options.seed
    if seed is None:  # guaranteed by GenerationContext, narrowed for the type checker
        raise ValueError("options.seed must be resolved before assembly")
    accepted = sorted(ctx.collector.accepted, key=lambda a: (a.citations[0].char_start, a.slot.id))
    questions = [_question(n, a, ctx.language, seed) for n, a in enumerate(accepted, start=1)]
    delivered = len(questions)
    credit_limit = ctx.credit_limit_error
    if delivered == 0:
        if credit_limit is not None:
            raise CreditLimitReached(credit_limit.detail)
        provider_failures = sum(result.upstream_errors for result in results)
        if provider_failures * 2 > attempts:
            raise UpstreamUnavailable(
                f"The model provider failed or timed out on {provider_failures} of {attempts} "
                "attempts."
            )
        if _out_of_time(ctx):
            raise NoValidQuestion(
                f"No question passed verification before the deadline ({attempts} attempts)."
            )
        raise NoValidQuestion(f"No question passed verification after {attempts} attempts.")

    requested = ctx.options.count
    partial_reason: PartialReason | None = None
    if delivered < requested:
        if credit_limit is not None:
            partial_reason = "credit_limit_reached"
        elif _out_of_time(ctx):
            partial_reason = "deadline_exceeded"  # includes the cooperative stop (too little time)
        else:
            partial_reason = "budget_exhausted"

    focus = [p for p in ctx.document.passages if p.id in ctx.focus_ids]
    span = (min(p.start for p in focus), max(p.end for p in focus))
    # docs/product.md#101-definitions: a zone is covered when at least one cited passage lies in it,
    # whichever citation.
    cited_offsets = [c.char_start for q in questions for c in q.citations]
    coverage = coverage_at_n(span, cited_offsets, delivered)
    rejections = Counter(code for result in results for code in result.failures)
    warnings = list(warnings)
    if credit_limit is not None and CREDIT_LIMIT_WARNING not in warnings:
        warnings.append(CREDIT_LIMIT_WARNING)
    if ctx.collector.unchecked and DUPLICATE_CHECK_WARNING not in warnings:
        warnings.append(DUPLICATE_CHECK_WARNING)

    report = GenerationReport(
        requested=requested,
        delivered=delivered,
        by_type={t: sum(q.type == t for q in questions) for t in _TYPES},
        by_difficulty={d: sum(q.difficulty == d for q in questions) for d in _DIFFICULTIES},
        attempts=attempts,
        regenerations=sum(max(result.attempts - 1, 0) for result in results),
        replacements=sum(result.slot.replacement_of is not None for result in results),
        first_pass_rejections=sum(
            _first_attempt_failed(result)
            for result in results
            if result.slot.replacement_of is None
        ),
        rejections=dict(sorted(rejections.items())),
        blind_check=BlindCheckReport(
            checked=sum(result.blind_checks for result in results),
            rejected=rejections.get("blind_defensible", 0),
            failed=sum(result.blind_failures for result in results),
        ),
        coverage=coverage,
        cost=cost,
        latency_ms=latency_ms,
        models=_models_used(ctx),
        seed=seed,
        partial_reason=partial_reason,
        warnings=warnings,
        skipped_pages=ctx.document.stats.skipped_pages,
        damaged_pages=ctx.document.stats.damaged_pages,
        ocr_pages=ctx.document.stats.ocr_pages,
        ocr_failed_pages=ctx.document.stats.ocr_failed_pages,
        request_id=request_id,
        trace_id=trace_id,
    )
    return QuizResult(quiz=Quiz(language=ctx.language, questions=questions), report=report)
