from collections.abc import Callable
from typing import Any

import httpx
import pytest
import respx
import structlog

from quiztonic.api.app import create_app
from quiztonic.api.readiness import CatalogMonitor
from quiztonic.config import Settings
from quiztonic.llm.catalog import EMBEDDING_MODELS_URL, MODELS_URL, CatalogCheck
from quiztonic.llm.costs import CostTracker
from quiztonic.retrieval.embeddings import EMBEDDINGS_URL
from quiztonic.service import QuizService


class Checks:
    def __init__(self, *outcomes: CatalogCheck) -> None:
        self.outcomes = list(outcomes)
        self.calls = 0

    async def __call__(self) -> CatalogCheck:
        self.calls += 1
        return self.outcomes[min(self.calls, len(self.outcomes)) - 1]


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


async def test_ready_reflects_catalog(
    api_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> None:
    clock = Clock()
    checks = Checks(
        CatalogCheck(ok=False, errors=["catalog down", "model x missing"]), CatalogCheck(ok=True)
    )
    monitor = CatalogMonitor(checks, clock=clock)
    async with make_client(api_settings, service, monitor) as client:
        with structlog.testing.capture_logs() as logs:
            r = await client.get("/v1/ready")
        assert r.status_code == 503 and r.json()["code"] == "upstream_unavailable"
        # The public page does not list the configured models; the server log does.
        assert "model x" not in r.json()["detail"]
        failures = [e for e in logs if e["event"] == "catalog_check_failed"]
        assert failures[0]["errors"] == ["catalog down", "model x missing"]

        clock.now = 30  # within 60 s: no new check
        assert (await client.get("/v1/ready")).status_code == 503
        assert checks.calls == 1

        clock.now = 61
        r = await client.get("/v1/ready")
        assert r.status_code == 200 and r.json() == {"status": "ready"}
        assert checks.calls == 2

        clock.now = 500  # a valid catalog is not re-checked
        assert (await client.get("/v1/ready")).status_code == 200
        assert checks.calls == 2


async def test_ready_is_503_when_never_checked(api_client: Any) -> None:
    assert (await api_client.get("/v1/ready")).status_code == 503


@respx.mock
async def test_embeddings_price_is_read_after_the_catalog_recovers(
    api_settings: Settings,
) -> None:
    models = api_settings.models
    chat = {
        "data": [
            *(
                {"id": m, "supported_parameters": ["structured_outputs"]}
                for m in (models.generation, models.verification, models.judge)
            ),
            {
                "id": models.blind,
                "supported_parameters": ["structured_outputs", "reasoning"],
                "reasoning": {"supported_efforts": ["low"], "mandatory": False},
            },
            {
                "id": models.ocr,
                "supported_parameters": ["structured_outputs"],
                "architecture": {"input_modalities": ["text", "image"]},
            },
        ]
    }
    embeddings = {"data": [{"id": models.embeddings, "pricing": {"prompt": "0.00000002"}}]}
    catalog_chat = respx.get(MODELS_URL).mock(side_effect=httpx.ConnectError("down"))
    respx.get(EMBEDDING_MODELS_URL).mock(return_value=httpx.Response(200, json=embeddings))
    respx.post(EMBEDDINGS_URL).mock(
        return_value=httpx.Response(
            200,
            json={"data": [{"embedding": [1.0], "index": 0}], "usage": {"prompt_tokens": 100}},
        )
    )
    app = create_app(api_settings)
    async with app.router.lifespan_context(app):  # startup check fails, app still starts
        monitor: CatalogMonitor = app.state.catalog
        assert (await monitor.current()).ok is False
        assert monitor.embedding_price_per_token is None

        catalog_chat.mock(return_value=httpx.Response(200, json=chat))  # OpenRouter is back
        monitor._interval_s = 0
        assert (await monitor.current()).ok is True

        tracker = CostTracker()
        await app.state.service._embeddings.with_tracker(tracker).aembed_documents(["a"])
    cost = tracker.breakdown()
    assert cost.by_task["embeddings"].cost_usd == pytest.approx(2e-6)
    assert cost.complete is True
