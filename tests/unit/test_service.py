import asyncio
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import langsmith
import pytest
from langchain_core.messages import BaseMessage
from langsmith.run_helpers import tracing_context

import quiztonic.service as service_module
from quiztonic.config import ReasoningSettings, Settings
from quiztonic.domain.errors import FocusEmpty
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import QuizResult
from quiztonic.generation.runtime import SlotResult
from quiztonic.ingestion.sources import PdfSource, TextSource, ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelSet, T
from quiztonic.observability.tracing import graph_config, trace_metadata
from quiztonic.service import QuizService
from tests.graph.conftest import SECTIONS, markdown_course
from tests.graph.test_graph import always_pass, always_valid, slot_number
from tests.support.fakes import FakeEmbeddings
from tests.support.service import CostedModel, build_service

MD = TextSource(text=markdown_course(SECTIONS), format="markdown")
GERMAN = TextSource(
    text="\n\n".join(
        f"## Abschnitt {i}\n\nDie Photosynthese ist der Vorgang, bei dem grüne Pflanzen Licht, "
        "Wasser und Kohlenstoffdioxid in Zucker und Sauerstoff umwandeln. Sie findet in den "
        "Chloroplasten statt, die das Blattgrün enthalten und das Sonnenlicht einfangen."
        for i in range(1, 6)
    ),
    format="markdown",
)
PDF_DIR = Path(__file__).parents[1] / "fixtures" / "pdf"


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


async def generate(
    service: QuizService, source: Any = MD, options: QuizOptions | None = None
) -> QuizResult:
    return await service.generate(
        source,
        options or QuizOptions(count=2),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
    )


async def test_service_returns_quiz_with_resolved_seed(settings: Settings) -> None:
    result = await generate(build_service(settings))
    assert result.report.delivered == 2 and result.report.request_id == "req_test"
    assert result.report.models["embeddings"] == settings.models.embeddings
    assert result.report.seed >= 0 and result.quiz.language == "fr"


async def test_service_keeps_given_seed_and_is_reproducible(settings: Settings) -> None:
    options = QuizOptions(count=2, seed=11)
    first = await generate(build_service(settings), options=options)
    second = await generate(build_service(settings), options=options)
    assert first.report.seed == 11
    assert [q.citations[0].passage_id for q in first.quiz.questions] == [
        q.citations[0].passage_id for q in second.quiz.questions
    ]


async def test_service_falls_back_to_collector_on_hard_timeout(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(service_module, "HARD_TIMEOUT_MARGIN_S", 0.2)
    settings = settings.model_copy(
        update={
            "generation": settings.generation.model_copy(
                update={"deadline_s": 0.3, "min_attempt_s": 0}
            )
        }
    )

    class SlowAfterFirst(CostedModel):
        async def ainvoke(  # type: ignore[override]
            self,
            messages: Sequence[BaseMessage],
            schema: type[T],
            *,
            timeout_s: float,
            tags: Sequence[str],
        ) -> T:
            if slot_number(tags) != 1:
                await asyncio.sleep(30)
            return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)

    verifier = CostedModel("test/verifier", always_pass, "verification")
    service = QuizService(
        settings=settings,
        models=ModelSet(
            generation=SlowAfterFirst("test/generator", always_valid, "generation"),
            verification=verifier,
            judge=verifier,
            blind=verifier,
        ),
        embeddings=FakeEmbeddings(),
    )
    result = await generate(service, options=QuizOptions(count=3))
    assert result.report.delivered == 1 and result.report.requested == 3
    assert result.report.partial_reason == "deadline_exceeded"


async def test_service_warns_on_unsupported_language(settings: Settings) -> None:
    result = await generate(build_service(settings), GERMAN)
    assert "language_unsupported" in result.report.warnings
    assert result.quiz.language == "en"


async def test_explicit_language_on_unsupported_document_has_no_warning(
    settings: Settings,
) -> None:
    result = await generate(build_service(settings), GERMAN, QuizOptions(count=2, language="fr"))
    assert "language_unsupported" not in result.report.warnings
    assert result.quiz.language == "fr"


async def test_service_warns_when_pdf_pages_are_skipped(settings: Settings) -> None:
    source = PdfSource(data=(PDF_DIR / "mixed.pdf").read_bytes(), filename="mixed.pdf")
    result = await generate(build_service(settings), source, QuizOptions(count=1))
    assert "pages_skipped" in result.report.warnings
    assert result.report.skipped_pages == [2]
    assert "text_layer_damaged" not in result.report.warnings
    assert result.report.damaged_pages == []


async def test_service_warns_when_the_text_layer_is_damaged(settings: Settings) -> None:
    data = (PDF_DIR / "no_tounicode.pdf").read_bytes()
    result = await generate(build_service(settings), PdfSource(data=data), QuizOptions(count=1))
    assert "text_layer_damaged" in result.report.warnings
    assert result.report.damaged_pages == [1, 2]
    assert "pages_skipped" not in result.report.warnings


async def test_domain_errors_propagate(settings: Settings) -> None:
    options = QuizOptions(count=2, focus={"sections": ["Absent"]})  # type: ignore[arg-type]
    with pytest.raises(FocusEmpty):
        await generate(build_service(settings), options=options)


