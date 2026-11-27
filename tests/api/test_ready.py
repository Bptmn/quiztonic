from collections.abc import Callable
from typing import Any

from quiztonic.api.readiness import CatalogMonitor
from quiztonic.config import Settings
from quiztonic.llm.catalog import CatalogCheck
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
        r = await client.get("/v1/ready")
        assert r.status_code == 503 and r.json()["code"] == "upstream_unavailable"
        assert "catalog down" in r.json()["detail"] and "model x missing" in r.json()["detail"]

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
