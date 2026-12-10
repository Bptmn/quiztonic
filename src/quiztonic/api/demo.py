"""The public demo instance (C-72, docs/deployment.md#a-demo-instance).

``QUIZTONIC_DEMO=true`` turns an instance of the same image into a showcase open to anyone: no
key, no password, no model. Its memory holds real quizzes, made once by QuizTonic from
Wikipedia articles and committed in ``demo_quizzes/``; visitors browse and retake them, and
their attempts are shared until the next reset. What would cost money or change what every
visitor sees (generating, deleting) answers 403 ``demo_read_only``.

The memory is guarded: the demo writes its mark in the file header before any quiz
(``QuizStore.mark_demo``), and refuses to start on a file that holds quizzes without that mark,
so a demo pointed at a real memory by mistake never wipes it. Its quizzes are written through
``QuizStore.save``, dated from the reset, at startup and every night at ``RESET_HOUR_UTC``, by a
task inside the API: no cron.
"""

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

import structlog
from fastapi import Depends, Request

from quiztonic.config import Settings
from quiztonic.domain.errors import DemoReadOnly
from quiztonic.domain.memory import SourceKind
from quiztonic.domain.report import QuizResult
from quiztonic.storage.quizzes import QuizStore

_log = structlog.get_logger("quiztonic.demo")

DEMO_QUIZZES_DIR = Path(__file__).parent / "demo_quizzes"
# The owner of every demo quiz and the key id of every visitor's request.
DEMO_KEY_ID = "demo"
RESET_HOUR_UTC = 3
# Attempts kept per quiz between two resets: bounds what anonymous visitors can write.
MAX_DEMO_ATTEMPTS = 200
READ_ONLY_DETAIL = (
    "This is the public demo: it shows quizzes already made, and does not generate or delete "
    "any. Install QuizTonic to make quizzes from your own documents."
)


@dataclass(frozen=True)
class DemoQuiz:
    title: str
    source_kind: SourceKind
    result: QuizResult


def load_demo_quizzes(folder: Path = DEMO_QUIZZES_DIR) -> list[DemoQuiz]:
    """The committed demo quizzes, in file-name order (the order the demo lists them in)."""
    quizzes = []
    for path in sorted(folder.glob("*.json")):
        record = json.loads(path.read_text("utf-8"))
        quizzes.append(
            DemoQuiz(
                title=record["title"],
                source_kind=record["source_kind"],
                result=QuizResult.model_validate(record["result"]),
            )
        )
    return quizzes


def open_demo_store(settings: Settings) -> QuizStore:
    """The demo's memory, marked as such and opened; refuses a file holding someone's quizzes."""
    memory = settings.memory
    store = QuizStore(
        memory.path,
        shared=True,
        retention_days=memory.retention_days,
        max_quizzes=memory.max_quizzes,
        max_attempts=MAX_DEMO_ATTEMPTS,
    )
    marked, has_quizzes = store.demo_state()
    if has_quizzes and not marked:
        raise RuntimeError(
            f"QUIZTONIC_DEMO=true, but the quiz memory {memory.path} holds quizzes and is not a "
            "demo memory: a demo resets its memory, so it refuses this one. Give the demo its "
            "own volume or QUIZTONIC_MEMORY__PATH."
        )
    store.mark_demo()
    store.open()
    return store


async def reset_demo(store: QuizStore, quizzes: list[DemoQuiz]) -> None:
    """Replace the whole memory, attempts included, by the demo quizzes, dated from now."""
    await store.delete_all(owner=DEMO_KEY_ID)
    # Newest first in the list: the first file is saved last.
    for quiz in reversed(quizzes):
        await store.save(
            quiz.result, owner=DEMO_KEY_ID, title=quiz.title, source_kind=quiz.source_kind
        )
    _log.info("demo_reset", quizzes=len(quizzes))


def seconds_until_reset(now: datetime) -> float:
    """Seconds from ``now`` to the next ``RESET_HOUR_UTC`` o'clock."""
    now = now.astimezone(UTC)
    target = now.replace(hour=RESET_HOUR_UTC, minute=0, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


async def nightly_resets(store: QuizStore, quizzes: list[DemoQuiz]) -> None:
    """Reset the demo every night until cancelled; a failed reset is logged and retried the
    next night."""
    while True:
        await asyncio.sleep(seconds_until_reset(datetime.now(UTC)))
        try:
            await reset_demo(store, quizzes)
        except Exception as exc:  # keep the loop alive; the demo still serves
            _log.error("demo_reset_failed", error=type(exc).__name__)


async def forbid_in_demo(request: Request) -> None:
    """403 ``demo_read_only`` on a demo instance; nothing otherwise."""
    settings: Settings = request.app.state.settings
    if settings.demo:
        raise DemoReadOnly(READ_ONLY_DETAIL)


# Taken by every route a demo refuses: generation and deletion.
NotInDemo = Annotated[None, Depends(forbid_in_demo)]
