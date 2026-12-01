"""Deterministic metrics of one generated quiz (PRD section 10.1)."""

from quiztonic.domain.document import Document
from quiztonic.domain.report import QuizResult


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
    return metrics
