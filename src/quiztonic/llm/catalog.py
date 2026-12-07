"""Startup validation of the configured models against the public OpenRouter catalog.

A misspelt model id, a model without structured output or an OCR model that cannot read images
shows up at startup rather than as a failed request (docs/models-and-costs.md#startup-validation). A
failed check does not stop the server: ``GET /v1/ready`` reports it until a re-check passes. The
check also reads the embeddings price, used when the embeddings endpoint returns no cost.
"""

import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
import structlog

from quiztonic.config import Settings, family_errors

__all__ = [
    "EMBEDDING_MODELS_URL",
    "FUNCTION_CALLING_MODELS",
    "MODELS_URL",
    "CatalogCheck",
    "CatalogMonitor",
    "check_catalog",
]

MODELS_URL = "https://openrouter.ai/api/v1/models"
EMBEDDING_MODELS_URL = "https://openrouter.ai/api/v1/embeddings/models"

# Chat models that reject strict ``json_schema`` output: the adapter uses
# ``method="function_calling"`` for them (docs/development.md#early-risks fallback). Empty until a
# model needs it.
FUNCTION_CALLING_MODELS: frozenset[str] = frozenset()


@dataclass
class CatalogCheck:
    """Outcome of one catalog check: the reasons it failed, and the embeddings price."""

    ok: bool
    errors: list[str] = field(default_factory=list)
    embedding_price_per_token: float | None = None


async def _fetch_models(client: httpx.AsyncClient, url: str) -> list[dict[str, Any]]:
    response = await client.get(url)
    response.raise_for_status()
    data = response.json()["data"]
    if not isinstance(data, list):
        raise ValueError("unexpected catalog body")
    return [row for row in data if isinstance(row, dict)]


def _embedding_price(row: dict[str, Any]) -> float | None:
    try:
        return float(row["pricing"]["prompt"])
    except KeyError, TypeError, ValueError:
        return None


def _reasoning_error(task: str, model_id: str, row: dict[str, Any], effort: str) -> str | None:
    """Why ``model_id`` cannot be run with ``effort``, or ``None`` when it can."""
    variable = f"(QUIZTONIC_REASONING__{task.upper()})"
    reasoning = row.get("reasoning")
    efforts = reasoning.get("supported_efforts") if isinstance(reasoning, dict) else None
    if (
        "reasoning" not in (row.get("supported_parameters") or [])
        or not isinstance(reasoning, dict)
        or not isinstance(efforts, list)
    ):
        return f"{task} model {model_id!r} does not expose reasoning effort {variable}"
    if effort == "none" and reasoning.get("mandatory"):
        return (
            f"{task} model {model_id!r} has mandatory reasoning and cannot use effort 'none' "
            f"{variable}"
        )
    if effort not in efforts:
        return f"{task} model {model_id!r} does not support reasoning effort {effort!r} {variable}"
    return None


def _ocr_errors(settings: Settings, chat_by_id: dict[Any, dict[str, Any]]) -> list[str]:
    """The OCR model must exist, give structured output and read images (F-25, F-35)."""
    model_id = settings.models.ocr
    row = chat_by_id.get(model_id)
    if row is None:
        return [f"ocr model {model_id!r} not found in the OpenRouter catalog"]
    errors: list[str] = []
    if "structured_outputs" not in (row.get("supported_parameters") or []):
        errors.append(f"ocr model {model_id!r} does not support structured_outputs")
    architecture = row.get("architecture")
    modalities = architecture.get("input_modalities") if isinstance(architecture, dict) else None
    if not isinstance(modalities, list) or "image" not in modalities:
        errors.append(
            f"ocr model {model_id!r} does not accept image input; choose a vision model or set "
            "QUIZTONIC_OCR__ENABLED=false"
        )
    effort = settings.reasoning.ocr
    if effort is not None and (message := _reasoning_error("ocr", model_id, row, effort)):
        errors.append(message)
    return errors


async def check_catalog(settings: Settings, client: httpx.AsyncClient) -> CatalogCheck:
    """Verify every configured model exists with the capabilities it needs.

    Network or catalog-format problems are reported in ``errors`` (never raised).
    """
    errors: list[str] = []
    models = settings.models
    try:
        chat_rows = await _fetch_models(client, MODELS_URL)
        embedding_rows = await _fetch_models(client, EMBEDDING_MODELS_URL)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        return CatalogCheck(
            ok=False, errors=[f"OpenRouter catalog unavailable: {type(exc).__name__}: {exc}"]
        )

    chat_by_id = {row.get("id"): row for row in chat_rows}
    for task, model_id, effort in (
        ("generation", models.generation, settings.reasoning.generation),
        ("verification", models.verification, settings.reasoning.verification),
        ("judge", models.judge, settings.reasoning.judge),
        ("blind", models.blind, settings.reasoning.blind),
    ):
        row = chat_by_id.get(model_id)
        if row is None:
            errors.append(f"{task} model {model_id!r} not found in the OpenRouter catalog")
            continue
        if "structured_outputs" not in (row.get("supported_parameters") or []):
            errors.append(f"{task} model {model_id!r} does not support structured_outputs")
        if effort is not None and (message := _reasoning_error(task, model_id, row, effort)):
            errors.append(message)
    if settings.ocr.enabled:
        errors.extend(_ocr_errors(settings, chat_by_id))

    price: float | None = None
    embedding_row = next(
        (row for row in embedding_rows if row.get("id") == models.embeddings), None
    )
    if embedding_row is None:
        errors.append(f"embeddings model {models.embeddings!r} not found in the OpenRouter catalog")
    else:
        price = _embedding_price(embedding_row)
        if price is None:
            errors.append(f"embeddings model {models.embeddings!r} has no readable input price")

    if not settings.allow_same_family:
        errors.extend(
            f"{error}; set QUIZTONIC_ALLOW_SAME_FAMILY=true to allow it"
            for error in family_errors(models)
        )
    return CatalogCheck(ok=not errors, errors=errors, embedding_price_per_token=price)


# Behind GET /v1/ready: the last check, refreshed lazily while it fails.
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
        """Embeddings price read by the last check (None before any check, or when it could
        not read the price)."""
        return self._last.embedding_price_per_token if self._last else None
