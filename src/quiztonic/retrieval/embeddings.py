"""OpenRouter embeddings adapter (async only, shared injected HTTP client).

Each batch is retried on transient failures (transport errors, timeouts, HTTP 408, 429 and
5xx) with a short exponential backoff (N-10); other failures (400, 401, 402, 403, malformed
body) are not retried.

The embeddings endpoint is plain HTTP, outside LangChain's callbacks, so the adapter records its
cost on the request's ``CostTracker`` itself: the cost OpenRouter returns, else the tokens times
the catalog price (flagged as estimated), else unknown.
"""

import asyncio
import copy
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Protocol, Self

import httpx
from langchain_core.embeddings import Embeddings
from pydantic import SecretStr

from quiztonic.domain.errors import CreditLimitReached, QuizTonicError, UpstreamUnavailable
from quiztonic.llm.cache import EmbeddingsEntry, ResponseCache
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.upstream import error_message, is_credit_limit

EMBEDDINGS_URL = "https://openrouter.ai/api/v1/embeddings"
RETRY_BACKOFF_S = (0.5, 1.0)  # one delay per retry: 2 retries after the first attempt
_RETRYABLE_STATUSES = {408, 429}


class _Transient(Exception):
    """A failed batch request worth retrying; carries the error to raise if retries run out."""

    def __init__(self, error: QuizTonicError) -> None:
        super().__init__(error.detail)
        self.error = error


class TrackableEmbeddings(Protocol):
    """LangChain embeddings (async methods) that can be scoped to a per-request tracker."""

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]: ...

    async def aembed_query(self, text: str) -> list[float]: ...

    def with_tracker(self, tracker: CostTracker | None) -> Self: ...


class OpenRouterEmbeddings(Embeddings):
    """Embeddings over OpenRouter's ``/embeddings`` endpoint, in batches of ``batch_size``.

    One instance is built at startup and shared; ``with_tracker`` gives each request a copy
    that records its costs. ``price_per_token`` may be a callable, so that a price the catalog
    monitor reads later is picked up.
    """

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
        retry_backoff_s: Sequence[float] = RETRY_BACKOFF_S,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._model = model
        self._api_key = api_key
        self._client = client
        self._tracker = cost_tracker
        self._provider = provider
        self._batch_size = batch_size
        self._price_per_token = price_per_token
        self._retry_backoff_s = tuple(retry_backoff_s)
        self._sleep = sleep

    def with_tracker(self, tracker: CostTracker | None) -> Self:
        """A shallow copy that records its calls on ``tracker`` (shares the HTTP client)."""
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
        delays = list(self._retry_backoff_s)
        while True:
            try:
                response = await self._post(payload)
            except _Transient as transient:
                if not delays:
                    raise transient.error from transient.__cause__
                await self._sleep(delays.pop(0))
            else:
                return self._vectors(response, len(batch))

    async def _post(self, payload: dict[str, Any]) -> httpx.Response:
        """One request; raises ``_Transient`` for a failure worth retrying."""
        try:
            response = await self._client.post(
                EMBEDDINGS_URL,
                json=payload,
                headers={"Authorization": f"Bearer {self._api_key.get_secret_value()}"},
            )
        except httpx.TransportError as exc:  # includes httpx.TimeoutException
            error = UpstreamUnavailable(
                f"Embeddings request to {self._model} failed: {type(exc).__name__}."
            )
            raise _Transient(error) from exc
        status = response.status_code
        if status == 200:
            return response
        detail = f"Embeddings model {self._model} returned HTTP {status}."
        # The body is read only to tell a credit limit apart; it never reaches the error.
        if is_credit_limit(status, error_message(response.text)):
            raise CreditLimitReached(detail)
        if status in _RETRYABLE_STATUSES or status >= 500:
            raise _Transient(UpstreamUnavailable(detail))
        raise UpstreamUnavailable(detail)

    def _vectors(self, response: httpx.Response, expected: int) -> list[list[float]]:
        try:
            body = response.json()
            rows = sorted(body["data"], key=lambda row: row["index"])
            indexes = [row["index"] for row in rows]
            vectors = [[float(x) for x in row["embedding"]] for row in rows]
        except (ValueError, KeyError, TypeError) as exc:
            raise UpstreamUnavailable(
                f"Embeddings model {self._model} returned an unexpected response body."
            ) from exc
        if indexes != list(range(expected)):
            # A missing, extra or repeated vector would silently misalign passages.
            raise UpstreamUnavailable(
                f"Embeddings model {self._model} returned {len(vectors)} vectors "
                f"for {expected} inputs."
            )
        usage = body.get("usage") or {}
        self._record(usage if isinstance(usage, dict) else {})
        return vectors

    def _price(self) -> float | None:
        price = self._price_per_token
        return price() if callable(price) else price

    def _record(self, usage: dict[str, Any]) -> None:
        if self._tracker is None:
            return
        raw_tokens = usage.get("prompt_tokens")
        tokens = int(raw_tokens) if isinstance(raw_tokens, int | float) else 0
        cost = usage.get("cost")
        estimated = False
        if isinstance(cost, int | float):
            cost_usd: float | None = float(cost)
        elif isinstance(raw_tokens, int | float) and (price := self._price()) is not None:
            cost_usd = tokens * price
            estimated = True
        else:
            cost_usd = None  # no cost and no token count: unknown, never an estimated zero
        self._tracker.record("embeddings", cost_usd, tokens, 0, estimated=estimated)


class _RequestRecorder(CostTracker):
    """Forwards each request's cost to ``target`` and keeps a copy, to store with the vectors."""

    def __init__(self, target: CostTracker | None) -> None:
        super().__init__()
        self._target = target
        self.requests: list[tuple[float | None, int]] = []

    def record(
        self,
        task: str,
        cost_usd: float | None,
        input_tokens: int,
        output_tokens: int,
        *,
        estimated: bool = False,
        provider_billed_usd: float = 0.0,
    ) -> None:
        self.requests.append((cost_usd, input_tokens))
        if self._target is not None:
            self._target.record(
                task,
                cost_usd,
                input_tokens,
                output_tokens,
                estimated=estimated,
                provider_billed_usd=provider_billed_usd,
            )


class CachedEmbeddings(Embeddings):
    """Embeddings replayed from the measurement commands' ``ResponseCache`` (DESIGN C-30).

    A hit returns the recorded vectors after the recorded duration and records each recorded
    request's cost and tokens on the tracker, as the live call did; a miss calls ``inner`` and
    stores what it returned. Never used by the API.
    """

    def __init__(
        self,
        inner: TrackableEmbeddings,
        cache: ResponseCache,
        *,
        model: str,
        provider: dict[str, Any],
        tracker: CostTracker | None = None,
    ) -> None:
        self._inner = inner
        self._cache = cache
        self._model = model
        self._provider = provider
        self._tracker = tracker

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
        key = self._cache.embeddings_key(self._model, self._provider, texts)
        entry = await self._cache.lookup_embeddings(key)
        if entry is not None:
            if self._tracker is not None:
                for cost_usd, tokens in entry.requests:
                    self._tracker.record("embeddings", cost_usd, tokens, 0)
            return entry.vectors
        recorder = _RequestRecorder(self._tracker)
        started = self._cache.clock()
        vectors = await self._inner.with_tracker(recorder).aembed_documents(texts)
        latency_s = self._cache.clock() - started
        self._cache.store_embeddings(key, EmbeddingsEntry(vectors, recorder.requests, latency_s))
        return vectors
