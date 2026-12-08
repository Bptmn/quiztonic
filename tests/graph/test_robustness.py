"""Deadline, duplicate-check and replacement edge cases of the graph (review of 2026-12-04)."""

import asyncio
from collections.abc import Sequence

import pytest
import structlog
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.domain.errors import NoValidQuestion, UpstreamUnavailable
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones
from quiztonic.generation.schemas import CandidateBatch
from quiztonic.llm.port import ModelOutputError
from tests.graph.conftest import FakeClock, GraphRunner, finish
from tests.graph.test_blind_check import undetermined_distractor
from tests.graph.test_graph import (
    Outcome,
    always_pass,
    always_valid,
    valid_but_clock_jumps,
    valid_except_in,
    valid_only_for_slots,
)
from tests.support.fakes import Script


class DeadlineBound:
    """Model double that honours ``timeout_s`` like the real adapter's ``asyncio.timeout``.

    A call given no time at all fails at once with ``TimeoutError``; ``hang_s`` makes the call
    hang for that long on the fake clock (capped by ``timeout_s``), then time out.
    """

    def __init__(
        self, model_id: str, script: Script, clock: FakeClock, hang_s: float | None = None
    ) -> None:
        self.model_id = model_id
        self._script = script
        self._clock = clock
        self._hang_s = hang_s
        self.timeouts: list[float] = []

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        self.timeouts.append(timeout_s)
        if timeout_s <= 0:
            raise TimeoutError
        if self._hang_s is not None:
            self._clock.advance(min(self._hang_s, timeout_s))
            raise TimeoutError
        outcome = self._script(schema, messages, tags)
        if isinstance(outcome, Exception):
            raise outcome
        assert isinstance(outcome, schema)
        return outcome


