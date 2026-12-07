"""Generation report returned with every quiz: cost, coverage, rejections, warnings
(docs/api.md#response).

These models are part of the API response, where a class docstring is published as the schema
description: changing one changes the OpenAPI contract, so explanations here are comments.
"""

from typing import Literal

from quiztonic.domain.base import FrozenModel
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.domain.quiz import Quiz

PartialReason = Literal["budget_exhausted", "deadline_exceeded", "credit_limit_reached"]


# Cost and tokens of one task (``generation``, ``verification``, ``ocr``...).
class TaskUsage(FrozenModel):
    cost_usd: float
    input_tokens: int
    output_tokens: int
    calls: int
    # At least one call returned no cost: its cost is tokens times the price read from the
    # OpenRouter catalog (embeddings only today), not what OpenRouter billed.
    estimated: bool = False


# Request cost per task; ``complete`` is False when some call's cost is unknown, so that
# ``total_usd`` is only a lower bound (F-26).
class CostBreakdown(FrozenModel):
    total_usd: float
    complete: bool
    by_task: dict[str, TaskUsage]
    # Part of ``total_usd`` billed directly by the model provider, when the operator routes a
    # model through its own provider key on OpenRouter (BYOK); 0 otherwise.
    provider_billed_usd: float = 0.0


class BlindCheckReport(FrozenModel):
    """Blind check of undetermined options (rule (b)): questions sent, and why it rejected some."""

    checked: int  # candidates sent to the blind solver
    rejected: int  # another option judged defensible (rejection code ``blind_defensible``)
    failed: int  # call failed, timed out or returned unusable output (also a rejection)


class GenerationReport(FrozenModel):
    requested: int
    delivered: int
    by_type: dict[QuestionType, int]
    by_difficulty: dict[Difficulty, int]
    attempts: int
    regenerations: int
    replacements: int
    first_pass_rejections: int
    rejections: dict[str, int]
    blind_check: BlindCheckReport
    coverage: float
    cost: CostBreakdown
    latency_ms: int
    models: dict[str, str]
    seed: int
    partial_reason: PartialReason | None
    warnings: list[str]
    # Pages (PDF pages, slides, images) left out for lack of usable text, and kept PDF pages
    # with a damaged text layer.
    skipped_pages: list[int]
    damaged_pages: list[int]
    # Pages read by OCR, and pages whose OCR failed or ran out of time (F-35, F-17).
    ocr_pages: list[int]
    ocr_failed_pages: list[int]
    request_id: str
    trace_id: str


# The success response of the quiz endpoints: the quiz and how it was made.
class QuizResult(FrozenModel):
    quiz: Quiz
    report: GenerationReport
