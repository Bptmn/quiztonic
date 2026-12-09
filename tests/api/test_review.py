"""The web app's review mode: ``POST /app/reviews`` and the page flag (C-49)."""

import hashlib
import json
import uuid
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import quiztonic.api.review as review_module
from quiztonic.config import AppSettings, Settings
from quiztonic.domain.review import ReviewRecord
from quiztonic.observability.logging import configure_logging
from quiztonic.service import QuizService
from tests.api.conftest import API_KEY, AUTH
from tests.support.course import SECTIONS, markdown_course

MD = markdown_course(SECTIONS)
MARKER = "Zorglub relecture unique 4b1d"


@pytest.fixture
def review_dir(tmp_path: Path) -> Path:
    return tmp_path / ".reviews"


@pytest.fixture
def review_settings(api_settings: Settings, review_dir: Path) -> Settings:
    return api_settings.model_copy(update={"app": AppSettings(review_dir=review_dir)})


@pytest.fixture
async def review_client(
    review_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> AsyncIterator[httpx.AsyncClient]:
    async with make_client(review_settings, service) as client:
        yield client


async def _quiz(client: httpx.AsyncClient, text: str = MD, count: int = 3) -> dict[str, Any]:
    body = {"source": {"type": "markdown", "text": text}, "options": {"count": count}}
    r = await client.post("/v1/quizzes", json=body, headers=AUTH)
    assert r.status_code == 200
    result: dict[str, Any] = r.json()
    return result


def _submission(
    result: dict[str, Any], *, kind: str = "markdown", comment: str = ""
) -> dict[str, Any]:
    questions = []
    for number, question in enumerate(result["quiz"]["questions"]):
        correct = set(question["correct_indices"])
        options = range(len(question["options"]))
        verdicts = ["correct" if i in correct else "incorrect" for i in options]
        if number == 0:
            verdicts[-1] = "undeterminable"
        questions.append(
            {
                "question_id": question["id"],
                "skipped": number == 2,
                "verdicts": verdicts,
                "felt_difficulty": "hard" if number == 0 else None,
                "tags": ["ambiguous"] if number == 0 else [],
                "comment": comment,
            }
        )
    return {
        "source_kind": kind,
        "url": "https://example.org/page" if kind == "url" else None,
        "options": {"count": len(questions)},
        "result": result,
        "review": {"questions": questions, "tags": ["repetitive"], "comment": comment},
    }


def _files(
    submission: dict[str, Any], source: tuple[str, bytes, str] | None = None
) -> dict[str, Any]:
    files: dict[str, Any] = {
        "record": ("review.json", json.dumps(submission).encode(), "application/json")
    }
    if source is not None:
        files["source"] = source
    return files


def _only_record(review_dir: Path) -> tuple[Path, ReviewRecord]:
    folders = [p for p in review_dir.iterdir()]
    assert len(folders) == 1, folders
    folder = folders[0]
    return folder, ReviewRecord.model_validate_json((folder / "review.json").read_bytes())


def _exists(path: Path) -> bool:
    return path.exists()


def _hidden_entries(folder: Path) -> list[Path]:
    return [p for p in folder.iterdir() if p.name.startswith(".")]


async def test_review_mode_is_off_by_default(api_client: httpx.AsyncClient) -> None:
    result = await _quiz(api_client)
    files = _files(_submission(result), ("text.md", MD.encode(), "text/markdown"))
    r = await api_client.post("/app/reviews", files=files, headers=AUTH)
    assert r.status_code == 404
    assert "data-review-mode" not in (await api_client.get("/app")).text


async def test_page_opens_in_review_mode_with_a_review_dir(
    review_client: httpx.AsyncClient,
) -> None:
    # Every screen, the results included, where the review is saved (web/src/test/).
    for path in ("/app", "/app/results", "/app/quizzes/q_0123456789abcdef"):
        page = (await review_client.get(path)).text
        assert '<body data-review-mode="on">' in page


async def test_review_route_needs_the_web_app(
    review_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> None:
    settings = review_settings.model_copy(
        update={"app": review_settings.app.model_copy(update={"enabled": False})}
    )
    async with make_client(settings, service) as client:
        r = await client.post("/app/reviews", files=_files({}), headers=AUTH)
    assert r.status_code == 404


async def test_saves_a_text_review_with_its_source(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    submission = _submission(result, comment="trop facile")
    r = await review_client.post(
        "/app/reviews",
        files=_files(submission, ("text.md", MD.encode(), "text/markdown")),
        headers=AUTH,
    )
    assert r.status_code == 201
    folder, record = _only_record(review_dir)
    assert r.json() == {"review_id": folder.name} and record.review_id == folder.name
    assert (folder / "source" / "text.md").read_text(encoding="utf-8") == MD
    assert record.source.kind == "markdown" and record.source.stored_as == "source/text.md"
    assert record.source.sha256 == hashlib.sha256(MD.encode()).hexdigest()
    assert record.source.size_bytes == len(MD.encode()) and record.source.filename is None
    # The full API response, less the quiz memory's id.
    assert record.result.model_dump(mode="json") == {k: v for k, v in result.items() if k != "id"}
    assert record.review.questions[0].verdicts[-1] == "undeterminable"
    assert record.review.questions[2].skipped and record.review.tags == ["repetitive"]
    assert record.server.settings["models"]["generation"]
    assert record.server.version
    saved = (folder / "review.json").read_text(encoding="utf-8")
    assert "sk-or-test" not in saved and "api_key_hashes" not in saved
    assert not _hidden_entries(review_dir)  # no staging folder left


async def test_saves_an_uploaded_file_under_a_safe_name(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    name = "../../Cours de géo: chapitre 1.md"
    r = await review_client.post(
        "/app/reviews",
        files=_files(_submission(result, kind="file"), (name, MD.encode(), "text/markdown")),
        headers=AUTH,
    )
    assert r.status_code == 201
    folder, record = _only_record(review_dir)
    assert record.source.filename == name
    assert record.source.stored_as == "source/Cours_de_géo_chapitre_1.md"
    assert (folder / record.source.stored_as).read_bytes() == MD.encode()


async def test_a_web_page_review_keeps_its_address_only(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    r = await review_client.post(
        "/app/reviews", files=_files(_submission(result, kind="url")), headers=AUTH
    )
    assert r.status_code == 201
    folder, record = _only_record(review_dir)
    assert record.source.url == "https://example.org/page" and record.source.stored_as is None
    assert not (folder / "source").exists()


async def test_saving_requires_the_client_key(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    files = _files(_submission(result), ("text.md", MD.encode(), "text/markdown"))
    r = await review_client.post("/app/reviews", files=files)
    assert r.status_code == 401
    assert not _exists(review_dir)


async def test_a_file_review_needs_its_source(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    r = await review_client.post(
        "/app/reviews", files=_files(_submission(result, kind="file")), headers=AUTH
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_request"
    assert not _exists(review_dir)


async def test_an_incomplete_review_is_422_without_echoing_it(
    review_client: httpx.AsyncClient, review_dir: Path
) -> None:
    result = await _quiz(review_client)
    submission = _submission(result, comment=MARKER)
    submission["review"]["questions"].pop()
    r = await review_client.post(
        "/app/reviews",
        files=_files(submission, ("text.md", MD.encode(), "text/markdown")),
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
    assert MARKER not in r.text and "every question" in r.json()["detail"]
    bad_json = await review_client.post(
        "/app/reviews", files={"record": ("review.json", b"{", "application/json")}, headers=AUTH
    )
    assert bad_json.status_code == 400
    assert not _exists(review_dir)


async def test_review_body_over_the_limit_is_413(review_client: httpx.AsyncClient) -> None:
    headers = {**AUTH, "Content-Length": str(64 * 1024 * 1024), "Content-Type": "text/plain"}
    r = await review_client.post("/app/reviews", content=b"x", headers=headers)
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"


async def test_review_route_stays_out_of_the_openapi_contract(
    review_client: httpx.AsyncClient,
) -> None:
    paths = (await review_client.get("/openapi.json")).json()["paths"]
    assert not [path for path in paths if path.startswith("/app")]


async def test_logs_never_contain_the_document_the_file_name_or_the_review(
    review_client: httpx.AsyncClient, review_dir: Path, capsys: Any
) -> None:
    configure_logging()  # bind the log stream to the captured stdout
    text = MD + f"\n\n## Marqueur\n\n{MARKER} est une phrase que les logs ne doivent pas contenir."
    result = await _quiz(review_client, text=text)
    r = await review_client.post(
        "/app/reviews",
        files=_files(
            _submission(result, kind="file", comment=f"commentaire {MARKER}"),
            (f"{MARKER}.md", text.encode(), "text/markdown"),
        ),
        headers=AUTH,
    )
    assert r.status_code == 201
    logs = capsys.readouterr().out
    event = next(
        json.loads(line)
        for line in logs.splitlines()
        if line.startswith("{") and json.loads(line)["event"] == "review_saved"
    )
    assert event["review_id"] == r.json()["review_id"] and event["reviewed"] == 2
    assert event["questions"] == 3 and event["source_kind"] == "file"
    assert MARKER not in logs and API_KEY not in logs and "sk-or-test" not in logs
    assert "trop" not in logs and "ambiguous" not in logs


class _FeedbackRecorder:
    def __init__(self, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.error = error

    def read_project(self, *, project_name: str) -> Any:
        return SimpleNamespace(id=uuid.uuid5(uuid.NAMESPACE_DNS, project_name))

    def create_feedback(self, **kwargs: Any) -> None:
        if self.error is not None:
            raise self.error
        self.calls.append(kwargs)


@pytest.fixture
def feedback(monkeypatch: pytest.MonkeyPatch) -> _FeedbackRecorder:
    """The API traces, and LangSmith feedback lands here instead of the network."""
    recorder = _FeedbackRecorder()
    monkeypatch.setattr(review_module, "get_cached_client", lambda: recorder)
    monkeypatch.setattr(review_module, "tracing_is_enabled", lambda: True)  # this route only
    return recorder


async def _save(client: httpx.AsyncClient, submission: dict[str, Any]) -> httpx.Response:
    return await client.post(
        "/app/reviews",
        files=_files(submission, ("text.md", MD.encode(), "text/markdown")),
        headers=AUTH,
    )


async def test_review_figures_go_to_the_quiz_trace_as_feedback(
    review_client: httpx.AsyncClient, feedback: _FeedbackRecorder
) -> None:
    result = await _quiz(review_client)
    r = await _save(review_client, _submission(result, comment=MARKER))
    assert r.status_code == 201
    trace_id = result["report"]["trace_id"]
    sent = {call["key"]: call["score"] for call in feedback.calls}
    # Question 0: last option undeterminable, felt hard, one tag; question 1 agrees; 2 skipped.
    options = sum(len(q["options"]) for q in result["quiz"]["questions"][:2])
    assert sent["review_questions"] == 2
    assert sent["review_question_agreement"] == 0.5
    assert sent["review_option_agreement"] == pytest.approx((options - 1) / options)
    assert sent["review_undeterminable"] == 1 and sent["review_answer_judged_false"] == 0
    assert sent["review_question_tags"] == 1 and sent["review_quiz_tags"] == 1
    felt_match = result["quiz"]["questions"][0]["difficulty"] == "hard"
    assert sent["review_level_match"] == float(felt_match)
    for call in feedback.calls:
        assert call["run_id"] == trace_id and call["trace_id"] == trace_id
        assert call["extend_trace_retention"] is False  # never an extended, billed trace
        assert call["session_id"] is not None
    assert MARKER not in str(feedback.calls)  # numbers only, never the comments
    # Ids derive from the review and the figure: a second send of the same review updates.
    assert len({call["feedback_id"] for call in feedback.calls}) == len(feedback.calls)


async def test_no_feedback_when_the_api_does_not_trace(
    review_client: httpx.AsyncClient, feedback: _FeedbackRecorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(review_module, "tracing_is_enabled", lambda: False)
    result = await _quiz(review_client)
    assert (await _save(review_client, _submission(result))).status_code == 201
    assert feedback.calls == []


async def test_a_failed_feedback_keeps_the_review(
    review_client: httpx.AsyncClient,
    review_dir: Path,
    feedback: _FeedbackRecorder,
) -> None:
    feedback.error = ConnectionError("langsmith down")
    result = await _quiz(review_client)
    assert (await _save(review_client, _submission(result))).status_code == 201
    _only_record(review_dir)  # saved all the same
