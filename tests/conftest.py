import os

# Tests never trace: LangSmith reads this at call time, so set it before anything runs.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ.pop("LANGSMITH_API_KEY", None)

# CLI output must not depend on the terminal running the tests. Typer forces a styled terminal
# when GITHUB_ACTIONS (or FORCE_COLOR) is set, and rich wraps its error boxes at the terminal
# width, so a long path or message gets cut differently on CI and locally (two red CI runs on
# 2026-12-04). Typer reads these when typer.rich_utils is imported: set them before any import.
# This is a safety net only: tests read the command tree or plain() (tests/support/cli.py), never
# rich help text.
os.environ["_TYPER_FORCE_DISABLE_TERMINAL"] = "1"
os.environ["TERMINAL_WIDTH"] = "200"
os.environ["COLUMNS"] = "200"
os.environ["NO_COLOR"] = "1"

from collections.abc import AsyncIterator, Iterator

import httpx
import pytest
import structlog

from quiztonic.api.app import create_app
from quiztonic.config import Settings

# Tests build their own Settings, read when each one is created: a QUIZTONIC_* or OPENROUTER_*
# variable exported in the developer's shell would override them (environment first).
for name in [name for name in os.environ if name.startswith(("QUIZTONIC_", "OPENROUTER_"))]:
    del os.environ[name]
# Nor may a quiztonic.toml in the working directory (C-68): an empty value reads no file. Tests
# of the settings file name theirs.
os.environ["QUIZTONIC_CONFIG_FILE"] = ""


@pytest.fixture(autouse=True)
def _private_quiz_memory(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Point every Settings built by a test at a quiz memory of its own: the default,
    ``data/quiztonic.sqlite`` in the working directory, is the developer's real memory, which a
    test that runs the app's startup would otherwise create, migrate and purge."""
    path = tmp_path_factory.mktemp("memory") / "quiztonic.sqlite"
    monkeypatch.setenv("QUIZTONIC_MEMORY__PATH", str(path))


@pytest.fixture(autouse=True)
def _restore_structlog() -> Iterator[None]:
    """Put back structlog's global configuration after each test: ``configure_logging`` (called
    by tests and by every ``create_app``) binds it to that test's captured stdout."""
    saved = structlog.get_config()
    yield
    structlog.configure(**saved)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app(settings))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
