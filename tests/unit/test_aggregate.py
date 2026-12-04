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


def test_undetermined_distractor_goes_to_the_blind_check_instead_of_failing_the_key() -> None:
    out = aggregate(question([1]), verdicts(correct={1}, undetermined=frozenset({3, 0})))
    assert out.accepted and out.failures == []
    assert out.undetermined == (0, 3)


def test_undetermined_key_option_still_fails_the_key() -> None:
    out = aggregate(question([0, 1]), verdicts(correct={0}, undetermined=frozenset({1})))
    assert not out.accepted and out.undetermined == ()
    assert out.failures == [
        Failure("key_exact", "verifier disagrees on options [1]; not determinable: options [1]")
    ]


def test_no_blind_check_when_the_key_disagrees_or_another_criterion_fails() -> None:
    wrong_key = aggregate(question([1]), verdicts(correct={2}, undetermined=frozenset({3})))
    assert not wrong_key.accepted and wrong_key.undetermined == ()
    assert wrong_key.failures[0].detail == (
        "verifier disagrees on options [1, 2]; not determinable: options [3]"
    )
    bad = CriterionVerdict(passed=False, rationale="needs the document")
    other = aggregate(
        question([1]), verdicts(correct={1}, undetermined=frozenset({3}), self_contained=bad)
    )
    assert not other.accepted
    assert [f.code for f in other.failures] == ["self_contained"]


def test_strict_rule_kept_for_the_offline_tools() -> None:
    out = aggregate(question([1]), verdicts(correct={1}, undetermined=frozenset({3})), strict=True)
    assert not out.accepted and out.undetermined == ()
    assert out.failures == [Failure("key_exact", "not determinable: options [3]")]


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
