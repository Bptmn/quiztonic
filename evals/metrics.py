"""Deterministic metrics of one generated quiz (docs/product.md#101-definitions)."""

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Question
from quiztonic.domain.report import QuizResult


def _correct_is_longest(question: Question) -> bool:
    """The correct option of a single-answer question is (one of) the longest options."""
    longest = max(len(option) for option in question.options)
    return len(question.options[question.correct_indices[0]]) == longest


def deterministic_metrics(result: QuizResult, document: Document) -> dict[str, float]:
    """Metrics recomputed from the result and the ingested document, with no model call.

    ``citations_valid`` is recomputed from the document: a citation counts when its ``quote``
    sits exactly at ``document.text[char_start:char_end]``.
    """
    report = result.report
    citations = [c for q in result.quiz.questions for c in q.citations]
    valid = sum(document.text[c.char_start : c.char_end] == c.quote for c in citations)
    metrics = {
        "citations_valid": valid / len(citations) if citations else 0.0,
        "coverage": report.coverage,
        "delivery_rate": report.delivered / report.requested,
        "first_pass_rejection_rate": report.first_pass_rejections / report.requested,
        "cost_usd": report.cost.total_usd,
        "latency_s": report.latency_ms / 1000,
    }
    if report.delivered > 0:
        metrics["cost_per_delivered_usd"] = report.cost.total_usd / report.delivered
    single = [q for q in result.quiz.questions if q.type == "single"]
    if single:
        metrics["correct_first_option_rate"] = sum(q.correct_indices[0] == 0 for q in single) / len(
            single
        )
        metrics["correct_longest_option_rate"] = sum(_correct_is_longest(q) for q in single) / len(
            single
        )
    return metrics
