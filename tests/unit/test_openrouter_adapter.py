import asyncio
from collections.abc import Sequence
from typing import Any, ClassVar

import httpx
import pytest
import structlog
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from openrouter.errors import NoResponseError, OpenRouterDefaultError, ResponseValidationError
from pydantic import BaseModel, SecretStr

from quiztonic.config import Settings
from quiztonic.domain.errors import CreditLimitReached, UpstreamUnavailable
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.llm.hedge import HedgedModel
from quiztonic.llm.ocr import PageTranscription
from quiztonic.llm.openrouter import (
    OpenRouterStructuredModel,
    build_model_set,
    classify_upstream_error,
    provider_preferences,
)
from quiztonic.llm.port import ModelOutputError
from quiztonic.smoke import smoke_model
from tests.support.fakes import ScriptedStructuredModel


def make_or_error(status: int, message: str = "boom") -> OpenRouterDefaultError:
    return OpenRouterDefaultError("", httpx.Response(status, text=message))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, UpstreamUnavailable),
        (401, UpstreamUnavailable),
        (402, CreditLimitReached),
        (403, UpstreamUnavailable),
        (404, UpstreamUnavailable),
        (408, UpstreamUnavailable),
        (422, UpstreamUnavailable),
        (429, UpstreamUnavailable),
        (500, UpstreamUnavailable),
        (503, UpstreamUnavailable),
    ],
)
def test_classify_upstream_error(status: int, expected: type[Exception]) -> None:
    error = classify_upstream_error(make_or_error(status), "vendor/model")
    assert isinstance(error, expected)
    assert str(status) in str(error)
    assert "vendor/model" in str(error)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ('{"error": {"code": 403, "message": "Key limit exceeded"}}', CreditLimitReached),
        ("Key limit exceeded (total limit)", CreditLimitReached),
        ("Insufficient credits for this request", CreditLimitReached),
        ("Your input was flagged by the moderation of the provider", UpstreamUnavailable),
        ("", UpstreamUnavailable),
        # "limit" or "credit" alone is not a spent key (review of 2026-11-27).
        ("Rate limit exceeded for this provider", UpstreamUnavailable),
        ("The prompt is over the context length limit of this model", UpstreamUnavailable),
        ("Access to this model is limited to approved accounts", UpstreamUnavailable),
        ("Credit card verification required for this provider", UpstreamUnavailable),
    ],
)
def test_classify_403_is_a_credit_limit_only_when_the_message_says_so(
    message: str, expected: type[Exception]
) -> None:
    error = classify_upstream_error(make_or_error(403, message), "vendor/model")
    assert isinstance(error, expected)
    assert "403" in str(error) and "flagged" not in str(error) and "Key" not in str(error)


def test_classify_response_validation_error_as_upstream() -> None:
    exc = ResponseValidationError("Response validation failed", httpx.Response(200), ValueError())
    assert isinstance(classify_upstream_error(exc, "m"), UpstreamUnavailable)


@pytest.mark.parametrize("exc", [httpx.ConnectError("x"), TimeoutError(), NoResponseError()])
def test_classify_transport_and_timeout(exc: BaseException) -> None:
    assert isinstance(classify_upstream_error(exc, "m"), UpstreamUnavailable)


def test_classify_unknown_error_returns_none() -> None:
    # The classifier only knows upstream error types; the adapter decides about the rest.
    assert classify_upstream_error(ValueError("x"), "m") is None


class FakeRunnable:
    def __init__(self, result: Any = None, error: BaseException | None = None, delay: float = 0):
        self.result = result
        self.error = error
        self.delay = delay
        self.configs: list[Any] = []

    async def ainvoke(self, messages: Sequence[BaseMessage], config: Any = None) -> Any:
        self.configs.append(config)
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return self.result


def make_model(runnable: FakeRunnable) -> OpenRouterStructuredModel:
    model = OpenRouterStructuredModel(
        model_id="vendor/model",
        api_key=SecretStr("sk-test"),
        temperature=0.0,
        provider={"data_collection": "deny"},
    )
    model._runnables[CandidateQuestion] = runnable  # type: ignore[assignment]
    return model


MESSAGES = [HumanMessage("hi")]


def _question() -> CandidateQuestion:
    return CandidateQuestion(
        type="single", stem="s", options=["a", "b", "c", "d"], correct_indices=[0],
        explanation="e", citations=[],
    )  # fmt: skip


