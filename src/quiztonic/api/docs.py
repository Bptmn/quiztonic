"""The interactive API documentation, ``/docs`` (Swagger UI) and ``/redoc``.

FastAPI's own pages load their scripts from a CDN at a floating major version
(``swagger-ui-dist@5``), so a new upstream release would run on this origin, next to the web app's
client key, without any change here. These routes serve the same pages with exact versions:
Dependabot does not see them, so bump them by hand with FastAPI.
"""

from fastapi import APIRouter, Request
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.responses import HTMLResponse

SWAGGER_UI_VERSION = "5.36.0"
REDOC_VERSION = "2.5.4"
_CDN = "https://cdn.jsdelivr.net/npm"

router = APIRouter(include_in_schema=False)


def _openapi_url(request: Request) -> str:
    """The schema's address, behind a proxy's root path too, as FastAPI's own pages give it."""
    return str(request.scope.get("root_path", "")).rstrip("/") + "/openapi.json"


@router.get("/docs")
async def swagger_ui(request: Request) -> HTMLResponse:
    return get_swagger_ui_html(
        openapi_url=_openapi_url(request),
        title="QuizTonic - Swagger UI",
        swagger_js_url=f"{_CDN}/swagger-ui-dist@{SWAGGER_UI_VERSION}/swagger-ui-bundle.js",
        swagger_css_url=f"{_CDN}/swagger-ui-dist@{SWAGGER_UI_VERSION}/swagger-ui.css",
    )


@router.get("/redoc")
async def redoc(request: Request) -> HTMLResponse:
    return get_redoc_html(
        openapi_url=_openapi_url(request),
        title="QuizTonic - ReDoc",
        redoc_js_url=f"{_CDN}/redoc@{REDOC_VERSION}/bundles/redoc.standalone.js",
    )
