"""Masking of document text in LangSmith traces (F-31, docs/operations.md#5-langsmith-traces).

The recording clients below override only the SDK's last step before the network
(``_create_run``, ``_update_run``): the SDK's own ``create_run`` and ``update_run`` still run, so
the masking these tests see is the one LangSmith would apply in production.
"""

import uuid
from collections.abc import Iterator
from typing import Any

import langsmith
import langsmith.run_trees as run_trees
import pytest
from langchain_core.exceptions import OutputParserException
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langsmith import traceable
from langsmith.run_helpers import tracing_context

from quiztonic.config import Settings
from quiztonic.domain.options import QuizOptions
from quiztonic.generation.schemas import CriterionVerdict, OptionVerdict
from quiztonic.ingestion.sources import TextSource
from quiztonic.llm.port import ModelOutputError
from quiztonic.observability import tracing
from quiztonic.observability.tracing import MaskingClient, install_trace_masking, mask_content
from tests.support.course import SECTIONS, markdown_course
from tests.support.service import build_service

MARKER = "Zorglub quantique unique 7f3a9c"


class _Recording:
    """Keeps the payloads the SDK would send, after its own transforms (hiding included)."""

    created: list[dict[str, Any]]
    updated: list[dict[str, Any]]

    def _create_run(self, run_create: dict[str, Any], **_: Any) -> None:
        self.created.append(run_create)

    def _update_run(self, run_update: dict[str, Any], **_: Any) -> None:
        self.updated.append(run_update)

    def payloads(self) -> str:
        return str(self.created) + str(self.updated)

    def runs(self, run_type: str) -> list[dict[str, Any]]:
        return [run for run in self.created if run.get("run_type") == run_type]


class RecordingMaskingClient(_Recording, MaskingClient):
    def __init__(self) -> None:
        super().__init__(api_key="test", auto_batch_tracing=False)
        self.created, self.updated = [], []


class RecordingPlainClient(_Recording, langsmith.Client):
    def __init__(self) -> None:
        super().__init__(api_key="test", auto_batch_tracing=False)
        self.created, self.updated = [], []


@pytest.fixture
def default_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """A fresh process: no default LangSmith client yet, restored afterwards."""
    monkeypatch.setattr(run_trees, "_CLIENT", None)
    return


def _settings(settings: Settings, content: str) -> Settings:
    return settings.model_copy(update={"trace_content": content})


def test_mask_content_keeps_structure_verdicts_and_numbers_but_no_text() -> None:
    message = {
        "lc": 1,
        "type": "constructor",
        "id": ["langchain", "schema", "messages", "HumanMessage"],
        "kwargs": {"content": MARKER, "type": "human"},
    }
    verdict = OptionVerdict(
        index=2, status="not_determinable", evidence_passage_ids=["p3"], rationale=MARKER
    )
    masked = mask_content(
        {
            "messages": [[message]],
            "verdict": verdict,
            "faithfulness": CriterionVerdict(passed=False, rationale=MARKER),
            "codes": ["key_exact"],
            "difficulty": "hard",
            "options": [MARKER, "hard"],
            "usage": {"input_tokens": 100, "total_cost": 0.002},
            "partial": None,
        }
    )
    assert MARKER not in str(masked)
    assert masked["messages"][0][0]["id"] == message["id"]
    assert masked["messages"][0][0]["kwargs"] == {
        "content": f"<masked: {len(MARKER)} chars>",
        "type": "human",
    }
    assert masked["verdict"] == {
        "index": 2,
        "status": "not_determinable",
        "evidence_passage_ids": ["p3"],
        "rationale": f"<masked: {len(MARKER)} chars>",
    }
    assert masked["faithfulness"]["passed"] is False
    assert masked["codes"] == ["key_exact"] and masked["difficulty"] == "hard"
    # A string of the pipeline's vocabulary survives anywhere; any other text is its length.
    assert masked["options"] == [f"<masked: {len(MARKER)} chars>", "hard"]
    assert masked["usage"] == {"input_tokens": 100, "total_cost": 0.002}
    assert masked["partial"] is None


def test_mask_content_keeps_graph_routes_and_reading_labels() -> None:
    masked = mask_content({"output": "blind_check", "next": ["finalize"], "origin": "ocr"})
    assert masked == {"output": "blind_check", "next": ["finalize"], "origin": "ocr"}


def test_mask_content_hides_objects_it_cannot_read() -> None:
    class Opaque:
        def __repr__(self) -> str:
            return MARKER

    assert mask_content({"thing": Opaque()}) == {"thing": "<masked: Opaque>"}


def test_masked_is_the_default(settings: Settings) -> None:
    assert Settings.model_fields["trace_content"].default == "masked"
    assert settings.trace_content == "masked"


def test_install_replaces_the_default_client_once(settings: Settings, default_client: None) -> None:
    install_trace_masking(settings)
    installed = run_trees._CLIENT
    assert isinstance(installed, MaskingClient)
    assert run_trees.get_cached_client() is installed  # what every run without a client uses
    install_trace_masking(settings)
    assert run_trees._CLIENT is installed


