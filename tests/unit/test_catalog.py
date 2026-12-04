import httpx
import respx

from quiztonic.config import Settings
from quiztonic.llm.catalog import EMBEDDING_MODELS_URL, MODELS_URL, check_catalog, model_family

_BLIND = "deepseek/blind"
_OCR = "google/vision"


def _settings(
    *, same_family: bool = False, reasoning: dict[str, str | None] | None = None, **models: str
) -> Settings:
    """Test settings; the blind model's reasoning is unset unless ``reasoning`` sets it."""
    payload: dict[str, object] = {
        "openrouter_api_key": "sk-test",
        "api_key_hashes": "0" * 64,
        "allow_same_family": same_family,
        "models": {
            "generation": "anthropic/gen",
            "verification": "openai/ver",
            "embeddings": "openai/emb",
            "judge": "google/judge",
            "blind": _BLIND,
            "ocr": _OCR,
            **models,
        },
        "reasoning": {"blind": None, **(reasoning or {})},
    }
    return Settings.model_validate(payload)


def _chat(model_id: str, *, structured: bool = True) -> dict[str, object]:
    return {
        "id": model_id,
        "supported_parameters": ["temperature", *(["structured_outputs"] if structured else [])],
        "architecture": {"input_modalities": ["text"]},
        "pricing": {"prompt": "0.0000001", "completion": "0.0000005"},
    }


def _reasoning_chat(
    model_id: str, *, efforts: list[str] | None, mandatory: bool = False, parameter: bool = True
) -> dict[str, object]:
    row = _chat(model_id)
    if parameter:
        row["supported_parameters"] = [*row["supported_parameters"], "reasoning"]  # type: ignore[misc]
    reasoning: dict[str, object] = {"mandatory": mandatory, "default_effort": "medium"}
    if efforts is not None:
        reasoning["supported_efforts"] = efforts
    row["reasoning"] = reasoning
    return row


def _vision(model_id: str = _OCR, *, structured: bool = True) -> dict[str, object]:
    row = _chat(model_id, structured=structured)
    row["architecture"] = {"input_modalities": ["text", "image"]}
    return row


def _mock(chat: list[dict[str, object]], emb: list[dict[str, object]]) -> None:
    """Mock the catalog; the blind and OCR models are listed unless ``chat`` already has them."""
    if not any(row["id"] == _BLIND for row in chat):
        chat = [*chat, _chat(_BLIND)]
    if not any(row["id"] == _OCR for row in chat):
        chat = [*chat, _vision()]
    respx.get(MODELS_URL).mock(return_value=httpx.Response(200, json={"data": chat}))
    respx.get(EMBEDDING_MODELS_URL).mock(return_value=httpx.Response(200, json={"data": emb}))


def test_model_family_reexported() -> None:
    assert model_family("openai/gpt") == "openai"


@respx.mock
async def test_catalog_ok_reads_embedding_price() -> None:
    _mock(
        [_chat("anthropic/gen"), _chat("openai/ver"), _chat("google/judge")],
        [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}],
    )
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert result.ok
    assert result.errors == []
    assert result.embedding_price_per_token == 2e-8


@respx.mock
async def test_catalog_reports_missing_capability_and_missing_models() -> None:
    _mock(
        [_chat("anthropic/gen", structured=False), _chat("openai/ver")],
        [{"id": "other/emb", "pricing": {"prompt": "0.00000002"}}],
    )
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert not result.ok
    joined = "\n".join(result.errors)
    assert "anthropic/gen" in joined and "structured_outputs" in joined
    assert "google/judge" in joined
    assert "openai/emb" in joined
    assert result.embedding_price_per_token is None


@respx.mock
async def test_catalog_rejects_same_family() -> None:
    _mock(
        [_chat("openai/gen"), _chat("openai/ver"), _chat("google/judge")],
        [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}],
    )
    settings = _settings(same_family=True, generation="openai/gen")
    settings.allow_same_family = False  # Settings rejects this at startup; the check is defensive
    async with httpx.AsyncClient() as client:
        result = await check_catalog(settings, client)
    assert not result.ok
    assert any("family" in error for error in result.errors)


@respx.mock
async def test_catalog_allows_same_family_when_configured() -> None:
    _mock(
        [_chat("openai/gen"), _chat("openai/ver"), _chat("google/judge")],
        [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}],
    )
    settings = _settings(same_family=True, generation="openai/gen")
    settings.allow_same_family = True
    async with httpx.AsyncClient() as client:
        result = await check_catalog(settings, client)
    assert result.ok


@respx.mock
async def test_catalog_network_error_yields_not_ok() -> None:
    respx.get(MODELS_URL).mock(side_effect=httpx.ConnectError("down"))
    respx.get(EMBEDDING_MODELS_URL).mock(side_effect=httpx.ConnectError("down"))
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert not result.ok
    assert result.errors


@respx.mock
async def test_catalog_http_error_status_yields_not_ok() -> None:
    respx.get(MODELS_URL).mock(return_value=httpx.Response(500))
    respx.get(EMBEDDING_MODELS_URL).mock(return_value=httpx.Response(200, json={"data": []}))
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert not result.ok


_EFFORTS = ["max", "xhigh", "high", "medium", "low", "none"]


async def _check(chat: list[dict[str, object]], **reasoning: str | None) -> list[str]:
    _mock(chat, [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}])
    async with httpx.AsyncClient() as client:
        return (await check_catalog(_settings(reasoning=reasoning), client)).errors


