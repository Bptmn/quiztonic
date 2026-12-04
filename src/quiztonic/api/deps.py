"""FastAPI dependencies that read the objects the lifespan (or a test) put on ``app.state``.

They are ``async def`` because none of them blocks: a plain ``def`` dependency would run in the
threadpool, which it shares with PDF ingestion.
"""

from typing import Annotated

from fastapi import Depends, Request

from quiztonic.api.readiness import CatalogMonitor
from quiztonic.config import Settings
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.service import QuizService


async def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


async def get_service(request: Request) -> QuizService:
    service: QuizService | None = getattr(request.app.state, "service", None)
    if service is None:
        raise UpstreamUnavailable("The generation service is not initialised.")
    return service


async def get_catalog(request: Request) -> CatalogMonitor | None:
    monitor: CatalogMonitor | None = getattr(request.app.state, "catalog", None)
    return monitor


SettingsDep = Annotated[Settings, Depends(get_settings)]
ServiceDep = Annotated[QuizService, Depends(get_service)]
CatalogDep = Annotated[CatalogMonitor | None, Depends(get_catalog)]
