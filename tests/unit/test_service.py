import asyncio
import contextlib
import time
import uuid
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
import respx
import structlog
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import BaseModel, SecretStr

import quiztonic.service as service_module
from quiztonic.config import ReasoningSettings, Settings
from quiztonic.domain.errors import FocusEmpty, QuizTonicError, UpstreamUnavailable
from quiztonic.domain.options import Focus, QuizOptions
from quiztonic.domain.report import QuizResult
from quiztonic.generation.runtime import SlotResult
from quiztonic.generation.schemas import CandidateBatch
from quiztonic.ingestion.sources import FileSource, TextSource, ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelSet
from quiztonic.observability.tracing import config_hash, graph_config, trace_metadata
from quiztonic.retrieval.embeddings import EMBEDDINGS_URL, OpenRouterEmbeddings
from quiztonic.service import QuizService
from tests.graph.conftest import SECTIONS, markdown_course
from tests.graph.test_graph import always_pass, always_valid, slot_number
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel
from tests.support.service import CostedEmbeddings, CostedModel, build_service
from tests.support.tracing import capture_runs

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
        async def ainvoke[T: BaseModel](  # type: ignore[override]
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


async def test_batch_calls_left_running_are_cancelled_when_the_graph_ends(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A batch call no slot awaits any more (hard stop) must not run on, and bill, after the
    # response (C-38).
    monkeypatch.setattr(service_module, "HARD_TIMEOUT_MARGIN_S", 0.2)
    settings = settings.model_copy(
        update={
            "generation": settings.generation.model_copy(
                update={"deadline_s": 0.3, "min_attempt_s": 0, "batch_size": 2}
            )
        }
    )
    batches: list[asyncio.Task[Any]] = []

    class StalledBatch(CostedModel):
        async def ainvoke[T: BaseModel](  # type: ignore[override]
            self,
            messages: Sequence[BaseMessage],
            schema: type[T],
            *,
            timeout_s: float,
            tags: Sequence[str],
        ) -> T:
            if schema is CandidateBatch:
                task = asyncio.current_task()
                assert task is not None
                batches.append(task)
                await asyncio.sleep(30)
            return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)

    verifier = CostedModel("test/verifier", always_pass, "verification")
    service = QuizService(
        settings=settings,
        models=ModelSet(
            generation=StalledBatch("test/generator", always_valid, "generation"),
            verification=verifier,
            judge=verifier,
            blind=verifier,
        ),
        embeddings=FakeEmbeddings(),
    )
    with contextlib.suppress(QuizTonicError):
        await asyncio.wait_for(generate(service, options=QuizOptions(count=2)), timeout=5)
    assert batches
    await asyncio.sleep(0)  # let the cancellation land
    assert all(task.cancelled() for task in batches)


async def test_a_cancelled_quiz_is_logged_as_cancelled_not_as_a_500(settings: Settings) -> None:
    class Stalled(CostedEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            await asyncio.sleep(30)
            return await super().aembed_documents(texts)

    service = build_service(settings, embeddings=Stalled())
    with structlog.testing.capture_logs() as logs:
        task = asyncio.create_task(generate(service))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    [entry] = [line for line in logs if line["event"] == "quiz_generated"]
    assert entry["status"] is None and entry["cancelled"] is True


async def test_indexing_slower_than_the_deadline_is_an_upstream_error(settings: Settings) -> None:
    # N-8: the deadline covers the whole request, the embeddings calls of indexing included.
    settings = settings.model_copy(
        update={"generation": settings.generation.model_copy(update={"deadline_s": 0.2})}
    )

    class StalledEmbeddings(CostedEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            await asyncio.sleep(30)
            return await super().aembed_documents(texts)

    service = build_service(settings, embeddings=StalledEmbeddings())
    with pytest.raises(UpstreamUnavailable, match="deadline"):
        await asyncio.wait_for(generate(service), timeout=5)


@respx.mock
async def test_embeddings_retries_during_indexing_stop_at_the_deadline(
    settings: Settings,
) -> None:
    # Tracker item "embeddings-deadline": the real adapter retries a 503 after 0.5 s, then 1 s;
    # the deadline (0.3 s) cuts the first wait, and the answer is a 503 within the deadline.
    settings = settings.model_copy(
        update={
            "generation": settings.generation.model_copy(
                update={"deadline_s": 0.3, "min_attempt_s": 0}
            )
        }
    )
    route = respx.post(EMBEDDINGS_URL).mock(return_value=httpx.Response(503, text="down"))
    async with httpx.AsyncClient() as client:
        embeddings = OpenRouterEmbeddings(
            model="m/embed",
            api_key=SecretStr("sk-or-test"),
            client=client,
            cost_tracker=None,
            provider={},
        )
        service = build_service(settings, embeddings=embeddings)  # type: ignore[arg-type]
        started = time.monotonic()
        with pytest.raises(UpstreamUnavailable, match="deadline"):
            await generate(service)
    assert time.monotonic() - started < 1.0  # not 0.5 + 1 s of retries, nor more
    assert route.call_count == 1


async def test_indexing_that_leaves_no_time_to_generate_is_an_upstream_error(
    settings: Settings,
) -> None:
    # Indexing ends with less than min_attempt_s left: no attempt could start, and a 422
    # "no question" would blame the document for the provider's slowness.
    settings = settings.model_copy(
        update={
            "generation": settings.generation.model_copy(
                update={"deadline_s": 0.6, "min_attempt_s": 0.4}
            )
        }
    )

    class SlowEmbeddings(CostedEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            await asyncio.sleep(0.3)
            return await super().aembed_documents(texts)

    service = build_service(settings, embeddings=SlowEmbeddings())
    with pytest.raises(UpstreamUnavailable, match="deadline"):
        await asyncio.wait_for(generate(service), timeout=5)


async def test_a_timeout_escaping_the_graph_is_not_taken_for_the_deadline(
    settings: Settings,
) -> None:
    service = build_service(settings)

    async def broken_graph(*args: Any, **kwargs: Any) -> Any:
        raise TimeoutError("raised by a node, not by the hard stop")

    service._graph = SimpleNamespace(ainvoke=broken_graph)  # type: ignore[assignment]
    with pytest.raises(TimeoutError, match="raised by a node"):
        await generate(service)


async def test_an_incomplete_cost_is_flagged_in_the_report(settings: Settings) -> None:
    class UnpricedEmbeddings(CostedEmbeddings):
        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            if self._tracker is not None:
                self._tracker.record("embeddings", None, len(texts), 0)
            return await FakeEmbeddings.aembed_documents(self, texts)

    complete = (await generate(build_service(settings))).report
    assert complete.cost.complete and "cost_incomplete" not in complete.warnings
    report = (await generate(build_service(settings, embeddings=UnpricedEmbeddings()))).report
    assert report.cost.complete is False and "cost_incomplete" in report.warnings


class _MeteredChat(BaseChatModel):
    """A LangChain chat model billed 0.01 $ a call: the request's CostTracker sees it start."""

    delay_s: float = 0.0

    @property
    def _llm_type(self) -> str:
        return "metered-chat"

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> ChatResult:
        raise NotImplementedError

    async def _agenerate(
        self, messages: list[BaseMessage], *args: Any, **kwargs: Any
    ) -> ChatResult:
        await asyncio.sleep(self.delay_s)
        message = AIMessage(content="ok", response_metadata={"cost": 0.01})
        return ChatResult(generations=[ChatGeneration(message=message)])


class CutShortGenerator(ScriptedStructuredModel):
    """Calls a LangChain chat model under its timeout, as the OpenRouter adapter does; the first
    call of slot 1 hangs and is cut short, so it is billed but never reports a cost."""

    def __init__(self) -> None:
        super().__init__("test/generator", always_valid)
        self._hung = False

    async def ainvoke[T: BaseModel](  # type: ignore[override]
        self, messages: Sequence[BaseMessage], schema: type[T], *, timeout_s: float, tags: Any
    ) -> T:
        hang = slot_number(tags) == 1 and not self._hung
        self._hung = self._hung or hang
        async with asyncio.timeout(timeout_s):
            await _MeteredChat(delay_s=10.0 if hang else 0.0).ainvoke(
                "question", config={"tags": list(tags)}
            )
        return await super().ainvoke(messages, schema, timeout_s=timeout_s, tags=tags)


async def test_a_call_cut_short_in_the_graph_flags_the_quiz_cost(settings: Settings) -> None:
    # Review line 109: the cut call reaches the report, through the graph's own callbacks.
    settings = settings.model_copy(
        update={"generation": settings.generation.model_copy(update={"llm_timeout_s": 0.05})}
    )
    verifier = ScriptedStructuredModel("test/verifier", always_pass)
    service = QuizService(
        settings=settings,
        models=ModelSet(
            generation=CutShortGenerator(),
            verification=verifier,
            judge=verifier,
            blind=verifier,
        ),
        embeddings=FakeEmbeddings(),
    )
    report = (await generate(service)).report
    assert report.delivered == 2 and report.rejections == {"timeout": 1}
    assert report.cost.by_task["generation"].calls == 3  # the cut call is counted
    assert report.cost.by_task["generation"].cost_usd == pytest.approx(0.02)
    assert report.cost.complete is False and "cost_incomplete" in report.warnings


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
    source = FileSource(data=(PDF_DIR / "mixed.pdf").read_bytes(), filename="mixed.pdf")
    result = await generate(build_service(settings), source, QuizOptions(count=1))
    assert "pages_skipped" in result.report.warnings
    assert result.report.skipped_pages == [2]
    assert "text_layer_damaged" not in result.report.warnings
    assert result.report.damaged_pages == []


async def test_service_warns_when_the_text_layer_is_damaged(settings: Settings) -> None:
    data = (PDF_DIR / "no_tounicode.pdf").read_bytes()
    result = await generate(build_service(settings), FileSource(data=data), QuizOptions(count=1))
    assert "text_layer_damaged" in result.report.warnings
    assert result.report.damaged_pages == [1, 2]
    assert "pages_skipped" not in result.report.warnings


async def test_domain_errors_propagate(settings: Settings) -> None:
    options = QuizOptions(count=2, focus={"sections": ["Absent"]})  # type: ignore[arg-type]
    with pytest.raises(FocusEmpty):
        await generate(build_service(settings), options=options)


async def test_root_run_carries_trace_id_and_real_cost_metadata(settings: Settings) -> None:
    trace_id = uuid.uuid7()
    marker = "Zorglub quantique unique 7f3a9c"
    source = TextSource(
        text=markdown_course(SECTIONS) + f"\n\n## M\n\n{marker}.", format="markdown"
    )
    with capture_runs() as client:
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
    # The quality bench's configuration fingerprint, and numbers to filter and chart on.
    assert metadata["config_hash"] == config_hash(settings)
    assert metadata["delivery_rate"] == 1.0
    assert isinstance(metadata["latency_s"], float) and metadata["latency_s"] >= 0
    assert isinstance(metadata["first_pass_rejections"], int)
    # The embeddings send no run: their cost is the root run's own; model calls carry theirs.
    embeddings = metadata["cost"]["by_task"]["embeddings"]["cost_usd"]
    assert embeddings > 0
    assert metadata["usage_metadata"] == {"total_cost": pytest.approx(embeddings)}
    # Every run of the graph carries the fingerprint too, model calls included.
    graph_runs = [r for r in client.created if r.get("parent_run_id") is not None]
    in_graph = [r for r in graph_runs if r["name"] not in {"ingestion", "indexing"}]
    assert in_graph and all(
        r["extra"]["metadata"].get("config_hash") == config_hash(settings) for r in in_graph
    )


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
        config="abcd1234",
    )
    assert metadata["reasoning"] == {
        "generation": None,
        "verification": "low",
        "judge": None,
        "blind": "low",
        "ocr": None,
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
        config="abcd1234",
    )
    assert document.text[:50] not in str(metadata)
    assert metadata["models"]["generation"] == settings.models.generation
    tracker = CostTracker()
    config = graph_config(tracker=tracker, max_concurrency=4, config="abcd1234")
    assert config["run_name"] == "quiz_graph" and config["callbacks"] == [tracker]
    assert config["tags"] == ["quiztonic"] and config["max_concurrency"] == 4
    assert config["metadata"] == {"config_hash": "abcd1234"}


async def test_ingestion_and_indexing_runs_summarize_their_outputs(settings: Settings) -> None:
    marker = "Zorglub quantique unique 7f3a9c"
    source = TextSource(
        text=markdown_course(SECTIONS) + f"\n\n## M\n\n{marker}.", format="markdown"
    )
    with capture_runs() as client:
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
        "ocr_pages": [],
        "ocr_failed_pages": [],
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


def test_trace_inputs_of_a_web_page_name_its_host_never_its_path_or_query() -> None:
    from quiztonic.domain.sources import UrlSource

    url = "https://cours.example.org/prive/chapitre-3?jeton=abc123"
    summary = service_module._summarize_inputs({"source": UrlSource(url=url), "options": None})
    assert summary["source"] == {"type": "url", "host": "cours.example.org"}
    assert "abc123" not in str(summary)


async def test_hard_questions_become_medium_on_a_one_passage_document(settings: Settings) -> None:
    # C-48: a hard question combines two distinct passages; a document with one cannot
    # give it, so its hard slots are asked as medium and the report says so.
    body = f"{SECTIONS[0][1]} {SECTIONS[1][1]}"  # above the 500-character minimum, one passage
    short = TextSource(text=markdown_course([("Cours", body)]), format="markdown")
    options = QuizOptions(count=2, difficulty={"medium": 0.5, "hard": 0.5})
    result = await generate(build_service(settings), short, options)
    assert result.report.delivered == 2
    assert [q.difficulty for q in result.quiz.questions] == ["medium", "medium"]
    assert "hard_as_medium" in result.report.warnings


async def test_a_focus_on_one_passage_turns_hard_into_medium_too(settings: Settings) -> None:
    options = QuizOptions(count=1, difficulty={"hard": 1.0}, focus=Focus(sections=["Les volcans"]))
    result = await generate(build_service(settings), options=options)
    assert [q.difficulty for q in result.quiz.questions] == ["medium"]
    assert "hard_as_medium" in result.report.warnings


async def test_hard_questions_stay_hard_when_two_distinct_passages_exist(
    settings: Settings,
) -> None:
    result = await generate(
        build_service(settings), options=QuizOptions(count=2, difficulty={"hard": 1.0})
    )
    assert [q.difficulty for q in result.quiz.questions] == ["hard", "hard"]
    assert all(len({c.passage_id for c in q.citations}) == 2 for q in result.quiz.questions)
    assert "hard_as_medium" not in result.report.warnings
