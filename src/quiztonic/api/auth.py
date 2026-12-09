"""API key authentication (docs/api.md#authentication).

Two layers check the same key. ``ApiKeyGateMiddleware`` answers 401 before the app reads the
request body: FastAPI parses a JSON or multipart body before it resolves any dependency, so
without it an unauthenticated client could make the server read up to the upload cap first
(C-62). The ``require_api_key`` dependency then gives the route the key id and declares the
``HTTPBearer`` scheme in OpenAPI.
"""

from collections.abc import Collection
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.security.utils import get_authorization_scheme_param
from starlette.types import ASGIApp, Receive, Scope, Send

from quiztonic.api.deps import SettingsDep
from quiztonic.api.limits import route_path
from quiztonic.api.problems import unauthorized
from quiztonic.config import Settings
from quiztonic.domain.api_keys import verify_api_key

_bearer = HTTPBearer(auto_error=False)


async def require_api_key(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: SettingsDep,
) -> str:
    """The key id (8 characters of the key's hash) of a valid bearer key, else a 401."""
    if credentials is not None:
        matched = verify_api_key(credentials.credentials, settings.api_key_hashes)
        if matched is not None:
            return matched
    raise HTTPException(status_code=401, headers={"WWW-Authenticate": "Bearer"})


# The key id of the request's valid bearer key: the dependency every protected route takes.
ApiKeyId = Annotated[str, Depends(require_api_key)]


def _bearer_key(scope: Scope) -> str | None:
    """The bearer key of the ``Authorization`` header, read as ``HTTPBearer`` reads it."""
    header = next((v for k, v in scope["headers"] if k == b"authorization"), None)
    if header is None:
        return None
    scheme, key = get_authorization_scheme_param(header.decode("latin-1"))
    return key if scheme.lower() == "bearer" and key else None


class ApiKeyGateMiddleware:
    """Answers the 401 problem to a POST on a protected path without a valid key, before the
    body is read (pure ASGI). It reads the settings on the app, as the dependency does."""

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
        key = _bearer_key(scope)
        if key is not None and verify_api_key(key, settings.api_key_hashes) is not None:
            await self.app(scope, receive, send)
            return
        request_id = str(scope.get("state", {}).get("request_id", "req_unknown"))
        await unauthorized(request_id)(scope, receive, send)
