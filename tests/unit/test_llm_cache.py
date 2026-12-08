"""Response cache of the measurement commands (C-30), through the real OpenRouter adapter.

OpenRouter HTTP is mocked with respx: the calls go through ``ChatOpenRouter`` and LangChain's
cache hook exactly as in a real run, and no request leaves the machine.
"""

import json
import uuid
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import ExitStack, asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, SecretStr

from quiztonic.config import Settings
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.domain.options import QuizOptions
from quiztonic.ingestion.sources import TextSource
from quiztonic.llm.cache import CacheStats, EmbeddingsEntry, ResponseCache
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.hedge import HedgedModel
from quiztonic.llm.openrouter import OpenRouterStructuredModel, build_model_set
from quiztonic.llm.port import ModelSet
from quiztonic.retrieval.embeddings import CachedEmbeddings
from quiztonic.service import QuizService
from tests.graph.conftest import SECTIONS, FakeClock, markdown_course
from tests.graph.test_graph import blind_solution, valid, verdict
from tests.support.fakes import FakeEmbeddings, prompt_passages

COMPLETIONS = r"https://openrouter\.ai/api/v1/chat/completions"


class Answer(BaseModel):
    value: int


class OtherAnswer(BaseModel):
    value: int


def completion(content: str, *, cost: float, tokens: tuple[int, int] = (100, 40)) -> httpx.Response:
    """An OpenRouter chat completion as the SDK expects it, with its usage and cost."""
    return httpx.Response(
        200,
        json={
            "id": "gen-1",
            "object": "chat.completion",
            "created": 1,
            "model": "vendor/model",
            "system_fingerprint": None,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": tokens[0],
                "completion_tokens": tokens[1],
                "total_tokens": sum(tokens),
                "cost": cost,
            },
        },
    )


type OpenCache = Callable[..., ResponseCache]


@pytest.fixture
def open_cache() -> Iterator[OpenCache]:
    """Builds caches that are closed when the test ends (no unclosed sqlite connection)."""
    with ExitStack() as stack:
        yield lambda *args, **kwargs: stack.enter_context(ResponseCache(*args, **kwargs))


def model(cache: ResponseCache | None, **overrides: Any) -> OpenRouterStructuredModel:
    params: dict[str, Any] = {
        "model_id": "vendor/model",
        "api_key": SecretStr("sk-or-test"),
        "temperature": 0.7,
        "provider": {"data_collection": "deny"},
        "max_retries": 0,
        "cache": cache,
    }
    return OpenRouterStructuredModel(**{**params, **overrides})


class Sleeps:
    """Records the replayed waits instead of sleeping."""

    def __init__(self) -> None:
        self.waits: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.waits.append(seconds)


MESSAGES = [HumanMessage("What is the answer?")]


async def ask(
    target: OpenRouterStructuredModel,
    schema: type[BaseModel] = Answer,
    tracker: CostTracker | None = None,
) -> Any:
    return await target.ainvoke(
        MESSAGES,
        schema,
        timeout_s=5,
        tags=["task:generation"],
        callbacks=[tracker] if tracker else [],
    )


async def test_a_hit_replays_the_answer_its_cost_tokens_and_duration(
    tmp_path: Path, open_cache: OpenCache
) -> None:
    path = tmp_path / "llm.sqlite"
    clock = FakeClock()

    def respond(request: httpx.Request) -> httpx.Response:
        clock.advance(2.5)  # the recorded call takes 2.5 s
        return completion('{"value": 42}', cost=0.002)

    with respx.mock() as mock:
        route = mock.post(url__regex=COMPLETIONS).mock(side_effect=respond)
        first = ResponseCache(path, clock=clock, sleep=Sleeps())
        fresh = CostTracker()
        assert (await ask(model(first), tracker=fresh)).value == 42
        assert first.stats == CacheStats(calls=1)
        first.close()

        sleeps = Sleeps()
        second = open_cache(path, sleep=sleeps)  # a new process, same file
        replayed = CostTracker()
        assert (await ask(model(second), tracker=replayed)).value == 42

    assert route.call_count == 1
    # The product cost and tokens are those of the recorded call: KPIs stay valid.
    assert replayed.breakdown() == fresh.breakdown()
    assert replayed.breakdown().by_task["generation"].cost_usd == pytest.approx(0.002)
    assert replayed.breakdown().by_task["generation"].input_tokens == 100
    assert sleeps.waits == [pytest.approx(2.5)]  # the latency is replayed, not faked
    assert second.stats == CacheStats(calls=1, hits=1, replayed_usd=0.002)
    assert second.stats.hit_rate == 1.0


