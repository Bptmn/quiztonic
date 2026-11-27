from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quiztonic import __version__
from quiztonic.api.routes import router
from quiztonic.config import Settings
from quiztonic.observability.logging import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging()
    app = FastAPI(title="QuizTonic", version=__version__)
    app.state.settings = settings
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    app.include_router(router, prefix="/v1")
    return app
