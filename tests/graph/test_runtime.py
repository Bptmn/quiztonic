import asyncio

import pytest

from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import AttemptBudget, Deadline, ResultCollector
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.retrieval.index import PassageIndex


def candidate(stem: str, correct: str) -> CandidateQuestion:
    return CandidateQuestion(
        type="single",
        stem=stem,
        options=[correct, "Le noyau", "Le ribosome", "La membrane"],
        correct_indices=[0],
        explanation="",
        citations=[CandidateCitation(passage_id="p-0001", quote="x", supports_options=[0])],
    )


def slot(n: int, zone: int) -> Slot:
    return Slot(id=f"s-{n:02d}", zone_id=zone, difficulty="easy", type="single")


def test_budget_is_strict() -> None:
    b = AttemptBudget(2)
    assert [b.try_acquire() for _ in range(3)] == [True, True, False]
    assert b.used == 2 and b.remaining == 0


def test_budget_reports_usage() -> None:
    b = AttemptBudget(5)
    b.try_acquire()
    assert (b.used, b.remaining) == (1, 4)


def test_budget_rejects_negative_total() -> None:
    with pytest.raises(ValueError, match="negative"):
        AttemptBudget(-1)


def test_deadline_with_fake_clock() -> None:
    t = [100.0]
    d = Deadline(10, clock=lambda: t[0])
    t[0] = 107.5
    assert d.remaining() == pytest.approx(2.5) and not d.expired()
    t[0] = 110.0
    assert d.expired()
    t[0] = 125.0
    assert d.remaining() == pytest.approx(-15.0) and d.expired()


async def test_collector_rejects_near_duplicate(index: PassageIndex) -> None:
    collector = ResultCollector(index)
    q = candidate("Quel organite produit l'énergie de la cellule ?", "La mitochondrie")
    assert await collector.try_accept(slot(1, 0), q, []) is True
    assert await collector.try_accept(slot(2, 1), q.model_copy(), []) is False
    assert [a.slot.id for a in collector.accepted] == ["s-01"]


async def test_collector_accepts_distinct_questions_and_counts_zones(index: PassageIndex) -> None:
    collector = ResultCollector(index)
    first = candidate("Quel organite produit l'énergie de la cellule ?", "La mitochondrie")
    other = candidate("En quelle année commence la Révolution française ?", "En 1789")
    third = candidate("Quelle planète est la plus grande du système solaire ?", "Jupiter")
    assert await collector.try_accept(slot(1, 0), first, []) is True
    assert await collector.try_accept(slot(2, 0), other, []) is True
    assert await collector.try_accept(slot(3, 2), third, []) is True
    assert collector.accepted_per_zone() == {0: 2, 2: 1}
    assert collector.accepted[1].candidate == other


async def test_collector_compares_stem_and_correct_answers_only(index: PassageIndex) -> None:
    collector = ResultCollector(index)
    q = candidate("Quel organite produit l'énergie de la cellule ?", "La mitochondrie")
    other_distractors = q.model_copy(
        update={"options": ["La mitochondrie", "Le cytoplasme", "Le golgi", "La paroi"]}
    )
    assert await collector.try_accept(slot(1, 0), q, [])
    assert await collector.try_accept(slot(2, 0), other_distractors, []) is False


async def test_collector_threshold_is_configurable(index: PassageIndex) -> None:
    lenient = ResultCollector(index, threshold=1.01)
    q = candidate("Quel organite produit l'énergie de la cellule ?", "La mitochondrie")
    assert await lenient.try_accept(slot(1, 0), q, [])
    assert await lenient.try_accept(slot(2, 0), q, [])
    strict = ResultCollector(index, threshold=-1.0)
    other = candidate("En quelle année commence la Révolution française ?", "En 1789")
    assert await strict.try_accept(slot(1, 0), q, [])
    assert await strict.try_accept(slot(2, 0), other, []) is False


async def test_collector_is_safe_under_concurrency(index: PassageIndex) -> None:
    collector = ResultCollector(index)
    q = candidate("Quel organite produit l'énergie de la cellule ?", "La mitochondrie")
    outcomes = await asyncio.gather(*(collector.try_accept(slot(n, 0), q, []) for n in range(5)))
    assert sorted(outcomes) == [False, False, False, False, True]
    assert len(collector.accepted) == 1