async def test_runs_and_repeated_requests_each_get_their_own_sample(
    tmp_path: Path, open_cache: OpenCache
) -> None:
    path = tmp_path / "llm.sqlite"
    answers = iter(range(1, 10))

    def respond(request: httpx.Request) -> httpx.Response:
        return completion(json.dumps({"value": next(answers)}), cost=0.001)

    with respx.mock() as mock:
        route = mock.post(url__regex=COMPLETIONS).mock(side_effect=respond)
        recording = open_cache(path, sleep=Sleeps())
        # The same request twice in one run: two samples, as without the cache.
        assert [(await ask(model(recording))).value for _ in range(2)] == [1, 2]
        assert route.call_count == 2

        replay = open_cache(path, sleep=Sleeps())
        replay.start_run(1)
        assert [(await ask(model(replay))).value for _ in range(2)] == [1, 2]
        assert route.call_count == 2  # both replayed, in order

        replay.start_run(2)  # --repeat: run 2 is a new sample
        assert (await ask(model(replay))).value == 3
        assert route.call_count == 3


@pytest.mark.parametrize(
    ("change", "schema"),
    [
        ({"temperature": 0.0}, Answer),
        ({"reasoning_effort": "low"}, Answer),
        ({"provider": {"data_collection": "allow"}}, Answer),
        ({"model_id": "vendor/other"}, Answer),
        ({}, OtherAnswer),
    ],
)
async def test_the_key_covers_every_request_parameter_and_the_schema(
    tmp_path: Path, change: dict[str, Any], schema: type[BaseModel], open_cache: OpenCache
) -> None:
    cache = open_cache(tmp_path / "llm.sqlite", sleep=Sleeps())
    with respx.mock() as mock:
        route = mock.post(url__regex=COMPLETIONS).mock(
            return_value=completion('{"value": 1}', cost=0.001)
        )
        await ask(model(cache))
        cache.start_run(1)
        await ask(model(cache, **change), schema)
    assert route.call_count == 2
    assert cache.stats.hits == 0


async def test_a_failed_call_is_never_stored(tmp_path: Path, open_cache: OpenCache) -> None:
    path = tmp_path / "llm.sqlite"
    with respx.mock() as mock:
        route = mock.post(url__regex=COMPLETIONS).mock(
            side_effect=[httpx.Response(400), completion('{"value": 7}', cost=0.001)]
        )
        cache = open_cache(path, sleep=Sleeps())
        with pytest.raises(UpstreamUnavailable):
            await ask(model(cache))
        assert (await ask(model(cache))).value == 7
    assert route.call_count == 2
    assert cache.stats.hits == 0


