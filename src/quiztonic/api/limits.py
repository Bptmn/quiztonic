"""Early rejection of oversized request bodies, before the multipart parser runs."""

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from quiztonic.api.problems import problem_response

# Room for the multipart envelope and the ``options`` field around the file itself.
ENVELOPE_ALLOWANCE_BYTES = 1024 * 1024


class BodyLimitMiddleware:
    """Answers 413 when ``Content-Length`` exceeds the upload limit (pure ASGI).

    Requests without ``Content-Length`` (chunked) pass through: the route reads the upload in
    bounded chunks and enforces the exact limit.
    """

    def __init__(self, app: ASGIApp, *, max_file_mb: int, prefix: str = "/v1/quizzes") -> None:
        self.app = app
        self._limit = max_file_mb * 1024 * 1024 + ENVELOPE_ALLOWANCE_BYTES
        self._prefix = prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["method"] == "POST"
            and scope["path"].startswith(self._prefix)
        ):
            for name, value in scope["headers"]:
                if name == b"content-length":
                    try:
                        too_large = int(value) > self._limit
                    except ValueError:
                        too_large = False
                    if too_large:
                        request_id = str(scope.get("state", {}).get("request_id", "req_unknown"))
                        response: JSONResponse = problem_response(
                            413,
                            "payload_too_large",
                            f"The request body exceeds the maximum of {self._limit} bytes.",
                            request_id,
                        )
                        await response(scope, receive, send)
                        return
        await self.app(scope, receive, send)
