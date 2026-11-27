"""Test doubles shared across test modules."""

import hashlib
import math
import re
from collections.abc import Callable, Sequence
from typing import Self

from langchain_core.embeddings import Embeddings
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import T

DIMENSIONS = 64
_WORD = re.compile(r"\w+", re.UNICODE)


class FakeEmbeddings(Embeddings):
    """Deterministic hashed bag-of-words embeddings (64 dims, L2-normalized, async only)."""

    def with_tracker(self, tracker: CostTracker | None) -> Self:
        return self

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("async only")

    def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError("async only")

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    async def aembed_query(self, text: str) -> list[float]:
        return self._vector(text)

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * DIMENSIONS
        for word in _WORD.findall(text.lower()):
            digest = hashlib.sha256(word.encode()).digest()
            vector[int.from_bytes(digest[:4], "big") % DIMENSIONS] += 1.0
        norm = math.sqrt(sum(v * v for v in vector))
        if norm == 0.0:
            return vector
        return [v / norm for v in vector]


Script = Callable[[type[BaseModel], Sequence[BaseMessage], Sequence[str]], BaseModel | Exception]


class ScriptedStructuredModel:
    """``StructuredModel`` double: the script returns or raises whatever it decides."""

    def __init__(self, model_id: str, script: Script) -> None:
        self.model_id = model_id
        self._script = script
        self.calls: list[tuple[str, list[str]]] = []

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[T],
        *,
        timeout_s: float,
        tags: Sequence[str],
    ) -> T:
        self.calls.append((schema.__name__, list(tags)))
        outcome = self._script(schema, messages, tags)
        if isinstance(outcome, Exception):
            raise outcome
        assert isinstance(outcome, schema)
        return outcome
