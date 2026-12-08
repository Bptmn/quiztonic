"""RFC 9457 problem responses and the exception handlers that produce them."""

import re
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from quiztonic.api.disconnect import ClientDisconnected
from quiztonic.domain.errors import InvalidRequest, PayloadTooLarge, QuizTonicError

_MAX_VALIDATION_ITEMS = 5
# Problem codes for the other HTTP errors Starlette raises itself, such as the multipart parser's
# limits (too many fields, a form part over 1 MiB). Any other status gets ``http_error``.
_HTTP_ERROR_CODES = {400: InvalidRequest.code, 413: PayloadTooLarge.code}
PROBLEM_MEDIA_TYPE = "application/problem+json"
_LONE_SURROGATE = re.compile(r"[\ud800-\udfff]")
# nginx's code for a request whose client closed the connection: only the access log sees it.
CLIENT_CLOSED_REQUEST = 499


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "req_unknown"))


def problem_response(
    status: int,
    code: str,
    detail: str,
    request_id: str,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """The problem document. A detail may echo the client's own input (the focus sections of
    ``focus_empty``): a lone surrogate from a JSON ``\\ud800`` escape, which UTF-8 cannot
    encode, becomes U+FFFD, as in the document text (docs/ingestion.md#normalization), instead of a
    500."""
    detail = _LONE_SURROGATE.sub("\ufffd", detail)
    return JSONResponse(
        status_code=status,
        content={
            "type": f"urn:quiztonic:problem:{code}",
            "title": code.replace("_", " ").capitalize(),
            "status": status,
            "detail": detail,
            "instance": request_id,
            "code": code,
        },
        media_type=PROBLEM_MEDIA_TYPE,
        headers=headers,
    )


def _validation_summary(exc: RequestValidationError) -> str:
    # Only locations and messages: never ``input``, which may contain document text.
    errors = exc.errors()
    parts = [
        f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in errors[:_MAX_VALIDATION_ITEMS]
    ]
    if len(errors) > _MAX_VALIDATION_ITEMS:
        parts.append(f"and {len(errors) - _MAX_VALIDATION_ITEMS} more")
    return "; ".join(parts) or "Request validation failed."


async def _domain_error(request: Request, exc: Exception) -> Response:
    exc = cast(QuizTonicError, exc)
    return problem_response(exc.status, exc.code, exc.detail, _request_id(request))


async def _validation_error(request: Request, exc: Exception) -> Response:
    exc = cast(RequestValidationError, exc)
    if any(error["type"] == "json_invalid" for error in exc.errors()):
        # Not JSON at all (400), as opposed to JSON that breaks the schema (422).
        return problem_response(
            InvalidRequest.status,
            InvalidRequest.code,
            "The request body is not valid JSON.",
            _request_id(request),
        )
    return problem_response(422, "validation_error", _validation_summary(exc), _request_id(request))


async def _http_exception(request: Request, exc: Exception) -> Response:
    exc = cast(StarletteHTTPException, exc)
    request_id = _request_id(request)
    if exc.status_code == 401:
        return unauthorized(request_id, dict(exc.headers or {}))
    if exc.status_code == 404:
        return problem_response(404, "not_found", "No endpoint matches this path.", request_id)
    if exc.status_code == 405:  # keeps the ``Allow`` header set by the router
        return problem_response(
            405,
            "method_not_allowed",
            "This endpoint does not accept this HTTP method.",
            request_id,
            dict(exc.headers or {}),
        )
    # Starlette's own messages (e.g. "Too many fields"), never the submitted content.
    code = _HTTP_ERROR_CODES.get(exc.status_code, "http_error")
    return problem_response(
        exc.status_code, code, str(exc.detail), request_id, dict(exc.headers or {})
    )


async def _client_disconnected(request: Request, exc: Exception) -> Response:
    return problem_response(
        CLIENT_CLOSED_REQUEST,
        "client_disconnected",
        "The client closed the connection before the response.",
        _request_id(request),
    )


def unauthorized(request_id: str, headers: dict[str, str] | None = None) -> JSONResponse:
    """The 401 problem, with the ``WWW-Authenticate: Bearer`` challenge."""
    return problem_response(
        401,
        "unauthorized",
        "Missing or invalid API key.",
        request_id,
        {"WWW-Authenticate": "Bearer", **(headers or {})},
    )


def internal_error(request_id: str) -> JSONResponse:
    """The 500 problem: a generic message, never the exception's text."""
    return problem_response(500, "internal_error", "An unexpected error occurred.", request_id)


async def _unhandled(request: Request, exc: Exception) -> Response:
    """Last resort, in Starlette's ServerErrorMiddleware.

    ``RequestContextMiddleware`` logs and answers unexpected exceptions itself; one reaches this
    point only when its response had already started, or from that middleware itself. Starlette
    re-raises it after this handler and the server logs it then: logging it here too would write
    it twice.
    """
    request_id = _request_id(request)
    headers = {"X-Request-ID": request_id}
    if trace_id := getattr(request.state, "trace_id", None):
        headers["X-Trace-ID"] = str(trace_id)
    response = internal_error(request_id)
    response.headers.update(headers)
    return response


def install_problem_handlers(app: FastAPI) -> None:
    app.add_exception_handler(QuizTonicError, _domain_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_exception)
    app.add_exception_handler(ClientDisconnected, _client_disconnected)
    app.add_exception_handler(Exception, _unhandled)
    _declare_problems_in_openapi(app)


def _declare_problems_in_openapi(app: FastAPI) -> None:
    """Declare every error response as ``application/problem+json``, as the handlers send it.

    FastAPI documents an additional response's ``model`` under the route's own media type
    (``application/json``), and every 4xx and 5xx of this API is a problem (docs/api.md#errors).
    """
    build = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = build()  # cached by FastAPI in app.openapi_schema: patched once, in place
            for operations in schema.get("paths", {}).values():
                for operation in operations.values():
                    for status, response in operation.get("responses", {}).items():
                        content = response.get("content", {})
                        if status[:1] in ("4", "5") and "application/json" in content:
                            content[PROBLEM_MEDIA_TYPE] = content.pop("application/json")
        return app.openapi_schema or build()

    app.openapi = openapi  # type: ignore[method-assign]  # FastAPI's documented extension point
