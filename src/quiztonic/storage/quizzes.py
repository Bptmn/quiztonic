"""The quiz memory: one SQLite file with the stored quizzes and the attempts at them (C-66).

Python's own ``sqlite3``, no extra dependency. Each operation opens its own connection in a
worker thread (``asyncio.to_thread``), so the event loop never waits on the disk and no
connection is shared between threads. The schema version lives in ``PRAGMA user_version``;
``_MIGRATIONS`` brings an older file up to date when the store opens.

Privacy (docs/api.md#quiz-memory): a row holds the API response (the quiz, its quotes, its
report) and a title (file name, page address or first line of a pasted text), never the
document. The file and its folder are readable by their owner only, deleted rows are
overwritten (``secure_delete``), and a quiz older than the retention period, or beyond the
per-owner cap, is deleted at startup and at every new quiz.
"""

import asyncio
import contextlib
import os
import sqlite3
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import structlog
from pydantic import TypeAdapter, ValidationError

from quiztonic.domain.memory import (
    Attempt,
    AttemptIn,
    QuizPage,
    QuizSummary,
    ScoredAnswer,
    SourceKind,
    StoredQuiz,
    score_attempt,
)
from quiztonic.domain.report import QuizResult

_log = structlog.get_logger("quiztonic.storage")

_MIGRATIONS: tuple[str, ...] = (
    """
    CREATE TABLE quizzes (
        id TEXT PRIMARY KEY,
        owner TEXT NOT NULL,
        created_at TEXT NOT NULL,
        title TEXT NOT NULL,
        source_kind TEXT NOT NULL,
        language TEXT NOT NULL,
        question_count INTEGER NOT NULL,
        cost_usd REAL NOT NULL,
        result TEXT NOT NULL
    );
    CREATE INDEX quizzes_by_owner ON quizzes (owner, id);
    CREATE INDEX quizzes_by_date ON quizzes (created_at);
    CREATE TABLE attempts (
        id TEXT PRIMARY KEY,
        quiz_id TEXT NOT NULL REFERENCES quizzes (id) ON DELETE CASCADE,
        created_at TEXT NOT NULL,
        score INTEGER NOT NULL,
        total INTEGER NOT NULL,
        answers TEXT NOT NULL
    );
    CREATE INDEX attempts_by_quiz ON attempts (quiz_id, id);
    """,
)
SCHEMA_VERSION = len(_MIGRATIONS)
# The mark of a demo instance's memory (C-72), in the file header's ``application_id`` ("QTD0"),
# so it needs no schema change and is written before any demo quiz.
DEMO_APPLICATION_ID = 0x51544430
_ANSWERS = TypeAdapter(list[ScoredAnswer])

_SUMMARY_COLUMNS = """
    q.id, q.created_at, q.title, q.source_kind, q.language, q.question_count, q.cost_usd,
    (SELECT COUNT(*) FROM attempts a WHERE a.quiz_id = q.id),
    (SELECT a.score FROM attempts a WHERE a.quiz_id = q.id ORDER BY a.id DESC LIMIT 1),
    (SELECT MAX(a.score) FROM attempts a WHERE a.quiz_id = q.id)
"""


def _iso(moment: datetime) -> str:
    """A UTC instant in one fixed format, so that strings compare like instants."""
    return moment.astimezone(UTC).isoformat(timespec="microseconds")


def _summary(row: sqlite3.Row) -> QuizSummary:
    return QuizSummary(
        id=row[0],
        created_at=datetime.fromisoformat(row[1]),
        title=row[2],
        source_kind=row[3],
        language=row[4],
        question_count=row[5],
        cost_usd=row[6],
        attempt_count=row[7],
        last_score=row[8],
        best_score=row[9],
    )


def _attempt(row: sqlite3.Row) -> Attempt:
    return Attempt(
        id=row["id"],
        created_at=datetime.fromisoformat(row["created_at"]),
        score=row["score"],
        total=row["total"],
        answers=_ANSWERS.validate_json(row["answers"]),
    )


