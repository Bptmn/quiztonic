"""An API request is one LangSmith trace, named by the ``X-Trace-ID`` it returns (N-17)."""

import uuid
from collections.abc import Callable
from typing import Any

from quiztonic.config import Settings
from tests.api.conftest import AUTH
from tests.graph.conftest import SECTIONS, markdown_course
from tests.support.service import build_service
from tests.support.tracing import capture_runs


async def test_api_request_is_one_trace_named_by_its_trace_id(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    service = build_service(api_settings, traced=True)
    body = {
        "source": {"type": "markdown", "text": markdown_course(SECTIONS)},
        "options": {"count": 2},
    }

    with capture_runs() as client:
        async with make_client(api_settings, service) as api:
            response = await api.post("/v1/quizzes", json=body, headers=AUTH)

    assert response.status_code == 200, response.text
    roots = client.roots()
    assert [run["name"] for run in roots] == ["quiz_generation"]
    trace_id = response.headers["X-Trace-ID"]
    assert str(roots[0]["id"]) == str(uuid.UUID(trace_id))
    assert client.trace_ids() == {str(roots[0]["id"])}
    assert len(client.created) > 5  # ingestion, indexing, graph nodes and model calls
