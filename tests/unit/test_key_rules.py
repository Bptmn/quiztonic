from datetime import date
from typing import Any, Literal

import pytest

from evals.key_rules import (
    KEY_RULES,
    Judged,
    KeyRulesReport,
    KeyVerdict,
    MissingBlindVerdict,
    candidate_key,
    escalation_on_replays,
    key_passes,
    key_rules_to_markdown,
    needs_blind,
    rules_on_replay,
    simulate_document,
    simulate_suite,
    verdict_from_detail,
    verdict_from_statuses,
)
from evals.replay import OptionRecord, ReplayItem, ReplayMetrics, ReplayOutcome, ReplayReport
from evals.report import AttemptRow, DocumentReport, SlotRecord, build_report
from quiztonic.generation.schemas import (
    CandidateCitation,
    CandidateQuestion,
    CriterionVerdict,
    OptionVerdict,
    Verification,
)
from quiztonic.generation.verifier import aggregate

Status = Literal["correct", "incorrect", "not_determinable"]


def _verdict(expected: set[int], correct: set[int], undetermined: set[int]) -> KeyVerdict:
    return KeyVerdict(
        expected=frozenset(expected),
        judged_correct=frozenset(correct),
        undetermined=frozenset(undetermined),
    )


@pytest.mark.parametrize(
    ("question_type", "verdict", "expected"),
    [
        # strict, lenient, by_type
        ("single", _verdict({0}, {0}, set()), (True, True, True)),
        ("single", _verdict({0}, {0}, {2}), (False, True, True)),  # undetermined distractor
        ("single", _verdict({0}, set(), {0}), (False, False, False)),  # undetermined key
        ("single", _verdict({0}, {0, 1}, set()), (False, False, False)),  # true distractor
        ("single", _verdict({0}, {1}, set()), (False, False, False)),  # wrong key
        ("multiple", _verdict({0, 1}, {0, 1}, {3}), (False, True, False)),
        ("multiple", _verdict({0, 1}, {0, 1}, set()), (True, True, True)),
        ("multiple", _verdict({0, 1}, {0}, {1}), (False, False, False)),
    ],
)
def test_key_passes_by_rule(
    question_type: str, verdict: KeyVerdict, expected: tuple[bool, bool, bool]
) -> None:
    got = tuple(
        key_passes(rule, question_type, verdict) for rule in ("strict", "lenient", "by_type")
    )
    assert got == expected


def test_lenient_blind_asks_the_solver_only_for_undetermined_options() -> None:
    clean = _verdict({0}, {0}, set())
    undetermined = _verdict({0}, {0}, {3})
    assert key_passes("lenient_blind", "single", clean)  # no solver needed
    assert not key_passes("lenient_blind", "single", _verdict({0}, {0, 1}, {3}), True)
    assert key_passes("lenient_blind", "single", undetermined, True)
    assert not key_passes("lenient_blind", "single", undetermined, False)
    with pytest.raises(MissingBlindVerdict):
        key_passes("lenient_blind", "single", undetermined)
    assert needs_blind(undetermined) and not needs_blind(clean)
    assert not needs_blind(_verdict({0}, {0, 1}, {3}))


def _verification(statuses: list[Status]) -> Verification:
    ok = CriterionVerdict(passed=True, rationale="ok")
    return Verification(
        options=[
            OptionVerdict(index=i, status=s, evidence_passage_ids=[], rationale="r")
            for i, s in enumerate(statuses)
        ],
        faithfulness=ok,
        distractors_plausible=ok,
        difficulty_matches=ok,
        self_contained=ok,
    )


def _candidate(key: list[int], question_type: str = "single", stem: str = "Q ?") -> Any:
    return CandidateQuestion(
        type=question_type,  # type: ignore[arg-type]
        stem=stem,
        options=["a", "b", "c", "d"],
        correct_indices=key,
        explanation="e",
        citations=[CandidateCitation(passage_id="p-0001", quote="a", supports_options=key)],
    )


