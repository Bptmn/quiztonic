import httpx
import structlog


async def test_health_checks_are_not_access_logged(api_client: httpx.AsyncClient) -> None:
    # The Docker healthcheck polls /v1/health every 30 s: logging it drowns real requests.
    with structlog.testing.capture_logs() as logs:
        health = await api_client.get("/v1/health")
        demo = await api_client.get("/demo")
    assert health.status_code == 200 and demo.status_code == 200
    assert health.headers["x-request-id"].startswith("req_")
    paths = [event["path"] for event in logs if event["event"] == "request"]
    assert paths == ["/demo"]
