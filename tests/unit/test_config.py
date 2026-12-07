from pathlib import Path

import pytest
from pydantic import ValidationError

from quiztonic.config import GenerationSettings, Settings, model_family
from quiztonic.domain.options import QuizOptions

HASH_A = "a" * 64
HASH_B = "0123456789abcdef" * 4


def test_api_key_hashes_and_cors_parse_comma_separated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", f"{HASH_A}, {HASH_B},")
    monkeypatch.setenv("QUIZTONIC_CORS_ORIGINS", "https://a.example,https://b.example")
    s = Settings(_env_file=None)
    assert s.api_key_hashes == [HASH_A, HASH_B]
    assert s.cors_origins == ["https://a.example", "https://b.example"]


def test_cors_defaults_to_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.delenv("QUIZTONIC_CORS_ORIGINS", raising=False)
    assert Settings(_env_file=None).cors_origins == []


def test_nested_model_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_MODELS__GENERATION", "mistralai/mistral-small-2603")
    s = Settings(_env_file=None)
    assert s.models.generation == "mistralai/mistral-small-2603"
    assert s.models.verification == "openai/gpt-oss-120b"


def test_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    s = Settings(_env_file=None)
    assert s.models.generation == "anthropic/claude-haiku-5.5"
    assert s.models.embeddings == "openai/text-embedding-3-small"
    assert s.models.judge == "google/gemini-4-hydrogen"
    # Blind check of undetermined options: the model and effort of evals/results/UNDETERMINED.md.
    assert s.models.blind == "deepseek/deepseek-v4-flash-0731"
    assert s.reasoning.blind == "low"
    assert s.generation.blind_timeout_s == 60
    assert s.limits.max_chars == 250_000
    assert s.generation.deadline_s == 120
    # The largest quiz runs its whole first wave at once (DESIGN C-new, docs/research/LATENCY.md).
    assert s.generation.max_concurrency == 20
    assert s.openrouter_data_collection == "deny"
    assert s.openrouter_zdr is False
    assert s.openrouter_api_key.get_secret_value() == "sk-or-test"
    assert "sk-or-test" not in repr(s)


def test_missing_openrouter_key_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_key_hashes=[HASH_A])


def test_model_family() -> None:
    assert model_family("openai/gpt-6-luna") == "openai"
    assert model_family("standalone") == "standalone"


def test_same_family_generator_and_verifier_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_MODELS__GENERATION", "openai/gpt-6-luna")
    with pytest.raises(ValidationError, match="same family"):
        Settings(_env_file=None)
    monkeypatch.setenv("QUIZTONIC_ALLOW_SAME_FAMILY", "true")
    assert Settings(_env_file=None).allow_same_family is True


