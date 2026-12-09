"""Browser sessions (docs/api.md#browser-sessions, C-69): sign in with the instance password.

``GET /v1/session`` tells the web app whether this server has a password and whether the browser
is signed in; ``POST /v1/session`` checks the password and sets the session cookie; ``DELETE``
removes it from this browser. The cookie is ``HttpOnly`` (the page's script cannot read it),
``SameSite=Strict`` (never sent with a request started by another site) and ``Secure`` over HTTPS,
including behind a TLS proxy that says so (``X-Forwarded-Proto``). Sign-in attempts are limited:
5 a minute from one address, 20 a minute in all, beyond which the answer is 429 for a minute.
"""

import time
from collections import deque
from typing import Annotated

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from quiztonic.api.auth import SESSION_COOKIE, cookie_session, session_keys_of
from quiztonic.api.problems import problem_response, unauthorized
from quiztonic.api.schemas import Problem
from quiztonic.domain.errors import TooManyAttempts
from quiztonic.domain.sessions import SESSION_SECONDS, issue_session, password_matches

router = APIRouter(prefix="/session", tags=["browser session"])

ATTEMPTS_PER_ADDRESS = 5
ATTEMPTS_IN_ALL = 20
WINDOW_S = 60.0


class SessionState(BaseModel):
    """What the web app needs to choose between the sign-in screen and the key box."""

    password_login: bool = Field(description="The server has an instance password.")
    signed_in: bool = Field(description="This browser holds a valid session.")
    demo: bool = Field(
        default=False,
        description="The public demo instance: open to anyone, read-only, reset every night.",
    )


class SignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: Annotated[str, Field(min_length=1, max_length=1024)]


class AttemptLimiter:
    """Sign-in attempts of the last minute, per address and in all (in memory, per process)."""

    def __init__(self) -> None:
        self._all: deque[float] = deque()
        self._by_address: dict[str, deque[float]] = {}

    def allow(self, address: str, now: float) -> bool:
        """Count one attempt, unless the address or the whole server is over its limit."""
        horizon = now - WINDOW_S
        for queue in (self._all, *self._by_address.values()):
            while queue and queue[0] <= horizon:
                queue.popleft()
        self._by_address = {a: q for a, q in self._by_address.items() if q}
        mine = self._by_address.setdefault(address, deque())
        if len(mine) >= ATTEMPTS_PER_ADDRESS or len(self._all) >= ATTEMPTS_IN_ALL:
            return False
        mine.append(now)
        self._all.append(now)
        return True


def _limiter(request: Request) -> AttemptLimiter:
    state = request.app.state
    if getattr(state, "sign_in_limiter", None) is None:
        state.sign_in_limiter = AttemptLimiter()
    limiter: AttemptLimiter = state.sign_in_limiter
    return limiter


def _secure(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return request.url.scheme == "https" or forwarded == "https"


@router.get("")
async def session_state(request: Request) -> SessionState:
    """Whether this server signs browsers in with a password, and whether this one is."""
    keys = session_keys_of(request.app.state)
    return SessionState(
        password_login=keys is not None,
        signed_in=cookie_session(request.cookies, keys),
        demo=request.app.state.settings.demo,
    )


@router.post(
    "",
    status_code=204,
    responses={
        401: {"model": Problem, "description": "Wrong password, or no password on this server."},
        429: {"model": Problem, "description": "Too many attempts in the last minute."},
    },
)
async def sign_in(body: SignIn, request: Request) -> Response:
    """Check the instance password and open a session of 30 days in this browser."""
    request_id = str(getattr(request.state, "request_id", "req_unknown"))
    address = request.client.host if request.client else "unknown"
    if not _limiter(request).allow(address, time.monotonic()):
        return problem_response(
            TooManyAttempts.status,
            TooManyAttempts.code,
            "Too many sign-in attempts: try again in a minute.",
            request_id,
            {"Retry-After": str(int(WINDOW_S))},
        )
    keys = session_keys_of(request.app.state)
    if keys is None or not password_matches(keys, body.password):
        return unauthorized(request_id)
    response = Response(status_code=204)
    response.set_cookie(
        SESSION_COOKIE,
        issue_session(keys, time.time()),
        max_age=SESSION_SECONDS,
        path="/",
        httponly=True,
        samesite="strict",
        secure=_secure(request),
    )
    return response


@router.delete("", status_code=204)
async def sign_out(request: Request) -> Response:
    """Remove the session from this browser (other browsers keep theirs until it ends)."""
    response = Response(status_code=204)
    response.delete_cookie(
        SESSION_COOKIE, path="/", httponly=True, samesite="strict", secure=_secure(request)
    )
    return response
