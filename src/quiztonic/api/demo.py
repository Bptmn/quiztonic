"""Minimal test page served next to the API (``GET /demo``).

A single self-contained HTML file: it calls the public quiz endpoints with the operator's client
key, exactly like an integrator would, so it needs no extra backend logic. It is a testing aid,
not the product UI (PRD D8), and stays out of the OpenAPI contract.
"""

from functools import cache
from importlib.resources import files

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

router = APIRouter(include_in_schema=False)


@cache
def _page() -> str:
    return files("quiztonic.api").joinpath("static", "demo.html").read_text(encoding="utf-8")


@router.get("/")
async def root() -> RedirectResponse:
    return RedirectResponse("/demo")


@router.get("/demo")
async def demo() -> HTMLResponse:
    return HTMLResponse(_page())
