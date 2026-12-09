"""Request id propagation, access logging and the 500 problem (pure ASGI: contextvars stay intact).

Every response gets ``X-Request-ID``; a response to a request for which a quiz route generated
a trace id (``scope["state"]["trace_id"]``) also gets ``X-Trace-ID``, errors included.

An unexpected exception is logged here once, with the request's ids, and answered with the 500
problem. It does not propagate: Starlette's ServerErrorMiddleware would re-raise it, and the
server would log it a second time as multiline plain text, breaking the JSON log.
"""

import asyncio
import time
import uuid

import structlog
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from quiztonic.api.problems import internal_error

logger = structlog.get_logger("quiztonic.access")
error_logger = structlog.get_logger("quiztonic.api.problems")

# Polled by the Docker healthcheck every 30 s: an access line each time drowns real requests.
_UNLOGGED_PATHS = frozenset({"/v1/health"})


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = "req_" + uuid.uuid4().hex[:16]
        state = scope.setdefault("state", {})
        state["request_id"] = request_id
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        status: int | None = 500
        cancelled = False
        started = False
        start = time.perf_counter()

        async def send_wrapper(message: Message) -> None:
            nonlocal status, started
            if message["type"] == "http.response.start":
                status = message["status"]
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                if trace_id := state.get("trace_id"):
                    headers["X-Trace-ID"] = trace_id
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except asyncio.CancelledError:  # shutdown: no answer, and not a server error
            cancelled = True
            if not started:
                status = None
            raise
        except Exception:
            if started:
                raise  # nothing left to answer with: the server closes the connection
            error_logger.exception(
                "unhandled_exception", request_id=request_id, trace_id=state.get("trace_id")
            )
            await internal_error(request_id)(scope, receive, send_wrapper)
        finally:
            if scope["path"] not in _UNLOGGED_PATHS:
                logger.info(
                    "request",
                    method=scope["method"],
                    path=scope["path"],
                    status=status,
                    **({"cancelled": True} if cancelled else {}),
                    duration_ms=round((time.perf_counter() - start) * 1000, 1),
                )
            structlog.contextvars.clear_contextvars()
