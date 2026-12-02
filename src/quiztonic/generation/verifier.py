"""Verifier: per-option evidence, the verification call and the aggregation of its verdicts."""

from collections.abc import Sequence

from langchain_core.messages import BaseMessage

from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import Failure, FailureCode, Outcome
from quiztonic.generation.generator import format_passage, target_definition
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import GenerationContext
from quiztonic.generation.schemas import CandidateQuestion, CriterionVerdict, Verification
from quiztonic.llm.prompts import render
from quiztonic.retrieval.index import PassageIndex

EVIDENCE_K = 3


def format_question(candidate: CandidateQuestion) -> str:
    """Render a candidate for the verifier: type, stem, indexed options, declared key."""
    lines = [f"Type: {candidate.type}", f"Stem: {candidate.stem}", "Options:"]
    lines.extend(f"{index}) {option}" for index, option in enumerate(candidate.options))
    lines.append(f"Correct indices: {list(candidate.correct_indices)}")
    lines.append(f"Explanation: {candidate.explanation}")
    return "\n".join(lines)


async def gather_evidence(
    index: PassageIndex,
    document: Document,
    stem: str,
    options: Sequence[str],
    k: int = EVIDENCE_K,
) -> list[str]:
    """Top-``k`` passages of the whole document for each "stem + option" query (§5.3).

    Returns formatted passage blocks, deduplicated, in document order. All queries are
    embedded in one call.
    """
    vectors = await index.embed_many([f"{stem} {option}" for option in options])
    found = {passage_id for vector in vectors for passage_id, _ in index.search(vector, k)}
    return [format_passage(document, p.id) for p in document.passages if p.id in found]


def build_verification_messages(
    document: Document,
    candidate: CandidateQuestion,
    cited_passage_ids: Sequence[str],
    evidence: Sequence[str],
    *,
    difficulty: Difficulty,
    question_type: QuestionType,
) -> list[BaseMessage]:
    """Render the verification prompt for a candidate and its evidence."""
    return render(
        "verification",
        question=format_question(candidate),
        cited_passages="\n\n".join(format_passage(document, pid) for pid in cited_passage_ids),
        evidence="\n\n".join(evidence),
        difficulty=difficulty,
        difficulty_definition=target_definition(difficulty, question_type),
    )


async def verify_candidate(
    ctx: GenerationContext,
    candidate: CandidateQuestion,
    citations: Sequence[Citation],
    *,
    slot: Slot,
) -> Verification:
    """Ask the verification model to judge every option and the four criteria.

    Raises whatever the model raises; the graph turns it into a failed attempt.
    """
    cited_ids = list(dict.fromkeys(citation.passage_id for citation in citations))
    evidence = await gather_evidence(ctx.index, ctx.document, candidate.stem, candidate.options)
    messages = build_verification_messages(
        ctx.document,
        candidate,
        cited_ids,
        evidence,
        difficulty=slot.difficulty,
        question_type=slot.type,
    )
    return await ctx.models.verification.ainvoke(
        messages,
        Verification,
        timeout_s=min(ctx.settings.llm_timeout_s, ctx.deadline.remaining()),
        tags=["task:verification", f"slot:{slot.id}"],
    )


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
