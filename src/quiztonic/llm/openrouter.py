"""OpenRouter structured-output adapter, upstream error classification and model wiring.

Timeout contract: ``OpenRouterStructuredModel.ainvoke`` bounds each call with
``asyncio.timeout``. A timeout it raises itself propagates as a plain ``TimeoutError`` (not
``UpstreamUnavailable``) so the graph can count it as a ``timeout`` failure.

Failure contract: every other exception of the model call becomes a domain error, so that one
bad call costs one attempt instead of failing the whole request. ``classify_upstream_error``
maps the known upstream types (any OpenRouter HTTP error, no response, transport errors); any
other exception (for instance the ``ValueError`` that ``langchain_openrouter`` raises when
OpenRouter answers HTTP 200 with an ``error`` body or without choices) becomes
``UpstreamUnavailable``. Only ``_PROGRAMMING_ERRORS`` (a broken installation or a broken
invariant of our own code, which would fail every attempt the same way) propagate unchanged.
"""

import asyncio
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

import httpx
import numpy as np
import structlog
from langchain_core.caches import BaseCache
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_openrouter import ChatOpenRouter
from openrouter.errors import NoResponseError, OpenRouterError
from pydantic import BaseModel, SecretStr, ValidationError

from quiztonic.config import ReasoningEffort, Settings
from quiztonic.domain.errors import CreditLimitReached, QuizTonicError, UpstreamUnavailable
from quiztonic.generation.generator import DIFFICULTY_DEFINITIONS, DIFFICULTY_RUBRIC
from quiztonic.generation.schemas import BlindSolution, CandidateQuestion, Verification
from quiztonic.ingestion.render import encode_png
from quiztonic.llm.catalog import FUNCTION_CALLING_MODELS
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.ocr import OCR_TEMPERATURE, PageTranscription, ocr_messages
from quiztonic.llm.port import ModelOutputError, ModelSet, T
from quiztonic.llm.prompts import render
from quiztonic.llm.upstream import is_credit_limit

logger = structlog.get_logger("quiztonic.llm")

_PROGRAMMING_ERRORS = (ImportError, NameError, NotImplementedError, AssertionError)

GENERATION_TEMPERATURE = 0.7
VERIFICATION_TEMPERATURE = 0.0
JUDGE_TEMPERATURE = 0.0
BLIND_TEMPERATURE = 0.0  # as measured in evals/results/UNDETERMINED.md


def classify_upstream_error(exc: BaseException, model_id: str = "unknown") -> QuizTonicError | None:
    """Map a known upstream failure to a domain error, or ``None`` for any other exception.

    Any OpenRouter HTTP error is ``UpstreamUnavailable``, except a credit limit (402, or 403
    whose message mentions a key or credit limit), which is ``CreditLimitReached``. The detail
    names the HTTP status (when any) and the model id, never the upstream message or secrets.
    """
    if isinstance(exc, OpenRouterError):
        status = exc.status_code
        if is_credit_limit(status, exc.message):
            return CreditLimitReached(f"Model {model_id} returned HTTP {status}.")
        return UpstreamUnavailable(
            f"Model {model_id} returned HTTP {status}.", upstream_status=status
        )
    if isinstance(exc, httpx.TransportError | TimeoutError | NoResponseError):
        return UpstreamUnavailable(f"Request to model {model_id} failed: {type(exc).__name__}.")
    return None


# The finish reasons of a complete answer, as OpenRouter normalizes them: any other one
# (``length``, ``content_filter``, ``error``) means the output was cut or broken.
COMPLETE_FINISH_REASONS = frozenset({"stop", "tool_calls"})
# One call of the --smoke diagnostic: generous, since it reports the duration instead of failing.
SMOKE_TIMEOUT_S = 90


