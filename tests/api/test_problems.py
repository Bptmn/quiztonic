from collections.abc import AsyncIterator
from typing import Annotated

import httpx
import pytest
import structlog
from fastapi import Depends, FastAPI
from pydantic import BaseModel
from typer.testing import CliRunner

from quiztonic.api.app import create_app
from quiztonic.api.auth import require_api_key
from quiztonic.cli import app as cli_app
from quiztonic.config import Settings
from quiztonic.domain import errors
from quiztonic.domain.api_keys import generate_api_key, hash_api_key
from quiztonic.domain.errors import PdfNoTextLayer, QuizTonicError

KEY = generate_api_key()


class Body(BaseModel):
    n: int


def _build(settings: Settings) -> FastAPI:
    app = create_app(settings)

    @app.get("/boom")
    async def boom() -> None:
        raise PdfNoTextLayer("no text layer")

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal text")

    @app.post("/echo")
    async def echo(body: Body) -> dict[str, int]:
        return {"n": body.n}

    @app.get("/protected")
    async def protected(kid: Annotated[str, Depends(require_api_key)]) -> dict[str, str]:
        return {"key_id": kid}

    @app.get("/raise/{name}")
    async def raise_named(name: str) -> None:
        raise getattr(errors, name)("some detail")

    return app