@pytest.mark.parametrize("blind", ["anthropic/claude-sonnet-5.5", "openai/gpt-6-luna"])
def test_blind_model_of_the_generator_or_verifier_family_is_rejected(
    monkeypatch: pytest.MonkeyPatch, blind: str
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_MODELS__BLIND", blind)
    with pytest.raises(ValidationError, match="blind-check model must not share a family"):
        Settings(_env_file=None)
    monkeypatch.setenv("QUIZTONIC_ALLOW_SAME_FAMILY", "true")
    assert Settings(_env_file=None).models.blind == blind


def test_validation_errors_do_not_echo_secret_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-SECRETMARKER")
    monkeypatch.delenv("QUIZTONIC_API_KEY_HASHES", raising=False)
    with pytest.raises(ValidationError) as info:
        Settings(_env_file=None)
    assert "SECRETMARKER" not in str(info.value)


def test_api_key_hashes_are_normalized_to_lowercase(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", f"{HASH_A.upper()}, {HASH_B.upper()}")
    assert Settings(_env_file=None).api_key_hashes == [HASH_A, HASH_B]


@pytest.mark.parametrize(
    "bad",
    [
        "SECRETabc",  # too short
        "SECRET" + "a" * 58,  # not hexadecimal
        "a" * 65,  # too long
        "é" * 64,  # not ASCII (compare_digest would raise a TypeError at request time)
    ],
    ids=["too_short", "not_hex", "too_long", "not_ascii"],
)
def test_malformed_api_key_hash_is_rejected(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", f"{HASH_A},{bad}")
    with pytest.raises(ValidationError, match="SHA-256") as info:
        Settings(_env_file=None)
    assert bad not in str(info.value) and "SECRET" not in str(info.value)


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("generation", "deadline_s", 0),
        ("generation", "attempt_budget_factor", 0),
        ("generation", "max_regenerations", -1),
        ("generation", "max_concurrency", 0),
        ("generation", "min_attempt_s", -1),
        ("generation", "llm_timeout_s", 0),
        ("limits", "max_file_mb", 0),
        ("limits", "max_pages", 0),
        ("limits", "max_chars", 0),
        ("limits", "min_chars", -1),
    ],
)
def test_out_of_range_settings_are_rejected(
    monkeypatch: pytest.MonkeyPatch, section: str, field: str, value: float
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv(f"QUIZTONIC_{section.upper()}__{field.upper()}", str(value))
    with pytest.raises(ValidationError) as info:
        Settings(_env_file=None)
    assert [error["loc"] for error in info.value.errors()] == [(section, field)]


def test_min_chars_above_max_chars_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_LIMITS__MIN_CHARS", "1000")
    monkeypatch.setenv("QUIZTONIC_LIMITS__MAX_CHARS", "999")
    with pytest.raises(ValidationError, match="min_chars"):
        Settings(_env_file=None)


def test_boundary_settings_are_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_GENERATION__MAX_REGENERATIONS", "0")
    monkeypatch.setenv("QUIZTONIC_GENERATION__MIN_ATTEMPT_S", "0")
    monkeypatch.setenv("QUIZTONIC_GENERATION__MAX_CONCURRENCY", "1")
    monkeypatch.setenv("QUIZTONIC_LIMITS__MIN_CHARS", "0")
    s = Settings(_env_file=None)
    assert s.generation.max_regenerations == 0 and s.limits.min_chars == 0


def test_reasoning_settings_read_from_nested_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_REASONING__VERIFICATION", "low")
    s = Settings(_env_file=None)
    assert s.reasoning.verification == "low"
    assert s.reasoning.generation is None and s.reasoning.judge is None


def test_unknown_reasoning_effort_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv("QUIZTONIC_REASONING__GENERATION", "turbo")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_reasoning_env_means_model_default(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    for task in ("GENERATION", "VERIFICATION", "JUDGE", "BLIND"):
        monkeypatch.setenv(f"QUIZTONIC_REASONING__{task}", raw)
    s = Settings(_env_file=None)
    assert s.reasoning.generation is None
    assert s.reasoning.verification is None
    assert s.reasoning.judge is None
    assert s.reasoning.blind is None


def test_environment_variable_beats_the_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # start_demo.sh relies on this: its ephemeral hash, set in the environment, must win over
    # the hashes of `.env` (uv's --env-file never overrides an existing variable either).
    env_file = tmp_path / ".env"
    env_file.write_text(f"OPENROUTER_API_KEY=sk-or-test\nQUIZTONIC_API_KEY_HASHES={HASH_B}\n")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    assert Settings(_env_file=env_file).api_key_hashes == [HASH_A]


def test_log_format_defaults_to_auto_and_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    assert Settings(_env_file=None).log_format == "auto"
    monkeypatch.setenv("QUIZTONIC_LOG_FORMAT", "console")
    assert Settings(_env_file=None).log_format == "console"
    monkeypatch.setenv("QUIZTONIC_LOG_FORMAT", "pretty")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    "name",
    [
        "QUIZTONIC_MODELS__GENERATON",
        "QUIZTONIC_REASONING__VERIFICATON",
        "QUIZTONIC_GENERATION__DEADLINE",
        "QUIZTONIC_LIMITS__MAX_FILE",
        "QUIZTONIC_OCR__ENABLE",
        "QUIZTONIC_WEB__TIMEOUT",
    ],
)
def test_unknown_nested_setting_fails_at_startup(
    monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    # A typo in a nested setting must not leave the API on the default value without a word.
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    monkeypatch.setenv(name, "secret-value-7f3a")
    with pytest.raises(ValidationError) as info:
        Settings(_env_file=None)
    [error] = info.value.errors()
    assert error["type"] == "extra_forbidden"
    assert error["loc"] == tuple(name.removeprefix("QUIZTONIC_").lower().split("__"))
    assert "secret-value-7f3a" not in str(info.value)


def test_unknown_nested_setting_in_the_env_file_fails(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"OPENROUTER_API_KEY=sk-or-test\nQUIZTONIC_API_KEY_HASHES={HASH_A}\n"
        "QUIZTONIC_MODELS__GENERATON=mistralai/mistral-small-2603\n"
    )
    with pytest.raises(ValidationError, match=r"extra_forbidden|Extra inputs"):
        Settings(_env_file=env_file)


def test_env_example_holds_only_known_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    # Every line of .env.example, commented ones included, must name a real setting.
    example = Path(__file__).parents[2] / ".env.example"
    lines = [line.lstrip("# ").strip() for line in example.read_text().splitlines()]
    assignments = dict(
        line.split("=", 1) for line in lines if line.startswith("QUIZTONIC_") and "=" in line
    )
    assert "QUIZTONIC_MODELS__GENERATION" in assignments
    for name, value in assignments.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    Settings(_env_file=None)


def test_demo_review_dir_is_off_by_default_and_read_from_its_variable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("QUIZTONIC_API_KEY_HASHES", HASH_A)
    assert Settings(_env_file=None).demo.review_dir is None
    monkeypatch.setenv("QUIZTONIC_DEMO__REVIEW_DIR", "")
    assert Settings(_env_file=None).demo.review_dir is None
    monkeypatch.setenv("QUIZTONIC_DEMO_ENABLED", "false")
    monkeypatch.setenv("QUIZTONIC_DEMO__REVIEW_DIR", str(tmp_path))
    settings = Settings(_env_file=None)
    assert settings.demo.review_dir == tmp_path and settings.demo_enabled is False
    monkeypatch.setenv("QUIZTONIC_DEMO__REVIEW_DIRR", str(tmp_path))
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_largest_quiz_runs_its_first_wave_at_once() -> None:
    """A slot waiting for a free task delays the whole quiz (docs/research/LATENCY.md)."""
    largest = next(m.le for m in QuizOptions.model_fields["count"].metadata if hasattr(m, "le"))
    assert GenerationSettings().max_concurrency >= largest
