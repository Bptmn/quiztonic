from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import partial

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quiztonic import __version__
from quiztonic.api.limits import BodyLimitMiddleware
from quiztonic.api.middleware import RequestContextMiddleware
from quiztonic.api.problems import install_problem_handlers
from quiztonic.api.readiness import CatalogMonitor
from quiztonic.api.routes import router
from quiztonic.config import Settings
from quiztonic.llm.catalog import check_catalog
from quiztonic.llm.openrouter import build_model_set, provider_preferences
from quiztonic.observability.logging import configure_logging
from quiztonic.retrieval.embeddings import OpenRouterEmbeddings
from quiztonic.service import QuizService

_HTTP_TIMEOUT_S = 30.0


def create_app(
    settings: Settings | None = None,
    *,
    service: QuizService | None = None,
    catalog: CatalogMonitor | None = None,
) -> FastAPI:
    """Build the application.

    By default the lifespan creates the real wiring (shared HTTP client, catalog check,
    ``QuizService``). Passing ``service`` (and optionally ``catalog``) skips it entirely: no
    client is built and no network call is made, which is how the tests inject scripted models.
    """
    settings = settings or Settings()
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with httpx.AsyncClient(timeout=_HTTP_TIMEOUT_S) as client:
            monitor = CatalogMonitor(partial(check_catalog, settings, client))
            await monitor.refresh()  # a failure does not prevent startup
            app.state.catalog = monitor
            app.state.service = QuizService(
                settings=settings,
                models=build_model_set(settings),
                embeddings=OpenRouterEmbeddings(
                    model=settings.models.embeddings,
                    api_key=settings.openrouter_api_key,
                    client=client,
                    cost_tracker=None,
                    provider=provider_preferences(settings),
                    price_per_token=lambda: monitor.embedding_price_per_token,
                ),
            )
            yield

    app = FastAPI(
        title="QuizTonic",
        version=__version__,
        lifespan=None if service is not None else lifespan,
    )
    app.state.settings = settings
    app.state.service = service
    app.state.catalog = catalog
    app.add_middleware(
        BodyLimitMiddleware,
        max_file_mb=settings.limits.max_file_mb,
        max_chars=settings.limits.max_chars,
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.add_middleware(RequestContextMiddleware)
    install_problem_handlers(app)
    app.include_router(router, prefix="/v1")
    return app
