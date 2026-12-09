"""The quiz memory through the API: a delivered quiz is stored, listed, read, retaken and
deleted, per client key (docs/api.md#quiz-memory)."""

import sqlite3
from collections.abc import AsyncIterator, Callable
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx
import pytest

from quiztonic.api.app import create_app, open_store
from quiztonic.config import Settings
from quiztonic.domain.api_keys import hash_api_key
from quiztonic.service import QuizService
from quiztonic.storage.quizzes import QuizStore
from tests.api.conftest import API_KEY, AUTH
from tests.support.course import SECTIONS, markdown_course

MD = markdown_course(SECTIONS)
OTHER_KEY = "qt_other_key_for_memory_tests"
OTHER = {"Authorization": f"Bearer {OTHER_KEY}"}


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=[hash_api_key(API_KEY), hash_api_key(OTHER_KEY)],
    )


@pytest.fixture
def store(tmp_path: Path) -> QuizStore:
    store = QuizStore(tmp_path / "quiztonic.sqlite")
    store.open()
    return store


@pytest.fixture
async def client(
    settings: Settings, service: QuizService, store: QuizStore
) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(settings, service=service, store=store))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _generate(client: httpx.AsyncClient, headers: dict[str, str] = AUTH) -> dict[str, Any]:
    body = {"source": {"type": "markdown", "text": MD}, "options": {"count": 3}}
    r = await client.post("/v1/quizzes", json=body, headers=headers)
    assert r.status_code == 200, r.text
    payload: dict[str, Any] = r.json()
    return payload


async def test_a_delivered_quiz_is_stored_and_listed(client: httpx.AsyncClient) -> None:
    delivered = await _generate(client)
    assert delivered["id"]
    page = (await client.get("/v1/quizzes", headers=AUTH)).json()
    assert page["next_cursor"] is None and page["retention_days"] == 90
    [item] = page["items"]
    assert item["id"] == delivered["id"]
    assert item["title"] == MD.splitlines()[0].strip("# ")
    assert item["source_kind"] == "markdown" and item["question_count"] == 3
    assert item["attempt_count"] == 0 and item["best_score"] is None

    r = await client.get(f"/v1/quizzes/{delivered['id']}", headers=AUTH)
    assert r.status_code == 200
    stored = r.json()
    assert stored["result"] == {k: v for k, v in delivered.items() if k != "id"}
    assert stored["attempts"] == []


async def test_the_document_text_is_not_stored(client: httpx.AsyncClient, store: QuizStore) -> None:
    delivered = await _generate(client)
    quotes = {c["quote"] for q in delivered["quiz"]["questions"] for c in q["citations"]}
    raw = store.path.read_bytes()
    # A paragraph no question quotes is nowhere in the file.
    unquoted = [p for p in MD.split("\n\n") if len(p) > 80 and not any(q in p for q in quotes)]
    assert unquoted and not any(p.encode() in raw for p in unquoted)


async def test_an_attempt_is_scored_by_the_server(client: httpx.AsyncClient) -> None:
    delivered = await _generate(client)
    first, second, _ = delivered["quiz"]["questions"]
    answers = [
        {"question_id": first["id"], "chosen": first["correct_indices"]},
        {"question_id": second["id"], "chosen": []},
    ]
    r = await client.post(
        f"/v1/quizzes/{delivered['id']}/attempts", json={"answers": answers}, headers=AUTH
    )
    assert r.status_code == 201, r.text
    attempt = r.json()
    assert (attempt["score"], attempt["total"]) == (1, 3)
    assert [a["correct"] for a in attempt["answers"]] == [True, False]
    [item] = (await client.get("/v1/quizzes", headers=AUTH)).json()["items"]
    assert (item["attempt_count"], item["last_score"], item["best_score"]) == (1, 1, 1)


