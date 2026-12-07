"""Live diagnostic of the configured models: one small call per task, one line each.

``uv run --env-file .env python -m quiztonic.smoke`` checks, for real and for a few
thousandths of a dollar, that each model answers the structured output of its task and that
OpenRouter returns its cost. It renders the real prompts, so it imports ``generation`` and
lives outside ``llm``, which must not depend on it (the layering in
docs/architecture.md#layering-rule). Never traced (docs/operations.md#5-langsmith-traces).
"""

import asyncio
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from langchain_core.messages import BaseMessage
from pydantic import BaseModel, ValidationError

from quiztonic.config import Settings
from quiztonic.generation.generator import DIFFICULTY_DEFINITIONS, DIFFICULTY_RUBRIC
from quiztonic.generation.schemas import BlindSolution, CandidateQuestion, Verification
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.ocr import PageTranscription, ocr_messages
from quiztonic.llm.openrouter import build_model_set, classify_upstream_error
from quiztonic.llm.prompts import render
from quiztonic.png import encode_png

# One call per task: generous, since the line reports the duration instead of failing.
SMOKE_TIMEOUT_S = 90

# A tiny French document: the prompts are rendered for a French quiz, the product's main case.
_SMOKE_PASSAGE = (
    '<passage id="p-0001" page="1">La photosynthèse est le processus par lequel les plantes '
    "vertes convertissent la lumière du soleil, l'eau et le dioxyde de carbone en glucose et en "
    "dioxygène. Elle se déroule dans les chloroplastes, qui contiennent de la chlorophylle."
    "</passage>"
)


@dataclass(frozen=True)
class SmokeResult:
    """Outcome of one smoke call, printed as one aligned line."""

    task: str
    model_id: str
    outcome: str
    parsed_type: str | None
    cost_present: bool
    cost_usd: float
    elapsed_s: float

    def line(self) -> str:
        return (
            f"{self.task:<12} {self.model_id:<32} {self.outcome:<34} "
            f"parsed={self.parsed_type or '-':<17} "
            f"cost_present={'yes' if self.cost_present else 'no'} cost={self.cost_usd} "
            f"elapsed={self.elapsed_s:.1f}s"
        )


async def smoke_model(
    task: str, model: Any, schema: type[BaseModel], messages: Sequence[BaseMessage]
) -> SmokeResult:
    """Call ``model.ainvoke`` once and report how it went (never raises)."""
    tracker = CostTracker()
    started = time.monotonic()
    outcome = "OK"
    parsed_type: str | None = None
    try:
        parsed = await model.ainvoke(
            messages, schema, timeout_s=SMOKE_TIMEOUT_S, tags=[f"task:{task}"], callbacks=[tracker]
        )
        parsed_type = type(parsed).__name__
    except Exception as exc:
        classified = classify_upstream_error(exc, model.model_id)
        outcome = f"error {type(classified or exc).__name__}"
        if classified is not None:
            outcome += f" ({type(exc).__name__})"
    elapsed = time.monotonic() - started
    breakdown = tracker.breakdown()
    return SmokeResult(
        task=task,
        model_id=model.model_id,
        outcome=outcome,
        parsed_type=parsed_type,
        cost_present=bool(breakdown.by_task) and breakdown.complete,
        cost_usd=breakdown.total_usd,
        elapsed_s=elapsed,
    )


def _smoke_messages() -> dict[str, tuple[type[BaseModel], list[BaseMessage]]]:
    """Expected schema and rendered prompt per task, on the same sample passage."""
    definition = DIFFICULTY_DEFINITIONS["easy"]
    generation = render(
        "generation",
        language="fr",
        question_type="single",
        difficulty="easy",
        difficulty_definition=definition,
        difficulty_rubric=DIFFICULTY_RUBRIC,
        passages=_SMOKE_PASSAGE,
        related_passages="",
        previous_attempt="",
        failures="",
    )
    question = (
        "Stem: Où se déroule la photosynthèse ?\n"
        "Options: 0) Dans les chloroplastes 1) Dans les mitochondries 2) Dans le noyau "
        "3) Dans les ribosomes\nCorrect indices: [0]\n"
        "Explanation: La photosynthèse se déroule dans les chloroplastes."
    )
    verification = {
        "question": question,
        "cited_passages": _SMOKE_PASSAGE,
        "evidence": _SMOKE_PASSAGE,
        "difficulty": "easy",
        "difficulty_definition": definition,
    }
    blind = render(
        "blind",
        question_type="single",
        stem="Où se déroule la photosynthèse ?",
        options="0) Dans les mitochondries\n1) Dans les chloroplastes\n2) Dans le noyau\n"
        "3) Dans les ribosomes",
        passages=_SMOKE_PASSAGE,
    )
    return {
        "generation": (CandidateQuestion, generation),
        "verification": (Verification, render("verification", **verification)),
        "judge": (Verification, render("judge", **verification)),
        "blind": (BlindSolution, blind),
        # A blank page: the model should answer has_text=false.
        "ocr": (PageTranscription, ocr_messages(encode_png(np.full((64, 48), 255, np.uint8)))),
    }


async def _smoke() -> None:
    try:
        # The smoke check needs no client API key hashes; never print the validation error
        # itself, it echoes input values (including the OpenRouter key).
        settings = Settings(api_key_hashes=[])
    except ValidationError as exc:
        fields = ", ".join(str(error["loc"][0]) for error in exc.errors())
        raise SystemExit(f"Invalid settings, check these fields: {fields}") from None
    models = build_model_set(settings)
    cases = _smoke_messages()
    for task, model in (
        ("generation", models.generation),
        ("verification", models.verification),
        ("judge", models.judge),
        ("blind", models.blind),
        ("ocr", models.ocr),
    ):
        schema, messages = cases[task]
        print((await smoke_model(task, model, schema, messages)).line())


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--smoke"]):  # --smoke: the former entry point's flag
        raise SystemExit("usage: python -m quiztonic.smoke")
    from langsmith.run_helpers import tracing_context

    # A diagnostic, not a quiz: never traced, whatever LANGSMITH_TRACING says
    # (docs/operations.md#5-langsmith-traces).
    with tracing_context(enabled=False):
        asyncio.run(_smoke())