class QuizStore:
    """The stored quizzes of one server.

    ``shared`` is the memory's scope (``QUIZTONIC_MEMORY__SCOPE``): False, each client key sees
    only its own quizzes; True, every key of the server sees them all, for an instance with a
    single user whose key changes at every start (``start.sh``). ``retention_days`` 0 keeps
    quizzes until they are deleted. ``max_quizzes`` bounds the quizzes of one scope (one key, or
    the whole server when shared): the oldest go first.
    """

    def __init__(
        self,
        path: Path,
        *,
        shared: bool = False,
        retention_days: int = 90,
        max_quizzes: int = 500,
        max_attempts: int | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.path = path
        self.shared = shared
        self.retention_days = retention_days
        self.max_quizzes = max_quizzes
        self.max_attempts = max_attempts
        self._clock = clock

    # ── Lifecycle ───────────────────────────────────────────────────────────────────────────

    def open(self) -> None:
        """Create the folder and the file when missing, migrate the schema, purge."""
        self._create_file()
        with self._connect() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"The quiz memory {self.path} has schema version {version}, newer than this "
                    f"QuizTonic ({SCHEMA_VERSION}): update QuizTonic or use another file."
                )
            conn.execute("PRAGMA journal_mode = WAL")
            for number in range(version, SCHEMA_VERSION):
                conn.executescript(
                    f"BEGIN; {_MIGRATIONS[number]} PRAGMA user_version = {number + 1}; COMMIT;"
                )
        purged = self._purge_sync()
        _log.info("quiz_memory_opened", schema=SCHEMA_VERSION, purged=purged, shared=self.shared)

    def _create_file(self) -> None:
        if not self.path.parent.exists():
            self.path.parent.mkdir(mode=0o700, parents=True)
        if not self.path.exists():
            # Created owner-only before SQLite opens it, so it is never readable by others; the
            # -wal and -shm files take the main file's mode.
            os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))

    def demo_state(self) -> tuple[bool, bool]:
        """Whether the file carries the demo mark, and whether it holds any quiz; read without
        creating, migrating or purging anything, so a real memory is left untouched."""
        if not self.path.exists():
            return False, False
        conn = sqlite3.connect(f"{self.path.as_uri()}?mode=ro", uri=True, timeout=5.0)
        with contextlib.closing(conn):
            marked = conn.execute("PRAGMA application_id").fetchone()[0] == DEMO_APPLICATION_ID
            tables = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'quizzes'"
            ).fetchone()[0]
            quizzes = tables and conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0]
        return marked, bool(quizzes)

    def mark_demo(self) -> None:
        """Write the demo mark into the file header (it creates the file when missing)."""
        self._create_file()
        with self._connect() as conn:
            conn.execute(f"PRAGMA application_id = {DEMO_APPLICATION_ID}")

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=5.0, isolation_level=None)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA secure_delete = ON")
            yield conn
        finally:
            conn.close()

    @contextlib.contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")

    # ── Scope and retention ─────────────────────────────────────────────────────────────────

    def _scope(self, owner: str) -> tuple[str, list[object]]:
        """The SQL condition (on alias ``q``) that limits rows to what ``owner`` may see."""
        clauses: list[str] = []
        params: list[object] = []
        if not self.shared:
            clauses.append("q.owner = ?")
            params.append(owner)
        if cutoff := self._cutoff():
            clauses.append("q.created_at >= ?")
            params.append(cutoff)
        return (" AND ".join(clauses) or "1"), params

    def _cutoff(self) -> str | None:
        if self.retention_days == 0:
            return None
        return _iso(self._clock() - timedelta(days=self.retention_days))

    def _purge_sync(self, conn: sqlite3.Connection | None = None) -> int:
        if conn is None:
            with self._transaction() as own:
                return self._purge_sync(own)
        cutoff = self._cutoff()
        if cutoff is None:
            return 0
        return conn.execute("DELETE FROM quizzes WHERE created_at < ?", (cutoff,)).rowcount

    # ── Operations ──────────────────────────────────────────────────────────────────────────

    async def save(
        self, result: QuizResult, *, owner: str, title: str, source_kind: SourceKind
    ) -> str:
        """Store a delivered quiz and return its id."""
        return await asyncio.to_thread(self._save, result, owner, title, source_kind)

    def _save(self, result: QuizResult, owner: str, title: str, source_kind: SourceKind) -> str:
        quiz_id = str(uuid.uuid7())
        with self._transaction() as conn:
            conn.execute(
                "INSERT INTO quizzes (id, owner, created_at, title, source_kind, language, "
                "question_count, cost_usd, result) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    quiz_id,
                    owner,
                    _iso(self._clock()),
                    title,
                    source_kind,
                    result.quiz.language,
                    len(result.quiz.questions),
                    result.report.cost.total_usd,
                    result.model_dump_json(),
                ),
            )
            self._purge_sync(conn)
            scope = "" if self.shared else "WHERE owner = ?"
            conn.execute(
                f"DELETE FROM quizzes WHERE id IN (SELECT id FROM quizzes {scope} "  # noqa: S608
                "ORDER BY id DESC LIMIT -1 OFFSET ?)",
                (*([] if self.shared else [owner]), self.max_quizzes),
            )
        return quiz_id

    async def page(self, *, owner: str, limit: int = 50, cursor: str | None = None) -> QuizPage:
        """A page of the quizzes ``owner`` may see, newest first."""
        return await asyncio.to_thread(self._page, owner, limit, cursor)

    def _page(self, owner: str, limit: int, cursor: str | None) -> QuizPage:
        where, params = self._scope(owner)
        if cursor is not None:
            where += " AND q.id < ?"
            params.append(cursor)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT {_SUMMARY_COLUMNS} FROM quizzes q WHERE {where} "  # noqa: S608
                "ORDER BY q.id DESC LIMIT ?",
                (*params, limit + 1),
            ).fetchall()
        items = [_summary(row) for row in rows[:limit]]
        return QuizPage(
            items=items,
            next_cursor=items[-1].id if len(rows) > limit else None,
            retention_days=self.retention_days or None,
        )

    async def get(self, quiz_id: str, *, owner: str) -> StoredQuiz | None:
        """The stored quiz with its attempts, or None when ``owner`` may not see it."""
        return await asyncio.to_thread(self._get, quiz_id, owner)

    def _get(self, quiz_id: str, owner: str) -> StoredQuiz | None:
        with self._connect() as conn:
            return self._read(conn, quiz_id, owner)

    def _read(self, conn: sqlite3.Connection, quiz_id: str, owner: str) -> StoredQuiz | None:
        where, params = self._scope(owner)
        row = conn.execute(
            f"SELECT {_SUMMARY_COLUMNS}, q.result FROM quizzes q "  # noqa: S608
            f"WHERE q.id = ? AND {where}",
            (quiz_id, *params),
        ).fetchone()
        if row is None:
            return None
        attempts = conn.execute(
            "SELECT * FROM attempts WHERE quiz_id = ? ORDER BY id DESC", (quiz_id,)
        ).fetchall()
        try:
            result = QuizResult.model_validate_json(row[10])
        except ValidationError:
            # Stored by a QuizTonic whose response had another shape: it cannot be shown.
            _log.warning("stored_quiz_unreadable", quiz_id=quiz_id)
            return None
        return StoredQuiz(
            summary=_summary(row), result=result, attempts=[_attempt(a) for a in attempts]
        )

    async def delete(self, quiz_id: str, *, owner: str) -> bool:
        """Delete one quiz and its attempts; False when ``owner`` may not see it."""
        return await asyncio.to_thread(self._delete, quiz_id, owner)

    def _delete(self, quiz_id: str, owner: str) -> bool:
        owned = "" if self.shared else " AND owner = ?"
        with self._transaction() as conn:
            deleted = conn.execute(
                f"DELETE FROM quizzes WHERE id = ?{owned}",  # noqa: S608
                (quiz_id, *([] if self.shared else [owner])),
            ).rowcount
        if deleted:
            self._checkpoint()
        return deleted > 0

    async def delete_all(self, *, owner: str) -> int:
        """Delete every quiz ``owner`` may see; returns how many."""
        return await asyncio.to_thread(self._delete_all, owner)

    def _delete_all(self, owner: str) -> int:
        with self._transaction() as conn:
            if self.shared:
                deleted = conn.execute("DELETE FROM quizzes").rowcount
            else:
                deleted = conn.execute("DELETE FROM quizzes WHERE owner = ?", (owner,)).rowcount
        if deleted:
            self._checkpoint()
        return deleted

    def _checkpoint(self) -> None:
        """Copy the write-ahead log into the file and empty it, so a deleted quiz's old pages do
        not linger there: ``secure_delete`` overwrites them in the main file only."""
        with self._connect() as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    async def add_attempt(self, quiz_id: str, attempt: AttemptIn, *, owner: str) -> Attempt | None:
        """Score and store an attempt; None when ``owner`` may not see the quiz. Raises
        ``UnknownQuestion`` for an answer to a question the quiz does not have."""
        return await asyncio.to_thread(self._add_attempt, quiz_id, attempt, owner)

    def _add_attempt(self, quiz_id: str, attempt: AttemptIn, owner: str) -> Attempt | None:
        # One transaction, so a quiz deleted between the read and the insert answers None (404)
        # instead of failing on the foreign key.
        with self._transaction() as conn:
            stored = self._read(conn, quiz_id, owner)
            if stored is None:
                return None
            score, answers = score_attempt(stored.result.quiz, attempt)
            recorded = Attempt(
                id=str(uuid.uuid7()),
                created_at=self._clock(),
                score=score,
                total=len(stored.result.quiz.questions),
                answers=answers,
            )
            conn.execute(
                "INSERT INTO attempts (id, quiz_id, created_at, score, total, answers) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    recorded.id,
                    quiz_id,
                    _iso(recorded.created_at),
                    recorded.score,
                    recorded.total,
                    _ANSWERS.dump_json(answers).decode(),
                ),
            )
            if self.max_attempts is not None:
                conn.execute(
                    "DELETE FROM attempts WHERE id IN (SELECT id FROM attempts WHERE quiz_id = ? "
                    "ORDER BY id DESC LIMIT -1 OFFSET ?)",
                    (quiz_id, self.max_attempts),
                )
        return recorded
