"""Verifier: per-option evidence, the verification call and the aggregation of its verdicts.

The verifier (a model of another family than the generator) judges each option on its own; the
code, not the model, then decides whether the declared key holds
(docs/verification.md#aggregation-in-code).
"""

from collections.abc import Sequence

from langchain_core.messages import BaseMessage

from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.domain.quiz import OPTION_COUNT, Citation
from quiztonic.generation.checks import Failure, FailureCode, Outcome
from quiztonic.generation.generator import format_passage, target_definition
from quiztonic.generation.planner import Slot
from quiztonic.generation.runtime import GenerationContext
from quiztonic.generation.schemas import CandidateQuestion, CriterionVerdict, Verification
from quiztonic.llm.prompts import fragment, render, with_system_section, with_user_section
from quiztonic.retrieval.index import PassageIndex

# Passages retrieved per option ("stem + option"), so that the verifier also sees the passages
# that could make a distractor true, not only the ones the generator cited
# (docs/retrieval.md#three-uses-of-search).
EVIDENCE_K = 3


def format_question(candidate: CandidateQuestion) -> str:
    """Render a candidate for the verifier: type, stem, indexed options, declared key."""
    lines = [f"Type: {candidate.type}", f"Stem: {candidate.stem}", "Options:"]
    lines.extend(f"{index}) {option}" for index, option in enumerate(candidate.options))
    lines.append(f"Correct indices: {list(candidate.correct_indices)}")
    lines.append(f"Explanation: {candidate.explanation}")
    return "\n".join(lines)


def format_quotes(candidate: CandidateQuestion) -> str:
    """The quotes as the learner sees them, with their passage and the options they support."""
    lines = ["Quotes shown to the learner (passage id, options supported, quote):"]
    lines.extend(
        f"- [{citation.passage_id}] options {list(citation.supports_options)}: «{citation.quote}»"
        for citation in candidate.citations
    )
    return "\n".join(lines)


async def evidence_passage_ids(
    index: PassageIndex,
    document: Document,
    stem: str,
    options: Sequence[str],
    k: int = EVIDENCE_K,
) -> list[str]:
    """Top-``k`` passages of the whole document for each "stem + option" query
    (docs/retrieval.md#three-uses-of-search).

    Returns passage ids, deduplicated, in document order. All queries are embedded in one call.
    """
    vectors = await index.embed_many([f"{stem} {option}" for option in options])
    found = {passage_id for vector in vectors for passage_id, _ in index.search(vector, k)}
    return [p.id for p in document.passages if p.id in found]


async def gather_evidence(
    index: PassageIndex,
    document: Document,
    stem: str,
    options: Sequence[str],
    k: int = EVIDENCE_K,
) -> list[str]:
    """The evidence passages of ``evidence_passage_ids``, as formatted passage blocks."""
    ids = await evidence_passage_ids(index, document, stem, options, k)
    return [format_passage(document, pid) for pid in ids]


def build_verification_messages(
    document: Document,
    candidate: CandidateQuestion,
    cited_passage_ids: Sequence[str],
    evidence: Sequence[str],
    *,
    difficulty: Difficulty,
    question_type: QuestionType,
    quote_faithfulness: bool = False,
) -> list[BaseMessage]:
    """Render the verification prompt for a candidate and its evidence.

    ``quote_faithfulness`` (C-50) lists the quotes after the evidence and has the verifier
    judge faithfulness (a) on them alone (``prompts/verification_quotes.md``).
    """
    messages = render(
        "verification",
        question=format_question(candidate),
        cited_passages="\n\n".join(format_passage(document, pid) for pid in cited_passage_ids),
        evidence="\n\n".join(evidence),
        difficulty=difficulty,
        difficulty_definition=target_definition(difficulty, question_type),
    )
    if not quote_faithfulness:
        return messages
    messages = with_system_section(messages, fragment("verification_quotes"))
    return with_user_section(messages, format_quotes(candidate))


async def verify_candidate(
    ctx: GenerationContext,
    candidate: CandidateQuestion,
    citations: Sequence[Citation],
    *,
    slot: Slot,
    evidence_ids: Sequence[str] | None = None,
) -> Verification:
    """Ask the verification model to judge every option and the four criteria.

    ``evidence_ids`` are the evidence passages when already gathered (``evidence_passage_ids``).
    Raises whatever the model raises; the graph turns it into a failed attempt.
    """
    cited_ids = list(dict.fromkeys(citation.passage_id for citation in citations))
    if evidence_ids is None:
        evidence_ids = await evidence_passage_ids(
            ctx.index, ctx.document, candidate.stem, candidate.options
        )
    messages = build_verification_messages(
        ctx.document,
        candidate,
        cited_ids,
        [format_passage(ctx.document, pid) for pid in evidence_ids],
        difficulty=slot.difficulty,
        question_type=slot.type,
        quote_faithfulness=ctx.settings.quote_faithfulness,
    )
    return await ctx.models.verification.ainvoke(
        messages,
        Verification,
        timeout_s=min(ctx.settings.llm_timeout_s, ctx.deadline.remaining()),
        tags=["task:verification", f"slot:{slot.id}"],
    )


def aggregate(
    candidate: CandidateQuestion, verification: Verification, *, strict: bool = False
) -> Outcome:
    """Combine option verdicts and criteria; the key check is computed here, not by the LLM.

    The key passes when the options judged correct are exactly the declared key (rule (b), C-26,
    docs/verification.md#aggregation-in-code): a distractor the verifier could not determine does
    not reject the question by itself, it is returned in ``Outcome.undetermined`` for the blind
    check. A key option it could not determine is not judged correct, so it still fails the key.
    ``strict`` is the pre-C-26 rule, used by the offline tools to stay comparable with their
    earlier reports: any undetermined option fails the key and ``undetermined`` stays empty.
    """
    indexes = [verdict.index for verdict in verification.options]
    if sorted(indexes) != list(range(OPTION_COUNT)):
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
    if disagreeing or (strict and undetermined):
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
    pending = () if strict or disagreeing else tuple(sorted(undetermined))
    return Outcome(accepted=not failures, failures=failures, undetermined=pending)
