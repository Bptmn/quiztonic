"""BodyLimitMiddleware matches routes as Starlette does: without the proxy's root path."""

import httpx
import pytest
from starlette.types import Receive, Scope, Send

from quiztonic.api.limits import BodyLimitMiddleware


async def _accept(scope: Scope, receive: Receive, send: Send) -> None:
    while (await receive()).get("more_body", False):
        pass
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


@pytest.mark.parametrize(
    ("root_path", "url"),
    [("", "/v1/quizzes"), ("/api", "/api/v1/quizzes"), ("/api", "/api/v1/quizzes/from-file")],
)
async def test_limit_applies_behind_a_root_path(root_path: str, url: str) -> None:
    app = BodyLimitMiddleware(_accept, max_file_mb=0, max_chars=0)
    transport = httpx.ASGITransport(app=app, root_path=root_path)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(url, content=b"x" * (2 * 1024 * 1024))
    assert response.status_code == 413
    assert response.json()["code"] == "payload_too_large"


async def test_other_paths_under_a_root_path_pass() -> None:
    app = BodyLimitMiddleware(_accept, max_file_mb=0, max_chars=0)
    transport = httpx.ASGITransport(app=app, root_path="/api")
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/health", content=b"x" * (2 * 1024 * 1024))
    assert response.status_code == 200


async def test_an_attempt_has_a_small_limit_of_its_own() -> None:
    app = BodyLimitMiddleware(_accept, max_file_mb=10, max_chars=500_000)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        small = await client.post("/v1/quizzes/abc/attempts", content=b"x" * 60_000)
        large = await client.post("/v1/quizzes/abc/attempts", content=b"x" * 70_000)
        quiz = await client.post("/v1/quizzes", content=b"x" * 70_000)
    assert small.status_code == 200
    assert large.status_code == 413
    assert quiz.status_code == 200
