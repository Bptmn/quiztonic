"""On-disk response cache for the model calls of the measurement commands (C-30).

Only the measurement commands of the CLI (``quality run``, ``quality baseline`` and
``quality baseline-judge``) build one and hand it to ``open_wiring``. The API and ``QuizService``
never get one: a product request always calls the models.

Chat-model calls go through LangChain's own cache hook (``cache=`` of ``ChatOpenRouter``), so the
key is LangChain's: the serialized model (id, temperature, reasoning effort, provider
preferences, retries), the call parameters (the structured-output schema) and the full messages.
Two additions make a cached run a faithful replay of a fresh one:

* the run (``start_run``) and the occurrence of an identical request within the run join the
  key, so ``--repeat N`` draws N samples, and a request made twice in one run (the generator
  samples at temperature 0.7) gets two answers, never the same answer twice;
* a hit waits for the recorded duration of the original call before it answers, so the
  end-to-end latency, the deadline and the concurrency behave as they would without the cache.

On a hit LangChain fires the usual callbacks with the recorded message, so ``CostTracker``
records the original cost and tokens: the reports keep the product cost. The cache counts what
it replayed (``stats``), so a report can also show the money actually spent. Failed calls are
never stored. Embeddings are cached by ``CachedEmbeddings`` (``retrieval/embeddings.py``)
through ``lookup_embeddings`` and ``store_embeddings``, without run or occurrence: the same texts
always get the same vectors.
"""

import asyncio
import contextvars
import hashlib
import json
import sqlite3
import time
from array import array
from collections import Counter
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Self

from langchain_core.caches import RETURN_VAL_TYPE, BaseCache
from langchain_core.messages import message_to_dict, messages_from_dict
from langchain_core.outputs import ChatGeneration
from pydantic import BaseModel, ConfigDict

from quiztonic.llm.costs import openrouter_call_cost

# Part of every key: bump it when the stored format changes, and every old entry is ignored.
FORMAT_VERSION = 1


class CacheStats(BaseModel):
    """What the cache saw: model calls, embeddings calls, and the cost it replayed.

    ``replayed_unknown`` counts the hits whose recorded cost was unknown (the original call
    reported none): the money saved, and so the money spent, is then only a lower bound.
    """

    model_config = ConfigDict(frozen=True)

    calls: int = 0
    hits: int = 0
    embedding_calls: int = 0
    embedding_hits: int = 0
    replayed_usd: float = 0.0
    replayed_unknown: int = 0

    def __add__(self, other: CacheStats) -> CacheStats:
        return CacheStats(
            calls=self.calls + other.calls,
            hits=self.hits + other.hits,
            embedding_calls=self.embedding_calls + other.embedding_calls,
            embedding_hits=self.embedding_hits + other.embedding_hits,
            replayed_usd=self.replayed_usd + other.replayed_usd,
            replayed_unknown=self.replayed_unknown + other.replayed_unknown,
        )

    def __sub__(self, earlier: CacheStats) -> CacheStats:
        return CacheStats(
            calls=self.calls - earlier.calls,
            hits=self.hits - earlier.hits,
            embedding_calls=self.embedding_calls - earlier.embedding_calls,
            embedding_hits=self.embedding_hits - earlier.embedding_hits,
            replayed_usd=self.replayed_usd - earlier.replayed_usd,
            replayed_unknown=self.replayed_unknown - earlier.replayed_unknown,
        )

    @property
    def hit_rate(self) -> float | None:
        """Share of the model calls answered from the cache (embeddings left out)."""
        return self.hits / self.calls if self.calls else None


@dataclass(frozen=True)
class EmbeddingsEntry:
    """One cached embeddings call: its vectors, then cost and tokens of each request it made."""

    vectors: list[list[float]]
    requests: list[tuple[float | None, int]]
    latency_s: float


@dataclass(frozen=True)
class _Pending:
    """A missed lookup waiting for its answer: where to file it and when the call started."""

    owner: int
    key: str
    digest: str
    started: float