async def test_an_answer_to_an_unknown_question_is_a_422(client: httpx.AsyncClient) -> None:
    delivered = await _generate(client)
    r = await client.post(
        f"/v1/quizzes/{delivered['id']}/attempts",
        json={"answers": [{"question_id": "q-99", "chosen": [0]}]},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "validation_error"


@pytest.mark.parametrize(
    "chosen", [[4], [-1], [0, 1, 2, 3, 0]], ids=["index-4", "negative", "five"]
)
async def test_an_answer_outside_the_four_options_is_a_422(
    client: httpx.AsyncClient, chosen: list[int]
) -> None:
    delivered = await _generate(client)
    question = delivered["quiz"]["questions"][0]["id"]
    r = await client.post(
        f"/v1/quizzes/{delivered['id']}/attempts",
        json={"answers": [{"question_id": question, "chosen": chosen}]},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "validation_error"


async def test_with_key_scope_another_key_sees_nothing(client: httpx.AsyncClient) -> None:
    # The ``store`` fixture is per key (``shared=False``), as ``QUIZTONIC_MEMORY__SCOPE=key``.
    delivered = await _generate(client)
    quiz = f"/v1/quizzes/{delivered['id']}"
    assert (await client.get("/v1/quizzes", headers=OTHER)).json()["items"] == []
    for r in [
        await client.get(quiz, headers=OTHER),
        await client.delete(quiz, headers=OTHER),
        await client.post(f"{quiz}/attempts", json={"answers": []}, headers=OTHER),
    ]:
        assert r.status_code == 404 and r.json()["code"] == "quiz_not_found"
    assert (await client.get(quiz, headers=AUTH)).status_code == 200


async def test_delete_one_then_all(client: httpx.AsyncClient) -> None:
    first = await _generate(client)
    await _generate(client)
    r = await client.delete(f"/v1/quizzes/{first['id']}", headers=AUTH)
    assert r.status_code == 204
    assert (await client.get(f"/v1/quizzes/{first['id']}", headers=AUTH)).status_code == 404
    assert len((await client.get("/v1/quizzes", headers=AUTH)).json()["items"]) == 1
    assert (await client.delete("/v1/quizzes", headers=AUTH)).status_code == 204
    assert (await client.get("/v1/quizzes", headers=AUTH)).json()["items"] == []


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/v1/quizzes"),
        ("DELETE", "/v1/quizzes"),
        ("GET", "/v1/quizzes/abc"),
        ("DELETE", "/v1/quizzes/abc"),
        ("POST", "/v1/quizzes/abc/attempts"),
    ],
)
async def test_every_memory_route_needs_the_key(
    client: httpx.AsyncClient, method: str, path: str
) -> None:
    r = await client.request(method, path, json={"answers": []})
    assert r.status_code == 401 and r.json()["code"] == "unauthorized"


async def test_memory_off_answers_404_and_delivers_without_id(
    settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> None:
    async with make_client(settings, service) as client:
        delivered = await _generate(client)
        assert delivered["id"] is None
        r = await client.get("/v1/quizzes", headers=AUTH)
        assert r.status_code == 404 and r.json()["code"] == "memory_disabled"


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "/v1/quizzes"), ("DELETE", "/v1/quizzes"), ("GET", "/v1/quizzes/abc")],
)
async def test_memory_off_still_asks_for_the_key_first(
    settings: Settings,
    service: QuizService,
    make_client: Callable[..., Any],
    method: str,
    path: str,
) -> None:
    async with make_client(settings, service) as client:
        r = await client.request(method, path)
    assert r.status_code == 401 and r.json()["code"] == "unauthorized"


async def test_a_quiz_that_cannot_be_stored_is_still_delivered(
    client: httpx.AsyncClient, store: QuizStore
) -> None:
    with closing(sqlite3.connect(store.path)) as conn, conn:
        conn.execute("DROP TABLE attempts")
        conn.execute("DROP TABLE quizzes")
    delivered = await _generate(client)
    assert delivered["id"] is None and delivered["report"]["delivered"] == 3


def test_open_store_follows_the_settings(tmp_path: Path) -> None:
    base = {"_env_file": None, "openrouter_api_key": "sk-or-test", "api_key_hashes": []}
    off = Settings(**base, memory={"enabled": False})  # type: ignore[arg-type]
    assert open_store(off) is None
    path = tmp_path / "data" / "memory.sqlite"
    on = Settings(**base, memory={"path": path, "scope": "instance"})  # type: ignore[arg-type]
    store = open_store(on)
    assert store is not None and store.shared and path.exists()


async def test_by_default_every_key_shares_one_memory(
    settings: Settings, service: QuizService, tmp_path: Path
) -> None:
    # One user per instance: the default scope opens a shared store, so a quiz made with one key
    # (or in the browser) is listed, read and retaken with another.
    settings.memory.path = tmp_path / "quiztonic.sqlite"
    store = open_store(settings)
    assert store is not None and store.shared
    transport = httpx.ASGITransport(app=create_app(settings, service=service, store=store))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        delivered = await _generate(client)
        listed = (await client.get("/v1/quizzes", headers=OTHER)).json()["items"]
        assert [item["id"] for item in listed] == [delivered["id"]]
        assert (
            await client.get(f"/v1/quizzes/{delivered['id']}", headers=OTHER)
        ).status_code == 200
