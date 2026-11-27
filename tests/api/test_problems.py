from collections.abc import AsyncIterator
from typing import Annotated

import httpx
import pytest
import structlog
from fastapi import Depends, FastAPI
from pydantic import BaseModel
from typer.testing import CliRunner

from quiztonic.api.app import create_app
from quiztonic.api.auth import generate_api_key, hash_api_key, require_api_key
from quiztonic.cli import app as cli_app
from quiztonic.config import Settings
from quiztonic.domain.errors import PdfNoTextLayer

KEY = generate_api_key()


class Body(BaseModel):
    n: int


def _build(settings: Settings) -> FastAPI:
    app = create_app(settings)

    @app.get("/boom")
    async def boom() -> None:
        raise PdfNoTextLayer("no text layer")

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal text")

    @app.post("/echo")
    async def echo(body: Body) -> dict[str, int]:
        return {"n": body.n}

    @app.get("/protected")
    async def protected(kid: Annotated[str, Depends(require_api_key)]) -> dict[str, str]:
        return {"key_id": kid}

    return app


@pytest.fixture
async def tclient() -> AsyncIterator[httpx.AsyncClient]:
    s = Settings(
        _env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=[hash_api_key(KEY)]
    )
    transport = httpx.ASGITransport(app=_build(s), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_domain_error_rendered_as_problem(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/boom")
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "pdf_no_text_layer"
    assert body["type"] == "urn:quiztonic:problem:pdf_no_text_layer"
    assert body["status"] == 422
    assert body["detail"] == "no text layer"
    assert body["title"]
    assert body["instance"] == r.headers["x-request-id"]
    assert body["instance"].startswith("req_")


async def test_unhandled_exception_is_generic_500(tclient: httpx.AsyncClient) -> None:
    with structlog.testing.capture_logs() as logs:
        r = await tclient.get("/crash")
    assert r.status_code == 500
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "internal_error"
    assert "secret internal text" not in r.text
    assert body["instance"] == r.headers["x-request-id"]
    errors = [e for e in logs if e["event"] == "unhandled_exception"]
    assert errors
    assert errors[0]["request_id"] == body["instance"]
    assert errors[0]["log_level"] == "error"


async def test_validation_error_does_not_echo_input(tclient: httpx.AsyncClient) -> None:
    r = await tclient.post("/echo", json={"n": "DOCUMENT-TEXT-SECRET"})
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "validation_error"
    assert "body.n" in body["detail"]
    assert "DOCUMENT-TEXT-SECRET" not in r.text


async def test_protected_route_requires_bearer(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/protected")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "unauthorized"

    bad = await tclient.get("/protected", headers={"Authorization": "Bearer nope"})
    assert bad.status_code == 401
    assert bad.json()["code"] == "unauthorized"

    ok = await tclient.get("/protected", headers={"Authorization": f"Bearer {KEY}"})
    assert ok.status_code == 200
    assert ok.json() == {"key_id": hash_api_key(KEY)[:8]}


async def test_unknown_route_keeps_default_404(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/nope")
    assert r.status_code == 404


async def test_access_log_has_request_fields(tclient: httpx.AsyncClient) -> None:
    with structlog.testing.capture_logs() as logs:
        r = await tclient.get("/v1/health")
    entry = next(e for e in logs if e["event"] == "request")
    assert (entry["method"], entry["path"], entry["status"]) == ("GET", "/v1/health", 200)
    assert entry["duration_ms"] >= 0
    assert r.headers["x-request-id"].startswith("req_")


def test_cli_hash_key_prints_key_and_matching_hash() -> None:
    result = CliRunner().invoke(cli_app, ["hash-key"])
    assert result.exit_code == 0
    key = next(w for w in result.output.split() if w.startswith("qt_"))
    digest = next(w for w in result.output.split() if len(w) == 64)
    assert hash_api_key(key) == digest
