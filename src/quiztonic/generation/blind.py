"""Blind check of undetermined options (rule (b), docs/verification.md#blind-check).

When the verifier confirms the key but cannot determine a distractor, a model of a third family
reads the stem, the type, the options (shuffled, so the position of the key carries no signal) and
the passages the verifier saw: the cited passages and the evidence, merged in document order. It
never sees the key nor the explanation. It marks every option defensible or not, and the question
passes when no option outside the key is defensible. Measured offline first: ``quiztonic
blind-solve`` (``evals/blind.py``) builds its prompt with the same functions.
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass

from langchain_core.messages import BaseMessage

from quiztonic.domain.document import Document
from quiztonic.domain.options import QuestionType
from quiztonic.domain.quiz import Citation
from quiztonic.generation.generator import format_passage
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import GenerationContext
from quiztonic.generation.schemas import BlindSolution, CandidateQuestion
from quiztonic.llm.port import ModelOutputError
from quiztonic.llm.prompts import render


@dataclass(frozen=True)
class BlindVerdict:
    """The solver's judgement, by original option index."""

    defensible: tuple[int, ...]
    rationales: tuple[str, ...]


def shuffled_order(salt: str, count: int) -> list[int]:
    """``order[shown] = original`` index, drawn with ``random.Random(salt)``."""
    order = list(range(count))
    random.Random(salt).shuffle(order)  # noqa: S311 - reproducible, not security-sensitive
    return order


def blind_decision(defensible: Sequence[int], correct_indices: Sequence[int]) -> bool:
    """Accept when no option outside the key is defensible."""
    return set(defensible) <= set(correct_indices)


def build_blind_messages(
    document: Document,
    *,
    question_type: QuestionType,
    stem: str,
    options: Sequence[str],
    order: Sequence[int],
    passage_ids: Sequence[str],
) -> list[BaseMessage]:
    """Render the blind prompt: options in ``order``, passages in document order, no key."""
    wanted = set(passage_ids)
    shown = [p.id for p in document.passages if p.id in wanted]
    return render(
        "blind",
        question_type=question_type,
        stem=stem,
        options="\n".join(
            f"{shown_index}) {options[original]}" for shown_index, original in enumerate(order)
        ),
        passages="\n\n".join(format_passage(document, pid) for pid in shown),
    )


def read_solution(solution: BlindSolution, order: Sequence[int]) -> BlindVerdict:
    """Map the solver's shown indexes back to the original options.

    Raises ``ModelOutputError`` unless every shown index is judged exactly once.
    """
    shown = sorted(option.index for option in solution.options)
    if shown != list(range(len(order))):
        raise ModelOutputError(f"blind option indexes must be 0-{len(order) - 1} once each")
    rationales = [""] * len(order)
    defensible: list[int] = []
    for option in solution.options:
        original = order[option.index]
        rationales[original] = option.rationale
        if option.defensible:
            defensible.append(original)
    return BlindVerdict(defensible=tuple(sorted(defensible)), rationales=tuple(rationales))


async def blind_check(
    ctx: GenerationContext,
    candidate: CandidateQuestion,
    citations: Sequence[Citation],
    evidence_ids: Sequence[str],
    *,
    slot: Slot,
    attempt: int,
) -> BlindVerdict:
    """Ask the blind model which options are defensible.

    The option order is drawn from the quiz seed, the slot and the attempt, so a run is
    reproducible. Raises whatever the model raises, or ``ModelOutputError`` for unusable
    indexes; the graph turns it into a failed attempt.
    """
    order = shuffled_order(f"{ctx.options.seed}:blind:{slot.id}:{attempt}", len(candidate.options))
    cited = [citation.passage_id for citation in citations]
    messages = build_blind_messages(
        ctx.document,
        question_type=candidate.type,
        stem=candidate.stem,
        options=candidate.options,
        order=order,
        passage_ids=[*cited, *evidence_ids],
    )
    solution = await ctx.models.blind.ainvoke(
        messages,
        BlindSolution,
        timeout_s=min(ctx.settings.blind_timeout_s, ctx.deadline.remaining()),
        tags=["task:blind", f"slot:{slot.id}"],
    )
    return read_solution(solution, order)