async def test_adapter_returns_parsed_and_passes_tags() -> None:
    question = _question()
    runnable = FakeRunnable({"raw": AIMessage(""), "parsed": question, "parsing_error": None})
    result = await make_model(runnable).ainvoke(
        MESSAGES, CandidateQuestion, timeout_s=5, tags=["task:generation", "slot:1"]
    )
    assert result is question
    assert runnable.configs == [{"tags": ["task:generation", "slot:1"]}]


async def test_adapter_raises_model_output_error_on_parsing_error() -> None:
    runnable = FakeRunnable({"raw": AIMessage(""), "parsed": None, "parsing_error": ValueError()})
    with pytest.raises(ModelOutputError):
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=5, tags=[])


async def test_adapter_raises_model_output_error_when_parsed_is_none() -> None:
    runnable = FakeRunnable({"raw": AIMessage(""), "parsed": None, "parsing_error": None})
    with pytest.raises(ModelOutputError):
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=5, tags=[])


async def test_adapter_maps_upstream_error_to_domain_error() -> None:
    original = make_or_error(402)
    runnable = FakeRunnable(error=original)
    with pytest.raises(CreditLimitReached) as info:
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=5, tags=[])
    assert info.value.__cause__ is original


PAYLOAD = "secret document passage"


@pytest.mark.parametrize(
    "error",
    [
        # What langchain_openrouter raises on an HTTP 200 carrying an error or no choices.
        ValueError(f"OpenRouter API returned an error: {PAYLOAD} (code: 400)"),
        ValueError("OpenRouter API returned a response with no choices."),
        KeyError(PAYLOAD),
        TypeError(PAYLOAD),
        NoResponseError(PAYLOAD),
        ResponseValidationError(PAYLOAD, httpx.Response(200), ValueError()),
        make_or_error(404, PAYLOAD),
        make_or_error(422, PAYLOAD),
    ],
)
async def test_adapter_maps_any_failed_call_to_upstream_unavailable(error: Exception) -> None:
    runnable = FakeRunnable(error=error)
    with structlog.testing.capture_logs() as logs, pytest.raises(UpstreamUnavailable) as info:
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=5, tags=[])
    assert info.value.__cause__ is error
    assert "vendor/model" in str(info.value) and PAYLOAD not in str(info.value)
    [entry] = [e for e in logs if e["event"] == "model_call_failed"]
    assert entry["error_type"] == type(error).__name__ and entry["model_id"] == "vendor/model"
    assert entry["code"] == "upstream_unavailable"
    assert PAYLOAD not in str(logs)


@pytest.mark.parametrize("error", [NotImplementedError("bug"), AssertionError("bug")])
async def test_adapter_lets_programming_errors_propagate(error: Exception) -> None:
    runnable = FakeRunnable(error=error)
    with pytest.raises(type(error)):
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=5, tags=[])


async def test_adapter_lets_its_own_timeout_propagate_as_timeout_error() -> None:
    runnable = FakeRunnable({"raw": None, "parsed": _question(), "parsing_error": None}, delay=1)
    with pytest.raises(TimeoutError):
        await make_model(runnable).ainvoke(MESSAGES, CandidateQuestion, timeout_s=0.01, tags=[])


def test_structured_runnable_is_built_lazily_and_cached() -> None:
    model = OpenRouterStructuredModel(
        model_id="vendor/model", api_key=SecretStr("sk-test"), temperature=0.0, provider={}
    )
    assert model._runnables == {}
    first = model._runnable_for(CandidateQuestion)
    assert model._runnable_for(CandidateQuestion) is first


def _settings(**overrides: Any) -> Settings:
    # Never read the repository's .env: it holds real secrets and local model choices.
    return Settings(
        _env_file=None, openrouter_api_key="sk-test", api_key_hashes="0" * 64, **overrides
    )


def test_provider_preferences() -> None:
    assert provider_preferences(_settings()) == {"data_collection": "deny"}
    assert provider_preferences(
        _settings(openrouter_zdr=True, openrouter_data_collection="allow")
    ) == {
        "data_collection": "allow",
        "zdr": True,
    }


