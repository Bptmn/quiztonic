import httpx
import respx

from quiztonic.config import Settings
from quiztonic.llm.catalog import EMBEDDING_MODELS_URL, MODELS_URL, check_catalog, model_family


def _settings(*, same_family: bool = False, **models: str) -> Settings:
    payload: dict[str, object] = {
        "openrouter_api_key": "sk-test",
        "api_key_hashes": "0" * 64,
        "allow_same_family": same_family,
        "models": {
            "generation": "anthropic/gen",
            "verification": "openai/ver",
            "embeddings": "openai/emb",
            "judge": "google/judge",
            **models,
        },
    }
    return Settings.model_validate(payload)


def _chat(model_id: str, *, structured: bool = True) -> dict[str, object]:
    return {
        "id": model_id,
        "supported_parameters": ["temperature", *(["structured_outputs"] if structured else [])],
        "architecture": {"input_modalities": ["text"]},
        "pricing": {"prompt": "0.0000001", "completion": "0.0000005"},
    }


def _mock(chat: list[dict[str, object]], emb: list[dict[str, object]]) -> None:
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
