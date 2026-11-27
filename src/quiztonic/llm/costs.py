"""Per-request cost tracking fed by LangChain callbacks and the embeddings adapter."""

from typing import Any
from uuid import UUID

from langchain_core.callbacks import AsyncCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from quiztonic.domain.report import CostBreakdown, TaskUsage

TASK_TAG_PREFIX = "task:"
UNKNOWN_TASK = "unknown"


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
        self._complete = True

    def record(
        self,
        task: str,
        cost_usd: float | None,
        input_tokens: int,
        output_tokens: int,
        *,
        estimated: bool = False,
    ) -> None:
        """Add one call. An unknown cost (``None``) makes the breakdown incomplete.

        ``estimated`` costs count as known: the total stays complete.
        """
        self._calls[task] = self._calls.get(task, 0) + 1
        self._input_tokens[task] = self._input_tokens.get(task, 0) + input_tokens
        self._output_tokens[task] = self._output_tokens.get(task, 0) + output_tokens
        self._cost.setdefault(task, 0.0)
        if cost_usd is None:
            self._complete = False
        else:
            self._cost[task] += cost_usd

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
            total_usd=sum(self._cost.values()), complete=self._complete, by_task=by_task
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
        input_tokens = output_tokens = 0
        generation = response.generations[0][0] if response.generations else None
        if isinstance(generation, ChatGeneration):
            raw_cost = generation.message.response_metadata.get("cost")
            if isinstance(raw_cost, int | float):
                cost = float(raw_cost)
            usage = getattr(generation.message, "usage_metadata", None)
            if usage:
                input_tokens = int(usage.get("input_tokens", 0))
                output_tokens = int(usage.get("output_tokens", 0))
        self.record(task, cost, input_tokens, output_tokens)

    async def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        self._tasks_by_run.pop(run_id, None)
