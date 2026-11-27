"""OpenRouter structured-output adapter, upstream error classification and model wiring.

Timeout contract: ``OpenRouterStructuredModel.ainvoke`` bounds each call with
``asyncio.timeout``. A timeout it raises itself propagates as a plain ``TimeoutError`` (not
``UpstreamUnavailable``) so the graph can count it as a ``timeout`` failure. Every other
upstream failure is mapped by ``classify_upstream_error`` to a domain error.
"""

import asyncio
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, cast

import httpx
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_openrouter import ChatOpenRouter
from openrouter.errors import OpenRouterError
from pydantic import BaseModel, SecretStr, ValidationError

from quiztonic.config import Settings
from quiztonic.domain.errors import CreditLimitReached, QuizTonicError, UpstreamUnavailable
from quiztonic.generation.generator import DIFFICULTY_DEFINITIONS, DIFFICULTY_RUBRIC
from quiztonic.generation.schemas import CandidateQuestion, Verification
from quiztonic.llm.catalog import FUNCTION_CALLING_MODELS
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, ModelSet, T
from quiztonic.llm.prompts import render

_CREDIT_STATUSES = {402, 403}
_UPSTREAM_STATUSES = {401, 408, 429}

GENERATION_TEMPERATURE = 0.7
VERIFICATION_TEMPERATURE = 0.0
JUDGE_TEMPERATURE = 0.0


def classify_upstream_error(exc: BaseException, model_id: str = "unknown") -> QuizTonicError | None:
    """Map an upstream failure to a domain error, or ``None`` if it is not one.

    The detail names the HTTP status (when any) and the model id, never secrets.
    """
    if isinstance(exc, OpenRouterError):
        status = exc.raw_response.status_code
        if status in _CREDIT_STATUSES:
            return CreditLimitReached(f"Model {model_id} returned HTTP {status}.")
        if status in _UPSTREAM_STATUSES or status >= 500:
            return UpstreamUnavailable(f"Model {model_id} returned HTTP {status}.")
        return None
    if isinstance(exc, httpx.TransportError | TimeoutError):
        return UpstreamUnavailable(f"Request to model {model_id} failed: {type(exc).__name__}.")
    return None


class OpenRouterStructuredModel:
    """``StructuredModel`` backed by ``ChatOpenRouter`` (one client per schema, built lazily)."""

    def __init__(
        self,
        *,
        model_id: str,
        api_key: SecretStr,
        temperature: float,
        provider: dict[str, Any],
        max_retries: int = 2,
    ) -> None:
        self.model_id = model_id
        self._api_key = api_key
        self._temperature = temperature
        self._provider = provider
        self._max_retries = max_retries
        self._runnables: dict[type[Any], Runnable[Any, Any]] = {}

    def _runnable_for(self, schema: type[T]) -> Runnable[Any, Any]:
        runnable = self._runnables.get(schema)
        if runnable is None:
            chat = ChatOpenRouter(
                model_name=self.model_id,
                api_key=self._api_key,
                temperature=self._temperature,
                max_retries=self._max_retries,
                openrouter_provider=self._provider,
            )
            method: Literal["json_schema", "function_calling"] = (
                "function_calling" if self.model_id in FUNCTION_CALLING_MODELS else "json_schema"
            )
            runnable = chat.with_structured_output(
                schema, method=method, strict=True, include_raw=True
            )
            self._runnables[schema] = runnable
        return runnable

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
        callbacks: Sequence[BaseCallbackHandler] = (),
    ) -> T:
        runnable = self._runnable_for(schema)
        try:
            async with asyncio.timeout(timeout_s):
                config: RunnableConfig = {"tags": list(tags)}
                if callbacks:
                    config["callbacks"] = list(callbacks)
                result = await runnable.ainvoke(list(messages), config=config)
        except TimeoutError:
            raise
        except Exception as exc:
            domain_error = classify_upstream_error(exc, self.model_id)
            if domain_error is None:
                raise
            raise domain_error from exc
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


def build_model_set(settings: Settings) -> ModelSet:
    provider = provider_preferences(settings)

    def build(model_id: str, temperature: float) -> OpenRouterStructuredModel:
        return OpenRouterStructuredModel(
            model_id=model_id,
            api_key=settings.openrouter_api_key,
            temperature=temperature,
            provider=provider,
        )

    return ModelSet(
        generation=build(settings.models.generation, GENERATION_TEMPERATURE),
        verification=build(settings.models.verification, VERIFICATION_TEMPERATURE),
        judge=build(settings.models.judge, JUDGE_TEMPERATURE),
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
            messages, schema, timeout_s=90, tags=[f"task:{task}"], callbacks=[tracker]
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
    return {
        "generation": (CandidateQuestion, generation),
        "verification": (Verification, render("verification", **verification)),
        "judge": (Verification, render("judge", **verification)),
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
    ):
        schema, messages = cases[task]
        print((await smoke_model(task, model, schema, messages)).line())


if __name__ == "__main__":
    if "--smoke" not in sys.argv[1:]:
        raise SystemExit("usage: python -m quiztonic.llm.openrouter --smoke")
    asyncio.run(_smoke())