class OpenRouterStructuredModel:
    """``StructuredModel`` backed by ``ChatOpenRouter`` (one client per schema, built lazily).

    ``cache`` is the measurement commands' response cache (DESIGN C-30); the API never sets it.
    With ``require_complete`` (OCR), an answer whose finish reason says it was cut or broken is
    a ``ModelOutputError`` even when it parses: a page cut by ``max_tokens`` lost its end.
    """

    def __init__(
        self,
        *,
        model_id: str,
        api_key: SecretStr,
        temperature: float,
        provider: dict[str, Any],
        max_retries: int = 2,
        reasoning_effort: ReasoningEffort | None = None,
        cache: BaseCache | None = None,
        max_tokens: int | None = None,
        require_complete: bool = False,
    ) -> None:
        self.model_id = model_id
        self._require_complete = require_complete
        self._api_key = api_key
        self._temperature = temperature
        self._provider = provider
        self._max_retries = max_retries
        self._reasoning_effort = reasoning_effort
        self._cache = cache
        # Unset for most tasks (the provider's default). The OCR caps each page so a looping
        # answer stops (C-36); the plain-LLM baseline of the benchmark asks for a whole quiz in
        # one answer and sets it so the answer is not cut short.
        self._max_tokens = max_tokens
        self._runnables: dict[type[Any], Runnable[Any, Any]] = {}
        # Clients at another temperature than the task's own (the OCR's retry), built lazily.
        self._other_temperatures: dict[tuple[type[Any], float], Runnable[Any, Any]] = {}

    def _runnable_for(
        self, schema: type[T], temperature: float | None = None
    ) -> Runnable[Any, Any]:
        if temperature is None or temperature == self._temperature:
            runnable = self._runnables.get(schema)
            if runnable is None:
                runnable = self._runnables[schema] = self._build(schema, self._temperature)
            return runnable
        key = (schema, temperature)
        runnable = self._other_temperatures.get(key)
        if runnable is None:
            runnable = self._other_temperatures[key] = self._build(schema, temperature)
        return runnable

    def _build(self, schema: type[T], temperature: float) -> Runnable[Any, Any]:
        extra: dict[str, Any] = {}
        if self._reasoning_effort is not None:
            extra["reasoning"] = {"effort": self._reasoning_effort}
        if self._cache is not None:
            extra["cache"] = self._cache
        if self._max_tokens is not None:
            extra["max_tokens"] = self._max_tokens
        chat = ChatOpenRouter(
            model_name=self.model_id,
            api_key=self._api_key,
            temperature=temperature,
            max_retries=self._max_retries,
            openrouter_provider=self._provider,
            **extra,
        )
        method: Literal["json_schema", "function_calling"] = (
            "function_calling" if self.model_id in FUNCTION_CALLING_MODELS else "json_schema"
        )
        return chat.with_structured_output(schema, method=method, strict=True, include_raw=True)

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
        callbacks: Sequence[BaseCallbackHandler] = (),
        temperature: float | None = None,
    ) -> T:
        """Call the model; ``temperature`` overrides the task's own for this call only."""
        runnable = self._runnable_for(schema, temperature)
        try:
            async with asyncio.timeout(timeout_s):
                config: RunnableConfig = {"tags": list(tags)}
                if callbacks:
                    config["callbacks"] = list(callbacks)
                result = await runnable.ainvoke(list(messages), config=config)
        except TimeoutError:
            raise
        except _PROGRAMMING_ERRORS:
            raise
        except Exception as exc:
            domain_error = classify_upstream_error(exc, self.model_id) or UpstreamUnavailable(
                f"Model {self.model_id} call failed: {type(exc).__name__}."
            )
            # The exception type only: its message may carry the upstream payload.
            logger.warning(
                "model_call_failed",
                model_id=self.model_id,
                error_type=type(exc).__name__,
                status=getattr(exc, "status_code", None),
                code=domain_error.code,
            )
            raise domain_error from exc
        if self._require_complete:
            raw = result.get("raw")
            finish = getattr(raw, "response_metadata", {}).get("finish_reason")
            if finish is not None and finish not in COMPLETE_FINISH_REASONS:
                raise ModelOutputError(
                    f"Model {self.model_id} stopped its answer early (finish reason {finish})."
                )
        parsed = result.get("parsed")
        if result.get("parsing_error") is not None or parsed is None:
            raise ModelOutputError(
                f"Model {self.model_id} returned output that does not match {schema.__name__}."
            ) from result.get("parsing_error")
        return cast(T, parsed)


def provider_preferences(settings: Settings) -> dict[str, Any]:
    preferences: dict[str, Any] = {"data_collection": settings.openrouter_data_collection}
    if settings.openrouter_zdr:
        preferences["zdr"] = True
    return preferences


def build_model_set(settings: Settings, *, cache: BaseCache | None = None) -> ModelSet:
    """The models of each task; ``cache`` only from the measurement commands (DESIGN C-30)."""
    provider = provider_preferences(settings)

    def build(
        model_id: str,
        temperature: float,
        reasoning_effort: ReasoningEffort | None,
        max_tokens: int | None = None,
        require_complete: bool = False,
    ) -> OpenRouterStructuredModel:
        return OpenRouterStructuredModel(
            model_id=model_id,
            api_key=settings.openrouter_api_key,
            temperature=temperature,
            provider=provider,
            reasoning_effort=reasoning_effort,
            cache=cache,
            max_tokens=max_tokens,
            require_complete=require_complete,
        )

    reasoning = settings.reasoning
    return ModelSet(
        generation=build(settings.models.generation, GENERATION_TEMPERATURE, reasoning.generation),
        verification=build(
            settings.models.verification, VERIFICATION_TEMPERATURE, reasoning.verification
        ),
        judge=build(settings.models.judge, JUDGE_TEMPERATURE, reasoning.judge),
        blind=build(settings.models.blind, BLIND_TEMPERATURE, reasoning.blind),
        ocr=build(
            settings.models.ocr,
            OCR_TEMPERATURE,
            reasoning.ocr,
            settings.ocr.max_output_tokens,
            require_complete=True,
        ),
    )


_SMOKE_PASSAGE = (
    '<passage id="p-0001" page="1">La photosynthèse est le processus par lequel les plantes '
    "vertes convertissent la lumière du soleil, l'eau et le dioxyde de carbone en glucose et en "
    "dioxygène. Elle se déroule dans les chloroplastes, qui contiennent de la chlorophylle."
    "</passage>"
)


@dataclass(frozen=True)
class SmokeResult:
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
    if "--smoke" not in sys.argv[1:]:
        raise SystemExit("usage: python -m quiztonic.llm.openrouter --smoke")
    from langsmith.run_helpers import tracing_context

    # A diagnostic, not a quiz: never traced, whatever LANGSMITH_TRACING says (DESIGN section 14).
    with tracing_context(enabled=False):
        asyncio.run(_smoke())
