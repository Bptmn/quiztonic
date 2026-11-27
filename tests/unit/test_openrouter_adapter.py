import asyncio
from collections.abc import Sequence
from typing import Any

import httpx
import pytest
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from openrouter.errors import OpenRouterDefaultError
from pydantic import BaseModel, SecretStr

from quiztonic.config import Settings
from quiztonic.domain.errors import CreditLimitReached, UpstreamUnavailable
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.llm.openrouter import (
    OpenRouterStructuredModel,
    build_model_set,
    classify_upstream_error,
    provider_preferences,
    smoke_model,
)
from quiztonic.llm.port import ModelOutputError
from tests.support.fakes import ScriptedStructuredModel


def make_or_error(status: int) -> OpenRouterDefaultError:
    return OpenRouterDefaultError("boom", httpx.Response(status))


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, UpstreamUnavailable),
        (402, CreditLimitReached),
        (403, CreditLimitReached),
        (408, UpstreamUnavailable),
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


def test_classify_other_status_returns_none() -> None:
    assert classify_upstream_error(make_or_error(400), "m") is None


@pytest.mark.parametrize("exc", [httpx.ConnectError("x"), TimeoutError()])
def test_classify_transport_and_timeout(exc: BaseException) -> None:
    assert isinstance(classify_upstream_error(exc, "m"), UpstreamUnavailable)


def test_classify_unknown_error_returns_none() -> None:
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


async def test_adapter_propagates_unknown_errors() -> None:
    runnable = FakeRunnable(error=KeyError("x"))
    with pytest.raises(KeyError):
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
    return Settings.model_validate(
        {"openrouter_api_key": "sk-test", "api_key_hashes": "abc", **overrides}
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
    assert models.verification.model_id == "openai/gpt-6-luna"
    assert models.judge.model_id == "google/gemini-4-hydrogen"
    assert models.generation._temperature == 0.7
    assert models.verification._temperature == 0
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
    from quiztonic.llm.openrouter import _smoke_messages

    cases = _smoke_messages()
    assert set(cases) == {"generation", "verification", "judge"}
    assert DIFFICULTY_RUBRIC in str(cases["generation"][1][0].content)
    for _, messages in cases.values():
        assert f"easy ({DIFFICULTY_DEFINITIONS['easy']})" in str(messages[-1].content) + str(
            messages[0].content
        )
