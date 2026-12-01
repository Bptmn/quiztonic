from quiztonic.generation.checks import Failure
from quiztonic.generation.schemas import (
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.generation.verifier import aggregate


def question(key: list[int]) -> CandidateQuestion:
    return CandidateQuestion(
        type="single" if len(key) == 1 else "multiple",
        stem="s",
        options=["a", "b", "c", "d"],
        correct_indices=key,
        explanation="e",
        citations=[],
    )


def verdicts(
    *,
    correct: set[int],
    undetermined: frozenset[int] = frozenset(),
    indexes: tuple[int, ...] = (0, 1, 2, 3),
    **criteria: CriterionVerdict,
) -> Verification:
    def status(i: int) -> str:
        if i in undetermined:
            return "not_determinable"
        return "correct" if i in correct else "incorrect"

    ok = CriterionVerdict(passed=True, rationale="fine")
    return Verification(
        options=[
            OptionVerdict(index=i, status=status(i), evidence_passage_ids=[], rationale="r")  # type: ignore[arg-type]
            for i in indexes
        ],
        faithfulness=criteria.get("faithfulness", ok),
        distractors_plausible=criteria.get("distractors_plausible", ok),
        difficulty_matches=criteria.get("difficulty_matches", ok),
        self_contained=criteria.get("self_contained", ok),
    )


def test_aggregate_all_pass() -> None:
    out = aggregate(question([1]), verdicts(correct={1}))
    assert out.accepted
    assert out.failures == []


def test_aggregate_multiple_key_all_pass() -> None:
    assert aggregate(question([0, 2]), verdicts(correct={2, 0})).accepted


def test_aggregate_key_exact_computed_from_option_verdicts() -> None:
    out = aggregate(question([1]), verdicts(correct={1, 2}))
    assert not out.accepted
    assert out.failures[0].code == "key_exact"
    assert "2" in out.failures[0].detail


def test_aggregate_not_determinable_fails_key() -> None:
    out = aggregate(question([1]), verdicts(correct={1}, undetermined=frozenset({3})))
    assert not out.accepted
    assert out.failures[0].code == "key_exact"
    assert "3" in out.failures[0].detail


def test_aggregate_criterion_failure_keeps_rationale() -> None:
    bad = CriterionVerdict(passed=False, rationale="distractors are silly")
    out = aggregate(question([1]), verdicts(correct={1}, distractors_plausible=bad))
    assert not out.accepted
    assert out.failures == [Failure("distractors_plausible", "distractors are silly")]


def test_aggregate_returns_all_failures_key_first() -> None:
    bad = CriterionVerdict(passed=False, rationale="no")
    out = aggregate(
        question([1]),
        verdicts(correct={0}, self_contained=bad, faithfulness=bad, difficulty_matches=bad),
    )
    assert [f.code for f in out.failures] == [
        "key_exact",
        "faithfulness",
        "difficulty_matches",
        "self_contained",
    ]


def test_aggregate_invalid_option_indexes() -> None:
    for indexes in ((0, 1, 2), (0, 1, 2, 2), (1, 2, 3, 4), (0, 1, 2, 3, 3)):
        out = aggregate(question([1]), verdicts(correct={1}, indexes=indexes))
        assert not out.accepted
        assert [f.code for f in out.failures] == ["verifier_output_invalid"]


def test_key_exact_detail_names_each_option_with_the_verifier_rationale() -> None:
    verification = verdicts(correct={1}, undetermined=frozenset({2}))
    options = [
        o.model_copy(update={"rationale": "the passages never date it"}) if o.index == 2 else o
        for o in verification.options
    ]
    out = aggregate(question([1]), verification.model_copy(update={"options": options}))
    detail = out.failures[0].detail
    assert out.failures[0].code == "key_exact"
    assert 'option 2 "c": verifier says not_determinable, declared incorrect: ' in detail
    assert "the passages never date it" in detail
