"""/docs and /redoc load their scripts at exact versions, never a floating major."""

import re

import httpx
import pytest

from quiztonic.api.docs import REDOC_VERSION, SWAGGER_UI_VERSION


@pytest.mark.parametrize(
    ("path", "version"), [("/docs", SWAGGER_UI_VERSION), ("/redoc", REDOC_VERSION)]
)
async def test_docs_pages_pin_their_scripts(
    api_client: httpx.AsyncClient, path: str, version: str
) -> None:
    r = await api_client.get(path)
    assert r.status_code == 200
    scripts = re.findall(r'<script src="([^"]+)"', r.text)
    assert scripts and all(f"@{version}/" in src for src in scripts)
    assert "/openapi.json" in r.text


async def test_docs_pages_stay_out_of_the_schema(api_client: httpx.AsyncClient) -> None:
    paths = (await api_client.get("/openapi.json")).json()["paths"]
    assert "/docs" not in paths and "/redoc" not in paths
