"""Client authentication (docs/api.md#authentication): an API key, or a browser session.

On a demo instance (C-72, ``api/demo.py``) every request passes as the ``demo`` key id, and
the gate answers 403 ``demo_read_only`` to any POST but an attempt, before the body is read.

A request is authenticated by a bearer key whose SHA-256 is configured, or, when the instance has
a password, by a valid session cookie (``api/session.py``, C-69). Two layers check the same
thing. ``ApiKeyGateMiddleware`` answers before the app reads the request body: FastAPI parses a
JSON or multipart body before it resolves any dependency, so without it an unauthenticated client
could make the server read up to the upload cap first (C-62). The ``require_api_key`` dependency
then gives the route the key id (``session`` for a browser session) and declares the
``HTTPBearer`` scheme in OpenAPI.

**Same origin for changes made with the session.** The browser sends the cookie by itself, and
``SameSite=Strict`` looks only at the site: a page on ``blog.example.dev`` is the same site as
``app.example.dev``. So any change (every method but GET, HEAD and OPTIONS) authenticated by the
cookie must come from this server's own page: its ``Origin`` must name the host the request was
sent to, else 403 ``cross_origin``. A bearer key is never sent by the browser on its own, so it
needs no such check.
"""

import time
from collections.abc import Collection, Mapping
from http.cookies import CookieError, SimpleCookie
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.security.utils import get_authorization_scheme_param
from starlette.types import ASGIApp, Receive, Scope, Send

from quiztonic.api.demo import DEMO_KEY_ID, READ_ONLY_DETAIL
from quiztonic.api.deps import SettingsDep
from quiztonic.api.limits import ATTEMPT_SUFFIX, route_path
from quiztonic.api.problems import problem_response, unauthorized
from quiztonic.config import Settings
from quiztonic.domain.api_keys import verify_api_key
from quiztonic.domain.errors import CrossOrigin, DemoReadOnly
from quiztonic.domain.sessions import SESSION_KEY_ID, SessionKeys, session_valid

SESSION_COOKIE = "quiztonic_session"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
CROSS_ORIGIN_DETAIL = "Changes made with the browser session must come from this server's own page."

_bearer = HTTPBearer(auto_error=False)


def session_keys_of(state: object) -> SessionKeys | None:
    """The session keys the app derived from its password at startup, if it has one."""
    keys: SessionKeys | None = getattr(state, "session_keys", None)
    return keys


def cookie_session(cookies: Mapping[str, str], keys: SessionKeys | None) -> bool:
    value = cookies.get(SESSION_COOKIE)
    return keys is not None and value is not None and session_valid(keys, value, time.time())


def same_origin(headers: Mapping[str, str]) -> bool:
    """Whether the request's ``Origin`` names the host it was sent to (scheme aside: behind a
    TLS proxy the server sees plain HTTP while the page is HTTPS)."""
    origin = headers.get("origin")
    host = headers.get("host")
    return bool(origin and host) and urlsplit(origin).netloc.lower() == str(host).lower()


async def require_api_key(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: SettingsDep,
) -> str:
    """The key id of a valid bearer key, or ``session`` for a valid session cookie; else a 401.

    A change authenticated by the cookie alone must come from this server's page (403). On a
    demo instance, anyone passes as ``demo``."""
    if settings.demo:
        return DEMO_KEY_ID
    if credentials is not None:
        matched = verify_api_key(credentials.credentials, settings.api_key_hashes)
        if matched is not None:
            return matched
    elif cookie_session(request.cookies, session_keys_of(request.app.state)):
        if request.method not in SAFE_METHODS and not same_origin(request.headers):
            raise CrossOrigin(CROSS_ORIGIN_DETAIL)
        return SESSION_KEY_ID
    raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})


# The key id of the request's valid bearer key (`session` for a browser session): the dependency
# every protected route takes.
ApiKeyId = Annotated[str, Depends(require_api_key)]


def _header(scope: Scope, name: bytes) -> str | None:
    value = next((v for k, v in scope["headers"] if k == name), None)
    return value.decode("latin-1") if value is not None else None


def _bearer_key(scope: Scope) -> str | None:
    """The bearer key of the ``Authorization`` header, read as ``HTTPBearer`` reads it."""
    header = _header(scope, b"authorization")
    if header is None:
        return None
    scheme, key = get_authorization_scheme_param(header)
    return key if scheme.lower() == "bearer" and key else None


def _cookies(scope: Scope) -> dict[str, str]:
    jar: SimpleCookie = SimpleCookie()
    try:
        jar.load(_header(scope, b"cookie") or "")
    except CookieError:
        return {}
    return {name: morsel.value for name, morsel in jar.items()}


class ApiKeyGateMiddleware:
    """Answers the 401 problem to a POST on a protected path without a valid key or session,
    and the 403 to one made with the session from another page, before the body is read (pure
    ASGI). It reads the settings and session keys on the app, as the dependency does."""

    def __init__(
        self, app: ASGIApp, *, paths: Collection[str], prefixes: Collection[str] = ()
    ) -> None:
        self.app = app
        self._paths = frozenset(paths)
        self._prefixes = tuple(prefixes)

    def _guarded(self, path: str) -> bool:
        return path in self._paths or any(path.startswith(p) for p in self._prefixes)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or not self._guarded(route_path(scope))
        ):
            await self.app(scope, receive, send)
            return
        settings: Settings = scope["app"].state.settings
        request_id = str(scope.get("state", {}).get("request_id", "req_unknown"))
        if settings.demo:
            # A visitor may retake a quiz; generating one would cost money (C-72).
            if route_path(scope).endswith(ATTEMPT_SUFFIX):
                await self.app(scope, receive, send)
                return
            response = problem_response(403, DemoReadOnly.code, READ_ONLY_DETAIL, request_id)
            await response(scope, receive, send)
            return
        key = _bearer_key(scope)
        if key is not None:
            if verify_api_key(key, settings.api_key_hashes) is not None:
                await self.app(scope, receive, send)
                return
        elif cookie_session(_cookies(scope), session_keys_of(scope["app"].state)):
            headers = {
                "origin": _header(scope, b"origin") or "",
                "host": _header(scope, b"host") or "",
            }
            if same_origin(headers):
                await self.app(scope, receive, send)
                return
            response = problem_response(403, CrossOrigin.code, CROSS_ORIGIN_DETAIL, request_id)
            await response(scope, receive, send)
            return
        await unauthorized(request_id)(scope, receive, send)