def test_install_replaces_an_sdk_client_but_not_a_custom_one(
    settings: Settings, default_client: None
) -> None:
    run_trees._CLIENT = langsmith.Client(api_key="test", auto_batch_tracing=False)
    install_trace_masking(settings)
    assert isinstance(run_trees._CLIENT, MaskingClient)
    recorder = RecordingPlainClient()
    run_trees._CLIENT = recorder
    install_trace_masking(settings)
    assert run_trees._CLIENT is recorder


def test_full_content_leaves_the_default_client(settings: Settings, default_client: None) -> None:
    install_trace_masking(_settings(settings, "full"))
    assert run_trees._CLIENT is None


@traceable(run_type="chain", name="root")
async def _ask(model: GenericFakeChatModel, question: str) -> str:
    reply = await model.ainvoke([HumanMessage(question)])
    return str(reply.content)


def _fake_model() -> GenericFakeChatModel:
    reply = AIMessage(
        f"Réponse : {MARKER}",
        usage_metadata={"input_tokens": 12, "output_tokens": 5, "total_tokens": 17},
    )
    return GenericFakeChatModel(messages=iter([reply]))


async def test_langchain_model_calls_go_through_the_masking_client(
    settings: Settings, default_client: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracing, "MaskingClient", RecordingMaskingClient)
    install_trace_masking(settings)
    client = run_trees._CLIENT
    assert isinstance(client, RecordingMaskingClient)
    with tracing_context(enabled=True):  # as LANGSMITH_TRACING=true: no client named anywhere
        answer = await _ask(_fake_model(), f"Question sur {MARKER} ?")
    assert MARKER in answer  # the code still sees the text; only the trace loses it
    llm_runs = client.runs("llm")
    assert len(llm_runs) == 1  # the LangChain call landed on the installed client
    assert client.runs("chain")[0]["name"] == "root"
    assert MARKER not in client.payloads()
    message = llm_runs[0]["inputs"]["messages"][0][0]
    assert message["id"][-1] == "HumanMessage" and message["kwargs"]["type"] == "human"
    assert message["kwargs"]["content"].startswith("<masked: ")


async def test_full_content_sends_the_text(settings: Settings, default_client: None) -> None:
    client = RecordingPlainClient()
    run_trees._CLIENT = client
    install_trace_masking(_settings(settings, "full"))
    assert run_trees._CLIENT is client
    with tracing_context(enabled=True):
        await _ask(_fake_model(), f"Question sur {MARKER} ?")
    assert len(client.runs("llm")) == 1 and MARKER in client.payloads()


async def test_no_document_text_in_any_run_of_a_masked_quiz(
    settings: Settings, default_client: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracing, "MaskingClient", RecordingMaskingClient)
    install_trace_masking(settings)
    client = run_trees._CLIENT
    assert isinstance(client, RecordingMaskingClient)
    source = TextSource(
        text=markdown_course(SECTIONS) + f"\n\n## M\n\n{MARKER}.", format="markdown"
    )
    with tracing_context(enabled=True):
        result = await build_service(settings).generate(
            source,
            QuizOptions(count=2, seed=3),
            request_id="req_test",
            trace_id=uuid.uuid7(),
            api_key_id="abcd1234",
        )
    assert result.quiz.questions
    assert len(client.created) > 5  # the root, ingestion, indexing and the graph's runs
    payloads = client.payloads()
    assert "Zorglub" not in payloads
    for _, body in SECTIONS:  # no sentence of any section, quoted or not
        for sentence in body.split(". "):
            assert sentence[:40] not in payloads


@traceable(run_type="parser", name="parse")
def _parse(completion: str) -> str:
    raise OutputParserException(f"Failed to parse Question from completion {completion}")


@traceable(run_type="chain", name="root")
def _parse_or_fail(completion: str) -> str:
    try:
        return _parse(completion)
    except OutputParserException as error:
        raise ModelOutputError("unreadable answer") from error


def test_masked_runs_send_no_error_message(
    settings: Settings, default_client: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A parser error quotes the model's answer, so the document: only class names go out."""
    monkeypatch.setattr(tracing, "MaskingClient", RecordingMaskingClient)
    install_trace_masking(settings)
    client = run_trees._CLIENT
    assert isinstance(client, RecordingMaskingClient)
    with tracing_context(enabled=True), pytest.raises(ModelOutputError):
        _parse_or_fail(f'{{"question": "{MARKER}"}}')
    errors = [run["error"] for run in client.updated if run.get("error")]
    assert len(errors) == 2  # the parser run and the root run, sent by update_run
    assert MARKER not in client.payloads()
    assert "OutputParserException" in errors[0]
    assert "ModelOutputError" in errors[1]


def test_masked_error_on_run_creation(default_client: None) -> None:
    client = RecordingMaskingClient()
    client.create_run(
        name="parse",
        inputs={},
        run_type="parser",
        error=f"OutputParserException('{MARKER}')\n\nTraceback ...\nValueError: {MARKER}",
    )
    (created,) = client.created
    assert MARKER not in str(created)
    assert created["error"].startswith("<masked: OutputParserException, ValueError")


def test_full_content_sends_the_error_message(default_client: None) -> None:
    client = RecordingPlainClient()
    client.create_run(name="parse", inputs={}, run_type="parser", error=f"ValueError('{MARKER}')")
    assert MARKER in client.created[0]["error"]
