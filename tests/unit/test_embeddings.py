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


class RecordingSleep:
    """Injected backoff sleep: records the delays instead of waiting."""

    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


def _make(
    client: httpx.AsyncClient,
    tracker: CostTracker | None = None,
    *,
    batch_size: int = 128,
    price: float | Callable[[], float | None] | None = None,
    provider: dict[str, object] | None = None,
    sleep: RecordingSleep | None = None,
) -> OpenRouterEmbeddings:
    return OpenRouterEmbeddings(
        model="m/embed",
        api_key=SecretStr(KEY),
        client=client,
        cost_tracker=tracker,
        provider=provider if provider is not None else {"order": ["x"]},
        batch_size=batch_size,
        price_per_token=price,
        sleep=sleep or RecordingSleep(),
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
    assert b.by_task["embeddings"].estimated is True
    assert b.complete is True


@respx.mock
async def test_embeddings_without_usage_is_unknown_not_an_estimated_zero() -> None:
    respx.post(URL).mock(return_value=_reply([[1.0]], {}))
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        await _make(client, tracker, price=2e-8).aembed_documents(["a"])
    b = tracker.breakdown()
    assert b.complete is False and b.by_task["embeddings"].estimated is False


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
    ("status", "body", "exc", "calls"),
    [
        (400, "secret input text", UpstreamUnavailable, 1),
        (401, "secret input text", UpstreamUnavailable, 1),
        (402, "secret input text", CreditLimitReached, 1),
        (403, '{"error": {"message": "Key limit exceeded"}}', CreditLimitReached, 1),
        (403, "secret input text", UpstreamUnavailable, 1),
        # Only the error message counts, never the input a moderation refusal echoes back.
        (
            403,
            '{"error": {"message": "Input flagged", "metadata": {"flagged_input": '
            '"secret input text: the key limit and credit limit of a card"}}}',
            UpstreamUnavailable,
            1,
        ),
        (403, "Key limit exceeded, but not as JSON", UpstreamUnavailable, 1),
        (408, "secret input text", UpstreamUnavailable, 3),
        (429, "secret input text", UpstreamUnavailable, 3),
        (503, "secret input text", UpstreamUnavailable, 3),
    ],
)
async def test_embeddings_error_mapping(
    status: int, body: str, exc: type[Exception], calls: int
) -> None:
    route = respx.post(URL).mock(return_value=httpx.Response(status, text=body))
    async with httpx.AsyncClient() as client:
        with pytest.raises(exc) as info:
            await _make(client).aembed_documents(["secret input text"])
    message = str(info.value)
    assert str(status) in message and "m/embed" in message
    assert KEY not in message and "secret input text" not in message and "Key" not in message
    assert route.call_count == calls  # only transient statuses are retried


@respx.mock
@pytest.mark.parametrize(
    "transient",
    [
        httpx.ConnectError("down"),
        httpx.ReadTimeout("slow"),
        httpx.Response(429),
        httpx.Response(502),
    ],
)
async def test_embeddings_retry_transient_failures_then_succeed(
    transient: httpx.Response | Exception,
) -> None:
    ok = _reply([[1.0]], {"prompt_tokens": 1, "cost": 0.1})
    route = respx.post(URL).mock(side_effect=[transient, transient, ok])
    sleep = RecordingSleep()
    tracker = CostTracker()
    async with httpx.AsyncClient() as client:
        assert await _make(client, tracker, sleep=sleep).aembed_documents(["a"]) == [[1.0]]
    assert route.call_count == 3
    assert sleep.delays == [0.5, 1.0]  # short exponential backoff
    assert tracker.breakdown().by_task["embeddings"].calls == 1


@respx.mock
async def test_embeddings_retries_exhausted_raise_upstream_unavailable() -> None:
    route = respx.post(URL).mock(side_effect=httpx.ConnectError("down"))
    sleep = RecordingSleep()
    async with httpx.AsyncClient() as client:
        with pytest.raises(UpstreamUnavailable, match="ConnectError"):
            await _make(client, sleep=sleep).aembed_documents(["a"])
    assert route.call_count == 3 and sleep.delays == [0.5, 1.0]


@respx.mock
async def test_embeddings_do_not_retry_a_credit_limit() -> None:
    route = respx.post(URL).mock(return_value=httpx.Response(402))
    sleep = RecordingSleep()
    async with httpx.AsyncClient() as client:
        with pytest.raises(CreditLimitReached):
            await _make(client, sleep=sleep).aembed_documents(["a"])
    assert route.call_count == 1 and sleep.delays == []


@respx.mock
async def test_embeddings_malformed_body() -> None:
    respx.post(URL).mock(return_value=httpx.Response(200, json={"error": {"code": 1}}))
    async with httpx.AsyncClient() as client:
        with pytest.raises(UpstreamUnavailable):
            await _make(client).aembed_documents(["a"])


@respx.mock
@pytest.mark.parametrize(
    "data",
    [
        [{"embedding": [1.0], "index": 0}],  # one vector short
        [{"embedding": [1.0], "index": 0}, {"embedding": [2.0], "index": 0}],  # index repeated
        [{"embedding": [1.0], "index": 0}, {"embedding": [2.0], "index": 2}],  # index unknown
        [{"embedding": [float(i)], "index": i} for i in range(3)],  # one vector too many
    ],
)
async def test_embeddings_reject_a_batch_whose_vectors_do_not_match_the_inputs(
    data: list[dict[str, object]],
) -> None:
    respx.post(URL).mock(return_value=httpx.Response(200, json={"data": data}))
    async with httpx.AsyncClient() as client:
        with pytest.raises(UpstreamUnavailable, match="2 inputs"):
            await _make(client).aembed_documents(["a", "b"])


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
