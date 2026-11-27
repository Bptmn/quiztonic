from typing import Annotated

from fastapi import Depends, Request

from quiztonic.api.readiness import CatalogMonitor
from quiztonic.config import Settings
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.service import QuizService


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_service(request: Request) -> QuizService:
    service: QuizService | None = getattr(request.app.state, "service", None)
    if service is None:
        raise UpstreamUnavailable("The generation service is not initialised.")
    return service


def get_catalog(request: Request) -> CatalogMonitor | None:
    monitor: CatalogMonitor | None = getattr(request.app.state, "catalog", None)
    return monitor


ServiceDep = Annotated[QuizService, Depends(get_service)]
