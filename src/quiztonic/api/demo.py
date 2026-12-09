"""Test page served next to the API (``GET /demo``) and its fonts (``GET /demo/fonts/...``).

A single HTML file with its styles and script inline: it calls the public quiz endpoints with the
operator's client key, exactly like an integrator would, so it needs no extra backend logic. It is
a testing aid, not the product UI (D8), and stays out of the OpenAPI contract. Its two typefaces
are served from the package, never from a third-party host (C-63), so the page works offline and
a strict Content-Security-Policy can allow ``'self'`` only.

With a review directory (``QUIZTONIC_DEMO__REVIEW_DIR``), the page opens in review mode: its
``<body>`` carries ``data-review-mode="on"`` and it saves reviews through ``api/review.py``.
"""

from functools import cache
from importlib.resources import files

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from quiztonic.api.deps import SettingsDep

router = APIRouter(include_in_schema=False)

# The only files served under /demo/fonts/: a fixed list, so no path ever reaches the filesystem.
FONTS = frozenset({"bricolage-grotesque.woff2", "literata.woff2", "literata-italic.woff2"})
_FONT_CACHE = "public, max-age=604800"


@cache
def _page() -> str:
    return files("quiztonic.api").joinpath("static", "demo.html").read_text(encoding="utf-8")


@cache
def _font(name: str) -> bytes:
    return files("quiztonic.api").joinpath("static", "fonts", name).read_bytes()


@router.get("/")
async def root() -> RedirectResponse:
    return RedirectResponse("/demo")


@router.get("/demo")
async def demo(settings: SettingsDep) -> HTMLResponse:
    page = _page()
    if settings.demo.review_dir is not None:
        page = page.replace("<body>", '<body data-review-mode="on">', 1)
    return HTMLResponse(page)


@router.get("/demo/fonts/{name}")
async def font(name: str) -> Response:
    if name not in FONTS:
        raise HTTPException(status_code=404)  # the usual not_found problem
    return Response(_font(name), media_type="font/woff2", headers={"Cache-Control": _FONT_CACHE})