def test_build_model_set_uses_configured_models_and_temperatures() -> None:
    models = build_model_set(_settings())
    assert isinstance(models.generation, OpenRouterStructuredModel)
    assert models.generation.model_id == "anthropic/claude-haiku-5.5"
    assert models.verification.model_id == "openai/gpt-oss-120b"
    assert models.judge.model_id == "google/gemini-4-hydrogen"
    assert models.generation._temperature == 0.7
    assert isinstance(models.verification, HedgedModel)  # DESIGN C-new
    assert isinstance(models.verification.inner, OpenRouterStructuredModel)
    assert models.verification.inner._temperature == 0
    assert models.judge._temperature == 0


async def test_scripted_structured_model_records_calls_and_raises() -> None:
    question = _question()

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        return question if "ok" in tags else ModelOutputError("bad")

    fake = ScriptedStructuredModel("fake/model", script)
    assert await fake.ainvoke(MESSAGES, CandidateQuestion, timeout_s=1, tags=["ok"]) is question
    with pytest.raises(ModelOutputError):
        await fake.ainvoke(MESSAGES, CandidateQuestion, timeout_s=1, tags=["no"])
    assert fake.calls == [("CandidateQuestion", ["ok"]), ("CandidateQuestion", ["no"])]


class _SmokeModel:
    model_id = "vendor/model"

    def __init__(self, runnable: FakeRunnable) -> None:
        self._model = make_model(runnable)

    async def ainvoke(self, *args: Any, **kwargs: Any) -> Any:
        return await self._model.ainvoke(*args, **kwargs)


async def test_smoke_reports_parse_failure_as_error() -> None:
    runnable = FakeRunnable({"raw": AIMessage(""), "parsed": None, "parsing_error": ValueError()})
    result = await smoke_model("generation", _SmokeModel(runnable), CandidateQuestion, MESSAGES)
    assert result.outcome == "error ModelOutputError"
    assert result.parsed_type is None
    assert not result.cost_present


async def test_smoke_reports_success_with_parsed_type_and_forwards_callbacks() -> None:
    runnable = FakeRunnable({"raw": AIMessage(""), "parsed": _question(), "parsing_error": None})
    result = await smoke_model("generation", _SmokeModel(runnable), CandidateQuestion, MESSAGES)
    assert result.outcome == "OK"
    assert result.parsed_type == "CandidateQuestion"
    assert runnable.configs[0]["tags"] == ["task:generation"]
    assert len(runnable.configs[0]["callbacks"]) == 1


def test_smoke_messages_render_with_the_shared_definitions() -> None:
    from quiztonic.generation.generator import DIFFICULTY_DEFINITIONS, DIFFICULTY_RUBRIC
    from quiztonic.smoke import _smoke_messages

    cases = _smoke_messages()
    assert set(cases) == {"generation", "verification", "judge", "blind", "ocr"}
    image = cases["ocr"][1][-1].content[1]
    assert image["image_url"]["url"].startswith("data:image/png;base64,")
    assert DIFFICULTY_RUBRIC in str(cases["generation"][1][0].content)
    assert "Correct indices" not in str(cases["blind"][1][-1].content)  # never the key
    for task, (_, messages) in cases.items():
        if task in ("blind", "ocr"):
            continue
        assert f"easy ({DIFFICULTY_DEFINITIONS['easy']})" in str(messages[-1].content) + str(
            messages[0].content
        )


class _RecordingChat:
    calls: ClassVar[list[dict[str, Any]]] = []

    def __init__(self, **kwargs: Any) -> None:
        type(self).calls.append(kwargs)

    def with_structured_output(self, *args: Any, **kwargs: Any) -> Any:
        return object()


@pytest.mark.parametrize(("effort", "expected"), [("low", {"effort": "low"}), (None, None)])
def test_reasoning_effort_is_sent_only_when_set(
    monkeypatch: pytest.MonkeyPatch, effort: Any, expected: dict[str, str] | None
) -> None:
    _RecordingChat.calls = []
    monkeypatch.setattr("quiztonic.llm.openrouter.CostedChatOpenRouter", _RecordingChat)
    model = OpenRouterStructuredModel(
        model_id="vendor-a/model-x",
        api_key=SecretStr("sk-test"),
        temperature=0.0,
        provider={},
        reasoning_effort=effort,
    )
    model._runnable_for(CandidateQuestion)
    (kwargs,) = _RecordingChat.calls
    assert kwargs.get("reasoning") == expected
    if expected is None:
        assert "reasoning" not in kwargs


def _adapter(model: object) -> object:
    """The OpenRouter adapter of a task model, inside the verification hedge (DESIGN C-new)."""
    return model.inner if isinstance(model, HedgedModel) else model


