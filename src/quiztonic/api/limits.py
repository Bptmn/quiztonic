"""Early rejection of oversized request bodies, before any body parser runs."""

import contextlib

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from quiztonic.api.problems import problem_response

# Room for the multipart envelope and the ``options`` field around the file itself.
ENVELOPE_ALLOWANCE_BYTES = 1024 * 1024
# Worst case of a JSON-encoded character (``\uXXXX``) and slack for the other JSON fields.
JSON_BYTES_PER_CHAR = 6
JSON_OVERHEAD_BYTES = 64 * 1024
QUIZ_PATH_PREFIX = "/v1/quizzes"
UPLOAD_PATH = f"{QUIZ_PATH_PREFIX}/from-file"
# Routes on one stored quiz, such as POST /v1/quizzes/{id}/attempts (api/memory.py).
STORED_QUIZ_PREFIX = f"{QUIZ_PATH_PREFIX}/"
# An attempt holds at most 50 answers of a 64-character id and 10 indices (domain/memory.py):
# a few KB, so 64 KiB leaves room without buffering a quiz-sized body.
ATTEMPT_SUFFIX = "/attempts"
ATTEMPT_LIMIT_BYTES = 64 * 1024
# The web app's review mode re-sends the source with the review (api/review.py).
REVIEW_PATH = "/app/reviews"
REVIEW_RECORD_ALLOWANCE_BYTES = 8 * 1024 * 1024


class _BodyTooLarge(Exception):
    pass


def route_path(scope: Scope) -> str:
    """The path the routes match: behind a proxy, uvicorn keeps the ``root_path`` prefix in
    ``path``, and Starlette strips it before routing (``starlette._utils.get_route_path``)."""
    path: str = scope["path"]
    root_path: str = scope.get("root_path", "")
    if root_path and path.startswith(root_path):
        rest = path[len(root_path) :]
        if not rest or rest.startswith("/"):
            return rest
    return path


class BodyLimitMiddleware:
    """Answers 413 as soon as a quiz request body exceeds its limit (pure ASGI).

    The limit is enforced on ``Content-Length`` up front and on the running byte count of the
    body as it is received, so chunked bodies are cut off too, before the multipart parser or
    ``request.json()`` has buffered them. Limits: upload route, ``max_file_mb`` plus 1 MiB of
    multipart envelope; JSON route, ``max_chars`` x 6 bytes plus 64 KiB; an attempt at a stored
    quiz, 64 KiB; the web app's review route, the upload limit plus 8 MiB for the review itself.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        max_file_mb: int,
        max_chars: int,
    ) -> None:
        self.app = app
        self._upload_limit = max_file_mb * 1024 * 1024 + ENVELOPE_ALLOWANCE_BYTES
        self._json_limit = max_chars * JSON_BYTES_PER_CHAR + JSON_OVERHEAD_BYTES
        self._review_limit = self._upload_limit + REVIEW_RECORD_ALLOWANCE_BYTES

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        path = route_path(scope)
        if path == REVIEW_PATH:
            limit = self._review_limit
        elif path.startswith(STORED_QUIZ_PREFIX) and path.endswith(ATTEMPT_SUFFIX):
            limit = ATTEMPT_LIMIT_BYTES
        elif path.startswith(QUIZ_PATH_PREFIX):
            limit = self._upload_limit if path == UPLOAD_PATH else self._json_limit
        else:
            await self.app(scope, receive, send)
            return

        exceeded = False
        received = 0

        async def limited_receive() -> Message:
            nonlocal exceeded, received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    exceeded = True
                    raise _BodyTooLarge
            return message

        async def guarded_send(message: Message) -> None:
            if not exceeded:  # the app's own (400) reaction to the cut-off body is dropped
                await send(message)

        declared = next((v for k, v in scope["headers"] if k == b"content-length"), None)
        if declared is not None and declared.isdigit() and int(declared) > limit:
            exceeded = True
        else:
            with contextlib.suppress(_BodyTooLarge):
                await self.app(scope, limited_receive, guarded_send)
        if exceeded:
            request_id = str(scope.get("state", {}).get("request_id", "req_unknown"))
            response: JSONResponse = problem_response(
                413,
                "payload_too_large",
                f"The request body exceeds the maximum of {limit} bytes.",
                request_id,
            )
            await response(scope, receive, send)