@pytest.mark.parametrize(
    ("key", "statuses"),
    [
        ([0], ["correct", "incorrect", "not_determinable", "incorrect"]),
        ([0], ["not_determinable", "correct", "incorrect", "not_determinable"]),
        ([0, 2], ["correct", "not_determinable", "incorrect", "correct"]),
        ([1], ["correct", "correct", "incorrect", "incorrect"]),
    ],
)
def test_the_key_exact_detail_round_trips_to_the_statuses(
    key: list[int], statuses: list[Status]
) -> None:
    outcome = aggregate(_candidate(key), _verification(statuses), strict=True)
    detail = next(f.detail for f in outcome.failures if f.code == "key_exact")
    by_index = dict(enumerate(statuses))
    assert verdict_from_detail(key, detail) == verdict_from_statuses(key, by_index)


def test_a_passed_key_has_no_detail() -> None:
    assert verdict_from_detail([1], None) == _verdict({1}, {1}, set())


def _row(attempt: int, failures: list[tuple[str, str]], key: list[int] | None = None) -> AttemptRow:
    candidate = None if key is None else _candidate(key, stem=f"Q{attempt} ?").model_dump()
    return AttemptRow(
        attempt=attempt,
        candidate=candidate,
        failures=[{"code": code, "detail": detail} for code, detail in failures],
    )


_UNDETERMINED = ("key_exact", "not determinable: options [2]")
_TRUE_DISTRACTOR = ("key_exact", "verifier disagrees on options [1]")


def _slot(
    slot_id: str,
    status: str,
    attempts: int,
    history: list[AttemptRow],
    replacement_of: str | None = None,
) -> SlotRecord:
    return SlotRecord(
        id=slot_id,
        zone_id=0,
        difficulty="easy",
        type="single",
        status=status,  # type: ignore[arg-type]
        attempts=attempts,
        replacement_of=replacement_of,
        history=history,
    )


def test_simulation_truncates_histories_and_saves_replacements() -> None:
    slots = [
        _slot("s-01", "accepted", 1, []),
        # Rejected only for an undetermined option, then accepted.
        _slot("s-02", "accepted", 2, [_row(1, [_UNDETERMINED], [0])]),
        # Failed: undetermined, then a real disagreement, then a timeout; replaced.
        _slot(
            "s-03",
            "failed",
            3,
            [
                _row(1, [_TRUE_DISTRACTOR], [0]),
                _row(2, [_UNDETERMINED], [0]),
                _row(3, [("timeout", "t")]),
            ],
        ),
        _slot("s-04", "accepted", 2, [_row(1, [("difficulty_matches", "d")], [0])], "s-03"),
        # An undetermined option next to another failure fails under every rule.
        _slot("s-05", "accepted", 2, [_row(1, [_UNDETERMINED, ("self_contained", "x")], [0])]),
    ]
    strict = simulate_document("strict", "d", slots, {})
    assert strict.model_dump() == {
        "initial_slots": 4,
        "first_pass_rejections": 3,
        "attempts": 1 + 2 + 3 + 2 + 2,
        "delivered": 4,
        "blind_calls": 0,
        "missing_blind": 0,
        "relaxed_deliveries": 0,
        "escalations": 0,
        "missing_escalation": 0,
    }
    lenient = simulate_document("lenient", "d", slots, {})
    assert lenient.first_pass_rejections == 2  # s-03 (true distractor) and s-05
    assert lenient.attempts == 1 + 1 + 2 + 2  # s-03 delivers at attempt 2, s-04 never runs
    assert lenient.delivered == 4
    assert lenient.relaxed_deliveries == 2  # s-02 and s-03 deliver an undetermined option


def test_blind_simulation_counts_calls_and_uses_the_verdicts() -> None:
    row = _row(1, [_UNDETERMINED], [0])
    slots = [_slot("s-01", "accepted", 2, [row])]
    assert row.candidate is not None
    key = candidate_key("d", CandidateQuestion.model_validate(row.candidate))
    missing = simulate_document("lenient_blind", "d", slots, {})
    assert (missing.blind_calls, missing.missing_blind, missing.attempts) == (1, 1, 2)
    accepted = simulate_document("lenient_blind", "d", slots, {key: True})
    assert (accepted.blind_calls, accepted.attempts, accepted.first_pass_rejections) == (1, 1, 0)
    rejected = simulate_document("lenient_blind", "d", slots, {key: False})
    assert (rejected.attempts, rejected.first_pass_rejections) == (2, 1)


