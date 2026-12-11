"""The web app at /app: the committed React build, its screens, assets and fonts.

What the app does in the browser (the key from start.sh, the folded quotes, review mode…) is
tested with the app itself, in web/src/test/ (npm test).
"""

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from quiztonic.api.webapp import PAGE_PATHS
from quiztonic.config import Settings
from quiztonic.service import QuizService

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "src" / "quiztonic" / "api" / "static" / "app"
SCREENS = [path.replace("{quiz_id}", "q_0123456789abcdef") for path in PAGE_PATHS]


def asset_paths(page: str) -> list[str]:
    return re.findall(r'(?:src|href)="(/app/assets/[^"]+)"', page)


@pytest.mark.parametrize("path", SCREENS)
async def test_every_screen_address_serves_the_app(
    api_client: httpx.AsyncClient, path: str
) -> None:
    r = await api_client.get(path)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert '<div id="root">' in r.text
    # A new build must reach the browser at once: the page is revalidated, its assets are not.
    assert r.headers["cache-control"] == "no-cache"


async def test_app_page_loads_its_built_script_and_styles(api_client: httpx.AsyncClient) -> None:
    page = (await api_client.get("/app")).text
    assets = asset_paths(page)
    assert any(path.endswith(".js") for path in assets)
    assert any(path.endswith(".css") for path in assets)
    for path in assets:
        r = await api_client.get(path)
        assert r.status_code == 200, path
        assert "immutable" in r.headers["cache-control"]
        expected = "text/javascript" if path.endswith(".js") else "text/css"
        assert r.headers["content-type"].startswith(expected)


async def test_app_page_has_a_link_preview(api_client: httpx.AsyncClient) -> None:
    page = (await api_client.get("/app")).text
    # Shared links show the landing page's image: an absolute URL, since crawlers fetch it
    # from anywhere, and a <meta> the page itself never loads, so the CSP is unchanged.
    for tag in ("og:title", "og:description", "og:image", "twitter:card", "twitter:image"):
        assert re.search(rf'<meta (?:property|name)="{tag}" content="[^"]+"', page), tag
    assert '"https://quiztonic.bvelabs.dev/og.png"' in page


async def test_app_page_is_self_contained(api_client: httpx.AsyncClient) -> None:
    r = await api_client.get("/app")
    page = r.text
    # No third-party script, stylesheet or font: the page must work offline next to the API.
    assert not re.search(r'(?:src|href)="(?:https?:)?//', page)
    csp = r.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    # The CSP allows no inline script, so the page has none.
    assert not re.search(r"<script(?![^>]*\bsrc=)", page)


def test_built_assets_name_only_the_api_fonts() -> None:
    # The styles load the typefaces from /app/fonts/, never from another host.
    css = "".join(path.read_text(encoding="utf-8") for path in (BUILD / "assets").glob("*.css"))
    fonts = set(re.findall(r'url\("?([^")]+\.woff2)"?\)', css))
    assert fonts == {
        "/app/fonts/bricolage-grotesque.woff2",
        "/app/fonts/literata.woff2",
        "/app/fonts/literata-italic.woff2",
    }


async def test_app_assets_refuse_any_other_file(api_client: httpx.AsyncClient) -> None:
    for name in ("missing.js", "..%2Findex.html", "index.html"):
        r = await api_client.get(f"/app/assets/{name}")
        assert r.status_code == 404
        assert r.json()["code"] == "not_found"


async def test_unknown_app_address_is_not_found(api_client: httpx.AsyncClient) -> None:
    r = await api_client.get("/app/nowhere")
    assert r.status_code == 404


async def test_root_redirects_to_the_app(api_client: httpx.AsyncClient) -> None:
    r = await api_client.get("/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "/app"


async def test_app_can_be_disabled(
    api_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> None:
    settings = api_settings.model_copy(
        update={"app": api_settings.app.model_copy(update={"enabled": False})}
    )
    async with make_client(settings, service) as client:
        page_response = await client.get("/app")
        library = await client.get("/app/quizzes")
        root = await client.get("/", follow_redirects=False)
        page = (await client.get("/app/fonts/literata.woff2")).status_code
    assert page_response.status_code == 404
    assert page_response.json()["code"] == "not_found"
    assert library.status_code == 404
    assert root.status_code == 404
    assert page == 404


async def test_app_routes_stay_out_of_the_openapi_contract(api_client: httpx.AsyncClient) -> None:
    paths = (await api_client.get("/openapi.json")).json()["paths"]
    assert "/" not in paths
    assert not any(path.startswith("/app") for path in paths)


async def test_app_page_declares_an_icon(api_client: httpx.AsyncClient) -> None:
    # Without it, browsers request /favicon.ico and log a 404 on every visit.
    assert 'rel="icon"' in (await api_client.get("/app")).text


async def test_app_fonts_are_served_from_the_api(api_client: httpx.AsyncClient) -> None:
    for name in ("bricolage-grotesque.woff2", "literata.woff2", "literata-italic.woff2"):
        r = await api_client.get(f"/app/fonts/{name}")
        assert r.status_code == 200
        assert r.headers["content-type"] == "font/woff2"
        assert r.content[:4] == b"wOF2"
        assert "max-age" in r.headers["cache-control"]


async def test_app_files_forbid_type_sniffing(api_client: httpx.AsyncClient) -> None:
    page = await api_client.get("/app")
    paths = ["/app", *asset_paths(page.text), "/app/fonts/literata.woff2"]
    for path in paths:
        r = await api_client.get(path)
        assert r.headers["x-content-type-options"] == "nosniff", path


async def test_app_fonts_refuse_any_other_file(api_client: httpx.AsyncClient) -> None:
    for name in ("OFL-Literata.txt", "missing.woff2", "..%2Fapp%2Findex.html"):
        r = await api_client.get(f"/app/fonts/{name}")
        assert r.status_code == 404
        assert r.json()["code"] == "not_found"


@pytest.mark.parametrize(
    "path", ["/demo", "/demo/play", "/demo/quizzes/q1", "/demo/fonts/literata.woff2"]
)
async def test_the_former_demo_address_is_gone(api_client: httpx.AsyncClient, path: str) -> None:
    # The interface left /demo for /app (docs/decisions.md): no redirect, a plain 404.
    r = await api_client.get(path, follow_redirects=False)
    assert r.status_code == 404
