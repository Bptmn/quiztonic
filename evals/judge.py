"""LLM judge of delivered questions, for evaluation only (calibration: N-3, docs/quality-bench.md).

``judge_question`` grades a delivered question in a suite or benchmark run; ``judge_candidate``
grades a candidate as generated and also returns the per-option verdicts, which the calibration
against the bench-v1 reference compares with the reference labels
(``evals.bench.judge_calibration``).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from langchain_core.messages import BaseMessage

from quiztonic.domain.document import Document
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.domain.quiz import Question
from quiztonic.generation.generator import format_passage, target_definition
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion, Verification
from quiztonic.generation.verifier import aggregate, format_question
from quiztonic.llm.port import StructuredModel
from quiztonic.llm.prompts import render, render_text

JUDGE_TIMEOUT_S = 60.0
CRITERIA = (
    "faithfulness",
    "key_exact",
    "distractors_plausible",
    "difficulty_matches",
    "self_contained",
)


@dataclass(frozen=True)
class JudgeVerdict:
    """The judge's grade: one pass flag per criterion, and its status for each option.

    ``key_exact`` is recomputed from the option statuses by the definition of
    docs/product.md#101-definitions: the options judged correct are exactly the key. A key option
    judged not determinable fails it; a distractor judged not determinable does not (since
    2026-12-04: the strict rule, where any undetermined option failed it, disagreed with the
    reference on its least reliable labels, evals/results/bench-v1/JUDGE_CALIBRATION.md).
    ``options`` holds ``correct``, ``incorrect`` or ``not_determinable`` by option index ("" when
    the judge skipped one).
    """

    criteria: dict[str, bool]
    options: list[str]


def judge_messages(
    document: Document,
    candidate: CandidateQuestion,
    *,
    difficulty: Difficulty,
    question_type: QuestionType,
    evidence: Sequence[str],
    prompt: str | None = None,
) -> list[BaseMessage]:
    """The judge prompt for ``candidate``; ``prompt`` replaces ``judge.md`` (offline trials)."""
    cited_ids = list(dict.fromkeys(c.passage_id for c in candidate.citations))
    variables = {
        "question": format_question(candidate),
        "cited_passages": "\n\n".join(format_passage(document, pid) for pid in cited_ids),
        "evidence": "\n\n".join(evidence),
        "difficulty": difficulty,
        "difficulty_definition": target_definition(difficulty, question_type),
    }
    if prompt is None:
        return render("judge", **variables)
    return render_text(prompt, name="judge (candidate)", **variables)


async def judge_candidate(
    model: StructuredModel,
    document: Document,
    candidate: CandidateQuestion,
    *,
    difficulty: Difficulty,
    question_type: QuestionType,
    evidence: Sequence[str],
    prompt: str | None = None,
    timeout_s: float = JUDGE_TIMEOUT_S,
    tags: Sequence[str] = ("task:judge",),
) -> JudgeVerdict:
    """Grade one candidate; raises whatever the model raises."""
    messages = judge_messages(
        document,
        candidate,
        difficulty=difficulty,
        question_type=question_type,
        evidence=evidence,
        prompt=prompt,
    )
    verification = await model.ainvoke(messages, Verification, timeout_s=timeout_s, tags=tags)
    failed = {failure.code for failure in aggregate(candidate, verification).failures}
    statuses = {verdict.index: verdict.status for verdict in verification.options}
    return JudgeVerdict(
        criteria={
            "faithfulness": verification.faithfulness.passed,
            "key_exact": not failed & {"key_exact", "verifier_output_invalid"},
            "distractors_plausible": verification.distractors_plausible.passed,
            "difficulty_matches": verification.difficulty_matches.passed,
            "self_contained": verification.self_contained.passed,
        },
        options=[statuses.get(index, "") for index in range(len(candidate.options))],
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
        citations=[
            CandidateCitation(
                passage_id=c.passage_id, quote=c.quote, supports_options=c.supports_options
            )
            for c in question.citations
        ],
    )
    verdict = await judge_candidate(
        model,
        document,
        candidate,
        difficulty=question.difficulty,
        question_type=question.type,
        evidence=evidence,
    )
    return verdict.criteria
