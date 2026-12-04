from collections.abc import Sequence
from typing import Literal

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from evals.judge import judge_question
from evals.metrics import deterministic_metrics
from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Citation, Question, Quiz
from quiztonic.domain.report import BlindCheckReport, CostBreakdown, GenerationReport, QuizResult
from quiztonic.generation.schemas import Verification
from tests.graph.conftest import SECTIONS, ingest_markdown, markdown_course
from tests.graph.test_graph import verdict
from tests.support.fakes import ScriptedStructuredModel

DOCUMENT = ingest_markdown(markdown_course(SECTIONS))


def _citation(document: Document, start: int, end: int, *, quote: str | None = None) -> Citation:
    return Citation(
        passage_id=document.passages[0].id,
        page=None,
        char_start=start,
        char_end=end,
        quote=document.text[start:end] if quote is None else quote,
        origin="text_layer",
        supports_options=[0],
    )


def _question(citations: list[Citation]) -> Question:
    return Question(
        id="q-01",
        type="single",
        difficulty="medium",
        stem="Quelle est la bonne réponse ?",
        options=["A", "B", "C", "D"],
        correct_indices=[0],
        explanation="Parce que.",
        citations=citations,
    )


def _result(questions: list[Question], *, requested: int, first_pass: int) -> QuizResult:
    report = GenerationReport(
        requested=requested,
        delivered=len(questions),
        by_type={"single": len(questions), "multiple": 0},
        by_difficulty={"easy": 0, "medium": len(questions), "hard": 0},
        attempts=requested + first_pass,
        regenerations=first_pass,
        replacements=0,
        first_pass_rejections=first_pass,
        rejections={},
        blind_check=BlindCheckReport(checked=0, rejected=0, failed=0),
        coverage=0.75,
        cost=CostBreakdown(total_usd=0.042, complete=True, by_task={}),
        latency_ms=12_500,
        models={},
        seed=1,
        partial_reason="budget_exhausted" if len(questions) < requested else None,
        warnings=[],
        skipped_pages=[],
        damaged_pages=[],
        ocr_pages=[],
        ocr_failed_pages=[],
        request_id="r",
        trace_id="t",
    )
    return QuizResult(quiz=Quiz(language="fr", questions=questions), report=report)


def test_deterministic_metrics_on_known_result() -> None:
    good = _citation(DOCUMENT, 0, 20)
    bad = _citation(DOCUMENT, 30, 60, quote="not the text at this span")
    questions = [_question([good, bad]), _question([good]), _question([good])]
    metrics = deterministic_metrics(_result(questions, requested=4, first_pass=1), DOCUMENT)
    assert metrics == {
        "citations_valid": 0.75,  # 3 of 4 citations
        "coverage": 0.75,
        "delivery_rate": 0.75,
        "first_pass_rejection_rate": 0.25,
        "cost_usd": 0.042,
        "latency_s": 12.5,
        "cost_per_delivered_usd": 0.014,  # 0.042 over 3 delivered questions
        "correct_first_option_rate": 1.0,  # option A is correct in each helper question
        "correct_longest_option_rate": 1.0,  # all options have the same length (tie)
    }


def test_citations_valid_is_half_with_one_false_citation_out_of_two() -> None:
    questions = [_question([_citation(DOCUMENT, 0, 20), _citation(DOCUMENT, 5, 9, quote="x")])]
    metrics = deterministic_metrics(_result(questions, requested=1, first_pass=0), DOCUMENT)
    assert metrics["citations_valid"] == 0.5


def _judge_for(
    question: Question, *, wrong_option: int | None, failing: Sequence[str] = ()
) -> ScriptedStructuredModel:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        base = verdict(messages, failing=failing)
        if wrong_option is None:
            return base
        options = [
            o.model_copy(update={"status": "correct"}) if o.index == wrong_option else o
            for o in base.options
        ]
        return Verification(**{**base.model_dump(), "options": options})

    return ScriptedStructuredModel("test/judge", script)


