"""Hedged model calls: a second identical request when the first is slow (C-52).

The verification calls have a bimodal tail (docs/research/latency.md): they answer in 5 s at the
median and under 20 s 99.5 % of the time, while about 1 % of them never answer and run into the
60 s call timeout, which also throws the question away and costs a regeneration. ``HedgedModel``
wraps a ``StructuredModel``: when a call has not answered after ``after_s``, it sends the same
request again and returns the first valid answer; the slower call is cancelled. This is the
"hedged request" of Dean and Barroso (The Tail at Scale, 2013), fired late enough that it costs
a second request on a small share of the calls only.

Contract:

* the whole call, hedge included, stays within the caller's ``timeout_s``: the hedge gets the
  time left, and a hedge that would get less than ``min_hedge_s`` is not sent;
* a call that fails before ``after_s`` fails as before (no hedge, no retry); once the hedge is
  sent, a failure of one request waits for the other, and the call fails only when both have;
* calls tagged ``batch`` are never hedged: a batch generation call writes several questions and
  is slow by design (C-38);
* the cancelled request gets no end callback, like a call cut by its timeout: ``CostTracker``
  counts it at an unknown cost, and OpenRouter may still bill it. Each hedge logs one
  ``hedge_fired`` line and one ``hedge_settled`` line (who answered, after how long), never any
  content.
"""

import asyncio
import time
from collections.abc import Callable, Coroutine, Sequence
from typing import Any

import structlog
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.llm.port import StructuredModel

logger = structlog.get_logger("quiztonic.llm")

# A hedge with less time than this left before the caller's timeout could not answer anyway.
MIN_HEDGE_S = 5.0
NOT_HEDGED_TAG = "batch"  # see the module contract


def _consume(task: asyncio.Task[Any]) -> None:
    # A cancelled or abandoned request must not log "exception never retrieved".
    if not task.cancelled():
        task.exception()


def _task_tag(tags: Sequence[str]) -> str | None:
    return next((tag for tag in tags if tag.startswith("task:")), None)


class HedgedModel:
    """A ``StructuredModel`` that hedges slow calls of ``inner`` after ``after_s`` seconds."""

    def __init__(
        self,
        inner: StructuredModel,
        *,
        after_s: float,
        min_hedge_s: float = MIN_HEDGE_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.inner = inner
        self.model_id = inner.model_id
        self.after_s = after_s
        self.min_hedge_s = min_hedge_s
        self._clock = clock

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        def call(budget_s: float) -> Coroutine[Any, Any, T]:
            return self.inner.ainvoke(messages, schema, timeout_s=budget_s, tags=tags)

        if NOT_HEDGED_TAG in tags or timeout_s - self.after_s < self.min_hedge_s:
            return await call(timeout_s)
        started = self._clock()
        first = asyncio.ensure_future(call(timeout_s))
        first.add_done_callback(_consume)
        tasks = [first]
        try:
            done, _ = await asyncio.wait({first}, timeout=self.after_s)
            if done:
                return first.result()
            left = timeout_s - (self._clock() - started)
            if left < self.min_hedge_s:
                return await first
            logger.info(
                "hedge_fired",
                model_id=self.model_id,
                task=_task_tag(tags),
                after_ms=round((self._clock() - started) * 1000),
            )
            second = asyncio.ensure_future(call(left))
            second.add_done_callback(_consume)
            tasks.append(second)
            return await self._first_answer(first, second, started, tags)
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()

    async def _first_answer[T: BaseModel](
        self,
        first: asyncio.Future[T],
        second: asyncio.Future[T],
        started: float,
        tags: Sequence[str],
    ) -> T:
        """The first valid answer of the two requests; the original's error when both fail."""
        pending: set[asyncio.Future[T]] = {first, second}
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in (first, second):  # the original first, when both finish together
                if task in done and task.exception() is None:
                    self._settled(tags, started, winner="original" if task is first else "hedge")
                    return task.result()
        self._settled(tags, started, winner="none")
        error = first.exception() or second.exception()
        if error is None:  # unreachable: both requests are done and none answered
            raise RuntimeError("hedged call ended without an answer or an error")
        raise error

    def _settled(self, tags: Sequence[str], started: float, *, winner: str) -> None:
        logger.info(
            "hedge_settled",
            model_id=self.model_id,
            task=_task_tag(tags),
            winner=winner,
            elapsed_ms=round((self._clock() - started) * 1000),
        )