async def test_cached_embeddings_replay_vectors_cost_and_duration(
    tmp_path: Path, open_cache: OpenCache
) -> None:
    path = tmp_path / "llm.sqlite"

    class Inner(FakeEmbeddings):
        def __init__(self, tracker: CostTracker | None = None, calls: list[int] | None = None):
            self._tracker = tracker
            self.calls = [] if calls is None else calls

        def with_tracker(self, tracker: CostTracker | None) -> Inner:
            return Inner(tracker, self.calls)

        async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
            self.calls.append(len(texts))
            if self._tracker is not None:  # two requests, as two batches would
                self._tracker.record("embeddings", 0.0001, 7, 0)
                self._tracker.record("embeddings", 0.0002, 5, 0)
            return [[0.1 + i, 1 / 3] for i in range(len(texts))]

    inner = Inner()
    provider = {"data_collection": "deny"}
    texts = ["un passage", "un autre passage"]
    clock = FakeClock()
    first = ResponseCache(path, clock=clock, sleep=Sleeps())
    fresh = CostTracker()
    embedded = CachedEmbeddings(inner, first, model="vendor/embed", provider=provider)
    vectors = await embedded.with_tracker(fresh).aembed_documents(texts)
    first.close()

    sleeps = Sleeps()
    second = open_cache(path, sleep=sleeps)
    replayed = CostTracker()
    again = CachedEmbeddings(inner, second, model="vendor/embed", provider=provider)
    assert await again.with_tracker(replayed).aembed_documents(texts) == vectors  # exact floats
    assert inner.calls == [2]
    assert replayed.breakdown() == fresh.breakdown()  # same cost, tokens and request count
    assert second.stats.embedding_hits == 1
    assert second.stats.replayed_usd == pytest.approx(0.0003)
    assert sleeps.waits == [0.0] or sleeps.waits == []  # the fake clock did not move
    other = CachedEmbeddings(inner, second, model="vendor/other", provider=provider)
    await other.aembed_documents(texts)
    assert inner.calls == [2, 2]  # another model is another key


def test_embeddings_entries_round_trip_exactly(tmp_path: Path, open_cache: OpenCache) -> None:
    import asyncio

    cache = open_cache(tmp_path / "llm.sqlite", replay_latency=False)
    entry = EmbeddingsEntry([[0.1, 0.2 / 3], [1e-300, -5.0]], [(0.01, 3), (None, 2)], 1.5)
    cache.store_embeddings("emb:k", entry)
    assert asyncio.run(cache.lookup_embeddings("emb:k")) == entry
    assert cache.stats.replayed_unknown == 1  # a request without a known cost


# --- the API never caches ------------------------------------------------------------------


def test_the_product_models_have_no_cache(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, open_cache: OpenCache
) -> None:
    import quiztonic.llm.openrouter as openrouter_module

    built: list[dict[str, Any]] = []

    class Recorder:
        def __init__(self, **kwargs: Any) -> None:
            built.append(kwargs)

        def with_structured_output(self, *args: Any, **kwargs: Any) -> object:
            return object()

    monkeypatch.setattr(openrouter_module, "CostedChatOpenRouter", Recorder)
    models = build_model_set(settings)
    # The verification model is hedged by default (C-54): its adapter is inside.
    assert isinstance(models.verification, HedgedModel)
    for task_model in (models.generation, models.verification.inner, models.judge, models.blind):
        assert isinstance(task_model, OpenRouterStructuredModel)
        task_model._runnable_for(Answer)
    assert len(built) == 4 and all("cache" not in kwargs for kwargs in built)

    cache = open_cache(tmp_path / "llm.sqlite")
    measured = build_model_set(settings, cache=cache).generation
    assert isinstance(measured, OpenRouterStructuredModel)
    measured._runnable_for(Answer)
    assert built[-1]["cache"] is cache