@pytest.fixture
async def tclient() -> AsyncIterator[httpx.AsyncClient]:
    s = Settings(
        _env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=[hash_api_key(KEY)]
    )
    transport = httpx.ASGITransport(app=_build(s), raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_domain_error_rendered_as_problem(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/boom")
    assert r.status_code == 422
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "pdf_no_text_layer"
    assert body["type"] == "urn:quiztonic:problem:pdf_no_text_layer"
    assert body["status"] == 422
    assert body["detail"] == "no text layer"
    assert body["title"]
    assert body["instance"] == r.headers["x-request-id"]
    assert body["instance"].startswith("req_")


async def test_unhandled_exception_is_generic_500(tclient: httpx.AsyncClient) -> None:
    with structlog.testing.capture_logs() as logs:
        r = await tclient.get("/crash")
    assert r.status_code == 500
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "internal_error"
    assert "secret internal text" not in r.text
    assert body["instance"] == r.headers["x-request-id"]
    errors = [e for e in logs if e["event"] == "unhandled_exception"]
    assert errors
    assert errors[0]["request_id"] == body["instance"]
    assert errors[0]["log_level"] == "error"


async def test_unhandled_exception_is_logged_once_and_stays_inside_the_app() -> None:
    # Starlette's ServerErrorMiddleware re-raises after its handler: uvicorn then logged the
    # same error a second time, as multiline plain text in the middle of the JSON log.
    s = Settings(
        _env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=[hash_api_key(KEY)]
    )
    transport = httpx.ASGITransport(app=_build(s))  # raises whatever escapes the app
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        with structlog.testing.capture_logs() as logs:
            r = await c.get("/crash")
    assert r.status_code == 500 and r.json()["code"] == "internal_error"
    assert r.headers["x-request-id"] == r.json()["instance"]
    assert [e["event"] for e in logs if e["log_level"] == "error"] == ["unhandled_exception"]
    [access] = [e for e in logs if e["event"] == "request"]
    assert access["status"] == 500


async def test_validation_error_does_not_echo_input(tclient: httpx.AsyncClient) -> None:
    r = await tclient.post("/echo", json={"n": "DOCUMENT-TEXT-SECRET"})
    assert r.status_code == 422
    body = r.json()
    assert body["code"] == "validation_error"
    assert "body.n" in body["detail"]
    assert "DOCUMENT-TEXT-SECRET" not in r.text


async def test_protected_route_requires_bearer(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/protected")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "unauthorized"

    bad = await tclient.get("/protected", headers={"Authorization": "Bearer nope"})
    assert bad.status_code == 401
    assert bad.json()["code"] == "unauthorized"

    ok = await tclient.get("/protected", headers={"Authorization": f"Bearer {KEY}"})
    assert ok.status_code == 200
    assert ok.json() == {"key_id": hash_api_key(KEY)[:8]}


# Every domain error of docs/api.md#errors, with its stable code and HTTP status.
DOMAIN_ERRORS = [
    ("InvalidRequest", "invalid_request", 400),
    ("CrossOrigin", "cross_origin", 403),
    ("DemoReadOnly", "demo_read_only", 403),
    ("TooManyAttempts", "too_many_attempts", 429),
    ("PayloadTooLarge", "payload_too_large", 413),
    ("TooManyPages", "too_many_pages", 413),
    ("DocumentTooLong", "document_too_long", 413),
    ("UnsupportedMediaType", "unsupported_media_type", 415),
    ("DocumentTooShort", "document_too_short", 422),
    ("PdfNoTextLayer", "pdf_no_text_layer", 422),
    ("PdfUnreadable", "pdf_unreadable", 422),
    ("DocumentUnreadable", "document_unreadable", 422),
    ("NoTextDetected", "no_text_detected", 422),
    ("UrlNotAllowed", "url_not_allowed", 422),
    ("FocusEmpty", "focus_empty", 422),
    ("NoValidQuestion", "no_valid_question", 422),
    ("QuizNotFound", "quiz_not_found", 404),
    ("MemoryDisabled", "memory_disabled", 404),
    ("UrlFetchFailed", "url_fetch_failed", 502),
    ("UpstreamUnavailable", "upstream_unavailable", 503),
    ("CreditLimitReached", "credit_limit_reached", 503),
    ("UrlTimeout", "url_timeout", 504),
]


def test_domain_error_table_is_complete() -> None:
    assert {cls.__name__ for cls in QuizTonicError.__subclasses__()} == {
        name for name, _, _ in DOMAIN_ERRORS
    }


@pytest.mark.parametrize(("name", "code", "status"), DOMAIN_ERRORS)
async def test_every_domain_error_has_its_code_and_status(
    tclient: httpx.AsyncClient, name: str, code: str, status: int
) -> None:
    cls = getattr(errors, name)
    assert (cls.code, cls.status) == (code, status)
    r = await tclient.get(f"/raise/{name}")
    assert r.status_code == status
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert (body["code"], body["status"], body["detail"]) == (code, status, "some detail")
    assert body["type"] == f"urn:quiztonic:problem:{code}"


async def test_unknown_route_is_a_404_problem(tclient: httpx.AsyncClient) -> None:
    r = await tclient.get("/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "not_found" and body["status"] == 404
    assert body["instance"] == r.headers["x-request-id"]


async def test_wrong_method_is_a_405_problem_with_allow(tclient: httpx.AsyncClient) -> None:
    r = await tclient.put("/v1/quizzes")
    assert r.status_code == 405
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "method_not_allowed" and r.json()["status"] == 405
    assert r.headers["allow"] == "POST"  # Starlette names the first route on the path


@pytest.mark.parametrize("raw", [b'{"n": ', b"not json", b'{"n": 1,}'])
async def test_unparsable_json_body_is_400_invalid_request(
    tclient: httpx.AsyncClient, raw: bytes
) -> None:
    r = await tclient.post("/echo", content=raw, headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["code"] == "invalid_request"
    assert raw.decode() not in r.json()["detail"]


async def test_well_formed_but_invalid_json_body_stays_422(tclient: httpx.AsyncClient) -> None:
    r = await tclient.post("/echo", json={"m": 1})
    assert r.status_code == 422 and r.json()["code"] == "validation_error"


async def test_access_log_has_request_fields(tclient: httpx.AsyncClient) -> None:
    with structlog.testing.capture_logs() as logs:
        r = await tclient.get("/app")  # /v1/health is deliberately not access-logged
    entry = next(e for e in logs if e["event"] == "request")
    assert (entry["method"], entry["path"], entry["status"]) == ("GET", "/app", 200)
    assert entry["duration_ms"] >= 0
    assert r.headers["x-request-id"].startswith("req_")


def test_cli_hash_key_prints_key_and_matching_hash() -> None:
    result = CliRunner().invoke(cli_app, ["hash-key"])
    assert result.exit_code == 0
    key = next(w for w in result.output.split() if w.startswith("qt_"))
    digest = next(w for w in result.output.split() if len(w) == 64)
    assert hash_api_key(key) == digest


def test_cli_hash_key_plain_prints_only_the_key_then_its_hash() -> None:
    # Machine-readable form read by start.sh: exactly two lines, nothing else.
    result = CliRunner().invoke(cli_app, ["hash-key", "--plain"])
    assert result.exit_code == 0
    key, digest = result.output.splitlines()
    assert key.startswith("qt_") and hash_api_key(key) == digest


async def test_multipart_parser_limits_answer_a_400_problem(tclient: httpx.AsyncClient) -> None:
    # Starlette's form parser raises its own HTTPException: still RFC 9457, never plain JSON.
    too_many_fields = {f"field{i}": "x" for i in range(1001)}
    r = await tclient.post(
        "/v1/quizzes/from-file",
        headers={"Authorization": f"Bearer {KEY}"},
        data=too_many_fields,
        files={"file": ("doc.pdf", b"%PDF-1.4")},
    )
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "invalid_request" and "fields" in body["detail"]
    assert body["instance"] == r.headers["x-request-id"]
