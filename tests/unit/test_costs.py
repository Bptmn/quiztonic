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
