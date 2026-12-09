"""In-memory capture of the runs LangSmith would receive."""

import functools
import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, cast

import langsmith
import langsmith.run_trees as run_trees
import langsmith.utils as ls_utils
from langsmith.run_helpers import tracing_context

_ENV = {"LANGSMITH_TRACING": "true", "LANGSMITH_API_KEY": "lsv2-test-not-a-key"}


class RecordingClient(langsmith.Client):
    """LangSmith client that keeps runs in memory instead of sending them."""

    def __init__(self) -> None:
        super().__init__(api_key="test", auto_batch_tracing=False)
        self.created: list[dict[str, Any]] = []
        self.updated: list[dict[str, Any]] = []

    def create_run(self, **kwargs: Any) -> None:  # type: ignore[override]
        self.created.append(kwargs)

    def update_run(self, run_id: Any, **kwargs: Any) -> None:
        self.updated.append({"run_id": run_id, **kwargs})

    def roots(self) -> list[dict[str, Any]]:
        return [run for run in self.created if run.get("parent_run_id") is None]

    def trace_ids(self) -> set[str]:
        return {str(run["trace_id"]) for run in self.created}

    def tags(self) -> set[str]:
        return {tag for run in self.created for tag in run.get("tags") or []}


def _clear_env_cache() -> None:
    """Forget the SDK's cached environment reads (an ``lru_cache`` under ``@overload``s)."""
    cast("functools._lru_cache_wrapper[object]", ls_utils.get_env_var).cache_clear()


@contextmanager
def capture_runs(*, from_env: bool = False) -> Iterator[RecordingClient]:
    """Turn LangSmith tracing on and keep every run in memory, never on the network.

    By default tracing is enabled for the block, as the API does with ``LANGSMITH_TRACING=true``.
    ``from_env=True`` only puts ``LANGSMITH_TRACING=true`` and a dummy key in the environment, as
    a developer ``.env`` does, and leaves the decision to the code under test. The default client
    is replaced too, so a run that escapes its parent context lands here as well.
    """
    client = RecordingClient()
    saved_env = {name: os.environ.get(name) for name in _ENV}
    saved_client = run_trees._CLIENT
    run_trees._CLIENT = client
    if from_env:
        os.environ.update(_ENV)
    _clear_env_cache()
    try:
        if from_env:
            yield client
        else:
            with tracing_context(enabled=True, client=client):
                yield client
    finally:
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        run_trees._CLIENT = saved_client
        _clear_env_cache()
