from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, LLMResult

from quiztonic.llm.costs import CostTracker


def test_cost_tracker_aggregates_by_task() -> None:
    t = CostTracker()
    t.record("generation", 0.002, 1000, 200)
    t.record("generation", 0.001, 500, 100)
    t.record("verification", None, 800, 90)
    b = t.breakdown()
    assert b.by_task["generation"].cost_usd == pytest.approx(0.003)
    assert b.by_task["generation"].calls == 2
    assert b.by_task["generation"].input_tokens == 1500
    assert b.by_task["verification"].calls == 1
    assert b.complete is False
    assert b.total_usd == pytest.approx(0.003)


def test_cost_tracker_estimated_cost_keeps_complete() -> None:
    t = CostTracker()
    t.record("embeddings", 2e-6, 100, 0, estimated=True)
    b = t.breakdown()
    assert b.complete is True
    assert b.total_usd == pytest.approx(2e-6)


def _result(metadata: dict[str, float], usage: dict[str, int] | None) -> LLMResult:
    message = AIMessage(content="", response_metadata=metadata, usage_metadata=usage)  # type: ignore[arg-type]
    return LLMResult(generations=[[ChatGeneration(message=message)]])


async def test_cost_tracker_reads_openrouter_metadata() -> None:
    t = CostTracker()
    run_id = uuid4()
    await t.on_chat_model_start(
        serialized={}, messages=[[]], run_id=run_id, tags=["task:verification"]
    )
    usage = {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    await t.on_llm_end(_result({"cost": 0.0042}, usage), run_id=run_id)
    usage_by_task = t.breakdown().by_task["verification"]
    assert usage_by_task.cost_usd == pytest.approx(0.0042)
    assert (usage_by_task.input_tokens, usage_by_task.output_tokens) == (10, 5)
    assert t.breakdown().complete is True


async def test_cost_tracker_missing_cost_and_unknown_task() -> None:
    t = CostTracker()
    run_id = uuid4()
    await t.on_chat_model_start(serialized={}, messages=[[]], run_id=run_id, tags=["other"])
    await t.on_llm_end(_result({}, None), run_id=run_id)
    b = t.breakdown()
    assert b.by_task["unknown"].calls == 1
    assert b.complete is False


async def test_cost_tracker_forgets_run_on_error() -> None:
    t = CostTracker()
    run_id = uuid4()
    await t.on_chat_model_start(serialized={}, messages=[[]], run_id=run_id, tags=["task:x"])
    await t.on_llm_error(RuntimeError("boom"), run_id=run_id)
    await t.on_llm_end(_result({"cost": 0.1}, None), run_id=run_id)
    assert set(t.breakdown().by_task) == {"unknown"}


async def _tracked_call(metadata: dict[str, object]) -> CostTracker:
    t = CostTracker()
    run_id = uuid4()
    await t.on_chat_model_start(
        serialized={}, messages=[[]], run_id=run_id, tags=["task:generation"]
    )
    await t.on_llm_end(_result(metadata, None), run_id=run_id)  # type: ignore[arg-type]
    return t


async def test_cost_tracker_adds_the_provider_cost_of_a_byok_call() -> None:
    # With the operator's own provider key, OpenRouter reports its fee (0 within the free
    # quota) in ``cost`` and what the provider bills directly in ``upstream_inference_cost``.
    t = await _tracked_call({"cost": 0.0, "cost_details": {"upstream_inference_cost": 0.0012}})
    b = t.breakdown()
    assert b.by_task["generation"].cost_usd == pytest.approx(0.0012)
    assert b.total_usd == pytest.approx(0.0012)
    assert b.provider_billed_usd == pytest.approx(0.0012)
    assert b.complete is True


async def test_cost_tracker_adds_the_openrouter_fee_and_the_provider_cost() -> None:
    t = await _tracked_call({"cost": 6e-05, "cost_details": {"upstream_inference_cost": 0.0012}})
    b = t.breakdown()
    assert b.total_usd == pytest.approx(0.00126)
    assert b.provider_billed_usd == pytest.approx(0.0012)


async def test_cost_tracker_does_not_double_count_a_normal_call() -> None:
    # A normal call also carries ``upstream_inference_cost``, already included in ``cost``.
    t = await _tracked_call(
        {"cost": 8.51e-06, "cost_details": {"upstream_inference_cost": 8.51e-06}}
    )
    b = t.breakdown()
    assert b.total_usd == pytest.approx(8.51e-06)
    assert b.provider_billed_usd == 0.0


async def test_cost_tracker_ignores_malformed_cost_details() -> None:
    t = await _tracked_call({"cost": 0.002, "cost_details": {"upstream_inference_cost": "n/a"}})
    b = t.breakdown()
    assert b.total_usd == pytest.approx(0.002)
    assert b.provider_billed_usd == 0.0
