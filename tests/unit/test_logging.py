import io
import json
from collections.abc import Iterator
from typing import Any

import pytest
import structlog

from quiztonic.observability.logging import configure_logging


class _Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


@pytest.fixture(autouse=True)
def _restore_structlog() -> Iterator[None]:
    saved = structlog.get_config()
    yield
    structlog.configure(**saved)


def _log_once(stream: io.StringIO, monkeypatch: pytest.MonkeyPatch, **kwargs: Any) -> str:
    monkeypatch.setattr("sys.stdout", stream)
    configure_logging(**kwargs)
    structlog.get_logger().info("demo_event", answer=42)
    return stream.getvalue()


def test_auto_writes_json_when_stdout_is_not_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _log_once(io.StringIO(), monkeypatch)
    entry = json.loads(out)
    assert entry["event"] == "demo_event" and entry["answer"] == 42 and entry["level"] == "info"


def test_auto_renders_for_humans_on_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NO_COLOR", raising=False)
    out = _log_once(_Terminal(), monkeypatch)
    assert not out.startswith("{")
    assert "demo_event" in out and "answer" in out and "\x1b[" in out


def test_console_format_is_forced_without_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    # start_demo.sh writes the logs to a file it streams to the terminal.
    monkeypatch.delenv("NO_COLOR", raising=False)
    out = _log_once(io.StringIO(), monkeypatch, log_format="console")
    assert "demo_event" in out and not out.startswith("{") and "\x1b[" in out


def test_no_color_disables_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NO_COLOR", "1")
    out = _log_once(_Terminal(), monkeypatch)
    assert "demo_event" in out and "\x1b[" not in out


def test_json_format_is_forced_on_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _log_once(_Terminal(), monkeypatch, log_format="json")
    assert json.loads(out)["event"] == "demo_event"


def test_console_rendering_keeps_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NO_COLOR", "1")
    stream = io.StringIO()
    monkeypatch.setattr("sys.stdout", stream)
    configure_logging(log_format="console")
    try:
        raise ValueError("boom")
    except ValueError:
        structlog.get_logger().exception("failed")
    out = stream.getvalue()
    assert "failed" in out and "ValueError" in out and "boom" in out


def test_console_tracebacks_never_print_local_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    # Frame locals of a failing request hold the document text and the Authorization header.
    stream = io.StringIO()
    monkeypatch.setattr("sys.stdout", stream)
    configure_logging(log_format="console")
    document_text = "Zorglub confidential paragraph 7f3a9c"
    authorization = "Bearer qt_secret_client_key"
    try:
        raise RuntimeError(f"failed after {len(document_text) + len(authorization)} chars")
    except RuntimeError:
        structlog.get_logger().exception("unhandled_exception")
    out = stream.getvalue()
    assert "RuntimeError" in out
    assert document_text not in out and authorization not in out
