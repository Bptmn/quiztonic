import pytest
from pydantic import ValidationError

from quiztonic.config import Settings, model_family


def test_api_key_hashes_and_cors_parse_comma_separated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa, bbb,")
    monkeypatch.setenv("QUIZTONIC_CORS_ORIGINS", "https://a.example,https://b.example")
    s = Settings(_env_file=None)
    assert s.api_key_hashes == ["aaa", "bbb"]
    assert s.cors_origins == ["https://a.example", "https://b.example"]


def test_cors_defaults_to_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa")
    monkeypatch.delenv("QUIZTONIC_CORS_ORIGINS", raising=False)
    assert Settings(_env_file=None).cors_origins == []


def test_nested_model_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa")
    monkeypatch.setenv("QUIZTONIC_MODELS__GENERATION", "mistralai/mistral-small-2603")
    s = Settings(_env_file=None)
    assert s.models.generation == "mistralai/mistral-small-2603"
    assert s.models.verification == "openai/gpt-6-luna"


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa")
    s = Settings(_env_file=None)
    assert s.models.generation == "anthropic/claude-haiku-5.5"
    assert s.models.embeddings == "openai/text-embedding-3-small"
    assert s.models.judge == "google/gemini-4-hydrogen"
    assert s.limits.max_chars == 250_000
    assert s.generation.deadline_s == 120
    # The 10-question reference quiz runs its whole first wave at once (Task 12b).
    assert s.generation.max_concurrency == 10
    assert s.openrouter_data_collection == "deny"
    assert s.openrouter_zdr is False
    assert s.openrouter_api_key.get_secret_value() == "sk-or-test"
    assert "sk-or-test" not in repr(s)


def test_missing_openrouter_key_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_key_hashes=["x"])


def test_model_family() -> None:
    assert model_family("openai/gpt-6-luna") == "openai"
    assert model_family("standalone") == "standalone"


def test_same_family_generator_and_verifier_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", "aaa")
    monkeypatch.setenv("QUIZTONIC_MODELS__GENERATION", "openai/gpt-6-luna")
    with pytest.raises(ValidationError, match="same family"):
        Settings(_env_file=None)
    monkeypatch.setenv("QUIZTONIC_ALLOW_SAME_FAMILY", "true")
    assert Settings(_env_file=None).allow_same_family is True


def test_validation_errors_do_not_echo_secret_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-SECRETMARKER")
    monkeypatch.delenv("QUIZTONIC_API_KEY_HASHES", raising=False)
    with pytest.raises(ValidationError) as info:
        Settings(_env_file=None)
    assert "SECRETMARKER" not in str(info.value)