# Set by a missed lookup, read by the update of the same call. LangChain runs the lookup, the
# model call and the update in one coroutine, so they share this context; concurrent calls run
# in tasks with their own copies.
_PENDING: contextvars.ContextVar[_Pending | None] = contextvars.ContextVar(
    "quiztonic_cache_pending", default=None
)

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, payload BLOB NOT NULL, "
    "latency_s REAL NOT NULL, created_at TEXT NOT NULL)"
)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _dump_generations(generations: Sequence[Any]) -> bytes | None:
    """JSON of the chat generations, or ``None`` when one cannot be stored faithfully."""
    rows = []
    for generation in generations:
        if not isinstance(generation, ChatGeneration):
            return None
        message = generation.message.model_copy(update={"id": None})  # a run id, not content
        rows.append({"message": message_to_dict(message), "info": generation.generation_info})
    try:
        return json.dumps({"generations": rows}, ensure_ascii=False).encode()
    except TypeError, ValueError:
        return None


def _load_generations(payload: bytes) -> list[ChatGeneration]:
    rows = json.loads(payload)["generations"]
    return [
        ChatGeneration(message=messages_from_dict([row["message"]])[0], generation_info=row["info"])
        for row in rows
    ]


def _recorded_cost(generations: Sequence[ChatGeneration]) -> float | None:
    """Cost of the recorded call, as ``CostTracker`` reads it; ``None`` when unknown."""
    total = 0.0
    for generation in generations:
        cost, _ = openrouter_call_cost(generation.message.response_metadata)
        if cost is None:
            return None
        total += cost
    return total


def _dump_embeddings(entry: EmbeddingsEntry) -> bytes:
    """A JSON header, a NUL byte, then the vectors as float64 (the exact values received)."""
    dimensions = len(entry.vectors[0]) if entry.vectors else 0
    header = {"count": len(entry.vectors), "dimensions": dimensions, "requests": entry.requests}
    values = array("d", (value for vector in entry.vectors for value in vector))
    return json.dumps(header).encode() + b"\x00" + values.tobytes()


def _load_embeddings(payload: bytes, latency_s: float) -> EmbeddingsEntry:
    raw_header, raw_values = payload.split(b"\x00", 1)
    header = json.loads(raw_header)
    values = array("d")
    values.frombytes(raw_values)
    width = header["dimensions"]
    vectors = [values[i * width : (i + 1) * width].tolist() for i in range(header["count"])]
    requests = [(cost, int(tokens)) for cost, tokens in header["requests"]]
    return EmbeddingsEntry(vectors=vectors, requests=requests, latency_s=latency_s)