async def test_judge_recomputes_key_exact() -> None:
    question = _question([_citation(DOCUMENT, 0, 20)])
    agreeing = await judge_question(
        _judge_for(question, wrong_option=None), DOCUMENT, question, ["<passage/>"]
    )
    assert agreeing == {
        "faithfulness": True,
        "key_exact": True,
        "distractors_plausible": True,
        "difficulty_matches": True,
        "self_contained": True,
    }
    # The judge marks option 2 (outside the declared key) as correct: key_exact is False.
    disagreeing = await judge_question(
        _judge_for(question, wrong_option=2), DOCUMENT, question, ["<passage/>"]
    )
    assert disagreeing["key_exact"] is False and disagreeing["faithfulness"] is True


async def test_judge_reports_failed_criteria() -> None:
    question = _question([_citation(DOCUMENT, 0, 20)])
    verdicts = await judge_question(
        _judge_for(question, wrong_option=None, failing=("self_contained",)),
        DOCUMENT,
        question,
        [],
    )
    assert verdicts["self_contained"] is False and verdicts["key_exact"] is True


async def test_judge_prompt_carries_the_shared_target_definition() -> None:
    from quiztonic.generation.generator import DIFFICULTY_DEFINITIONS, DIFFICULTY_RUBRIC

    seen: list[Sequence[BaseMessage]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        seen.append(messages)
        return verdict(messages)

    question = _question([_citation(DOCUMENT, 0, 20)])
    await judge_question(ScriptedStructuredModel("test/judge", script), DOCUMENT, question, [])
    (messages,) = seen
    assert DIFFICULTY_RUBRIC not in str(messages[0].content)
    definition = DIFFICULTY_DEFINITIONS["medium"]
    assert f"medium: {definition}" in str(messages[0].content)
    assert f"medium ({definition})" in str(messages[1].content)


async def test_judge_prompt_states_the_easy_multiple_note() -> None:
    from quiztonic.generation.generator import target_definition

    seen: list[Sequence[BaseMessage]] = []

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel:
        seen.append(messages)
        return verdict(messages)

    question = _question([_citation(DOCUMENT, 0, 20)]).model_copy(
        update={"type": "multiple", "difficulty": "easy", "correct_indices": [0, 1]}
    )
    await judge_question(ScriptedStructuredModel("test/judge", script), DOCUMENT, question, [])
    (messages,) = seen
    assert f"easy ({target_definition('easy', 'multiple')})" in str(messages[1].content)


def test_cost_per_delivered_metric_only_when_something_is_delivered() -> None:
    questions = [_question([_citation(DOCUMENT, 0, 20)]), _question([_citation(DOCUMENT, 0, 20)])]
    metrics = deterministic_metrics(_result(questions, requested=2, first_pass=0), DOCUMENT)
    assert metrics["cost_per_delivered_usd"] == 0.021
    empty = deterministic_metrics(_result([], requested=2, first_pass=0), DOCUMENT)
    assert "cost_per_delivered_usd" not in empty


def _typed_question(
    options: list[str], correct: list[int], qtype: Literal["single", "multiple"] = "single"
) -> Question:
    return _question([_citation(DOCUMENT, 0, 20)]).model_copy(
        update={"options": options, "correct_indices": correct, "type": qtype}
    )


def test_bias_metrics_cover_single_questions_only() -> None:
    questions = [
        _typed_question(["court", "le plus long ici", "mid", "xx"], [0]),  # first, not longest
        _typed_question(["a", "bb", "ccc", "dddd"], [3]),  # last, longest
        _typed_question(["aa", "aa", "b", "c"], [1]),  # tie for longest, not first
        _typed_question(["a", "bb", "c", "d"], [1]),  # not first, longest
        _typed_question(["zz", "y", "x", "w"], [0, 1], "multiple"),  # ignored
    ]
    metrics = deterministic_metrics(_result(questions, requested=5, first_pass=0), DOCUMENT)
    assert metrics["correct_first_option_rate"] == 0.25
    assert metrics["correct_longest_option_rate"] == 0.75


def test_bias_metrics_are_omitted_without_single_question() -> None:
    questions = [_typed_question(["a", "b", "c", "d"], [0, 1], "multiple")]
    metrics = deterministic_metrics(_result(questions, requested=1, first_pass=0), DOCUMENT)
    assert "correct_first_option_rate" not in metrics
    assert "correct_longest_option_rate" not in metrics
