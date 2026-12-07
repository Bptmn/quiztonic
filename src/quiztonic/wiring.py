"""Real dependencies (HTTP client, model catalog, models, embeddings), built once.

The API lifespan and the measurement commands share this wiring; tests skip it and pass fakes
to ``create_app`` or ``QuizService`` instead.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial

import httpx

from quiztonic.config import Settings
from quiztonic.llm.cache import ResponseCache
from quiztonic.llm.catalog import CatalogMonitor as CatalogMonitor  # the API's readiness type
from quiztonic.llm.catalog import check_catalog
from quiztonic.llm.openrouter import build_model_set, provider_preferences
from quiztonic.llm.port import ModelSet
from quiztonic.observability.tracing import install_trace_masking
from quiztonic.retrieval.embeddings import (
    CachedEmbeddings,
    OpenRouterEmbeddings,
    TrackableEmbeddings,
)
from quiztonic.service import QuizService

HTTP_TIMEOUT_S = 30.0


@dataclass(frozen=True)
class Wiring:
    """What ``open_wiring`` yields: the service and the dependencies it was built from."""

    service: QuizService
    models: ModelSet
    embeddings: TrackableEmbeddings
    catalog: CatalogMonitor


@asynccontextmanager
async def open_wiring(
    settings: Settings, *, cache: ResponseCache | None = None
) -> AsyncIterator[Wiring]:
    """Create the shared HTTP client, run the catalog check and build the ``QuizService``.

    A failed catalog check does not prevent startup (see ``CatalogMonitor``). ``cache`` replays
    model and embeddings calls; only the measurement commands pass one (DESIGN C-30), never the
    API.
    """
    install_trace_masking(settings)  # before the first traced call creates the default client
    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_S) as client:
        monitor = CatalogMonitor(partial(check_catalog, settings, client))
        await monitor.refresh()
        models = build_model_set(settings, cache=cache)
        provider = provider_preferences(settings)
        embeddings: TrackableEmbeddings = OpenRouterEmbeddings(
            model=settings.models.embeddings,
            api_key=settings.openrouter_api_key,
            client=client,
            cost_tracker=None,
            provider=provider,
            price_per_token=lambda: monitor.embedding_price_per_token,
        )
        if cache is not None:
            embeddings = CachedEmbeddings(
                embeddings, cache, model=settings.models.embeddings, provider=provider
            )
        service = QuizService(settings=settings, models=models, embeddings=embeddings)
        yield Wiring(service=service, models=models, embeddings=embeddings, catalog=monitor)
