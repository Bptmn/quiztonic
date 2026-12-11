import io
import json

import httpx
import pytest
import structlog

from quiztonic import __version__


async def test_health_returns_ok(client: httpx.AsyncClient) -> None:
    r = await client.get("/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": __version__}


async def test_cors_not_enabled_without_origins(client: httpx.AsyncClient) -> None:
    r = await client.get("/v1/health", headers={"Origin": "https://a.example"})
    assert "access-control-allow-origin" not in r.headers


async def test_cors_enabled_with_origins() -> None:
    from quiztonic.api.app import create_app
    from quiztonic.config import Settings

    s = Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=["0" * 64],
        cors_origins=["https://a.example"],
    )
    transport = httpx.ASGITransport(app=create_app(s))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.get("/v1/health", headers={"Origin": "https://a.example"})
    assert r.headers["access-control-allow-origin"] == "https://a.example"
    # A browser client must be able to read the correlation headers.
    exposed = {h.strip().lower() for h in r.headers["access-control-expose-headers"].split(",")}
    assert exposed >= {"x-trace-id", "x-request-id"}


def _startup_events(monkeypatch: pytest.MonkeyPatch, hashes: list[str]) -> list[str]:
    from quiztonic.api.app import create_app
    from quiztonic.config import Settings

    out = io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    saved = structlog.get_config()
    try:
        create_app(
            Settings(
                _env_file=None,
                openrouter_api_key="sk-or-test",
                api_key_hashes=hashes,
                log_format="json",
            )
        )
    finally:
        structlog.configure(**saved)
    return [json.loads(line)["event"] for line in out.getvalue().splitlines()]


def test_startup_warns_when_no_client_key_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    # Without a key hash every quiz request is refused: say so once, at startup.
    assert "no_client_keys" in _startup_events(monkeypatch, [])
    assert "no_client_keys" not in _startup_events(monkeypatch, ["0" * 64])
