"""The public demo instance (C-72, docs/deployment.md#a-demo-instance)."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from quiztonic.api.app import create_app
from quiztonic.api.demo import (
    DEMO_QUIZZES_DIR,
    MAX_DEMO_ATTEMPTS,
    load_demo_quizzes,
    seconds_until_reset,
)
from quiztonic.config import Settings
from quiztonic.domain.memory import AttemptIn
from quiztonic.storage.quizzes import DEMO_APPLICATION_ID, QuizStore

SAME_ORIGIN = {"Origin": "http://test"}


def demo_settings(path: Path, **overrides: object) -> Settings:
    memory = {"path": path}
    return Settings(_env_file=None, demo=True, memory=memory, **overrides)  # type: ignore[arg-type]


@pytest.fixture
def memory_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "quiztonic.sqlite"


@pytest.fixture
async def demo(memory_path: Path) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(demo_settings(memory_path))
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


# ── Settings: one strict flag, no secret ──────────────────────────────────────────────────────


@pytest.mark.parametrize("value", ["yes", "1", "on", "ture", ""])
def test_demo_flag_accepts_only_true_or_false(
    value: str, monkeypatch: pytest.MonkeyPatch, memory_path: Path
) -> None:
    monkeypatch.setenv("QUIZTONIC_DEMO", value)
    with pytest.raises(ValidationError, match="true or false"):
        Settings(_env_file=None, openrouter_api_key="sk-or-test")


def test_demo_flag_reads_true_and_false(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUIZTONIC_DEMO", "TRUE")
    assert Settings(_env_file=None).demo is True
    monkeypatch.setenv("QUIZTONIC_DEMO", "false")
    assert Settings(_env_file=None, openrouter_api_key="sk-or-test").demo is False


def test_an_instance_that_is_not_a_demo_needs_the_openrouter_key() -> None:
    with pytest.raises(ValidationError, match="OPENROUTER_API_KEY is required"):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    ("overrides", "name"),
    [
        ({"openrouter_api_key": "sk-or-test"}, "OPENROUTER_API_KEY"),
        ({"api_key_hashes": ["0" * 64]}, "QUIZTONIC_API_KEY_HASHES"),
        ({"app_password": "correct horse battery staple"}, "QUIZTONIC_APP_PASSWORD"),
    ],
)
def test_a_demo_refuses_to_start_with_a_secret(
    overrides: dict[str, object], name: str, memory_path: Path
) -> None:
    with pytest.raises(ValidationError, match=name) as raised:
        demo_settings(memory_path, **overrides)
    assert "sk-or-test" not in str(raised.value)


def test_a_demo_refuses_to_start_with_a_langsmith_key(
    monkeypatch: pytest.MonkeyPatch, memory_path: Path
) -> None:
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2-test")
    with pytest.raises(ValidationError, match="LANGSMITH_API_KEY"):
        demo_settings(memory_path)


def test_a_demo_needs_its_memory_and_has_no_review_mode(memory_path: Path) -> None:
    with pytest.raises(ValidationError, match="quiz memory"):
        Settings(_env_file=None, demo=True, memory={"enabled": False})  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="review mode"):
        demo_settings(memory_path, app={"review_dir": "reviews"})


# ── The committed quizzes ─────────────────────────────────────────────────────────────────────


def test_the_committed_demo_quizzes_load_and_mix_languages_and_levels() -> None:
    quizzes = load_demo_quizzes()
    assert len(quizzes) >= 8
    assert {q.result.quiz.language for q in quizzes} == {"fr", "en"}
    levels = {question.difficulty for q in quizzes for question in q.result.quiz.questions}
    assert levels == {"easy", "medium", "hard"}
    for quiz in quizzes:
        assert quiz.title and quiz.source_kind == "url"
        for question in quiz.result.quiz.questions:
            assert question.citations, question.id
            for citation in question.citations:
                assert citation.quote and citation.url
                assert citation.char_end - citation.char_start == len(citation.quote)


def test_the_curated_demo_quizzes_keep_their_report_and_order_consistent() -> None:
    paths = sorted(DEMO_QUIZZES_DIR.glob("*.json"))
    # The NN- prefix sets the library order (file-name order), one quiz per position.
    assert [path.name[:3] for path in paths] == [f"{n:02d}-" for n in range(1, len(paths) + 1)]
    for path in paths:
        record = json.loads(path.read_text("utf-8"))
        questions = record["result"]["quiz"]["questions"]
        report = record["result"]["report"]
        ids = [question["id"] for question in questions]
        assert ids == [f"q-{n:02d}" for n in range(1, len(ids) + 1)], path.name
        # A curated quiz reports its kept questions ("8 of 8"); curation keeps the original count.
        assert 6 <= len(questions) == report["delivered"] == report["requested"], path.name
        assert report["by_difficulty"] == {
            level: sum(q["difficulty"] == level for q in questions)
            for level in report["by_difficulty"]
        }, path.name
        assert report["by_type"] == {
            kind: sum(q["type"] == kind for q in questions) for kind in report["by_type"]
        }, path.name
        curation = record["curation"]
        assert list(curation["generated_as"]) == ids, path.name
        generated = set(curation["generated_as"].values()) | {r["id"] for r in curation["removed"]}
        assert len(generated) == curation["requested_at_generation"] > len(ids), path.name
        assert {e["id"] for e in curation["edited"]} <= set(ids), path.name


def test_every_demo_quiz_names_its_source_and_licence() -> None:
    licence = (DEMO_QUIZZES_DIR / "LICENSE.md").read_text("utf-8")
    for path in sorted(DEMO_QUIZZES_DIR.glob("*.json")):
        source = json.loads(path.read_text("utf-8"))["source"]
        assert source["licence"] == "CC BY-SA 4.0"
        assert source["url"] in licence and str(source["revision"]) in licence, path.name


# ── The running demo ──────────────────────────────────────────────────────────────────────────


async def test_anyone_can_browse_and_retake_the_demo_quizzes(demo: httpx.AsyncClient) -> None:
    state = (await demo.get("/v1/session")).json()
    assert state == {"password_login": False, "signed_in": False, "demo": True}
    page = (await demo.get("/v1/quizzes")).json()
    assert len(page["items"]) == len(load_demo_quizzes())
    quiz_id = page["items"][0]["id"]
    quiz = (await demo.get(f"/v1/quizzes/{quiz_id}")).json()
    question = quiz["result"]["quiz"]["questions"][0]
    answers = {"answers": [{"question_id": question["id"], "chosen": [0]}]}
    attempt = await demo.post(f"/v1/quizzes/{quiz_id}/attempts", json=answers)
    assert attempt.status_code == 201
    # Shared by every visitor until the next reset.
    assert (await demo.get(f"/v1/quizzes/{quiz_id}")).json()["summary"]["attempt_count"] == 1
    assert (await demo.get("/v1/ready")).json() == {"status": "ready"}


@pytest.mark.parametrize(
    ("method", "path", "kwargs"),
    [
        ("POST", "/v1/quizzes", {"json": {"source": {"type": "text", "text": "x" * 600}}}),
        ("POST", "/v1/quizzes/from-file", {"files": {"file": ("a.txt", b"x" * 600)}}),
        ("DELETE", "/v1/quizzes", {}),
    ],
)
async def test_the_demo_refuses_to_generate_or_delete(
    demo: httpx.AsyncClient, method: str, path: str, kwargs: dict[str, object]
) -> None:
    response = await demo.request(method, path, headers=SAME_ORIGIN, **kwargs)  # type: ignore[arg-type]
    assert response.status_code == 403
    assert response.json()["code"] == "demo_read_only"


async def test_the_demo_refuses_to_delete_one_quiz(demo: httpx.AsyncClient) -> None:
    quiz_id = (await demo.get("/v1/quizzes")).json()["items"][0]["id"]
    response = await demo.delete(f"/v1/quizzes/{quiz_id}")
    assert response.status_code == 403
    assert response.json()["code"] == "demo_read_only"
    assert (await demo.get(f"/v1/quizzes/{quiz_id}")).status_code == 200


async def test_a_demo_has_no_review_route(demo: httpx.AsyncClient) -> None:
    assert (await demo.post("/app/reviews", json={})).status_code in (403, 404, 405)


async def test_a_restart_resets_the_memory(memory_path: Path) -> None:
    for _ in range(2):
        app = create_app(demo_settings(memory_path))
        async with app.router.lifespan_context(app):
            store = app.state.store
            page = await store.page(owner="demo")
            quiz_id = page.items[0].id
            stored = await store.get(quiz_id, owner="demo")
            question = stored.result.quiz.questions[0]
            answers = AttemptIn.model_validate(
                {"answers": [{"question_id": question.id, "chosen": [0]}]}
            )
            await store.add_attempt(quiz_id, answers, owner="demo")
            assert len(page.items) == len(load_demo_quizzes())
            assert all(item.attempt_count == 0 for item in page.items)


# ── The memory guard ──────────────────────────────────────────────────────────────────────────


async def test_a_demo_refuses_a_memory_that_holds_real_quizzes(memory_path: Path) -> None:
    real = QuizStore(memory_path)
    real.open()
    quiz = load_demo_quizzes()[0]
    await real.save(quiz.result, owner="someone", title="Mine", source_kind="text")
    app = create_app(demo_settings(memory_path))
    with pytest.raises(RuntimeError, match="not a demo memory"):
        async with app.router.lifespan_context(app):
            pass
    assert len((await real.page(owner="someone")).items) == 1


async def test_a_demo_marks_its_memory_before_writing(
    demo: httpx.AsyncClient, memory_path: Path
) -> None:
    with closing(sqlite3.connect(memory_path)) as conn:
        assert conn.execute("PRAGMA application_id").fetchone()[0] == DEMO_APPLICATION_ID


async def test_attempts_are_capped_per_quiz(tmp_path: Path) -> None:
    store = QuizStore(tmp_path / "m.sqlite", shared=True, max_attempts=2)
    store.open()
    quiz = load_demo_quizzes()[0]
    quiz_id = await store.save(quiz.result, owner="demo", title="t", source_kind="url")
    answers = AttemptIn.model_validate(
        {"answers": [{"question_id": quiz.result.quiz.questions[0].id, "chosen": [0]}]}
    )
    for _ in range(4):
        await store.add_attempt(quiz_id, answers, owner="demo")
    stored = await store.get(quiz_id, owner="demo")
    assert stored is not None and len(stored.attempts) == 2
    assert MAX_DEMO_ATTEMPTS >= 50


def test_the_reset_runs_at_three_in_the_morning_utc() -> None:
    assert seconds_until_reset(datetime(2026, 12, 9, 2, 0, tzinfo=UTC)) == 3600
    assert seconds_until_reset(datetime(2026, 12, 9, 3, 0, tzinfo=UTC)) == 24 * 3600
    assert seconds_until_reset(datetime(2026, 12, 9, 22, 30, tzinfo=UTC)) == 4.5 * 3600


def test_the_settings_file_can_turn_the_demo_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    toml_file = tmp_path / "quiztonic.toml"
    toml_file.write_text("demo = true\n", encoding="utf-8")
    monkeypatch.setenv("QUIZTONIC_CONFIG_FILE", str(toml_file))
    assert Settings(_env_file=None).demo is True
