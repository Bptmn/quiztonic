"""The quiz memory's SQLite store (storage/quizzes.py): scope, retention, cap, attempts."""

import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from quiztonic.domain.memory import AnswerIn, AttemptIn, UnknownQuestion, score_attempt, title_of
from quiztonic.domain.quiz import Citation, Question, Quiz
from quiztonic.domain.report import BlindCheckReport, CostBreakdown, GenerationReport, QuizResult
from quiztonic.storage.quizzes import SCHEMA_VERSION, QuizStore


def _question(qid: str, correct: list[int]) -> Question:
    return Question(
        id=qid,
        type="multiple" if len(correct) > 1 else "single",
        difficulty="easy",
        stem=f"Stem {qid}?",
        options=["A", "B", "C", "D"],
        correct_indices=correct,
        explanation="Because.",
        citations=[
            Citation(
                passage_id="p-0001",
                page=None,
                char_start=0,
                char_end=5,
                quote="quote",
                origin="text_layer",
                supports_options=correct,
            )
        ],
    )


def _result(cost: float = 0.01) -> QuizResult:
    return QuizResult(
        quiz=Quiz(language="fr", questions=[_question("q-01", [1]), _question("q-02", [0, 2])]),
        report=GenerationReport(
            requested=2,
            delivered=2,
            by_type={"single": 1, "multiple": 1},
            by_difficulty={"easy": 2},
            attempts=2,
            regenerations=0,
            replacements=0,
            first_pass_rejections=0,
            rejections={},
            blind_check=BlindCheckReport(checked=0, rejected=0, failed=0),
            coverage=1.0,
            cost=CostBreakdown(total_usd=cost, complete=True, by_task={}),
            latency_ms=1000,
            models={},
            seed=1,
            partial_reason=None,
            warnings=[],
            skipped_pages=[],
            damaged_pages=[],
            ocr_pages=[],
            ocr_failed_pages=[],
            request_id="req_x",
            trace_id="t",
        ),
    )


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


def _store(tmp_path: Path, clock: Clock, **kwargs: object) -> QuizStore:
    store = QuizStore(tmp_path / "memory" / "quiztonic.sqlite", clock=clock, **kwargs)  # type: ignore[arg-type]
    store.open()
    return store


async def _save(store: QuizStore, owner: str = "key1", title: str = "cours.pdf") -> str:
    return await store.save(_result(), owner=owner, title=title, source_kind="file")


