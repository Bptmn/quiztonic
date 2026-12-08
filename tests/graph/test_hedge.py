"""Hedged verification calls inside the graph (C-52)."""

import asyncio
import time
from collections.abc import Sequence

from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.llm.hedge import HedgedModel
from tests.graph.conftest import GraphRunner
from tests.graph.test_graph import always_pass, always_valid
from tests.support.fakes import ScriptedStructuredModel


class StallsOnce(ScriptedStructuredModel):
    """The first verification call of slot ``s-01`` never answers before its timeout."""

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        if "slot:s-01" in tags and not any("slot:s-01" in t for _, t in self.calls):
            self.calls.append((schema.__name__, list(tags)))
            async with asyncio.timeout(timeout_s):
                await asyncio.sleep(3600)
        return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)


async def test_a_stalled_verification_is_hedged_within_the_graph(run: GraphRunner) -> None:
    verifier = StallsOnce("test/verifier", always_pass)
    started = time.monotonic()
    result = await run(
        gen=always_valid,
        ver=HedgedModel(verifier, after_s=0.05),
        count=2,
        llm_timeout_s=10,
    )
    assert result.report.delivered == 2
    assert time.monotonic() - started < 2  # the hedge answered; nobody waited for the timeout
    # The stall cost neither a failed attempt nor a regeneration of the question.
    assert result.report.attempts == 2
    assert [tags for _, tags in verifier.calls].count(["task:verification", "slot:s-01"]) == 2


async def test_without_a_hedge_the_stall_costs_a_regeneration(run: GraphRunner) -> None:
    """The behaviour the hedge removes: the timeout fails the attempt (``timeout``)."""
    verifier = StallsOnce("test/verifier", always_pass)
    result = await run(gen=always_valid, ver=verifier, count=2, llm_timeout_s=0.2)
    assert result.report.delivered == 2
    assert result.report.attempts == 3
    assert result.report.rejections.get("timeout") == 1
