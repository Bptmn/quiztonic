"""Hedged verification calls (DESIGN C-52): a second request when the first is slow."""

import asyncio
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import pytest
from langchain_core.messages import BaseMessage, HumanMessage
from pydantic import BaseModel, SecretStr

from evals.runner import config_hash
from quiztonic.config import GenerationSettings, Settings
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.llm.hedge import HedgedModel
from quiztonic.llm.openrouter import OpenRouterStructuredModel, build_model_set
from quiztonic.llm.port import ModelOutputError, T

AFTER_S = 0.05
MESSAGES = [HumanMessage("question")]


class Answer(BaseModel):
    value: str


@dataclass
class Scripted:
    """Call ``i`` waits ``delays[i]`` seconds, then returns or raises ``outcomes[i]``."""

    delays: list[float]
    outcomes: list[str | Exception]
    model_id: str = "openai/gpt-oss-120b"
    budgets: list[float] = field(default_factory=list)
    cancelled: list[int] = field(default_factory=list)

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        index = len(self.budgets)
        self.budgets.append(timeout_s)
        try:
            await asyncio.sleep(self.delays[index])
        except asyncio.CancelledError:
            self.cancelled.append(index)
            raise
        outcome = self.outcomes[index]
        if isinstance(outcome, Exception):
            raise outcome
        return schema.model_validate({"value": outcome})


async def call(model: HedgedModel, *, timeout_s: float = 10.0, tags: Sequence[str] = ()) -> str:
    answer = await model.ainvoke(
        MESSAGES, Answer, timeout_s=timeout_s, tags=["task:verification", *tags]
    )
    return answer.value


async def test_fast_call_sends_one_request() -> None:
    inner = Scripted([0.0], ["first"])
    assert await call(HedgedModel(inner, after_s=AFTER_S)) == "first"
    assert inner.budgets == [10.0]


async def test_slow_call_is_hedged_and_the_hedge_answers_first() -> None:
    inner = Scripted([5.0, 0.0], ["first", "hedge"])
    assert await call(HedgedModel(inner, after_s=AFTER_S)) == "hedge"
    assert len(inner.budgets) == 2
    # The hedge gets the time left, so the whole call stays within the caller's timeout.
    assert inner.budgets[1] == pytest.approx(10.0 - AFTER_S, abs=0.05)
    await asyncio.sleep(0)  # let the cancellation reach the original request
    assert inner.cancelled == [0]


async def test_original_answering_after_the_hedge_was_sent_still_wins() -> None:
    inner = Scripted([2 * AFTER_S, 5.0], ["first", "hedge"])
    assert await call(HedgedModel(inner, after_s=AFTER_S)) == "first"
    await asyncio.sleep(0)
    assert inner.cancelled == [1]


async def test_failure_before_the_hedge_delay_fails_without_a_hedge() -> None:
    inner = Scripted([0.0], [UpstreamUnavailable("down")])
    with pytest.raises(UpstreamUnavailable):
        await call(HedgedModel(inner, after_s=AFTER_S))
    assert len(inner.budgets) == 1


async def test_failure_after_the_hedge_was_sent_waits_for_the_hedge() -> None:
    inner = Scripted([2 * AFTER_S, 4 * AFTER_S], [ModelOutputError("bad"), "hedge"])
    assert await call(HedgedModel(inner, after_s=AFTER_S)) == "hedge"


async def test_both_requests_failing_raise_the_original_error() -> None:
    inner = Scripted([3 * AFTER_S, 2 * AFTER_S], [TimeoutError(), ModelOutputError("bad")])
    with pytest.raises(TimeoutError):
        await call(HedgedModel(inner, after_s=AFTER_S))


async def test_batch_calls_are_never_hedged() -> None:
    inner = Scripted([3 * AFTER_S], ["batch"])
    assert await call(HedgedModel(inner, after_s=AFTER_S), tags=["batch"]) == "batch"
    assert len(inner.budgets) == 1


async def test_no_hedge_when_too_little_time_would_be_left() -> None:
    inner = Scripted([3 * AFTER_S], ["first"])
    model = HedgedModel(inner, after_s=AFTER_S, min_hedge_s=1.0)
    assert await call(model, timeout_s=0.5) == "first"
    assert len(inner.budgets) == 1


async def test_cancelling_the_call_cancels_both_requests() -> None:
    inner = Scripted([5.0, 5.0], ["first", "hedge"])
    task = asyncio.create_task(call(HedgedModel(inner, after_s=AFTER_S)))
    await asyncio.sleep(3 * AFTER_S)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0)
    assert sorted(inner.cancelled) == [0, 1]


def _settings(**generation: Any) -> Settings:
    # Never read the repository's .env: it holds real secrets and local model choices.
    return Settings(
        _env_file=None,
        openrouter_api_key=SecretStr("sk-test"),
        api_key_hashes="0" * 64,
        generation=GenerationSettings(**generation),
    )


def test_the_verification_hedge_is_on_by_default_at_20_s() -> None:
    """DESIGN C-new: adopted on three paid ``dev`` runs (docs/research/LATENCY.md, section 5.4)."""
    assert GenerationSettings().verification_hedge_s == 20


def test_only_the_verification_model_is_hedged_and_never_at_zero() -> None:
    plain = build_model_set(_settings(verification_hedge_s=0))
    assert isinstance(plain.verification, OpenRouterStructuredModel)
    hedged = build_model_set(_settings())
    assert isinstance(hedged.verification, HedgedModel)
    assert hedged.verification.after_s == 20
    assert hedged.verification.model_id == plain.verification.model_id
    for other in (hedged.generation, hedged.judge, hedged.blind):
        assert isinstance(other, OpenRouterStructuredModel)


def test_hedging_joins_the_config_hash_unless_off() -> None:
    assert config_hash(_settings()) == config_hash(_settings(verification_hedge_s=20))
    assert config_hash(_settings(verification_hedge_s=0)) != config_hash(_settings())
    assert config_hash(_settings(verification_hedge_s=25)) != config_hash(_settings())
