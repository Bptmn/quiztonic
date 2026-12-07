"""Reproducible shuffle of the answer options at assembly (docs/verification.md#assembly)."""

from collections import Counter
from typing import Literal

from quiztonic.domain.quiz import Citation, Question
from quiztonic.generation.assemble import _question
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import AcceptedQuestion
from quiztonic.generation.schemas import CandidateQuestion

OPTIONS = ["Alpha", "Bravo", "Charlie", "Delta"]


def _accepted(
    n: int,
    *,
    qtype: Literal["single", "multiple"] = "single",
    correct: list[int] | None = None,
    supports: list[int] | None = None,
) -> AcceptedQuestion:
    indices = correct if correct is not None else [0]
    candidate = CandidateQuestion(
        type=qtype,
        stem=f"Question {n} ?",
        options=list(OPTIONS),
        correct_indices=indices,
        explanation="Parce que.",
        citations=[],
    )
    citation = Citation(
        passage_id="p-0001",
        page=None,
        char_start=0,
        char_end=5,
        quote="x" * 5,
        origin="text_layer",
        supports_options=supports if supports is not None else indices,
    )
    return AcceptedQuestion(
        slot=Slot(id=f"s-{n:03d}", zone_id=0, difficulty="medium", type=qtype),
        candidate=candidate,
        citations=[citation],
    )


def _shuffled(n: int, seed: int = 7, **kwargs: object) -> Question:
    return _question(1, _accepted(n, **kwargs), "fr", seed)  # type: ignore[arg-type]


def test_correct_position_is_roughly_uniform() -> None:
    positions = Counter(_shuffled(n).correct_indices[0] for n in range(1, 801))
    for position in range(4):
        assert 0.15 <= positions[position] / 800 <= 0.35, positions


def test_same_seed_and_slot_give_the_same_order() -> None:
    assert _shuffled(3, seed=42).options == _shuffled(3, seed=42).options


def test_different_slots_and_seeds_can_differ() -> None:
    assert len({tuple(_shuffled(n).options) for n in range(1, 30)}) > 1
    assert len({tuple(_shuffled(3, seed=s).options) for s in range(30)}) > 1


def test_content_is_preserved_by_the_shuffle() -> None:
    for n in range(1, 60):
        question = _shuffled(n, correct=[2], supports=[2, 1])
        assert sorted(question.options) == sorted(OPTIONS)
        assert [question.options[i] for i in question.correct_indices] == ["Charlie"]
        support = question.citations[0].supports_options
        assert support == sorted(support)
        assert {question.options[i] for i in support} == {"Charlie", "Bravo"}


def test_multiple_keeps_all_correct_options_sorted() -> None:
    for n in range(1, 60):
        question = _shuffled(n, qtype="multiple", correct=[0, 2])
        assert question.correct_indices == sorted(question.correct_indices)
        assert {question.options[i] for i in question.correct_indices} == {"Alpha", "Charlie"}
