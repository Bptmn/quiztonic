"""Browser sessions opened with the instance password (docs/api.md#browser-sessions, C-69)."""

import time
from collections.abc import AsyncIterator, Callable
from functools import cache
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import SecretStr

import quiztonic.api.app as app_module
from quiztonic.api.app import create_app
from quiztonic.api.auth import SESSION_COOKIE
from quiztonic.config import Settings
from quiztonic.domain.sessions import (
    SESSION_SECONDS,
    derive_session_keys,
    issue_session,
    session_valid,
)
from quiztonic.service import QuizService
from quiztonic.storage.quizzes import QuizStore
from tests.api.conftest import AUTH

PASSWORD = "correct horse battery staple"  # noqa: S105 - a test value
# scrypt takes a few tenths of a second by design: derive each password once per run.
_keys = cache(derive_session_keys)
SAME_ORIGIN = {"Origin": "http://test"}


@pytest.fixture(autouse=True)
def _derive_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_module, "derive_session_keys", _keys)


@pytest.fixture
def password_settings(api_settings: Settings) -> Settings:
    return api_settings.model_copy(update={"app_password": SecretStr(PASSWORD)})


@pytest.fixture
def store(tmp_path: Path) -> QuizStore:
    store = QuizStore(tmp_path / "quiztonic.sqlite")
    store.open()
    return store


@pytest.fixture
def open_client(service: QuizService, store: QuizStore) -> Callable[[Settings], httpx.AsyncClient]:
    def factory(settings: Settings) -> httpx.AsyncClient:
        app = create_app(settings, service=service, store=store)
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    return factory


@pytest.fixture
async def client(
    password_settings: Settings, open_client: Callable[[Settings], httpx.AsyncClient]
) -> AsyncIterator[httpx.AsyncClient]:
    async with open_client(password_settings) as c:
        yield c


async def _sign_in(
    client: httpx.AsyncClient, password: str = PASSWORD, **kw: Any
) -> httpx.Response:
    return await client.post("/v1/session", json={"password": password}, **kw)


async def test_without_a_password_the_app_asks_for_a_key(
    api_settings: Settings, open_client: Callable[[Settings], httpx.AsyncClient]
) -> None:
    async with open_client(api_settings) as client:
        r = await client.get("/v1/session")
        assert r.json() == {"password_login": False, "signed_in": False, "demo": False}
        assert (await _sign_in(client)).status_code == 401


async def test_signing_in_sets_a_protected_cookie_of_thirty_days(
    client: httpx.AsyncClient,
) -> None:
    state = (await client.get("/v1/session")).json()
    assert state == {"password_login": True, "signed_in": False, "demo": False}
    r = await _sign_in(client)
    assert r.status_code == 204
    cookie = r.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    for attribute in ("HttpOnly", "SameSite=strict", f"Max-Age={SESSION_SECONDS}", "Path=/"):
        assert attribute.lower() in cookie.lower()
    assert "secure" not in cookie.lower()  # plain HTTP: a Secure cookie would never come back
    assert (await client.get("/v1/session")).json()["signed_in"] is True


async def test_the_cookie_is_secure_behind_a_tls_proxy(client: httpx.AsyncClient) -> None:
    r = await _sign_in(client, headers={"X-Forwarded-Proto": "https"})
    assert "; secure" in r.headers["set-cookie"].lower()


async def test_a_wrong_password_is_refused_without_a_cookie(client: httpx.AsyncClient) -> None:
    r = await _sign_in(client, "not the password at all")
    assert r.status_code == 401 and r.json()["code"] == "unauthorized"
    assert "set-cookie" not in r.headers


async def test_sign_in_attempts_are_limited(client: httpx.AsyncClient) -> None:
    for _ in range(5):
        assert (await _sign_in(client, "wrong password, try again")).status_code == 401
    r = await _sign_in(client)  # even the right one, for a minute
    assert r.status_code == 429 and r.json()["code"] == "too_many_attempts"
    assert r.headers["retry-after"] == "60"


async def test_the_session_opens_the_protected_routes(client: httpx.AsyncClient) -> None:
    assert (await client.get("/v1/quizzes")).status_code == 401
    await _sign_in(client)
    r = await client.get("/v1/quizzes")
    assert r.status_code == 200 and r.json()["items"] == []
    # A change from this server's own page passes the key check (the quiz does not exist).
    r = await client.post("/v1/quizzes/abc/attempts", json={"answers": []}, headers=SAME_ORIGIN)
    assert r.json()["code"] == "quiz_not_found"


@pytest.mark.parametrize(
    "headers", [{}, {"Origin": "https://blog.example.dev"}, {"Origin": "null"}]
)
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/v1/quizzes"),
        ("POST", "/v1/quizzes/from-file"),
        ("POST", "/v1/quizzes/abc/attempts"),
        ("DELETE", "/v1/quizzes"),
        ("DELETE", "/v1/quizzes/abc"),
    ],
)
async def test_a_change_with_the_session_from_another_page_is_refused(
    client: httpx.AsyncClient, method: str, path: str, headers: dict[str, str]
) -> None:
    await _sign_in(client)
    r = await client.request(method, path, json={}, headers=headers)
    assert r.status_code == 403 and r.json()["code"] == "cross_origin"


async def test_a_bearer_key_needs_no_origin(client: httpx.AsyncClient) -> None:
    r = await client.request("DELETE", "/v1/quizzes", headers=AUTH)
    assert r.status_code == 204


async def test_a_forged_or_ended_session_is_refused(client: httpx.AsyncClient) -> None:
    keys = _keys(PASSWORD)
    ended = issue_session(keys, time.time() - SESSION_SECONDS - 1)
    good = issue_session(keys, time.time())
    for value in (ended, good[:-1] + ("0" if good[-1] != "0" else "1"), "9999999999.abc", "x"):
        client.cookies.set(SESSION_COOKIE, value)
        assert (await client.get("/v1/quizzes")).status_code == 401
    client.cookies.set(SESSION_COOKIE, good)
    assert (await client.get("/v1/quizzes")).status_code == 200


async def test_a_new_password_ends_every_session(
    client: httpx.AsyncClient,
    password_settings: Settings,
    open_client: Callable[[Settings], httpx.AsyncClient],
) -> None:
    await _sign_in(client)
    value = client.cookies[SESSION_COOKIE]
    renewed = password_settings.model_copy(update={"app_password": SecretStr(PASSWORD + " again")})
    async with open_client(renewed) as other:
        other.cookies.set(SESSION_COOKIE, value)
        assert (await other.get("/v1/quizzes")).status_code == 401


async def test_signing_out_removes_the_cookie(client: httpx.AsyncClient) -> None:
    await _sign_in(client)
    r = await client.delete("/v1/session")
    assert r.status_code == 204 and "max-age=0" in r.headers["set-cookie"].lower()
    assert (await client.get("/v1/quizzes")).status_code == 401


def test_the_session_value_holds_no_password() -> None:
    keys = _keys(PASSWORD)
    value = issue_session(keys, 0)
    assert PASSWORD not in value and "correct" not in repr(keys)
    assert session_valid(keys, value, 1) and not session_valid(keys, value, SESSION_SECONDS)


def test_a_short_password_stops_startup(api_settings: Settings) -> None:
    with pytest.raises(ValueError, match="15 characters"):
        Settings(_env_file=None, openrouter_api_key="sk-or-test", app_password="too short")  # noqa: S106
