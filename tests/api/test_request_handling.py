"""The key is checked before the body is read, and a client that leaves stops its quiz."""

import asyncio
import json
from pathlib import Path

import pytest
import structlog
from starlette.types import Message

from quiztonic.api.app import create_app
from quiztonic.api.disconnect import until_disconnect
from quiztonic.config import Settings
from quiztonic.service import QuizService
from tests.api.conftest import API_KEY
from tests.support.course import MD
from tests.support.service import CostedEmbeddings, build_service


def _scope(path: str, headers: list[tuple[bytes, bytes]], root_path: str = "") -> dict[str, object]:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "server": ("test", 80),
        "client": ("127.0.0.1", 5000),
        "root_path": root_path,
        "path": root_path + path,
        "raw_path": (root_path + path).encode(),
        "query_string": b"",
        "headers": headers,
    }


class _Sent:
    def __init__(self) -> None:
        self.messages: list[Message] = []

    async def __call__(self, message: Message) -> None:
        self.messages.append(message)

    @property
    def status(self) -> int:
        return int(next(m["status"] for m in self.messages if m["type"] == "http.response.start"))

    @property
    def headers(self) -> dict[bytes, bytes]:
        start = next(m for m in self.messages if m["type"] == "http.response.start")
        return dict(start["headers"])

    @property
    def body(self) -> dict[str, object]:
        raw = b"".join(
            m.get("body", b"") for m in self.messages if m["type"] == "http.response.body"
        )
        loaded: dict[str, object] = json.loads(raw)
        return loaded


@pytest.mark.parametrize(
    ("path", "root_path", "authorization"),
    [
        ("/v1/quizzes/from-file", "", None),
        ("/v1/quizzes/from-file", "", b"Bearer qt_wrong_key"),
        ("/v1/quizzes", "", f"Basic {API_KEY}".encode()),
        ("/v1/quizzes", "/api", None),
    ],
)
async def test_an_unauthenticated_quiz_request_is_refused_before_its_body_is_read(
    api_settings: Settings,
    service: QuizService,
    path: str,
    root_path: str,
    authorization: bytes | None,
) -> None:
    app = create_app(api_settings, service=service)
    headers = [(b"content-type", b"multipart/form-data; boundary=x")]
    headers += [(b"authorization", authorization)] if authorization else []
    reads = 0

    async def receive() -> Message:
        nonlocal reads
        reads += 1
        return {"type": "http.request", "body": b"x" * 1024, "more_body": True}

    sent = _Sent()
    await app(_scope(path, headers, root_path), receive, sent)
    assert reads == 0
    assert sent.status == 401
    assert sent.headers[b"www-authenticate"] == b"Bearer"
    assert sent.headers[b"x-request-id"].startswith(b"req_")
    assert sent.body["code"] == "unauthorized"
    assert sent.body["detail"] == "Missing or invalid API key."


async def test_the_review_route_is_gated_only_when_review_mode_is_on(
    api_settings: Settings, service: QuizService, tmp_path: Path
) -> None:
    async def receive() -> Message:
        raise AssertionError("the body must not be read")

    off = create_app(api_settings, service=service)
    sent = _Sent()
    await off(_scope("/demo/reviews", []), receive, sent)
    assert sent.status == 404

    on_settings = api_settings.model_copy(
        update={"demo": api_settings.demo.model_copy(update={"review_dir": tmp_path})}
    )
    sent = _Sent()
    await create_app(on_settings, service=service)(_scope("/demo/reviews", []), receive, sent)
    assert sent.status == 401


async def test_a_client_that_disconnects_stops_its_quiz(api_settings: Settings) -> None:
    indexing = asyncio.Event()
    stopped = asyncio.Event()

    class StallAfterIndexing(CostedEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            vectors = await super().aembed_documents(texts)  # recorded on the request's cost
            indexing.set()
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                stopped.set()
                raise
            return vectors

    service = build_service(api_settings, embeddings=StallAfterIndexing())
    app = create_app(api_settings, service=service)
    body = json.dumps({"source": {"type": "markdown", "text": MD.text}, "options": {"count": 2}})
    messages: list[Message] = [{"type": "http.request", "body": body.encode(), "more_body": False}]

    async def receive() -> Message:
        if messages:
            return messages.pop(0)
        await indexing.wait()  # the client leaves while the quiz is running
        return {"type": "http.disconnect"}

    headers = [
        (b"content-type", b"application/json"),
        (b"authorization", f"Bearer {API_KEY}".encode()),
    ]
    sent = _Sent()
    with structlog.testing.capture_logs() as logs:
        await asyncio.wait_for(app(_scope("/v1/quizzes", headers), receive, sent), timeout=5)

    assert stopped.is_set()
    assert sent.status == 499
    assert sent.body["code"] == "client_disconnected"
    events = [line["event"] for line in logs]
    assert events.index("client_disconnected") < events.index("quiz_generated")
    [quiz] = [line for line in logs if line["event"] == "quiz_generated"]
    assert quiz["status"] is None and quiz["cancelled"] is True
    assert quiz["cost_usd"] > 0  # the embeddings call made before the client left
    assert quiz["delivered"] == 0
    [access] = [line for line in logs if line["event"] == "request"]
    assert access["status"] == 499
    for line in logs:  # no document content in any log line
        assert "chloroplastes" not in json.dumps(line, default=str)


async def test_a_client_that_stays_gets_its_quiz(api_settings: Settings) -> None:
    # The disconnect watcher waits on ``receive`` without consuming anything the route needs.
    service = build_service(api_settings)
    app = create_app(api_settings, service=service)
    body = json.dumps({"source": {"type": "markdown", "text": MD.text}, "options": {"count": 2}})
    messages: list[Message] = [{"type": "http.request", "body": body.encode(), "more_body": False}]
    done = asyncio.Event()

    async def receive() -> Message:
        if messages:
            return messages.pop(0)
        await done.wait()  # as servers do: disconnect only once the response is complete
        return {"type": "http.disconnect"}

    sent = _Sent()

    async def send(message: Message) -> None:
        await sent(message)
        if message["type"] == "http.response.body" and not message.get("more_body", False):
            done.set()

    headers = [
        (b"content-type", b"application/json"),
        (b"authorization", f"Bearer {API_KEY}".encode()),
    ]
    await asyncio.wait_for(app(_scope("/v1/quizzes", headers), receive, send), timeout=5)
    assert sent.status == 200
    assert len(sent.body["quiz"]["questions"]) == 2  # type: ignore[index]


async def test_a_cancelled_route_cancels_its_work_and_watcher() -> None:
    work_stopped = asyncio.Event()

    async def work() -> None:
        try:
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            work_stopped.set()
            raise

    async def receive() -> Message:
        await asyncio.sleep(30)
        return {"type": "http.disconnect"}

    route = asyncio.create_task(until_disconnect(receive, work()))
    await asyncio.sleep(0.01)
    route.cancel()
    with pytest.raises(asyncio.CancelledError):
        await route
    assert work_stopped.is_set()