class _RecordingClient(langsmith.Client):
    """LangSmith client that keeps runs in memory instead of sending them."""

    def __init__(self) -> None:
        super().__init__(api_key="test", auto_batch_tracing=False)
        self.created: list[dict[str, Any]] = []
        self.updated: list[dict[str, Any]] = []

    def create_run(self, **kwargs: Any) -> None:  # type: ignore[override]
        self.created.append(kwargs)

    def update_run(self, run_id: Any, **kwargs: Any) -> None:  # type: ignore[override]
        self.updated.append({"run_id": run_id, **kwargs})


async def test_root_run_carries_trace_id_and_real_cost_metadata(settings: Settings) -> None:
    client = _RecordingClient()
    trace_id = uuid.uuid7()
    marker = "Zorglub quantique unique 7f3a9c"
    source = TextSource(
        text=markdown_course(SECTIONS) + f"\n\n## M\n\n{marker}.", format="markdown"
    )
    with tracing_context(enabled=True, client=client):
        await build_service(settings).generate(
            source,
            QuizOptions(count=2, seed=3),
            request_id="req_test",
            trace_id=trace_id,
            api_key_id="abcd1234",
        )
    roots = [r for r in client.created if r.get("parent_run_id") is None]
    assert len(roots) == 1 and roots[0]["name"] == "quiz_generation"
    assert str(roots[0]["id"]) == str(trace_id)
    finished = next(u for u in client.updated if str(u["run_id"]) == str(trace_id))
    metadata = finished["extra"]["metadata"]
    assert metadata["request_id"] == "req_test" and metadata["api_key_id"] == "abcd1234"
    assert metadata["seed"] == 3 and metadata["document_fingerprint"]
    assert set(metadata["prompt_versions"]) == {
        "generation",
        "verification",
        "judge",
        "difficulty_rubric",
    }
    assert (
        metadata["cost"]["total_usd"] > 0 and metadata["cost_usd"] == metadata["cost"]["total_usd"]
    )
    assert metadata["delivered"] == 2 and metadata["requested"] == 2
    assert metadata["partial_reason"] is None
    assert marker not in str(roots[0].get("inputs"))  # inputs are summarized, not the document


def test_trace_metadata_carries_reasoning_settings(settings: Settings) -> None:
    document = ingest(MD, settings.limits)
    reasoning = ReasoningSettings(verification="low")
    metadata = trace_metadata(
        request_id="r",
        api_key_id="k",
        document=document,
        options=QuizOptions(seed=1),
        models=settings.models,
        reasoning=reasoning,
        seed=1,
    )
    assert metadata["reasoning"] == {
        "generation": None,
        "verification": "low",
        "judge": None,
        "blind": "low",
    }


def test_trace_metadata_has_no_document_text(settings: Settings) -> None:
    document = ingest(MD, settings.limits)
    metadata = trace_metadata(
        request_id="r",
        api_key_id="k",
        document=document,
        options=QuizOptions(seed=1),
        models=settings.models,
        reasoning=settings.reasoning,
        seed=1,
    )
    assert document.text[:50] not in str(metadata)
    assert metadata["models"]["generation"] == settings.models.generation
    tracker = CostTracker()
    config = graph_config(tracker=tracker, max_concurrency=4)
    assert config["run_name"] == "quiz_graph" and config["callbacks"] == [tracker]
    assert config["tags"] == ["quiztonic"] and config["max_concurrency"] == 4


async def test_ingestion_and_indexing_runs_summarize_their_outputs(settings: Settings) -> None:
    client = _RecordingClient()
    marker = "Zorglub quantique unique 7f3a9c"
    source = TextSource(
        text=markdown_course(SECTIONS) + f"\n\n## M\n\n{marker}.", format="markdown"
    )
    with tracing_context(enabled=True, client=client):
        result = await build_service(settings).generate(
            source,
            QuizOptions(count=2, seed=3),
            request_id="req_test",
            trace_id=uuid.uuid7(),
            api_key_id="abcd1234",
        )
    names = {str(r["id"]): r["name"] for r in client.created}
    outputs: dict[str, Any] = {
        names[str(u["run_id"])]: u.get("outputs")
        for u in client.updated
        if names.get(str(u["run_id"])) in {"ingestion", "indexing"}
    }
    assert set(outputs) == {"ingestion", "indexing"}
    assert marker not in str(outputs)  # the document text never reaches LangSmith
    document = ingest(source, settings.limits)
    assert outputs["ingestion"] == {
        "source_type": "markdown",
        "chars": document.stats.chars,
        "pages": 0,
        "skipped_pages": [],
        "damaged_pages": [],
        "sections": len(document.sections),
        "passages": len(document.passages),
        "language": "fr",
        "fingerprint": document.fingerprint,
    }
    assert outputs["indexing"] == {"passages": len(document.passages), "dimensions": 64}
    assert result.report.delivered == 2


def test_output_summaries_of_failed_runs_are_empty() -> None:
    # LangSmith calls process_outputs with None when the traced function raised.
    assert service_module._summarize_document(None) == {}
    assert service_module._summarize_index(None) == {}


async def test_generate_reports_slot_results_to_on_slots(settings: Settings) -> None:
    reported: list[Sequence[SlotResult]] = []
    options = QuizOptions(count=2, seed=5)
    plain = await generate(build_service(settings), options=options)
    result = await build_service(settings).generate(
        MD,
        options,
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
        on_slots=reported.append,
    )
    assert len(reported) == 1 and len(reported[0]) == 2
    assert result.quiz == plain.quiz and result.report.delivered == plain.report.delivered
