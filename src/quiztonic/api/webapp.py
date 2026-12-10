"""The web app served next to the API: ``GET /app``, its screens, assets and fonts.

The app is a React build (``web/``, compiled into ``api/static/app/`` and committed, C-67), so
running QuizTonic needs Python only. It calls the public quiz endpoints with the client key,
exactly like an integrator would, and stays out of the OpenAPI contract. Its typefaces are served
from the package, never from a third-party host (C-63), so the page works offline and its
Content-Security-Policy allows ``'self'`` only.

Each screen with an address (``PAGE_PATHS``) gets the same page; the app reads the path. With a
review directory (``QUIZTONIC_APP__REVIEW_DIR``), the page opens in review mode: its ``<body>``
carries ``data-review-mode="on"`` and it saves reviews through ``api/review.py``.
"""

from functools import cache
from importlib.resources import files
from importlib.resources.abc import Traversable

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from quiztonic.api.deps import SettingsDep

router = APIRouter(include_in_schema=False)

# The only files served under /app/fonts/: a fixed list, so no path ever reaches the filesystem.
FONTS = frozenset({"bricolage-grotesque.woff2", "literata.woff2", "literata-italic.woff2"})
_FONT_CACHE = "public, max-age=604800"
# Build assets carry a content hash in their name: a new build gets new names.
_ASSET_CACHE = "public, max-age=31536000, immutable"
# Browsers must use the declared type, never guess one from the content.
_NOSNIFF = {"X-Content-Type-Options": "nosniff"}
_ASSET_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
# The app's screens that have an address (web/src/lib/router.ts).
PAGE_PATHS = (
    "/app",
    "/app/play",
    "/app/results",
    "/app/quizzes",
    "/app/quizzes/{quiz_id}",
    "/app/settings",
    "/app/help",
)
# Scripts, styles, fonts and calls from this origin only; the icon is a data: URL and the quiz
# download a blob: URL. No inline script or style element (style attributes come from React).
CSP = (
    "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; "
    "form-action 'none'; frame-ancestors 'none'"
)


def _app_dir() -> Traversable:
    return files("quiztonic.api").joinpath("static", "app")


@cache
def _page() -> str:
    return _app_dir().joinpath("index.html").read_text(encoding="utf-8")


@cache
def _assets() -> dict[str, bytes]:
    # Read once: the served names are exactly the files of the build, so no path from the
    # request ever reaches the filesystem.
    folder = _app_dir().joinpath("assets")
    return {
        item.name: item.read_bytes()
        for item in folder.iterdir()
        if item.is_file() and any(item.name.endswith(suffix) for suffix in _ASSET_TYPES)
    }


@cache
def _font(name: str) -> bytes:
    return files("quiztonic.api").joinpath("static", "fonts", name).read_bytes()


@router.get("/")
async def root() -> RedirectResponse:
    return RedirectResponse("/app")


async def page(settings: SettingsDep) -> HTMLResponse:
    page = _page()
    if settings.app.review_dir is not None:
        page = page.replace("<body>", '<body data-review-mode="on">', 1)
    return HTMLResponse(
        page,
        headers={"Content-Security-Policy": CSP, "Cache-Control": "no-cache", **_NOSNIFF},
    )


for _path in PAGE_PATHS:
    router.add_api_route(_path, page, methods=["GET"])


@router.get("/app/assets/{name}")
async def asset(name: str) -> Response:
    content = _assets().get(name)
    if content is None:
        raise HTTPException(status_code=404)  # the usual not_found problem
    media_type = _ASSET_TYPES[name[name.rindex(".") :]]
    return Response(
        content, media_type=media_type, headers={"Cache-Control": _ASSET_CACHE, **_NOSNIFF}
    )


@router.get("/app/fonts/{name}")
async def font(name: str) -> Response:
    if name not in FONTS:
        raise HTTPException(status_code=404)  # the usual not_found problem
    return Response(
        _font(name), media_type="font/woff2", headers={"Cache-Control": _FONT_CACHE, **_NOSNIFF}
    )