async def test_saved_quiz_comes_back_whole(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    stored = await store.get(quiz_id, owner="key1")
    assert stored is not None
    assert stored.result == _result()
    assert stored.summary.title == "cours.pdf" and stored.summary.source_kind == "file"
    assert stored.summary.question_count == 2 and stored.summary.cost_usd == 0.01
    assert stored.summary.created_at == clock.now
    assert stored.attempts == [] and stored.summary.attempt_count == 0


async def test_file_and_folder_are_private(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    assert os.stat(store.path).st_mode & 0o777 == 0o600
    assert os.stat(store.path.parent).st_mode & 0o777 == 0o700


async def test_pages_newest_first_with_a_cursor(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    ids = [await _save(store, title=f"doc {n}") for n in range(5)]
    first = await store.page(owner="key1", limit=2)
    assert [item.id for item in first.items] == ids[::-1][:2]
    assert first.next_cursor == ids[3]
    second = await store.page(owner="key1", limit=2, cursor=first.next_cursor)
    assert [item.id for item in second.items] == [ids[2], ids[1]]
    last = await store.page(owner="key1", limit=2, cursor=second.next_cursor)
    assert [item.id for item in last.items] == [ids[0]] and last.next_cursor is None


async def test_a_key_sees_only_its_own_quizzes(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    mine = await _save(store, owner="key1")
    await _save(store, owner="key2")
    assert [item.id for item in (await store.page(owner="key1")).items] == [mine]
    assert await store.get(mine, owner="key2") is None
    assert not await store.delete(mine, owner="key2")
    assert await store.add_attempt(mine, AttemptIn(answers=[]), owner="key2") is None
    assert await store.delete_all(owner="key2") == 1
    assert await store.get(mine, owner="key1") is not None


async def test_shared_scope_shows_every_key_the_whole_memory(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock, shared=True)
    first = await _save(store, owner="run1")
    await _save(store, owner="run2")
    assert len((await store.page(owner="run3")).items) == 2
    assert await store.get(first, owner="run3") is not None
    assert await store.delete_all(owner="run3") == 2


async def test_expired_quizzes_are_hidden_then_purged(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock, retention_days=30)
    old = await _save(store)
    clock.now += timedelta(days=31)
    assert await store.get(old, owner="key1") is None
    assert (await store.page(owner="key1")).items == []
    fresh = await _save(store)  # a new quiz purges the expired ones
    with closing(sqlite3.connect(store.path)) as conn, conn:
        assert [r[0] for r in conn.execute("SELECT id FROM quizzes")] == [fresh]


async def test_retention_zero_keeps_quizzes(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock, retention_days=0)
    quiz_id = await _save(store)
    clock.now += timedelta(days=3650)
    store.open()
    assert await store.get(quiz_id, owner="key1") is not None


async def test_cap_drops_the_oldest_of_the_scope(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock, max_quizzes=2)
    other = await _save(store, owner="key2")
    ids = [await _save(store) for _ in range(3)]
    assert [item.id for item in (await store.page(owner="key1")).items] == ids[:0:-1]
    assert await store.get(other, owner="key2") is not None  # another key's cap


async def test_attempts_are_scored_and_summarized(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    first = await store.add_attempt(
        quiz_id,
        AttemptIn(answers=[AnswerIn(question_id="q-01", chosen=[1])]),
        owner="key1",
    )
    assert first is not None and (first.score, first.total) == (1, 2)
    clock.now += timedelta(minutes=5)
    second = await store.add_attempt(
        quiz_id,
        AttemptIn(
            answers=[
                AnswerIn(question_id="q-01", chosen=[0]),
                AnswerIn(question_id="q-02", chosen=[2, 0]),
            ]
        ),
        owner="key1",
    )
    assert second is not None and second.score == 1
    assert [a.correct for a in second.answers] == [False, True]
    stored = await store.get(quiz_id, owner="key1")
    assert stored is not None
    assert [a.id for a in stored.attempts] == [second.id, first.id]
    summary = stored.summary
    assert (summary.attempt_count, summary.last_score, summary.best_score) == (2, 1, 1)


async def test_deleting_a_quiz_deletes_its_attempts(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    await store.add_attempt(quiz_id, AttemptIn(answers=[]), owner="key1")
    assert await store.delete(quiz_id, owner="key1")
    with closing(sqlite3.connect(store.path)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM attempts").fetchone() == (0,)


async def test_a_deletion_leaves_no_copy_in_the_write_ahead_log(
    tmp_path: Path, clock: Clock
) -> None:
    store = _store(tmp_path, clock)
    first = await _save(store)
    await _save(store)
    assert await store.delete(first, owner="key1")
    wal = store.path.with_name(store.path.name + "-wal")
    assert not wal.exists() or wal.stat().st_size == 0
    await _save(store)
    assert await store.delete_all(owner="key1") == 2
    assert not wal.exists() or wal.stat().st_size == 0


async def test_an_answer_to_an_unknown_question_is_refused(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    with pytest.raises(UnknownQuestion):
        await store.add_attempt(
            quiz_id, AttemptIn(answers=[AnswerIn(question_id="q-99")]), owner="key1"
        )


async def test_a_newer_schema_is_refused(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    with closing(sqlite3.connect(store.path)) as conn, conn:
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    with pytest.raises(RuntimeError, match="newer than this QuizTonic"):
        store.open()


async def test_reopening_keeps_the_data(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    again = _store(tmp_path, clock)
    assert await again.get(quiz_id, owner="key1") is not None


async def test_an_unreadable_row_is_not_found(tmp_path: Path, clock: Clock) -> None:
    store = _store(tmp_path, clock)
    quiz_id = await _save(store)
    with closing(sqlite3.connect(store.path)) as conn, conn:
        conn.execute("UPDATE quizzes SET result = '{\"quiz\": 1}'")
    assert await store.get(quiz_id, owner="key1") is None


def test_score_keeps_the_last_answer_to_a_question() -> None:
    quiz = _result().quiz
    score, answers = score_attempt(
        quiz,
        AttemptIn(
            answers=[
                AnswerIn(question_id="q-01", chosen=[0]),
                AnswerIn(question_id="q-01", chosen=[1, 1]),
            ]
        ),
    )
    assert score == 1 and len(answers) == 1 and answers[0].chosen == [1]


@pytest.mark.parametrize(
    ("label", "title"),
    [
        ("cours.pdf", "cours.pdf"),
        ("\n\n#  La   photosynthèse  \nSuite", "La photosynthèse"),
        ("", "Untitled"),
        ("x" * 200, "x" * 119 + "…"),
    ],
)
def test_title(label: str, title: str) -> None:
    assert title_of(label) == title
