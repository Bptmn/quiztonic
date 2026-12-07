"""Each model call carries OpenRouter's real cost to LangSmith (C-7,
docs/operations.md#5-langsmith-traces).

``ChatOpenRouter`` keeps the cost in ``response_metadata``, which LangSmith does not read, and
LangSmith's price table does not know OpenRouter's model ids: every call showed a zero cost.
OpenRouter HTTP is mocked with respx and runs are captured offline.
"""

from typing import Any

import pytest
import respx
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

from quiztonic.llm.openrouter import CostedChatOpenRouter, with_cost
from tests.support.tracing import capture_runs
from tests.unit.test_llm_cache import COMPLETIONS, ask, completion, model


def _llm_usage(updated: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        u["extra"]["metadata"]["usage_metadata"]
        for u in updated
        if u.get("run_type") == "llm" and "usage_metadata" in u["extra"].get("metadata", {})
    ]


async def test_the_model_run_carries_the_billed_cost() -> None:
    with respx.mock() as mock, capture_runs() as client:
        mock.post(url__regex=COMPLETIONS).mock(
            return_value=completion('{"value": 42}', cost=0.002, tokens=(100, 40))
        )
        assert (await ask(model(None))).value == 42
    assert _llm_usage(client.updated) == [
        {"input_tokens": 100, "output_tokens": 40, "total_tokens": 140, "total_cost": 0.002}
    ]


def test_a_byok_call_counts_the_provider_bill_too() -> None:
    message = AIMessage(
        "x",
        usage_metadata={"input_tokens": 1, "output_tokens": 1, "total_tokens": 2},
        response_metadata={"cost": 0.0001, "cost_details": {"upstream_inference_cost": 0.003}},
    )
    with_cost(message)
    assert message.usage_metadata is not None
    assert message.usage_metadata.get("total_cost") == pytest.approx(0.0031)


def test_no_cost_reported_adds_nothing() -> None:
    message = AIMessage(
        "x", usage_metadata={"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}
    )
    with_cost(message)
    assert message.usage_metadata == {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}
    with_cost(HumanMessage("y"))  # not a model answer: ignored


def test_the_response_cache_keys_do_not_change() -> None:
    """The cache key holds LangChain's serialized model (C-30): the subclass keeps the
    parent's id, so the answers recorded before it are still replayed."""
    params: dict[str, Any] = {
        "model_name": "vendor/model",
        "api_key": SecretStr("sk-or-test"),
        "temperature": 0.7,
    }
    assert (
        CostedChatOpenRouter(**params)._get_llm_string()
        == ChatOpenRouter(**params)._get_llm_string()
    )