def jump_then(clock: FakeClock, seconds: float, script: Script) -> Script:
    """Advance the clock by ``seconds`` on every call, then answer like ``script``."""

    def wrapper(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        clock.advance(seconds)
        return script(schema, messages, tags)

    return wrapper


# --- a model call is never started past the deadline (review line 59) -----------------------


async def test_deadline_passing_between_generation_and_verification(
    run: GraphRunner, clock: FakeClock
) -> None:
    # The generation answers after the deadline: the verifier is not called with no time left.
    verifier = DeadlineBound("test/verifier", always_pass, clock)
    with pytest.raises(NoValidQuestion, match="deadline"):
        await run(gen=valid_but_clock_jumps(clock, 200), ver=verifier, count=1, clock=clock)
    [result] = run.results
    assert verifier.timeouts == []
    assert result.failures == ["timeout"] and result.upstream_errors == 0
    assert result.history[0].candidate is not None  # the unverified candidate is kept


async def test_call_cut_by_the_deadline_is_not_a_provider_failure(
    run: GraphRunner, clock: FakeClock
) -> None:
    # 10 s left when the verification starts: its timeout is the deadline, which cuts it.
    verifier = DeadlineBound("test/verifier", always_pass, clock, hang_s=60)
    with pytest.raises(NoValidQuestion):
        await run(gen=valid_but_clock_jumps(clock, 110), ver=verifier, count=1, clock=clock)
    assert verifier.timeouts == [pytest.approx(10)]
    [result] = run.results
    assert result.failures == ["timeout"] and result.upstream_errors == 0


async def test_own_timeout_with_time_left_is_still_a_provider_failure(
    run: GraphRunner, clock: FakeClock
) -> None:
    # The model's own 60 s timeout runs out with 60 s still left: the provider is at fault.
    verifier = DeadlineBound("test/verifier", always_pass, clock, hang_s=60)
    with pytest.raises(UpstreamUnavailable):
        await run(gen=always_valid, ver=verifier, count=1, clock=clock, deadline_s=1000)
    [result] = run.results
    assert result.failures == ["timeout", "timeout"] and result.upstream_errors == 2


async def test_blind_check_is_not_started_past_the_deadline(
    run: GraphRunner, clock: FakeClock
) -> None:
    blind = DeadlineBound("test/blind", always_pass, clock)
    with pytest.raises(NoValidQuestion):
        await run(
            gen=always_valid,
            ver=jump_then(clock, 200, undetermined_distractor),
            blind=blind,
            count=1,
            clock=clock,
        )
    [result] = run.results
    assert blind.timeouts == []
    assert result.failures == ["timeout"] and result.upstream_errors == 0
    assert result.blind_checks == 0


async def test_no_attempt_starts_past_the_deadline_even_without_a_minimum(
    run: GraphRunner, clock: FakeClock
) -> None:
    # min_attempt_s 0 must not let an attempt start with no time at all left.
    generator = DeadlineBound("test/generator", always_valid, clock)
    ctx = await run.context(gen=generator, ver=always_pass, count=1, clock=clock, min_attempt_s=0)
    clock.advance(120)
    state = await build_graph(ctx.settings).ainvoke({}, {}, context=ctx)
    assert generator.timeouts == [] and ctx.budget.used == 0
    assert [result.attempts for result in state["results"]] == [0]
    with pytest.raises(NoValidQuestion, match="deadline"):
        finish(ctx, state["results"])


class LateFailingBatch(DeadlineBound):
    """The batch call fails once the slots wait on it, after the deadline (C-38)."""

    async def ainvoke[T: BaseModel](
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        if schema is CandidateBatch:
            await asyncio.sleep(0.05)  # the slots start and wait on this call
            self._clock.advance(200)
            raise ModelOutputError("unusable batch")
        return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)


async def test_generation_after_a_late_failed_batch_is_not_sent(
    run: GraphRunner, clock: FakeClock
) -> None:
    # Each slot would fall back to a call of its own: past the deadline, it is not sent.
    generator = LateFailingBatch("test/generator", always_valid, clock)
    with pytest.raises(NoValidQuestion):
        await run(gen=generator, ver=always_pass, count=2, clock=clock, batch_size=2)
    assert generator.timeouts == []
    assert [(r.attempts, r.failures, r.upstream_errors) for r in run.results] == [
        (1, ["timeout"], 0),
        (1, ["timeout"], 0),
    ]


# --- the duplicate check has a timeout of its own (review line 60) ---------------------------


class StalledEmbedding:
    """Stands in for ``PassageIndex.embed`` in the duplicate check: it never answers."""

    def __init__(self) -> None:
        self.calls = 0

    async def embed(self, text: str) -> list[float]:
        self.calls += 1
        await asyncio.sleep(30)
        raise AssertionError("cancelled by the duplicate-check timeout before this point")


async def test_stalled_duplicate_check_accepts_the_question_with_a_warning(
    run: GraphRunner, monkeypatch: pytest.MonkeyPatch
) -> None:
    ctx = await run.context(gen=always_valid, ver=always_pass, count=2)
    ctx.collector.check_timeout_s = 0.05
    stalled = StalledEmbedding()
    monkeypatch.setattr(ctx.collector._index, "embed", stalled.embed)
    with structlog.testing.capture_logs() as logs:
        state = await asyncio.wait_for(
            build_graph(ctx.settings).ainvoke({}, {}, context=ctx), timeout=5
        )
    assert stalled.calls == 2 and ctx.collector.unchecked == 2
    assert [r.status for r in state["results"]] == ["accepted", "accepted"]
    skipped = [event for event in logs if event["event"] == "duplicate_check_skipped"]
    assert [event["error"] for event in skipped] == ["TimeoutError", "TimeoutError"]
    report = finish(ctx, state["results"]).report
    assert report.delivered == 2 and report.attempts == 2 and report.rejections == {}
    assert "duplicate_check_skipped" in report.warnings


async def test_duplicate_check_never_outlives_the_deadline(
    run: GraphRunner, clock: FakeClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The verification answers 50 ms before the deadline: the check gets 50 ms, not 10 s.
    ctx = await run.context(
        gen=always_valid, ver=jump_then(clock, 119.95, always_pass), count=1, clock=clock
    )
    stalled = StalledEmbedding()
    monkeypatch.setattr(ctx.collector._index, "embed", stalled.embed)
    state = await asyncio.wait_for(
        build_graph(ctx.settings).ainvoke({}, {}, context=ctx), timeout=5
    )
    assert [r.status for r in state["results"]] == ["accepted"]
    assert stalled.calls == 1 and ctx.collector.unchecked == 1


async def test_checked_questions_carry_no_duplicate_warning(run: GraphRunner) -> None:
    r = await run(gen=always_valid, ver=always_pass, count=2)
    assert run.ctx is not None and run.ctx.collector.unchecked == 0
    assert "duplicate_check_skipped" not in r.report.warnings


# --- replacement waves (review lines 66 and 109) --------------------------------------------


async def test_replacement_wave_plans_only_what_the_budget_can_start(run: GraphRunner) -> None:
    zones = build_zones(run._document.passages, 4)
    failing = {pid for zone in zones[:3] for pid in zone.passage_ids}
    # Budget 11: the first wave takes 1 + 3 x 3 = 10, which leaves one replacement, not three.
    r = await run(
        gen=valid_except_in(failing), ver=always_pass, count=4, attempt_budget_factor=2.75
    )
    assert r.report.attempts == 11 and r.report.replacements == 1
    assert all(result.attempts > 0 for result in run.results)
    assert r.report.delivered == 2 and r.report.partial_reason == "budget_exhausted"


async def test_a_failed_replacement_is_replaced_in_a_second_wave(run: GraphRunner) -> None:
    # s-01 fails, so does its replacement s-05; s-06 replaces s-05 in a second wave.
    r = await run(
        gen=valid_only_for_slots({"s-02", "s-03", "s-04", "s-06"}),
        ver=always_pass,
        count=4,
        attempt_budget_factor=2.5,
    )
    assert r.report.delivered == 4 and r.report.replacements == 2
    assert r.report.attempts == 10  # 3 + 1 + 1 + 1, then 3, then 1
    by_id = {result.slot.id: result for result in run.results}
    assert by_id["s-05"].slot.replacement_of == "s-01" and by_id["s-05"].status == "failed"
    assert by_id["s-06"].slot.replacement_of == "s-05" and by_id["s-06"].status == "accepted"
    # Neither replacement goes back to a zone where a slot already failed for good.
    assert by_id["s-05"].slot.zone_id != by_id["s-01"].slot.zone_id
    assert by_id["s-06"].slot.zone_id not in {
        by_id["s-01"].slot.zone_id,
        by_id["s-05"].slot.zone_id,
    }
    assert r.report.first_pass_rejections == 1
