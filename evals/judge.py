"""LLM judge (UNCALIBRATED: no human labels back it yet, see PRD section 10.1)."""

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Question
from quiztonic.generation.generator import format_passage, target_definition
from quiztonic.generation.schemas import CandidateQuestion, Verification
from quiztonic.generation.verifier import aggregate, format_question
from quiztonic.llm.port import StructuredModel
from quiztonic.llm.prompts import render

JUDGE_TIMEOUT_S = 60.0
CRITERIA = (
    "faithfulness",
    "key_exact",
    "distractors_plausible",
    "difficulty_matches",
    "self_contained",
)


async def judge_question(
    model: StructuredModel, document: Document, question: Question, evidence: list[str]
) -> dict[str, bool]:
    """Grade one delivered question; ``key_exact`` is recomputed from the per-option verdicts."""
    candidate = CandidateQuestion(
        type=question.type,
        stem=question.stem,
        options=question.options,
        correct_indices=question.correct_indices,
        explanation=question.explanation,
        citations=[],
    )
    cited_ids = list(dict.fromkeys(c.passage_id for c in question.citations))
    messages = render(
        "judge",
        question=format_question(candidate),
        cited_passages="\n\n".join(format_passage(document, pid) for pid in cited_ids),
        evidence="\n\n".join(evidence),
        difficulty=question.difficulty,
        difficulty_definition=target_definition(question.difficulty, question.type),
    )
    verification = await model.ainvoke(
        messages, Verification, timeout_s=JUDGE_TIMEOUT_S, tags=["task:judge"]
    )
    failed = {failure.code for failure in aggregate(candidate, verification, strict=True).failures}
    return {
        "faithfulness": verification.faithfulness.passed,
        "key_exact": not failed & {"key_exact", "verifier_output_invalid"},
        "distractors_plausible": verification.distractors_plausible.passed,
        "difficulty_matches": verification.difficulty_matches.passed,
        "self_contained": verification.self_contained.passed,
    }
