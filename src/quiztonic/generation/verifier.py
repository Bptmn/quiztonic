"""Verifier: pure aggregation of the LLM's verdicts into an accept/reject outcome."""

from quiztonic.generation.checks import Failure, FailureCode, Outcome
from quiztonic.generation.schemas import CandidateQuestion, CriterionVerdict, Verification


def aggregate(candidate: CandidateQuestion, verification: Verification) -> Outcome:
    """Combine option verdicts and criteria; the key check is computed here, not by the LLM."""
    indexes = [verdict.index for verdict in verification.options]
    if sorted(indexes) != [0, 1, 2, 3]:
        return Outcome(
            accepted=False,
            failures=[
                Failure(
                    "verifier_output_invalid",
                    f"option verdict indexes must be exactly 0-3 once each, got {indexes}",
                )
            ],
        )
    failures: list[Failure] = []
    judged_correct = {v.index for v in verification.options if v.status == "correct"}
    undetermined = {v.index for v in verification.options if v.status == "not_determinable"}
    expected = set(candidate.correct_indices)
    disagreeing = judged_correct ^ expected
    if disagreeing or undetermined:
        parts: list[str] = []
        if disagreeing:
            parts.append(f"verifier disagrees on options {sorted(disagreeing)}")
        if undetermined:
            parts.append(f"not determinable: options {sorted(undetermined)}")
        failures.append(Failure("key_exact", "; ".join(parts)))
    criteria: list[tuple[FailureCode, CriterionVerdict]] = [
        ("faithfulness", verification.faithfulness),
        ("distractors_plausible", verification.distractors_plausible),
        ("difficulty_matches", verification.difficulty_matches),
        ("self_contained", verification.self_contained),
    ]
    for code, verdict in criteria:
        if not verdict.passed:
            failures.append(Failure(code, verdict.rationale))
    return Outcome(accepted=not failures, failures=failures)
