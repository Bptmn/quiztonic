import httpx


async def test_health_returns_ok(client: httpx.AsyncClient) -> None:
    r = await client.get("/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "version": "0.1.0"}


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