def test_build_model_set_passes_reasoning_per_task(monkeypatch: pytest.MonkeyPatch) -> None:
    _RecordingChat.calls = []
    monkeypatch.setattr("quiztonic.llm.openrouter.CostedChatOpenRouter", _RecordingChat)
    settings = Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=["0" * 64],
        reasoning={"verification": "low"},
    )
    models = build_model_set(settings)
    for model in (models.generation, _adapter(models.verification), models.judge):
        model._runnable_for(CandidateQuestion)  # type: ignore[attr-defined]
    assert [c.get("reasoning") for c in _RecordingChat.calls] == [None, {"effort": "low"}, None]


def test_only_the_ocr_model_caps_its_output(monkeypatch: pytest.MonkeyPatch) -> None:
    # A vision model caught in a repetition loop would write, and bill, up to its own maximum.
    _RecordingChat.calls = []
    monkeypatch.setattr("quiztonic.llm.openrouter.CostedChatOpenRouter", _RecordingChat)
    settings = Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=["0" * 64],
        ocr={"max_output_tokens": 4000},
    )
    models = build_model_set(settings)
    assert models.ocr is not None
    for model in (models.generation, _adapter(models.verification), models.ocr):
        model._runnable_for(PageTranscription)  # type: ignore[attr-defined]
    assert [c.get("max_tokens") for c in _RecordingChat.calls] == [None, None, 4000]


def _transcription_result(finish_reason: str | None) -> dict[str, Any]:
    metadata = {} if finish_reason is None else {"finish_reason": finish_reason}
    page = PageTranscription(has_text=True, rotation=0, text="Texte")
    return {"raw": AIMessage("", response_metadata=metadata), "parsed": page, "parsing_error": None}


@pytest.mark.parametrize(
    ("finish_reason", "accepted"),
    [("stop", True), ("tool_calls", True), (None, True), ("length", False), ("error", False)],
)
async def test_a_required_complete_answer_must_finish_normally(
    finish_reason: str | None, accepted: bool
) -> None:
    model = OpenRouterStructuredModel(
        model_id="vendor/vision",
        api_key=SecretStr("sk-test"),
        temperature=0.0,
        provider={},
        require_complete=True,
    )
    model._runnables[PageTranscription] = FakeRunnable(_transcription_result(finish_reason))  # type: ignore[assignment]
    call = model.ainvoke(MESSAGES, PageTranscription, timeout_s=5, tags=["task:ocr"])
    if accepted:
        assert (await call).text == "Texte"
    else:
        with pytest.raises(ModelOutputError, match="stopped its answer early"):
            await call


async def test_other_tasks_ignore_the_finish_reason() -> None:
    model = make_model(FakeRunnable(_transcription_result("length")))
    model._runnables[PageTranscription] = model._runnables[CandidateQuestion]
    assert (await model.ainvoke(MESSAGES, PageTranscription, timeout_s=5, tags=[])).text == "Texte"


def test_a_call_can_override_the_temperature(monkeypatch: pytest.MonkeyPatch) -> None:
    _RecordingChat.calls = []
    monkeypatch.setattr("quiztonic.llm.openrouter.CostedChatOpenRouter", _RecordingChat)
    model = OpenRouterStructuredModel(
        model_id="vendor/vision", api_key=SecretStr("sk-test"), temperature=0.0, provider={}
    )
    default = model._runnable_for(PageTranscription)
    assert model._runnable_for(PageTranscription, 0.0) is default
    warmer = model._runnable_for(PageTranscription, 0.3)
    assert warmer is not default and model._runnable_for(PageTranscription, 0.3) is warmer
    assert [c["temperature"] for c in _RecordingChat.calls] == [0.0, 0.3]


def test_only_the_ocr_model_requires_a_complete_answer() -> None:
    models = build_model_set(_settings())
    assert models.ocr is not None and models.ocr._require_complete  # type: ignore[attr-defined]
    assert not models.generation._require_complete  # type: ignore[attr-defined]


def test_a_provider_failure_says_whether_another_try_may_work() -> None:
    assert classify_upstream_error(make_or_error(429)).transient  # type: ignore[union-attr]
    assert classify_upstream_error(make_or_error(502)).transient  # type: ignore[union-attr]
    assert not classify_upstream_error(make_or_error(400)).transient  # type: ignore[union-attr]
