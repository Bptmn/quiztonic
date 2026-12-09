import asyncio

import httpx
import pytest
import structlog
from starlette.types import Message, Receive, Scope, Send

from quiztonic.api.middleware import RequestContextMiddleware


async def test_health_checks_are_not_access_logged(api_client: httpx.AsyncClient) -> None:
    # The Docker healthcheck polls /v1/health every 30 s: logging it drowns real requests.
    with structlog.testing.capture_logs() as logs:
        health = await api_client.get("/v1/health")
        app_page = await api_client.get("/app")
    assert health.status_code == 200 and app_page.status_code == 200
    assert health.headers["x-request-id"].startswith("req_")
    paths = [event["path"] for event in logs if event["event"] == "request"]
    assert paths == ["/app"]


async def test_a_cancelled_request_is_not_logged_as_a_500() -> None:
    async def stalled(scope: Scope, receive: Receive, send: Send) -> None:
        await asyncio.sleep(30)

    async def receive() -> Message:
        return {"type": "http.disconnect"}

    async def send(message: Message) -> None:
        pass

    app = RequestContextMiddleware(stalled)
    scope = {"type": "http", "method": "POST", "path": "/v1/quizzes", "headers": []}
    with structlog.testing.capture_logs() as logs:
        task = asyncio.create_task(app(scope, receive, send))
        await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    [entry] = [event for event in logs if event["event"] == "request"]
    assert entry["status"] is None and entry["cancelled"] is True