def test_simulate_suite_measures_the_cost_per_attempt() -> None:
    document = DocumentReport(
        id="d",
        language="fr",
        format="markdown",
        requested=1,
        slots=[_slot("s-01", "accepted", 2, [_row(1, [_UNDETERMINED], [0])])],
        attempts=2,
        delivered=1,
        cost_by_task={"generation": 0.003, "verification": 0.001, "embeddings": 0.0005},
    )
    report = build_report(
        suite="mini",
        day=date(2026, 12, 2),
        config_hash="h",
        models={},
        prompt_versions={},
        documents=[document],
    )
    suite = simulate_suite("mini", [("r1", report)], {}, rules=("strict", "lenient"))
    assert suite.cost_per_attempt_usd == pytest.approx(0.002)
    assert suite.fixed_cost_usd == pytest.approx(0.0005)
    assert suite.rules["strict"].attempts == 2 and suite.rules["lenient"].attempts == 1
    markdown = key_rules_to_markdown(
        KeyRulesReport(
            date="2026-12-02",
            blind_model=None,
            blind_cost_per_call_usd=0.0,
            suites=[suite],
            replays=[],
        )
    )
    row = next(line for line in markdown.splitlines() if "(a) undetermined accepted" in line)
    assert row.startswith("| (a) undetermined accepted | 0 / 1 (0.0")
    assert row.endswith(") | 1 | 1 | 1 | 0 | 0.00250 $ |")


def _replay_item(key: list[int], defect: str | None, accepted: bool, stem: str) -> ReplayItem:
    return ReplayItem(
        source="r",
        document_id="d",
        difficulty="easy",
        type="single",
        candidate=_candidate(key, stem=stem),
        reference_accepted=accepted,
        reference_codes=[] if accepted else ["key_exact"],
        defect=defect,  # type: ignore[arg-type]
    )


def test_escalation_judges_undetermined_attempts_on_the_whole_document() -> None:
    row = _row(1, [_UNDETERMINED], [0])
    slots = [_slot("s-01", "accepted", 2, [row])]
    assert row.candidate is not None
    key = candidate_key("d", CandidateQuestion.model_validate(row.candidate))
    clean = Judged(
        statuses={0: "correct", 1: "incorrect", 2: "incorrect", 3: "incorrect"}, others=frozenset()
    )
    still = Judged(
        statuses={0: "correct", 1: "incorrect", 2: "not_determinable", 3: "incorrect"},
        others=frozenset(),
    )
    escalated = simulate_document("escalate_strict", "d", slots, {}, {key: clean})
    assert (escalated.attempts, escalated.escalations, escalated.first_pass_rejections) == (1, 1, 0)
    assert escalated.relaxed_deliveries == 0  # the kept verdict leaves nothing undetermined
    unknown = simulate_document("escalate_strict", "d", slots, {}, {})
    assert (unknown.attempts, unknown.missing_escalation) == (2, 1)  # the top-3 verdict is kept
    strict = simulate_document("escalate_strict", "d", slots, {}, {key: still})
    lenient = simulate_document("escalate_lenient", "d", slots, {}, {key: still})
    assert (strict.attempts, lenient.attempts, lenient.relaxed_deliveries) == (2, 1, 1)
    blind = simulate_document("escalate_blind", "d", slots, {key: False}, {key: still})
    assert (blind.attempts, blind.blind_calls) == (2, 1)


def _outcome(index: int, statuses: list[str], codes: list[str], stem: str) -> ReplayOutcome:
    return ReplayOutcome(
        item_index=index,
        accepted=not codes,
        codes=codes,
        error=None,
        source="r",
        document_id="d",
        stem=stem,
        reference_codes=[],
        option_verdicts=[
            OptionRecord(index=i, status=s, evidence_passage_ids=[]) for i, s in enumerate(statuses)
        ],
    )


