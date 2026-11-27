"""OpenRouter embeddings adapter (async only, shared injected HTTP client)."""

import copy
from collections.abc import Callable
from typing import Any, Protocol, Self

import httpx
from langchain_core.embeddings import Embeddings
from pydantic import SecretStr

from quiztonic.domain.errors import CreditLimitReached, UpstreamUnavailable
from quiztonic.llm.costs import CostTracker

EMBEDDINGS_URL = "https://openrouter.ai/api/v1/embeddings"
_CREDIT_STATUSES = {402, 403}


class TrackableEmbeddings(Protocol):
    """LangChain embeddings (async methods) that can be scoped to a per-request tracker."""

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]: ...

    async def aembed_query(self, text: str) -> list[float]: ...

    def with_tracker(self, tracker: CostTracker | None) -> Self: ...


class OpenRouterEmbeddings(Embeddings):
    def __init__(
        self,
        *,
        model: str,
        api_key: SecretStr,
        client: httpx.AsyncClient,
        cost_tracker: CostTracker | None,
        provider: dict[str, Any],
        batch_size: int = 128,
        price_per_token: float | Callable[[], float | None] | None = None,
    ) -> None:
        self._model = model
        self._api_key = api_key
        self._client = client
        self._tracker = cost_tracker
        self._provider = provider
        self._batch_size = batch_size
        self._price_per_token = price_per_token

    def with_tracker(self, tracker: CostTracker | None) -> Self:
        clone = copy.copy(self)
        clone._tracker = tracker
        return clone

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("async only")

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError("async only")

    async def aembed_query(self, text: str) -> list[float]:
        return (await self.aembed_documents([text]))[0]

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            vectors.extend(await self._embed_batch(texts[start : start + self._batch_size]))
        return vectors

    async def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        payload: dict[str, Any] = {"model": self._model, "input": batch}
        if self._provider:
            payload["provider"] = self._provider
        try:
            response = await self._client.post(
                EMBEDDINGS_URL,
                json=payload,
                headers={"Authorization": f"Bearer {self._api_key.get_secret_value()}"},
            )
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            raise UpstreamUnavailable(
                f"Embeddings request to {self._model} failed: {type(exc).__name__}."
            ) from exc
        status = response.status_code
        if status in _CREDIT_STATUSES:
            raise CreditLimitReached(f"Embeddings model {self._model} returned HTTP {status}.")
        if status != 200:
            raise UpstreamUnavailable(f"Embeddings model {self._model} returned HTTP {status}.")
        try:
            body = response.json()
            rows = sorted(body["data"], key=lambda row: row["index"])
            vectors = [[float(x) for x in row["embedding"]] for row in rows]
        except (ValueError, KeyError, TypeError) as exc:
            raise UpstreamUnavailable(
                f"Embeddings model {self._model} returned an unexpected response body."
            ) from exc
        usage = body.get("usage") or {}
        self._record(usage if isinstance(usage, dict) else {})
        return vectors

    def _price(self) -> float | None:
        price = self._price_per_token
        return price() if callable(price) else price

    def _record(self, usage: dict[str, Any]) -> None:
        if self._tracker is None:
            return
        tokens = int(usage.get("prompt_tokens") or 0)
        cost = usage.get("cost")
        estimated = False
        if isinstance(cost, int | float):
            cost_usd: float | None = float(cost)
        elif (price := self._price()) is not None:
            cost_usd = tokens * price
            estimated = True
        else:
            cost_usd = None
        self._tracker.record("embeddings", cost_usd, tokens, 0, estimated=estimated)