async def test_the_api_lifespan_opens_its_wiring_without_cache(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quiztonic.api.app as app_module

    calls: list[dict[str, Any]] = []

    @asynccontextmanager
    async def fake_wiring(_: Settings, **kwargs: Any) -> AsyncIterator[Any]:
        calls.append(kwargs)
        yield type("W", (), {"catalog": None, "service": None})()

    monkeypatch.setattr(app_module, "open_wiring", fake_wiring)
    app = app_module.create_app(settings)
    async with app.router.lifespan_context(app):
        pass
    assert calls == [{}]


# --- the payoff: a changed verifier re-runs for the verification only ----------------------

MODEL_COSTS = {"test/generator": 0.003, "test/verifier-a": 0.001, "test/verifier-b": 0.001}


def scripted_openrouter(calls: dict[str, int]) -> Callable[[httpx.Request], httpx.Response]:
    """Answer each OpenRouter request with the graph tests' scripts, by model id."""

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        model_id = body["model"]
        calls[model_id] = calls.get(model_id, 0) + 1
        roles = {"system": SystemMessage, "user": HumanMessage}
        messages: list[BaseMessage] = [roles[m["role"]](m["content"]) for m in body["messages"]]
        answer: BaseModel
        if model_id == "test/generator":
            passage_id = prompt_passages(messages)[0][0]
            answer = valid(messages, [], variant=int(passage_id.rsplit("-", 1)[1]))
        elif model_id.startswith("test/verifier"):
            answer = verdict(messages)
        else:
            answer = blind_solution()
        return completion(answer.model_dump_json(), cost=MODEL_COSTS.get(model_id, 0.0005))

    return respond


def quiz_service(settings: Settings, cache: ResponseCache, verifier_id: str) -> QuizService:
    def build(model_id: str, temperature: float) -> OpenRouterStructuredModel:
        return model(cache, model_id=model_id, temperature=temperature)

    verifier = build(verifier_id, 0.0)
    return QuizService(
        settings=settings,
        models=ModelSet(
            generation=build("test/generator", 0.7),
            verification=verifier,
            judge=verifier,
            blind=build("test/blind", 0.0),
        ),
        embeddings=FakeEmbeddings(),
    )


async def test_rerun_after_a_verifier_change_pays_only_the_verification(
    settings: Settings, tmp_path: Path
) -> None:
    path = tmp_path / "llm.sqlite"
    source = TextSource(text=markdown_course(SECTIONS), format="markdown")
    options = QuizOptions(count=3, seed=7)

    async def generate(verifier_id: str) -> tuple[Any, CacheStats, dict[str, int]]:
        cache = ResponseCache(path, sleep=Sleeps())
        calls: dict[str, int] = {}
        with respx.mock() as mock:
            mock.post(url__regex=COMPLETIONS).mock(side_effect=scripted_openrouter(calls))
            result = await quiz_service(settings, cache, verifier_id).generate(
                source,
                options,
                request_id="req_cache",
                trace_id=uuid.uuid7(),
                api_key_id="eval",
            )
        cache.close()
        return result, cache.stats, calls

    before, _, first_calls = await generate("test/verifier-a")
    after, stats, second_calls = await generate("test/verifier-b")

    assert before.report.delivered == after.report.delivered == 3
    assert first_calls["test/generator"] == 3
    assert "test/generator" not in second_calls  # every generation replayed
    assert second_calls["test/verifier-b"] == 3  # the changed verifier is called
    # The quiz and the product cost per task are those of an uncached run.
    assert [q.stem for q in after.quiz.questions] == [q.stem for q in before.quiz.questions]
    cost_before, cost_after = before.report.cost.by_task, after.report.cost.by_task
    assert cost_after["generation"] == cost_before["generation"]
    assert cost_after["verification"].cost_usd == pytest.approx(0.003)
    # Only the verification was paid.
    assert stats.hits == 3 and stats.calls == 6
    assert stats.replayed_usd == pytest.approx(cost_before["generation"].cost_usd)
    spent = after.report.cost.total_usd - stats.replayed_usd
    assert spent == pytest.approx(cost_after["verification"].cost_usd)


# --- reports: product cost, money spent, hit rate ------------------------------------------


def _document(doc_id: str, cache: CacheStats | None) -> Any:
    from evals.report import DocumentReport

    return DocumentReport(
        id=doc_id,
        language="fr",
        format="text",
        requested=2,
        delivered=2,
        cost_by_task={"generation": 0.006, "verification": 0.002},
        latency_s=10.0,
        cache=cache,
    )


def test_suite_report_shows_product_cost_real_spend_and_hit_rate() -> None:
    from datetime import date

    from evals.report import build_report, to_markdown

    documents = [
        _document("a", CacheStats(calls=4, hits=2, replayed_usd=0.006)),
        _document("b", CacheStats(calls=2, hits=1, embedding_calls=1, embedding_hits=1)),
    ]
    report = build_report(
        suite="mini",
        day=date(2026, 12, 4),
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=documents,
        judge_skipped=True,
    )
    assert report.cache == CacheStats(
        calls=6, hits=3, embedding_calls=1, embedding_hits=1, replayed_usd=0.006
    )
    assert report.total_cost_usd == pytest.approx(0.016)  # the product cost, as if uncached
    assert report.spent_usd == pytest.approx(0.010)
    markdown = to_markdown(report)
    assert "Cost generation / judge / total (as without cache) | 0.0160 $" in markdown
    assert "Actual spend of this run | 0.0100 $" in markdown
    assert "Model calls replayed from the cache | 3 / 6 (50.0%)" in markdown
    assert "replayed calls at their recorded duration" in markdown
    # Reports written before the cache existed still load, without cache figures.
    legacy = report.model_dump(mode="json")
    legacy.pop("cache")
    for document in legacy["documents"]:
        document.pop("cache")
    old = type(report).model_validate(legacy)
    assert old.cache is None and old.spent_usd == old.total_cost_usd


def test_bench_run_spends_only_what_the_cache_did_not_replay(settings: Settings) -> None:
    from datetime import date

    from evals.bench.run import BenchRun, Pins, _cache_line, document_spend
    from evals.report import build_report

    replayed = _document("a", CacheStats(calls=3, hits=3, replayed_usd=0.008))
    assert document_spend(replayed) == pytest.approx(0.0)
    assert document_spend(_document("b", None)) == pytest.approx(0.008)

    report = build_report(
        suite="bench-v1:dev",
        day=date(2026, 12, 4),
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[replayed],
    )
    pins = Pins(
        bench="bench-v1", version="1.2.0", manifest_sha256="m", sums_sha256=None,
        core_sha256="c", commit="x", dirty=False, tier="dev", documents=["a"],
        config_hash="abcd1234", models={}, reasoning={}, prompt_versions={}, seed=1,
        judge=False, started_at="2026-12-04T00:00:00+00:00",
    )  # fmt: skip
    run = BenchRun(
        pins=pins, budget_usd=1.0, spent_usd=0.0, stopped_for_budget=False, report=report
    )
    line = _cache_line(run)
    assert "3/3 model calls replayed (100%)" in line
    assert "not a new sample" in line


async def test_evaluator_records_cache_usage_per_document(
    settings: Settings, tmp_path: Path, open_cache: OpenCache
) -> None:
    from evals.runner import _Evaluator, load_manifest
    from tests.support.service import CostedEmbeddings, build_service

    datasets = tmp_path / "datasets"
    (datasets / "mini").mkdir(parents=True)
    (datasets / "mini" / "doc.md").write_text(markdown_course(SECTIONS), encoding="utf-8")
    (datasets / "mini" / "manifest.yaml").write_text(
        "- id: doc\n  path: doc.md\n  format: markdown\n  language: fr\n  license: CC0-1.0\n"
        "  source_url: null\n  options: {count: 2, seed: 3}\n",
        encoding="utf-8",
    )
    evaluate = _Evaluator(
        service=build_service(settings),
        judge=None,
        settings=settings,
        embeddings=CostedEmbeddings(),
        suite_dir=datasets / "mini",
        cache=open_cache(tmp_path / "llm.sqlite"),
    )
    (entry,) = load_manifest("mini", datasets)
    document = await evaluate(entry)
    # The scripted models bypass LangChain, so nothing is replayed, but it is measured.
    assert document.cache == CacheStats()


async def test_an_ocr_answer_is_replayed_only_for_the_same_image_and_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, open_cache: OpenCache
) -> None:
    # The key holds the whole multimodal message: the page image (as its base64 data URL), the
    # prompt text (so its version), the model and the temperature of the call.
    import numpy as np

    from quiztonic.ingestion.render import encode_png
    from quiztonic.llm import ocr

    page = '{"has_text": true, "rotation": 0, "text": "Texte"}'
    one = encode_png(np.zeros((8, 6), dtype=np.uint8))
    other = encode_png(np.full((8, 6), 255, dtype=np.uint8))
    cache = open_cache(tmp_path / "llm.sqlite", sleep=Sleeps())
    vision = model(cache, model_id="vendor/vision", temperature=0.0)

    async def read(image: bytes, temperature: float | None = None) -> None:
        await vision.ainvoke(
            ocr.ocr_messages(image),
            ocr.PageTranscription,
            timeout_s=5,
            tags=["task:ocr", "page:1"],
            temperature=temperature,
        )

    with respx.mock() as mock:
        route = mock.post(url__regex=COMPLETIONS).mock(return_value=completion(page, cost=0.001))
        await read(one)
        cache.start_run(1)
        await read(one)  # same page, same prompt: replayed
        assert (route.call_count, cache.stats.hits) == (1, 1)
        cache.start_run(2)
        await read(other)  # another page
        cache.start_run(3)
        await read(one, temperature=0.3)  # the retry of a rejected page
        cache.start_run(4)
        system, user = ocr.render("ocr")
        changed = system.model_copy(update={"content": f"{system.content} One more rule."})
        monkeypatch.setattr(ocr, "render", lambda name: (changed, user))
        await read(one)  # a new version of the prompt
    assert route.call_count == 4 and cache.stats.hits == 1


