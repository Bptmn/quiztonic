"""Run-scoped control objects of the generation graph (docs/architecture.md#control-objects).

They live in the LangGraph run context, never in the graph state: they are shared by every
slot of a run and are not serializable. The graph only touches them from async callables, which
LangGraph runs on the event loop (it runs sync callables in a thread pool); the locks below are
defense in depth for any caller running in a worker thread.
"""

import asyncio
import math
import random
import threading
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel

from quiztonic.config import GenerationSettings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import CreditLimitReached
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import AttemptRecord, FailureCode
from quiztonic.generation.planner import Slot, Zone
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.llm.port import ModelSet
from quiztonic.retrieval.index import PassageIndex

# Cosine similarity of two "stem + correct answers" embeddings above which the later question
# is a duplicate (docs/verification.md#duplicates).
DUPLICATE_THRESHOLD = 0.92
# One embeddings call answers in well under a second; past this, the check is skipped (C-44).
DUPLICATE_CHECK_TIMEOUT_S = 10.0


class AttemptBudget:
    """Global budget of generation attempts for one quiz (F-16).

    ``try_acquire`` is strict under concurrency: its check-then-increment holds a
    ``threading.Lock``, so it stays atomic even when called from worker threads.
    """

    def __init__(self, total: int) -> None:
        if total < 0:
            raise ValueError("attempt budget must not be negative")
        self._total = total
        self._used = 0
        self._lock = threading.Lock()

    def try_acquire(self) -> bool:
        """Take one attempt from the budget; False once it is spent."""
        with self._lock:
            if self._used >= self._total:
                return False
            self._used += 1
            return True

    @property
    def used(self) -> int:
        return self._used

    @property
    def remaining(self) -> int:
        return self._total - self._used


class Deadline:
    """Monotonic deadline, started at construction."""

    def __init__(self, seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._at = clock() + seconds

    def remaining(self) -> float:
        return self._at - self._clock()

    def expired(self) -> bool:
        return self.remaining() <= 0


@dataclass(frozen=True)
class AcceptedQuestion:
    """A verified question with its resolved citations, as the collector recorded it."""

    slot: Slot
    candidate: CandidateQuestion
    citations: list[Citation]


class SlotResult(BaseModel):
    """Final outcome of one slot, sent up to the parent graph."""

    slot: Slot
    status: Literal["accepted", "failed"]
    attempts: int
    failures: list[FailureCode]
    upstream_errors: int  # provider-side failures: upstream errors and model-call timeouts
    blind_checks: int = 0  # candidates sent to the blind solver (docs/verification.md#blind-check)
    blind_failures: int = 0  # blind calls that failed, timed out or returned unusable output
    history: list[AttemptRecord] = []  # every failed attempt, in order


class ResultCollector:
    """Records questions as soon as they are accepted and rejects near-duplicates
    (docs/verification.md#duplicates).

    A hard deadline can stop the graph at any time: the questions recorded here are never lost.
    ``check_timeout_s`` bounds the embeddings call of the duplicate check, as does the time left.
    """

    def __init__(
        self,
        index: PassageIndex,
        threshold: float = DUPLICATE_THRESHOLD,
        check_timeout_s: float = DUPLICATE_CHECK_TIMEOUT_S,
    ) -> None:
        self._index = index
        self._threshold = threshold
        self.check_timeout_s = check_timeout_s
        self._lock = asyncio.Lock()
        self._vectors: list[NDArray[np.float64]] = []
        self.accepted: list[AcceptedQuestion] = []
        self.unchecked = 0  # questions accepted without the duplicate check (C-44)

    async def try_accept(
        self,
        slot: Slot,
        candidate: CandidateQuestion,
        citations: list[Citation],
        *,
        remaining_s: float = math.inf,
    ) -> bool:
        """Accept the question unless its "stem + correct answers" is too close to one accepted.

        The embedding is computed before taking the lock so that slots do not wait on each
        other's embedding calls; the lock covers the compare-then-append section. The call gets
        ``check_timeout_s``, or ``remaining_s`` (the deadline's time left) if that is shorter:
        it raises ``TimeoutError`` past it, and the provider's errors as they come.
        """
        correct = " ".join(candidate.options[i] for i in candidate.correct_indices)
        async with asyncio.timeout(max(min(self.check_timeout_s, remaining_s), 0.0)):
            raw = await self._index.embed(f"{candidate.stem} {correct}")
        vector = np.asarray(raw, dtype=np.float64)
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = vector / norm
        async with self._lock:
            if any(float(vector @ other) >= self._threshold for other in self._vectors):
                return False
            self._vectors.append(vector)
            self.accepted.append(AcceptedQuestion(slot, candidate, citations))
            return True

    async def accept_unchecked(
        self, slot: Slot, candidate: CandidateQuestion, citations: list[Citation]
    ) -> None:
        """Accept a verified question whose duplicate check could not run (C-44)."""
        async with self._lock:
            self.accepted.append(AcceptedQuestion(slot, candidate, citations))
            self.unchecked += 1

    def accepted_per_zone(self) -> dict[int, int]:
        return dict(Counter(question.slot.zone_id for question in self.accepted))


@dataclass
class GenerationContext:
    """LangGraph run context (``context_schema``) of the generation graph."""

    document: Document
    index: PassageIndex
    options: QuizOptions
    language: Literal["fr", "en"]
    check_language: bool
    focus_ids: set[str]
    zones: list[Zone]
    models: ModelSet
    embeddings_model_id: str
    budget: AttemptBudget
    deadline: Deadline
    collector: ResultCollector
    settings: GenerationSettings
    rng: random.Random  # seeded: drives the initial slot plan only
    # First credit-limit error of the run: no attempt starts after it (it cannot be retried).
    credit_limit_error: CreditLimitReached | None = None
    # Batch generation (C-38): slot id -> the task writing the first candidates of its
    # group. Filled by ``plan`` for the initial wave only; empty when ``batch_size`` is 1.
    first_candidates: dict[str, asyncio.Task[dict[str, CandidateQuestion]]] = field(
        default_factory=dict, repr=False, compare=False
    )
    _credit_lock: threading.Lock = field(
        default_factory=threading.Lock, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if self.options.seed is None:
            raise ValueError("options.seed must be resolved before generation (it is reported)")

    def record_credit_limit(self, error: CreditLimitReached) -> None:
        """Keep the first credit-limit error of the run."""
        with self._credit_lock:
            if self.credit_limit_error is None:
                self.credit_limit_error = error
