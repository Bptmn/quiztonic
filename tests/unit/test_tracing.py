"""One LangSmith trace per quiz, and nothing else traced (docs/operations.md#5-langsmith-traces,
N-17).

Runs are captured offline (``capture_runs``): tracing is on for the block, as in the API with
``LANGSMITH_TRACING=true``, and every run lands in an in-memory client. Model doubles go through
a LangChain runnable, like the OpenRouter adapter, so each model call is a run that would become
a stray root if it escaped the quiz.
"""

import uuid
from collections.abc import Sequence

import httpx
import pytest
import respx
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.config import Settings
from quiztonic.domain.errors import NoValidQuestion
from quiztonic.domain.options import QuizOptions
from quiztonic.generation.planner import build_zones
from quiztonic.ingestion.sources import TextSource, ingest
from quiztonic.llm.catalog import EMBEDDING_MODELS_URL, MODELS_URL
from quiztonic.retrieval.embeddings import EMBEDDINGS_URL
from quiztonic.service import QuizService
from quiztonic.wiring import open_wiring
from tests.graph.conftest import SECTIONS, markdown_course
from tests.graph.test_blind_check import undetermined_distractor
from tests.graph.test_graph import (
    Outcome,
    always_invalid_quote,
    slot_number,
    valid_except_in,
    verdict,
)
from tests.support.fakes import Script
from tests.support.service import build_service
from tests.support.tracing import RecordingClient, capture_runs

SOURCE = TextSource(text=markdown_course(SECTIONS), format="markdown")


def fail_then_undetermined() -> Script:
    """First verification of each slot fails (regeneration), the next one sends the candidate
    to the blind solver (an undetermined distractor)."""
    seen: set[int] = set()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Outcome:
        number = slot_number(tags)
        if number not in seen:
            seen.add(number)
            return verdict(messages, failing=("distractors_plausible",))
        return undetermined_distractor(schema, messages, tags)

    return script


async def _generate(service: QuizService, count: int) -> tuple[RecordingClient, uuid.UUID]:
    trace_id = uuid.uuid7()
    with capture_runs() as client:
        await service.generate(
            SOURCE,
            QuizOptions(count=count, seed=5),
            request_id="req_trace",
            trace_id=trace_id,
            api_key_id="abcd1234",
        )
    return client, trace_id


def assert_one_trace(client: RecordingClient, trace_id: uuid.UUID) -> None:
    """Exactly one root, ``quiz_generation`` with the request's trace id, and every run in it."""
    roots = client.roots()
    assert [run["name"] for run in roots] == ["quiz_generation"]
    assert str(roots[0]["id"]) == str(trace_id)
    assert client.trace_ids() == {str(trace_id)}


async def test_regenerations_and_blind_check_stay_in_the_quiz_trace(settings: Settings) -> None:
    service = build_service(settings, ver=fail_then_undetermined(), traced=True)

    client, trace_id = await _generate(service, count=2)

    assert_one_trace(client, trace_id)
    names = [run["name"] for run in client.created]
    assert {"ingestion", "indexing", "quiz_graph"} <= set(names)
    assert {"task:generation", "task:verification", "task:blind"} <= client.tags()
    # 2 slots x (generate, verify, regenerate, verify, blind solve): every call is a nested run.
    assert len([name for name in names if name.startswith("test/")]) == 10


async def test_replacement_wave_stays_in_the_quiz_trace(settings: Settings) -> None:
    zone_0 = set(build_zones(ingest(SOURCE, settings.limits).passages, 4)[0].passage_ids)
    generation = settings.generation.model_copy(update={"attempt_budget_factor": 3.0})
    service = build_service(
        settings.model_copy(update={"generation": generation}),
        gen=valid_except_in(zone_0),
        traced=True,
    )

    client, trace_id = await _generate(service, count=4)

    assert_one_trace(client, trace_id)
    slots = {tag for tag in client.tags() if tag.startswith("slot:")}
    assert "slot:s-05" in slots  # the replacement slot of the second wave


async def test_failed_generation_is_still_one_trace(settings: Settings) -> None:
    service = build_service(settings, gen=always_invalid_quote, traced=True)
    trace_id = uuid.uuid7()

    with capture_runs() as client, pytest.raises(NoValidQuestion):
        await service.generate(
            SOURCE, QuizOptions(count=2, seed=5), request_id="r", trace_id=trace_id, api_key_id="k"
        )

    assert_one_trace(client, trace_id)
    finished = next(u for u in client.updated if str(u["run_id"]) == str(trace_id))
    assert finished.get("error")


@respx.mock
async def test_startup_catalog_check_readiness_and_embeddings_send_no_run(
    settings: Settings,
) -> None:
    respx.get(MODELS_URL).mock(return_value=httpx.Response(200, json={"data": []}))
    respx.get(EMBEDDING_MODELS_URL).mock(return_value=httpx.Response(200, json={"data": []}))
    respx.post(EMBEDDINGS_URL).mock(
        return_value=httpx.Response(200, json={"data": [{"index": 0, "embedding": [1.0, 0.0]}]})
    )
    with capture_runs() as client:
        async with open_wiring(settings) as wiring:  # startup: catalog check
            await wiring.catalog.current()  # GET /v1/ready
            await wiring.embeddings.aembed_query("photosynthèse")  # plain HTTP, not a runnable

    assert client.created == []
