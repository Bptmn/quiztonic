import json
from collections.abc import Callable

import httpx
import pytest
import respx
from pydantic import SecretStr

from quiztonic.domain.errors import CreditLimitReached, UpstreamUnavailable
from quiztonic.llm.costs import CostTracker
from quiztonic.retrieval.embeddings import OpenRouterEmbeddings

URL = "https://openrouter.ai/api/v1/embeddings"
KEY = "sk-or-secret"


def _make(
    client: httpx.AsyncClient,
    tracker: CostTracker | None = None,
    *,
    batch_size: int = 128,
    price: float | Callable[[], float | None] | None = None,
    provider: dict[str, object] | None = None,
) -> OpenRouterEmbeddings:
    return OpenRouterEmbeddings(
        model="m/embed",
        api_key=SecretStr(KEY),
        client=client,
        cost_tracker=tracker,
        provider=provider if provider is not None else {"order": ["x"]},
        batch_size=batch_size,
        price_per_token=price,
    )


def _reply(vectors: list[list[float]], usage: dict[str, float]) -> httpx.Response:
    # Deliberately shuffled to prove ordering uses "index".
    data = [{"embedding": v, "index": i} for i, v in enumerate(vectors)]
    return httpx.Response(200, json={"data": data[::-1], "usage": usage})


@respx.mock
async def test_embeddings_batches_and_records_cost() -> None:
    route = respx.post(URL).mock(
        side_effect=[
            _reply([[1.0], [2.0]], {"prompt_tokens": 4, "total_tokens": 4, "cost": 0.00001}),
            _reply([[3.0]], {"prompt_tokens": 2, "total_tokens": 2, "cost": 0.00001}),
        ]
    )
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        vectors = await _make(client, tracker, batch_size=2).aembed_documents(["a", "b", "c"])
    assert vectors == [[1.0], [2.0], [3.0]]
    assert route.call_count == 2
    first = route.calls[0].request
    assert first.headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(first.content) == {
        "model": "m/embed",
        "input": ["a", "b"],
        "provider": {"order": ["x"]},
    }
    usage = tracker.breakdown().by_task["embeddings"]
    assert usage.calls == 2
    assert usage.cost_usd == pytest.approx(0.00002)
    assert usage.input_tokens == 6


@respx.mock
async def test_embeddings_omits_empty_provider_and_empty_input() -> None:
    route = respx.post(URL).mock(return_value=_reply([[1.0]], {"prompt_tokens": 1}))
    async with httpx.AsyncClient() as client:
        emb = _make(client, provider={})
        assert await emb.aembed_documents([]) == []
        assert route.call_count == 0
        assert await emb.aembed_query("q") == [1.0]
    assert "provider" not in json.loads(route.calls[0].request.content)


@respx.mock
async def test_embeddings_estimates_cost_when_missing() -> None:
    respx.post(URL).mock(return_value=_reply([[1.0]], {"prompt_tokens": 100, "total_tokens": 100}))
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        await _make(client, tracker, price=2e-8).aembed_documents(["a"])
    b = tracker.breakdown()
    assert b.by_task["embeddings"].cost_usd == pytest.approx(2e-6)
    assert b.complete is True


@respx.mock
async def test_embeddings_unknown_cost_marks_incomplete() -> None:
    respx.post(URL).mock(return_value=_reply([[1.0]], {"prompt_tokens": 100}))
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        await _make(client, tracker).aembed_documents(["a"])
    assert tracker.breakdown().complete is False


@respx.mock
async def test_with_tracker_returns_copy_using_new_tracker() -> None:
    respx.post(URL).mock(return_value=_reply([[1.0]], {"prompt_tokens": 1, "cost": 0.5}))
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        base = _make(client)
        scoped = base.with_tracker(tracker)
        assert scoped is not base
        await scoped.aembed_query("q")
    assert tracker.breakdown().total_usd == pytest.approx(0.5)


@respx.mock
@pytest.mark.parametrize(
    ("status", "exc"),
    [
        (401, UpstreamUnavailable),
        (402, CreditLimitReached),
        (403, CreditLimitReached),
        (408, UpstreamUnavailable),
        (429, UpstreamUnavailable),
        (503, UpstreamUnavailable),
    ],
)
async def test_embeddings_error_mapping(status: int, exc: type[Exception]) -> None:
    respx.post(URL).mock(return_value=httpx.Response(status, text="secret input text"))
    async with httpx.AsyncClient() as client:
        with pytest.raises(exc) as info:
            await _make(client).aembed_documents(["secret input text"])
    message = str(info.value)
    assert str(status) in message and "m/embed" in message
    assert KEY not in message and "secret input text" not in message


@respx.mock
async def test_embeddings_transport_error_and_malformed_body() -> None:
    async with httpx.AsyncClient() as client:
        respx.post(URL).mock(side_effect=httpx.ConnectError("down"))
        with pytest.raises(UpstreamUnavailable):
            await _make(client).aembed_documents(["a"])
        respx.post(URL).mock(side_effect=httpx.ReadTimeout("slow"))
        with pytest.raises(UpstreamUnavailable):
            await _make(client).aembed_documents(["a"])
        respx.post(URL).mock(return_value=httpx.Response(200, json={"error": {"code": 1}}))
        with pytest.raises(UpstreamUnavailable):
            await _make(client).aembed_documents(["a"])


async def test_sync_methods_are_not_supported() -> None:
    async with httpx.AsyncClient() as client:
        emb = _make(client)
        with pytest.raises(NotImplementedError, match="async only"):
            emb.embed_documents(["a"])
        with pytest.raises(NotImplementedError, match="async only"):
            emb.embed_query("a")


@respx.mock
async def test_embeddings_price_callable_is_read_at_call_time() -> None:
    respx.post(URL).mock(return_value=_reply([[1.0]], {"prompt_tokens": 100}))
    price: list[float | None] = [None]
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        adapter = _make(client, tracker, price=lambda: price[0])
        await adapter.aembed_documents(["a"])
        assert tracker.breakdown().complete is False
        price[0] = 2e-8
        await adapter.aembed_documents(["a"])
    assert tracker.breakdown().by_task["embeddings"].cost_usd == pytest.approx(2e-6)
