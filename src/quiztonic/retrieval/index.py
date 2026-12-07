"""In-memory passage index: cosine similarity over L2-normalized vectors (docs/retrieval.md#index).

Built for each request from the document's passages and never persisted. It serves related
passages for hard questions, evidence for each option for the verifier, and the duplicate check.
A numpy matrix is enough: a document holds at most a few hundred passages.
"""

from collections.abc import Sequence
from typing import Self

import numpy as np
from langchain_core.embeddings import Embeddings
from numpy.typing import NDArray

from quiztonic.domain.document import Document
from quiztonic.domain.errors import UpstreamUnavailable


def _normalize(matrix: NDArray[np.float64]) -> NDArray[np.float64]:
    norms = np.linalg.norm(matrix, axis=-1, keepdims=True)
    return matrix / np.where(norms == 0.0, 1.0, norms)


class PassageIndex:
    """The passage vectors of one document, and the embeddings model to embed queries with."""

    def __init__(
        self,
        embeddings: Embeddings,
        passage_ids: list[str],
        matrix: NDArray[np.float64],
    ) -> None:
        self._embeddings = embeddings
        self._ids = passage_ids
        self._rows = {pid: i for i, pid in enumerate(passage_ids)}
        self._matrix = matrix

    @classmethod
    async def build(cls, document: Document, embeddings: Embeddings) -> Self:
        """Embed every passage of ``document`` (in as few calls as the batch size allows)."""
        ids = [p.id for p in document.passages]
        texts = [document.passage_text(pid) for pid in ids]
        vectors = await embeddings.aembed_documents(texts)
        if len(vectors) != len(ids):  # the reshape below would hide a misalignment
            raise UpstreamUnavailable(
                f"Embeddings returned {len(vectors)} vectors for {len(ids)} passages."
            )
        matrix = _normalize(np.asarray(vectors, dtype=np.float64).reshape(len(ids), -1))
        return cls(embeddings, ids, matrix)

    @property
    def size(self) -> int:
        """Number of indexed passages."""
        return len(self._ids)

    @property
    def dimensions(self) -> int:
        """Dimension of the passage vectors."""
        return int(self._matrix.shape[1])

    async def embed(self, text: str) -> list[float]:
        return await self._embeddings.aembed_query(text)

    async def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed several queries in one embeddings call."""
        return await self._embeddings.aembed_documents(list(texts))

    def vector(self, passage_id: str) -> list[float]:
        return [float(x) for x in self._matrix[self._rows[passage_id]]]

    def centroid(self, passage_ids: Sequence[str]) -> list[float]:
        """Normalized mean vector of ``passage_ids``: the query for a zone's related passages."""
        rows = [self._rows[pid] for pid in passage_ids]
        mean = self._matrix[rows].mean(axis=0, keepdims=True)
        return [float(x) for x in _normalize(mean)[0]]

    def search(
        self,
        vector: Sequence[float],
        k: int,
        *,
        allowed: set[str] | None = None,
        exclude: set[str] | None = None,
    ) -> list[tuple[str, float]]:
        """The ``k`` passages most similar to ``vector``, best first, as ``(id, cosine)``.

        Only ids in ``allowed`` (when given) and not in ``exclude`` are candidates; ties keep
        document order.
        """
        candidates = [
            i
            for i, pid in enumerate(self._ids)
            if (allowed is None or pid in allowed) and (exclude is None or pid not in exclude)
        ]
        if not candidates or k <= 0:
            return []
        query = _normalize(np.asarray(vector, dtype=np.float64).reshape(1, -1))[0]
        scores = self._matrix[candidates] @ query
        order = np.argsort(-scores, kind="stable")[:k]
        return [(self._ids[candidates[i]], float(scores[i])) for i in order]
