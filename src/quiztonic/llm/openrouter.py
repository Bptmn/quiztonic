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
from collections.abc import Sequence
from typing import Any, Literal, cast

import httpx
import structlog
from langchain_core.caches import BaseCache
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatResult
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_openrouter import ChatOpenRouter
from openrouter.errors import NoResponseError, OpenRouterError
from pydantic import BaseModel, SecretStr

from quiztonic.config import ReasoningEffort, Settings
from quiztonic.domain.errors import CreditLimitReached, QuizTonicError, UpstreamUnavailable
from quiztonic.llm.catalog import FUNCTION_CALLING_MODELS
from quiztonic.llm.costs import openrouter_call_cost
from quiztonic.llm.hedge import HedgedModel
from quiztonic.llm.ocr import OCR_TEMPERATURE
from quiztonic.llm.port import ModelOutputError, ModelSet, StructuredModel
from quiztonic.llm.upstream import is_credit_limit

logger = structlog.get_logger("quiztonic.llm")

_PROGRAMMING_ERRORS = (ImportError, NameError, NotImplementedError, AssertionError)

# docs/generation.md#temperatures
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


class CostedChatOpenRouter(ChatOpenRouter):
    """``ChatOpenRouter`` whose messages carry OpenRouter's real cost in ``usage_metadata``.

    ``ChatOpenRouter`` leaves the cost in ``response_metadata``, which LangSmith does not read;
    its price table does not know OpenRouter's model ids either, so every call showed a zero
    cost (docs/research/langsmith.md). LangChain's tracer copies the message's
    ``usage_metadata`` into the LLM run, where LangSmith takes ``total_cost`` as sent
    (C-7, docs/operations.md#5-langsmith-traces). Same serialization id as the parent class, so the
    response cache keys (C-30) do not change.
    """

    @classmethod
    def lc_id(cls) -> list[str]:
        return ChatOpenRouter.lc_id()

    def get_name(self, suffix: str | None = None, *, name: str | None = None) -> str:
        return super().get_name(suffix, name=name or self.name or "ChatOpenRouter")

    def _create_chat_result(self, response: Any) -> ChatResult:
        result = super()._create_chat_result(response)
        for generation in result.generations:
            with_cost(generation.message)
        return result


def with_cost(message: BaseMessage) -> None:
    """Add the call's real cost to the message's ``usage_metadata``, when both are known."""
    if not isinstance(message, AIMessage) or message.usage_metadata is None:
        return
    cost, _ = openrouter_call_cost(message.response_metadata)
    if cost is not None:
        usage = cast("dict[str, Any]", dict(message.usage_metadata))
        usage["total_cost"] = cost
        message.usage_metadata = cast("Any", usage)


class OpenRouterStructuredModel:
    """``StructuredModel`` backed by ``ChatOpenRouter`` (one client per schema, built lazily).

    ``cache`` is the measurement commands' response cache (C-30); the API never sets it.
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
        self, schema: type[BaseModel], temperature: float | None = None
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

    def _build(self, schema: type[BaseModel], temperature: float) -> Runnable[Any, Any]:
        extra: dict[str, Any] = {}
        if self._reasoning_effort is not None:
            extra["reasoning"] = {"effort": self._reasoning_effort}
        if self._cache is not None:
            extra["cache"] = self._cache
        if self._max_tokens is not None:
            extra["max_tokens"] = self._max_tokens
        chat = CostedChatOpenRouter(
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

    async def ainvoke[T: BaseModel](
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
    """The models of each task; ``cache`` only from the measurement commands (C-30)."""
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
            api_key=settings.require_openrouter_key(),
            temperature=temperature,
            provider=provider,
            reasoning_effort=reasoning_effort,
            cache=cache,
            max_tokens=max_tokens,
            require_complete=require_complete,
        )

    reasoning = settings.reasoning
    verification: StructuredModel = build(
        settings.models.verification, VERIFICATION_TEMPERATURE, reasoning.verification
    )
    if settings.generation.verification_hedge_s > 0:  # C-52, C-54
        verification = HedgedModel(verification, after_s=settings.generation.verification_hedge_s)
    return ModelSet(
        generation=build(settings.models.generation, GENERATION_TEMPERATURE, reasoning.generation),
        verification=verification,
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
