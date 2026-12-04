"""Lazily refreshed result of the startup catalog check, behind ``GET /v1/ready``."""

import time
from collections.abc import Awaitable, Callable

import structlog

from quiztonic.llm.catalog import CatalogCheck

logger = structlog.get_logger("quiztonic.catalog")

RECHECK_INTERVAL_S = 60.0


class CatalogMonitor:
    """Keeps the last ``CatalogCheck``; while it fails, re-checks at most every 60 s.

    The re-check is triggered by calls to ``current`` (``/v1/ready``): no background task.
    """

    def __init__(
        self,
        checker: Callable[[], Awaitable[CatalogCheck]],
        *,
        interval_s: float = RECHECK_INTERVAL_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._checker = checker
        self._interval_s = interval_s
        self._clock = clock
        self._last: CatalogCheck | None = None
        self._checked_at = 0.0

    async def refresh(self) -> CatalogCheck:
        self._last = await self._checker()
        self._checked_at = self._clock()
        if not self._last.ok:
            # /v1/ready is public and only says that the check fails: the reasons (model ids,
            # provider errors) are for the operator.
            logger.warning("catalog_check_failed", errors=self._last.errors)
        return self._last

    async def current(self) -> CatalogCheck:
        if self._last is None or (
            not self._last.ok and self._clock() - self._checked_at >= self._interval_s
        ):
            return await self.refresh()
        return self._last

    @property
    def embedding_price_per_token(self) -> float | None:
        """Embeddings price of the last successful check (None until one succeeds)."""
        return self._last.embedding_price_per_token if self._last else None