@respx.mock
async def test_catalog_rejects_effort_outside_supported_efforts() -> None:
    errors = await _check(
        [
            _chat("anthropic/gen"),
            _reasoning_chat("openai/ver", efforts=["high", "low"]),
            _chat("google/judge"),
        ],
        verification="minimal",
    )
    assert errors == [
        "verification model 'openai/ver' does not support reasoning effort 'minimal' "
        "(QUIZTONIC_REASONING__VERIFICATION)"
    ]


@respx.mock
async def test_catalog_rejects_none_on_mandatory_reasoning() -> None:
    errors = await _check(
        [
            _reasoning_chat("anthropic/gen", efforts=["high", "low", "none"], mandatory=True),
            _chat("openai/ver"),
            _chat("google/judge"),
        ],
        generation="none",
    )
    assert errors == [
        "generation model 'anthropic/gen' has mandatory reasoning and cannot use effort 'none' "
        "(QUIZTONIC_REASONING__GENERATION)"
    ]


@respx.mock
async def test_catalog_rejects_effort_on_model_without_reasoning_control() -> None:
    errors = await _check(
        [
            _chat("anthropic/gen"),
            _chat("openai/ver"),
            _reasoning_chat("google/judge", efforts=None),
        ],
        generation="low",
        judge="low",
    )
    assert errors == [
        "generation model 'anthropic/gen' does not expose reasoning effort "
        "(QUIZTONIC_REASONING__GENERATION)",
        "judge model 'google/judge' does not expose reasoning effort (QUIZTONIC_REASONING__JUDGE)",
    ]
    no_parameter = await _check(
        [
            _reasoning_chat("anthropic/gen", efforts=_EFFORTS, parameter=False),
            _chat("openai/ver"),
            _chat("google/judge"),
        ],
        generation="low",
    )
    assert len(no_parameter) == 1 and "does not expose reasoning effort" in no_parameter[0]


@respx.mock
async def test_catalog_accepts_supported_effort_and_skips_check_when_unset() -> None:
    chat = [
        _reasoning_chat("anthropic/gen", efforts=_EFFORTS),
        _chat("openai/ver"),
        _chat("google/judge"),
    ]
    assert await _check(chat, generation="low") == []
    assert await _check(chat) == []


@respx.mock
async def test_catalog_checks_the_blind_model_and_its_default_effort() -> None:
    chat = [_chat("anthropic/gen"), _chat("openai/ver"), _chat("google/judge")]
    _mock(chat, [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}])
    no_blind = [*chat, _vision()]
    respx.get(MODELS_URL).mock(return_value=httpx.Response(200, json={"data": no_blind}))
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert result.errors == [f"blind model {_BLIND!r} not found in the OpenRouter catalog"]
    # The default effort ``low`` (UNDETERMINED.md) is validated like any other.
    assert await _check([*chat, _reasoning_chat(_BLIND, efforts=_EFFORTS)], blind="low") == []
    assert await _check([*chat, _chat(_BLIND)], blind="low") == [
        f"blind model {_BLIND!r} does not expose reasoning effort (QUIZTONIC_REASONING__BLIND)"
    ]


@respx.mock
async def test_catalog_rejects_a_blind_model_of_the_generator_or_verifier_family() -> None:
    for clash in ("anthropic/blind", "openai/blind"):
        _mock(
            [_chat("anthropic/gen"), _chat("openai/ver"), _chat("google/judge"), _chat(clash)],
            [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}],
        )
        settings = _settings(same_family=True, blind=clash)
        settings.allow_same_family = False  # Settings rejects this at startup
        async with httpx.AsyncClient() as client:
            result = await check_catalog(settings, client)
        assert len(result.errors) == 1 and "blind-check model" in result.errors[0]


_EMBEDDINGS = [{"id": "openai/emb", "pricing": {"prompt": "0.00000002"}}]
_MAIN = [_chat("anthropic/gen"), _chat("openai/ver"), _chat("google/judge")]


@respx.mock
async def test_catalog_requires_an_ocr_model_that_reads_images() -> None:
    # F-25: the OCR model exists, gives structured output and accepts image input.
    _mock([*_MAIN, _chat(_OCR)], _EMBEDDINGS)  # listed, but text only
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert len(result.errors) == 1
    assert f"ocr model {_OCR!r} does not accept image input" in result.errors[0]
    assert "QUIZTONIC_OCR__ENABLED=false" in result.errors[0]

    _mock([*_MAIN, _vision(structured=False)], _EMBEDDINGS)
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(), client)
    assert result.errors == [f"ocr model {_OCR!r} does not support structured_outputs"]


@respx.mock
async def test_catalog_reports_a_missing_ocr_model_and_its_effort() -> None:
    _mock([*_MAIN, _vision()], _EMBEDDINGS)
    async with httpx.AsyncClient() as client:
        result = await check_catalog(_settings(ocr="google/unknown"), client)
    assert result.errors == ["ocr model 'google/unknown' not found in the OpenRouter catalog"]
    assert await _check([*_MAIN, _vision()], ocr="low") == [
        f"ocr model {_OCR!r} does not expose reasoning effort (QUIZTONIC_REASONING__OCR)"
    ]


@respx.mock
async def test_catalog_skips_the_ocr_model_when_ocr_is_disabled() -> None:
    _mock([*_MAIN, _chat(_OCR)], _EMBEDDINGS)  # not a vision model
    settings = _settings()
    settings.ocr.enabled = False
    async with httpx.AsyncClient() as client:
        result = await check_catalog(settings, client)
    assert result.ok
