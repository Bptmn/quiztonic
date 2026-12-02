"""Per-request cost tracking fed by LangChain callbacks and the embeddings adapter."""

from typing import Any
from uuid import UUID

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from quiztonic.domain.report import CostBreakdown, TaskUsage

TASK_TAG_PREFIX = "task:"
UNKNOWN_TASK = "unknown"


def openrouter_call_cost(metadata: dict[str, Any]) -> tuple[float | None, float]:
    """Real cost of one OpenRouter call and the part billed directly by the provider.

    ``cost`` is what OpenRouter charges. ``cost_details.upstream_inference_cost`` is what the
    provider charges: on a normal call it is already included in ``cost`` (the two are equal),
    while on a call routed through the operator's own provider key (BYOK) ``cost`` only holds
    OpenRouter's fee, 0 within its free quota. An upstream cost above ``cost`` therefore marks
    a BYOK call, whose real cost is the sum. Returns ``(None, 0.0)`` when no cost is reported.
    """
    raw_cost = metadata.get("cost")
    if not isinstance(raw_cost, int | float):
        return None, 0.0
    cost = float(raw_cost)
    details = metadata.get("cost_details")
    upstream = details.get("upstream_inference_cost") if isinstance(details, dict) else None
    if isinstance(upstream, int | float) and float(upstream) > cost:
        return cost + float(upstream), float(upstream)
    return cost, 0.0


class CostTracker(AsyncCallbackHandler):
    """Aggregates cost and token usage by task for one request.

    ``record`` is synchronous (no ``await``), so concurrent asyncio tasks can call it safely.
    """

    def __init__(self) -> None:
        self._tasks_by_run: dict[UUID, str] = {}
        self._cost: dict[str, float] = {}
        self._input_tokens: dict[str, int] = {}
        self._output_tokens: dict[str, int] = {}
        self._calls: dict[str, int] = {}
        self._provider_billed = 0.0
        self._complete = True

    def record(
        self,
        task: str,
        cost_usd: float | None,
        input_tokens: int,
        output_tokens: int,
        *,
        estimated: bool = False,
        provider_billed_usd: float = 0.0,
    ) -> None:
        """Add one call. An unknown cost (``None``) makes the breakdown incomplete.

        ``estimated`` costs count as known: the total stays complete. ``provider_billed_usd`` is
        the part of ``cost_usd`` that the model provider bills directly (BYOK).
        """
        self._calls[task] = self._calls.get(task, 0) + 1
        self._input_tokens[task] = self._input_tokens.get(task, 0) + input_tokens
        self._output_tokens[task] = self._output_tokens.get(task, 0) + output_tokens
        self._cost.setdefault(task, 0.0)
        if cost_usd is None:
            self._complete = False
        else:
            self._cost[task] += cost_usd
            self._provider_billed += provider_billed_usd

    def breakdown(self) -> CostBreakdown:
        by_task = {
            task: TaskUsage(
                cost_usd=self._cost[task],
                input_tokens=self._input_tokens[task],
                output_tokens=self._output_tokens[task],
                calls=calls,
            )
            for task, calls in self._calls.items()
        }
        return CostBreakdown(
            total_usd=sum(self._cost.values()),
            complete=self._complete,
            by_task=by_task,
            provider_billed_usd=self._provider_billed,
        )

    async def on_chat_model_start(
        self,
        serialized: dict[str, Any],
        messages: list[list[BaseMessage]],
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        task = next(
            (t.removeprefix(TASK_TAG_PREFIX) for t in tags or [] if t.startswith(TASK_TAG_PREFIX)),
            UNKNOWN_TASK,
        )
        self._tasks_by_run[run_id] = task

    async def on_llm_end(
        self,
        response: LLMResult,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        task = self._tasks_by_run.pop(run_id, UNKNOWN_TASK)
        cost: float | None = None
        provider_billed = 0.0
        input_tokens = output_tokens = 0
        generation = response.generations[0][0] if response.generations else None
        if isinstance(generation, ChatGeneration):
            cost, provider_billed = openrouter_call_cost(generation.message.response_metadata)
            usage = getattr(generation.message, "usage_metadata", None)
            if usage:
                input_tokens = int(usage.get("input_tokens", 0))
                output_tokens = int(usage.get("output_tokens", 0))
        self.record(task, cost, input_tokens, output_tokens, provider_billed_usd=provider_billed)

    async def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        self._tasks_by_run.pop(run_id, None)