async def test_a_full_run_replays_the_documents_a_screening_run_recorded(
    settings: Settings, tmp_path: Path
) -> None:
    # Stage 1 runs a subset of dev, stage 2 the whole split with the same configuration
    # (evals.bench.subsets): the key holds the run number, the request and its occurrence, never
    # the tier or the other documents, so stage 2 replays every call of the subset's documents
    # and pays only for the others, whatever their order.
    path = tmp_path / "llm.sqlite"
    screened = TextSource(text=markdown_course(SECTIONS), format="markdown")
    other = TextSource(
        text=markdown_course(
            [(f"{title} : suite", f"{body} Autre texte.") for title, body in SECTIONS]
        ),
        format="markdown",
    )
    options = QuizOptions(count=3, seed=7)

    async def run(documents: list[TextSource]) -> tuple[list[Any], list[int], CacheStats]:
        cache = ResponseCache(path, sleep=Sleeps())
        cache.start_run(1)
        calls: dict[str, int] = {}
        paid: list[int] = []
        results = []
        with respx.mock() as mock:
            mock.post(url__regex=COMPLETIONS).mock(side_effect=scripted_openrouter(calls))
            service = quiz_service(settings, cache, "test/verifier-a")
            for source in documents:
                before = sum(calls.values())
                results.append(
                    await service.generate(
                        source,
                        options,
                        request_id="req_cache",
                        trace_id=uuid.uuid7(),
                        api_key_id="eval",
                    )
                )
                paid.append(sum(calls.values()) - before)
        cache.close()
        return results, paid, cache.stats

    (screen,), (screen_paid,), _ = await run([screened])
    assert screen_paid > 0
    (full_other, full_screened), (other_paid, replayed_paid), stats = await run([other, screened])

    assert replayed_paid == 0  # every call of the screened document was replayed
    assert other_paid > 0  # the new document is paid
    assert stats.hits == screen_paid
    assert [q.stem for q in full_screened.quiz.questions] == [q.stem for q in screen.quiz.questions]
    assert full_screened.report.cost.total_usd == pytest.approx(screen.report.cost.total_usd)
    assert full_other.report.delivered == 3
