"""FastAPI application factory.

``create_app`` builds the app around one ``QuizService``: the lifespan opens the real wiring
(HTTP clients, model catalog, embeddings) once, unless tests pass a fake ``service`` and
``catalog``. Middleware order matters: the request context (request and trace ids) wraps
everything, so every log line and problem response carries them; CORS comes next, so a browser
can read the errors too; the key gate answers 401 before anything reads the body, and the body
limit rejects oversized uploads before a route reads them.
"""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quiztonic import __version__
from quiztonic.api.auth import ApiKeyGateMiddleware
from quiztonic.api.demo import load_demo_quizzes, nightly_resets, open_demo_store, reset_demo
from quiztonic.api.docs import router as docs_router
from quiztonic.api.limits import (
    QUIZ_PATH_PREFIX,
    REVIEW_PATH,
    STORED_QUIZ_PREFIX,
    UPLOAD_PATH,
    BodyLimitMiddleware,
)
from quiztonic.api.memory import router as memory_router
from quiztonic.api.middleware import RequestContextMiddleware
from quiztonic.api.problems import install_problem_handlers
from quiztonic.api.review import router as review_router
from quiztonic.api.routes import router
from quiztonic.api.session import router as session_router
from quiztonic.api.webapp import router as webapp_router
from quiztonic.config import Settings
from quiztonic.domain.sessions import derive_session_keys
from quiztonic.observability.logging import configure_logging
from quiztonic.service import QuizService
from quiztonic.storage.quizzes import QuizStore
from quiztonic.wiring import CatalogMonitor, open_wiring


def open_store(settings: Settings) -> QuizStore | None:
    """The quiz memory the settings ask for, opened (migrated and purged), or None when off."""
    memory = settings.memory
    if not memory.enabled:
        return None
    store = QuizStore(
        memory.path,
        shared=memory.scope == "instance",
        retention_days=memory.retention_days,
        max_quizzes=memory.max_quizzes,
    )
    store.open()
    return store


def create_app(
    settings: Settings | None = None,
    *,
    service: QuizService | None = None,
    catalog: CatalogMonitor | None = None,
    store: QuizStore | None = None,
) -> FastAPI:
    """Build the application.

    By default the lifespan creates the real wiring (shared HTTP client, catalog check,
    ``QuizService``). Passing ``service`` (and optionally ``catalog``) skips it entirely: no
    client is built and no network call is made, which is how the tests inject scripted models.
    The quiz memory is then the ``store`` passed, none by default: tests give a temporary one.
    A demo instance (``settings.demo``, ``api/demo.py``) builds no wiring, whatever is passed: it
    opens its own memory and loads the demo quizzes into it.
    """
    settings = settings or Settings()
    configure_logging(log_format=settings.log_format)
    if not settings.demo and not settings.api_key_hashes and settings.app_password is None:
        # Fail-closed but silent otherwise: every quiz request would get a 401.
        structlog.get_logger("quiztonic.api").warning(
            "no_client_keys",
            hint="set QUIZTONIC_API_KEY_HASHES (uv run quiztonic hash-key) "
            "or QUIZTONIC_APP_PASSWORD",
        )

    @asynccontextmanager
    async def demo_lifespan(app: FastAPI) -> AsyncIterator[None]:
        """A demo calls no model: no wiring, only its memory, reset now and every night."""
        quizzes = load_demo_quizzes()
        store = open_demo_store(settings)
        await reset_demo(store, quizzes)
        app.state.store = store
        resets = asyncio.create_task(nightly_resets(store, quizzes))
        try:
            yield
        finally:
            resets.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await resets

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with open_wiring(settings) as wiring:
            app.state.catalog = wiring.catalog
            app.state.service = wiring.service
            app.state.store = open_store(settings)
            yield

    chosen_lifespan = None if service is not None else lifespan
    if settings.demo:
        chosen_lifespan = demo_lifespan
    app = FastAPI(
        title="QuizTonic",
        version=__version__,
        lifespan=chosen_lifespan,
        docs_url=None,  # served by api/docs.py with pinned script versions
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.service = service
    app.state.catalog = catalog
    app.state.store = store
    # Browser sessions (C-69): derived once, a few tenths of a second; the password is not kept.
    password = settings.app_password
    app.state.session_keys = derive_session_keys(password.get_secret_value()) if password else None
    app.add_middleware(
        BodyLimitMiddleware,
        max_file_mb=settings.limits.max_file_mb,
        max_chars=settings.limits.max_chars,
    )
    review_mode = settings.app.enabled and settings.app.review_dir is not None
    app.add_middleware(
        ApiKeyGateMiddleware,
        paths={QUIZ_PATH_PREFIX, UPLOAD_PATH, *([REVIEW_PATH] if review_mode else [])},
        prefixes=[STORED_QUIZ_PREFIX],
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["X-Trace-ID", "X-Request-ID"],
        )
    app.add_middleware(RequestContextMiddleware)
    install_problem_handlers(app)
    app.include_router(router, prefix="/v1")
    app.include_router(memory_router, prefix="/v1")
    app.include_router(session_router, prefix="/v1")
    app.include_router(docs_router)
    if settings.app.enabled:
        app.include_router(webapp_router)
    if review_mode:  # C-49
        app.include_router(review_router)
    return app
