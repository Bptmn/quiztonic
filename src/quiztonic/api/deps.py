"""FastAPI dependencies that read the objects the lifespan (or a test) put on ``app.state``.

They are ``async def`` because none of them blocks: a plain ``def`` dependency would run in the
threadpool, which it shares with PDF ingestion.
"""

from typing import Annotated

from fastapi import Depends, Request

from quiztonic.config import Settings
from quiztonic.domain.errors import MemoryDisabled, UpstreamUnavailable
from quiztonic.service import QuizService
from quiztonic.storage.quizzes import QuizStore
from quiztonic.wiring import CatalogMonitor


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


async def get_optional_store(request: Request) -> QuizStore | None:
    store: QuizStore | None = getattr(request.app.state, "store", None)
    return store


async def get_store(request: Request) -> QuizStore:
    store = await get_optional_store(request)
    if store is None:
        raise MemoryDisabled("This server keeps no quizzes (QUIZTONIC_MEMORY__ENABLED=false).")
    return store


SettingsDep = Annotated[Settings, Depends(get_settings)]
ServiceDep = Annotated[QuizService, Depends(get_service)]
CatalogDep = Annotated[CatalogMonitor | None, Depends(get_catalog)]
OptionalStoreDep = Annotated[QuizStore | None, Depends(get_optional_store)]
StoreDep = Annotated[QuizStore, Depends(get_store)]
