"""Every route needs the client key, except a short public list (docs/api.md#authentication).

The routes are read from the app itself, review mode on, so a route added later is covered
without a word here: it gets a 401 without a key, or the test fails until it is put in ``PUBLIC``
with a reason. The public routes neither spend credit nor read anyone's quizzes. The quiz memory
is not opened here, the strictest case: a request without a key gets the 401 before it learns
that the memory is off (tests/api/test_memory.py covers the memory on).
"""

import re
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from quiztonic.api.app import create_app
from quiztonic.config import AppSettings, Settings
from quiztonic.service import QuizService

PUBLIC = {
    # Liveness and readiness probes: no model call, no data (F-20).
    ("GET", "/v1/health"),
    ("GET", "/v1/ready"),
    # Signing in and out of a browser session, and asking whether one is open (C-69).
    ("GET", "/v1/session"),
    ("POST", "/v1/session"),
    ("DELETE", "/v1/session"),
    # The API contract and its viewers.
    ("GET", "/openapi.json"),
    ("GET", "/docs"),
    ("GET", "/redoc"),
    # The web app's shell, scripts and fonts: it asks for the key before any call.
    ("GET", "/"),
    ("GET", "/app"),
    ("GET", "/app/play"),
    ("GET", "/app/results"),
    ("GET", "/app/quizzes"),
    ("GET", "/app/quizzes/{quiz_id}"),
    ("GET", "/app/settings"),
    ("GET", "/app/help"),
    ("GET", "/app/assets/{name}"),
    ("GET", "/app/fonts/{name}"),
}
WRONG_KEY = {"Authorization": "Bearer qt_not_a_key_of_this_server"}
_PARAMETER = re.compile(r"\{[^}]+\}")


def _routes(app: FastAPI) -> Iterator[tuple[str, str]]:
    """Every (method, path) the app answers, routers included, HEAD aside."""
    for route in app.routes:
        # An included router (FastAPI ≥ 0.165) yields its routes with their full paths.
        contexts = getattr(route, "effective_route_contexts", None)
        entries = list(contexts()) if contexts else [route]
        for entry in entries:
            for method in sorted(getattr(entry, "methods", None) or ()):
                if method != "HEAD":
                    yield method, str(getattr(entry, "path", ""))


@pytest.fixture
def full_settings(api_settings: Settings, tmp_path: Path) -> Settings:
    return api_settings.model_copy(update={"app": AppSettings(review_dir=tmp_path / "reviews")})


@pytest.fixture
def routes(full_settings: Settings, service: QuizService) -> set[tuple[str, str]]:
    return set(_routes(create_app(full_settings, service=service)))


@pytest.fixture
async def full_client(
    full_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> AsyncIterator[httpx.AsyncClient]:
    async with make_client(full_settings, service) as client:
        yield client


def test_the_route_table_is_read_whole(routes: set[tuple[str, str]]) -> None:
    # If FastAPI changed how it lists routes, the test below would check nothing: fail here.
    assert {
        ("POST", "/v1/quizzes"),
        ("POST", "/v1/quizzes/from-file"),
        ("GET", "/v1/quizzes/{quiz_id}"),
        ("POST", "/app/reviews"),
    } <= routes


def test_every_public_route_exists(routes: set[tuple[str, str]]) -> None:
    assert sorted(PUBLIC - routes) == []


async def test_every_other_route_needs_the_key(
    routes: set[tuple[str, str]], full_client: httpx.AsyncClient
) -> None:
    open_routes: list[str] = []
    for method, path in sorted(routes - PUBLIC):
        url = _PARAMETER.sub("abc", path)
        for headers in ({}, WRONG_KEY):
            response = await full_client.request(method, url, headers=headers, json={})
            if response.status_code != 401 or response.json().get("code") != "unauthorized":
                open_routes.append(f"{method} {path} -> {response.status_code}")
    assert open_routes == [], "routes answering without a valid key"
