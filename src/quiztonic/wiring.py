"""Real-world wiring shared by the API lifespan and the evaluation CLI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial

import httpx

from quiztonic.api.readiness import CatalogMonitor
from quiztonic.config import Settings
from quiztonic.llm.catalog import check_catalog
from quiztonic.llm.openrouter import build_model_set, provider_preferences
from quiztonic.llm.port import ModelSet
from quiztonic.retrieval.embeddings import OpenRouterEmbeddings
from quiztonic.service import QuizService

HTTP_TIMEOUT_S = 30.0


@dataclass(frozen=True)
class Wiring:
    service: QuizService
    models: ModelSet
    embeddings: OpenRouterEmbeddings
    catalog: CatalogMonitor


@asynccontextmanager
async def open_wiring(settings: Settings) -> AsyncIterator[Wiring]:
    """Create the shared HTTP client, run the catalog check and build the ``QuizService``.

    A failed catalog check does not prevent startup (see ``CatalogMonitor``).
    """
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_S) as client:
        monitor = CatalogMonitor(partial(check_catalog, settings, client))
        await monitor.refresh()
        models = build_model_set(settings)
        embeddings = OpenRouterEmbeddings(
            model=settings.models.embeddings,
            api_key=settings.openrouter_api_key,
            client=client,
            cost_tracker=None,
            provider=provider_preferences(settings),
            price_per_token=lambda: monitor.embedding_price_per_token,
        )
        service = QuizService(settings=settings, models=models, embeddings=embeddings)
        yield Wiring(service=service, models=models, embeddings=embeddings, catalog=monitor)