class ResponseCache(BaseCache):
    """SQLite store of model answers keyed by request, run and occurrence (see the module doc).

    The database opens on first use, so building a cache costs nothing until a call goes
    through it. ``sleep`` and ``clock`` are injectable for tests.
    """

    def __init__(
        self,
        path: Path,
        *,
        replay_latency: bool = True,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.path = path
        self.clock = clock
        self._replay_latency = replay_latency
        self._sleep = sleep
        self._db: sqlite3.Connection | None = None
        self._run = 1
        self._seen: Counter[str] = Counter()
        self._stats = CacheStats()

    @property
    def stats(self) -> CacheStats:
        """Everything seen since the cache was built (subtract two readings for one span)."""
        return self._stats

    def start_run(self, run: int) -> None:
        """Start run ``run`` (1-based) of a configuration: it replays that run's answers only."""
        self._run = run
        self._seen.clear()

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _connection(self) -> sqlite3.Connection:
        if self._db is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # Autocommit, and a wait on the lock: several processes (worktrees) may share the file.
            db = sqlite3.connect(
                self.path, timeout=30.0, isolation_level=None, check_same_thread=False
            )
            db.execute("PRAGMA journal_mode=WAL")
            db.execute(_SCHEMA)
            self._db = db
        return self._db

    def _read(self, key: str) -> tuple[bytes, float] | None:
        row = (
            self._connection()
            .execute("SELECT payload, latency_s FROM responses WHERE key = ?", (key,))
            .fetchone()
        )
        return None if row is None else (bytes(row[0]), float(row[1]))

    def _write(self, key: str, payload: bytes, latency_s: float) -> None:
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        self._connection().execute(
            "INSERT OR IGNORE INTO responses VALUES (?, ?, ?, ?)",
            (key, payload, max(latency_s, 0.0), stamp),
        )

    # --- chat models (LangChain cache hook) ----------------------------------------------------

    @staticmethod
    def _digest(prompt: str, llm_string: str) -> str:
        return _sha256(f"{FORMAT_VERSION}\x00{llm_string}\x00{prompt}")

    def _find(self, prompt: str, llm_string: str) -> tuple[list[ChatGeneration], float] | None:
        digest = self._digest(prompt, llm_string)
        occurrence = self._seen[digest]
        self._seen[digest] += 1
        key = f"chat:r{self._run}:{occurrence}:{digest}"
        self._stats = self._stats.model_copy(update={"calls": self._stats.calls + 1})
        row = self._read(key)
        if row is None:
            _PENDING.set(_Pending(id(self), key, digest, self.clock()))
            return None
        return _load_generations(row[0]), row[1]

    def _count_hit(self, generations: Sequence[ChatGeneration]) -> None:
        cost = _recorded_cost(generations)
        stats = self._stats
        self._stats = stats.model_copy(
            update={
                "hits": stats.hits + 1,
                "replayed_usd": stats.replayed_usd + (cost or 0.0),
                "replayed_unknown": stats.replayed_unknown + (cost is None),
            }
        )

    def lookup(self, prompt: str, llm_string: str) -> RETURN_VAL_TYPE | None:
        found = self._find(prompt, llm_string)
        if found is None:
            return None
        generations, latency_s = found
        if self._replay_latency:
            time.sleep(latency_s)
        self._count_hit(generations)
        return list(generations)

    async def alookup(self, prompt: str, llm_string: str) -> RETURN_VAL_TYPE | None:
        found = self._find(prompt, llm_string)
        if found is None:
            return None
        generations, latency_s = found
        if self._replay_latency and latency_s > 0:
            await self._sleep(latency_s)  # counted only once answered (a timeout cancels it)
        self._count_hit(generations)
        return list(generations)

    def update(self, prompt: str, llm_string: str, return_val: RETURN_VAL_TYPE) -> None:
        pending = _PENDING.get()
        if (
            pending is None
            or pending.owner != id(self)
            or pending.digest != self._digest(prompt, llm_string)
        ):
            return  # no missed lookup of this call: nothing to file the answer under
        _PENDING.set(None)
        payload = _dump_generations(return_val)
        if payload is not None:
            self._write(pending.key, payload, self.clock() - pending.started)

    async def aupdate(self, prompt: str, llm_string: str, return_val: RETURN_VAL_TYPE) -> None:
        self.update(prompt, llm_string, return_val)

    def clear(self, **kwargs: Any) -> None:
        self._connection().execute("DELETE FROM responses")

    async def aclear(self, **kwargs: Any) -> None:
        self.clear(**kwargs)

    # --- embeddings ----------------------------------------------------------------------------

    @staticmethod
    def embeddings_key(model: str, provider: dict[str, Any], texts: Sequence[str]) -> str:
        request = json.dumps(
            {"model": model, "provider": provider, "texts": list(texts)},
            sort_keys=True,
            ensure_ascii=False,
        )
        return f"emb:{_sha256(f'{FORMAT_VERSION}\x00{request}')}"

    async def lookup_embeddings(self, key: str) -> EmbeddingsEntry | None:
        """The recorded call, after its recorded duration; ``None`` on a miss."""
        self._stats = self._stats.model_copy(
            update={"embedding_calls": self._stats.embedding_calls + 1}
        )
        row = self._read(key)
        if row is None:
            return None
        entry = _load_embeddings(*row)
        if self._replay_latency and entry.latency_s > 0:
            await self._sleep(entry.latency_s)
        costs = [cost for cost, _ in entry.requests]
        stats = self._stats
        self._stats = stats.model_copy(
            update={
                "embedding_hits": stats.embedding_hits + 1,
                "replayed_usd": stats.replayed_usd + sum(c for c in costs if c is not None),
                "replayed_unknown": stats.replayed_unknown + sum(c is None for c in costs),
            }
        )
        return entry

    def store_embeddings(self, key: str, entry: EmbeddingsEntry) -> None:
        self._write(key, _dump_embeddings(entry), entry.latency_s)
