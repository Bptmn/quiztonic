from collections.abc import Callable
from typing import Any

import httpx

from quiztonic.config import Settings
from quiztonic.service import QuizService


async def test_demo_page_is_served_as_html(api_client: httpx.AsyncClient) -> None:
    r = await api_client.get("/demo")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    page = r.text
    assert 'id="demo-form"' in page
    assert 'name="file"' in page
    assert "/v1/quizzes/from-file" in page
    assert "/v1/quizzes" in page
    assert 'value="url"' in page and 'id="url"' in page  # a web page by address (F-6)


async def test_demo_file_field_accepts_every_upload_format(api_client: httpx.AsyncClient) -> None:
    # Every file is uploaded as it is: the server reads its format (F-36, F-39, F-40, F-41).
    page = (await api_client.get("/demo")).text
    accept = (
        'accept="application/pdf,.pdf,.docx,.pptx,.odt,.odp,.epub,application/epub+zip,.srt,.vtt,'
        "text/vtt,image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp,text/markdown,.md,"
        '.markdown,text/plain,.txt"'
    )
    assert accept in page
    assert "textFileType" not in page


async def test_demo_card_folds_the_quotes_until_asked(api_client: httpx.AsyncClient) -> None:
    page = (await api_client.get("/demo")).text
    # The proof stays folded behind a button, open by default only in review mode.
    assert '"See the quotes"' in page
    assert "proof.open = REVIEW;" in page


async def test_demo_page_is_self_contained(api_client: httpx.AsyncClient) -> None:
    page = (await api_client.get("/demo")).text
    # No third-party script or stylesheet: the page must work offline next to the API.
    assert "<script src=" not in page
    assert '<link rel="stylesheet"' not in page


async def test_root_redirects_to_demo(api_client: httpx.AsyncClient) -> None:
    r = await api_client.get("/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "/demo"


async def test_demo_can_be_disabled(
    api_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> None:
    settings = api_settings.model_copy(update={"demo_enabled": False})
    async with make_client(settings, service) as client:
        demo = await client.get("/demo")
        root = await client.get("/", follow_redirects=False)
    assert demo.status_code == 404
    assert demo.json()["code"] == "not_found"
    assert root.status_code == 404


async def test_demo_routes_stay_out_of_the_openapi_contract(api_client: httpx.AsyncClient) -> None:
    paths = (await api_client.get("/openapi.json")).json()["paths"]
    assert "/demo" not in paths
    assert "/" not in paths


async def test_demo_page_declares_an_icon(api_client: httpx.AsyncClient) -> None:
    # Without it, browsers request /favicon.ico and log a 404 on every visit.
    assert 'rel="icon"' in (await api_client.get("/demo")).text


async def test_demo_fonts_are_served_from_the_api(api_client: httpx.AsyncClient) -> None:
    page = (await api_client.get("/demo")).text
    for name in ("bricolage-grotesque.woff2", "literata.woff2", "literata-italic.woff2"):
        assert f"/demo/fonts/{name}" in page
        r = await api_client.get(f"/demo/fonts/{name}")
        assert r.status_code == 200
        assert r.headers["content-type"] == "font/woff2"
        assert r.content[:4] == b"wOF2"
        assert "max-age" in r.headers["cache-control"]


async def test_demo_fonts_refuse_any_other_file(api_client: httpx.AsyncClient) -> None:
    for name in ("OFL-Literata.txt", "missing.woff2", "..%2Fdemo.html"):
        r = await api_client.get(f"/demo/fonts/{name}")
        assert r.status_code == 404
        assert r.json()["code"] == "not_found"


async def test_demo_font_routes_stay_out_of_the_openapi_contract(
    api_client: httpx.AsyncClient,
) -> None:
    paths = (await api_client.get("/openapi.json")).json()["paths"]
    assert not any(path.startswith("/demo") for path in paths)


async def test_demo_page_takes_the_key_from_the_address_fragment(
    api_client: httpx.AsyncClient,
) -> None:
    # start.sh opens /demo#key=…; the page reads the fragment and removes it from the address.
    page = (await api_client.get("/demo")).text
    assert 'location.hash.slice(1)).get("key")' in page
    assert "history.replaceState" in page


async def test_demo_page_hides_the_key_box_when_start_sh_gave_the_key(
    api_client: httpx.AsyncClient,
) -> None:
    # With the key from start.sh the page is the app as a user sees it: no key box, and a 401
    # means the session stopped, not a wrong key to paste.
    page = (await api_client.get("/demo")).text
    assert '$("key-box").hidden = Boolean(sessionKey);' in page
    assert "This session has ended" in page
    assert "make demo" not in page
