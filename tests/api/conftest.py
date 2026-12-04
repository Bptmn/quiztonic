from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest

from quiztonic.api.app import create_app
from quiztonic.config import Settings
from quiztonic.domain.api_keys import hash_api_key
from quiztonic.llm.catalog import CatalogMonitor
from quiztonic.service import QuizService
from tests.support.service import build_service

API_KEY = "qt_test_key_for_api_tests"
AUTH = {"Authorization": f"Bearer {API_KEY}"}


@pytest.fixture
def api_settings() -> Settings:
    return Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=[hash_api_key(API_KEY)],
    )


@pytest.fixture
def service(api_settings: Settings) -> QuizService:
    return build_service(api_settings)


@pytest.fixture
def make_client() -> Callable[..., Any]:
    """Return an async context manager factory for a client on an app with injected parts."""
    clients: list[httpx.AsyncClient] = []

    def factory(
        settings: Settings, service: QuizService, catalog: CatalogMonitor | None = None
    ) -> httpx.AsyncClient:
        transport = httpx.ASGITransport(app=create_app(settings, service=service, catalog=catalog))
        client = httpx.AsyncClient(transport=transport, base_url="http://test")
        clients.append(client)
        return client

    return factory


@pytest.fixture
async def api_client(
    api_settings: Settings, service: QuizService, make_client: Callable[..., Any]
) -> AsyncIterator[httpx.AsyncClient]:
    async with make_client(api_settings, service) as client:
        yield client