def test_rules_on_replay_groups_outcomes_and_keeps_other_criteria() -> None:
    items = [
        _replay_item([0], None, True, "A ?"),
        _replay_item([0], None, False, "B ?"),
        _replay_item([1], "wrong_key", False, "C ?"),
    ]
    undetermined = ["correct", "incorrect", "not_determinable", "incorrect"]
    outcomes = [
        _outcome(0, undetermined, ["key_exact"], "A ?"),
        _outcome(1, undetermined, ["difficulty_matches", "key_exact"], "B ?"),
        _outcome(
            2, ["correct", "not_determinable", "incorrect", "incorrect"], ["key_exact"], "C ?"
        ),
    ]
    report = ReplayReport(
        date="2026-12-02",
        suite="mini",
        model="m",
        reasoning=None,
        sources=["r"],
        budget_usd=1.0,
        spent_usd=0.0,
        stopped_by_budget=False,
        cost_per_verification_usd=None,
        output_tokens_per_call=None,
        metrics=ReplayMetrics(
            items=3,
            errors=0,
            invalid_outputs=0,
            agreement=None,
            reference_rejected=0,
            caught_by_code={},
            missed_critical=0,
            extra_rejections=0,
            extra_by_code={},
        ),
        outcomes=outcomes,
    )
    key_a = candidate_key("d", items[0].candidate)
    table = rules_on_replay("x", report, items, {key_a: False})
    assert table.groups["reference_accepted"].accepted == {
        "strict": 0,
        "lenient": 1,
        "by_type": 1,
        "lenient_blind": 0,
    }
    assert set(table.groups["reference_rejected"].accepted.values()) == {0}
    assert set(table.groups["wrong_key"].accepted.values()) == {0}
    assert (table.blind_calls, table.missing_blind) == (1, 0)
    assert set(KEY_RULES) == set(table.groups["wrong_key"].accepted)


def test_escalation_on_replays_keeps_the_whole_document_verdict_when_top3_is_undetermined() -> None:
    items = [_replay_item([0], None, False, "A ?"), _replay_item([0], None, True, "B ?")]
    undetermined = ["correct", "incorrect", "not_determinable", "incorrect"]
    clean = ["correct", "incorrect", "incorrect", "incorrect"]
    true_distractor = ["correct", "correct", "incorrect", "incorrect"]

    def report(outcomes: list[ReplayOutcome], evidence: str, cost: float) -> ReplayReport:
        return ReplayReport.model_validate(
            {
                "date": "2026-12-03",
                "suite": "long",
                "model": "m",
                "reasoning": None,
                "sources": ["r"],
                "budget_usd": 1.0,
                "spent_usd": 0.0,
                "stopped_by_budget": False,
                "cost_per_verification_usd": cost,
                "output_tokens_per_call": None,
                "evidence": evidence,
                "metrics": ReplayMetrics(
                    items=2,
                    errors=0,
                    invalid_outputs=0,
                    agreement=None,
                    reference_rejected=1,
                    caught_by_code={},
                    missed_critical=0,
                    extra_rejections=0,
                    extra_by_code={},
                ),
                "outcomes": outcomes,
            }
        )

    top3 = report(
        [_outcome(0, undetermined, ["key_exact"], "A ?"), _outcome(1, clean, [], "B ?")],
        "top3",
        0.001,
    )
    # The whole document settles A, and would wrongly reject B, which top-3 accepted.
    full = report(
        [_outcome(0, clean, [], "A ?"), _outcome(1, true_distractor, ["key_exact"], "B ?")],
        "full",
        0.004,
    )
    table = escalation_on_replays("x", (top3, items), (full, items), {})
    rejected = table.groups["reference_rejected"].accepted
    accepted = table.groups["reference_accepted"].accepted
    assert (rejected["strict"], rejected["full_strict"], rejected["escalate_strict"]) == (0, 1, 1)
    assert (accepted["strict"], accepted["full_strict"], accepted["escalate_strict"]) == (1, 0, 1)
    assert table.escalated == 1 and table.evidence == "top3+full"
    assert table.cost_per_verification_usd["escalate_strict"] == pytest.approx(0.001 + 0.5 * 0.004)
    assert table.cost_per_verification_usd["full_strict"] == 0.004
