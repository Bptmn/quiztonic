"""An OpenRouter structured model over respx-mocked chat completions."""

from typing import Any

import httpx
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, SecretStr

from quiztonic.llm.cache import ResponseCache
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.openrouter import OpenRouterStructuredModel

COMPLETIONS = r"https://openrouter\.ai/api/v1/chat/completions"


class Answer(BaseModel):
    value: int


def completion(content: str, *, cost: float, tokens: tuple[int, int] = (100, 40)) -> httpx.Response:
    """An OpenRouter chat completion as the SDK expects it, with its usage and cost."""
    return httpx.Response(
        200,
        json={
            "id": "gen-1",
            "object": "chat.completion",
            "created": 1,
            "model": "vendor/model",
            "system_fingerprint": None,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": tokens[0],
                "completion_tokens": tokens[1],
                "total_tokens": sum(tokens),
                "cost": cost,
            },
        },
    )


def model(cache: ResponseCache | None, **overrides: Any) -> OpenRouterStructuredModel:
    params: dict[str, Any] = {
        "model_id": "vendor/model",
        "api_key": SecretStr("sk-or-test"),
        "temperature": 0.7,
        "provider": {"data_collection": "deny"},
        "max_retries": 0,
        "cache": cache,
    }
    return OpenRouterStructuredModel(**{**params, **overrides})


MESSAGES = [HumanMessage("What is the answer?")]


async def ask(
    target: OpenRouterStructuredModel,
    schema: type[BaseModel] = Answer,
    tracker: CostTracker | None = None,
) -> Any:
    return await target.ainvoke(
        MESSAGES,
        schema,
        timeout_s=5,
        tags=["task:generation"],
        callbacks=[tracker] if tracker else [],
    )
