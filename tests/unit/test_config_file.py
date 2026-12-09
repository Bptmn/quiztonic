"""The optional settings file, quiztonic.toml, and the order of the sources (C-68,
docs/configuration.md#settings-file)."""

import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from quiztonic.config import (
    CONFIG_FILE_VARIABLE,
    DEFAULT_CONFIG_FILE,
    ConfigFileError,
    Settings,
    config_file_path,
    setting_specs,
)

HASH = "a" * 64
ROOT = Path(__file__).resolve().parents[2]


def _toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> Path:
    path = tmp_path / "quiztonic.toml"
    path.write_text(text, encoding="utf-8")
    monkeypatch.setenv(CONFIG_FILE_VARIABLE, str(path))
    return path


def _settings(env_file: Path | None = None, **init: object) -> Settings:
    init.setdefault("openrouter_api_key", "sk-or-test")
    init.setdefault("api_key_hashes", [HASH])
    return Settings(_env_file=env_file, **init)  # type: ignore[arg-type]


def test_the_settings_file_sets_top_level_and_grouped_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _toml(
        tmp_path,
        monkeypatch,
        'log_format = "json"\ncors_origins = ["https://a.example"]\n'
        '[models]\ngeneration = "mistralai/mistral-small-2603"\n'
        "[generation]\ndeadline_s = 90\n[limits]\nmax_pages = 50\n",
    )
    settings = _settings()
    assert settings.log_format == "json"
    assert settings.cors_origins == ["https://a.example"]
    assert settings.models.generation == "mistralai/mistral-small-2603"
    assert settings.models.verification == "openai/gpt-oss-120b"  # the rest keeps its default
    assert settings.generation.deadline_s == 90
    assert settings.limits.max_pages == 50


def test_sources_win_in_order_code_environment_env_file_settings_file_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # One setting per rung, each set by its rung and every rung below it.
    _toml(
        tmp_path,
        monkeypatch,
        "[generation]\ndeadline_s = 40\nmax_regenerations = 4\nmin_attempt_s = 4\n"
        "llm_timeout_s = 4\n",
    )
    env_file = tmp_path / ".env"
    env_file.write_text(
        "QUIZTONIC_GENERATION__DEADLINE_S=30\nQUIZTONIC_GENERATION__MAX_REGENERATIONS=3\n"
        "QUIZTONIC_GENERATION__MIN_ATTEMPT_S=3\n"
    )
    monkeypatch.setenv("QUIZTONIC_GENERATION__DEADLINE_S", "20")
    monkeypatch.setenv("QUIZTONIC_GENERATION__MAX_REGENERATIONS", "2")
    settings = _settings(env_file, generation={"deadline_s": 10})
    assert settings.generation.deadline_s == 10  # code arguments
    assert settings.generation.max_regenerations == 2  # environment
    assert settings.generation.min_attempt_s == 3  # .env
    assert settings.generation.llm_timeout_s == 4  # settings file
    assert settings.generation.blind_timeout_s == 60  # default


@pytest.mark.parametrize("table", ["[modles]\ngeneration = 'x'\n", "deadline_s = 90\n"])
def test_an_unknown_top_level_name_stops_startup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, table: str
) -> None:
    # Stricter than the environment, where a misspelled group name is ignored.
    _toml(tmp_path, monkeypatch, table)
    with pytest.raises(ConfigFileError, match="unknown setting"):
        _settings()


def test_an_unknown_name_in_a_table_stops_startup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _toml(tmp_path, monkeypatch, "[models]\ngeneraton = 'secret-value-7f3a'\n")
    with pytest.raises(ValidationError) as info:
        _settings()
    [error] = info.value.errors()
    assert error["type"] == "extra_forbidden" and error["loc"] == ("models", "generaton")
    assert "secret-value-7f3a" not in str(info.value)


@pytest.mark.parametrize("name", ["openrouter_api_key", "api_key_hashes", "app_password"])
def test_a_credential_in_the_settings_file_stops_startup_without_echoing_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    _toml(tmp_path, monkeypatch, f'{name} = "sk-or-SECRETMARKER"\n')
    with pytest.raises(ConfigFileError, match="credential") as info:
        _settings()
    assert "SECRETMARKER" not in str(info.value)


def test_a_bad_value_in_the_settings_file_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _toml(tmp_path, monkeypatch, "[generation]\ndeadline_s = 0\n")
    with pytest.raises(ValidationError):
        _settings()


def test_the_settings_file_named_by_the_variable_must_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CONFIG_FILE_VARIABLE, str(tmp_path / "missing.toml"))
    with pytest.raises(ConfigFileError, match="not a file"):
        _settings()


def test_the_default_settings_file_is_optional(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(CONFIG_FILE_VARIABLE)
    monkeypatch.chdir(tmp_path)
    assert config_file_path() == DEFAULT_CONFIG_FILE
    assert _settings().generation.deadline_s == 120
    (tmp_path / "quiztonic.toml").write_text("[generation]\ndeadline_s = 75\n")
    assert _settings().generation.deadline_s == 75


def test_an_empty_variable_reads_no_settings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "quiztonic.toml").write_text("[generation]\ndeadline_s = 75\n")
    monkeypatch.setenv(CONFIG_FILE_VARIABLE, " ")
    assert config_file_path() is None
    assert _settings().generation.deadline_s == 120


def test_every_setting_but_the_openrouter_key_has_a_default() -> None:
    specs = setting_specs()
    assert [spec.env_name for spec in specs if spec.required] == ["OPENROUTER_API_KEY"]
    assert {spec.env_name for spec in specs if spec.secret} == {
        "OPENROUTER_API_KEY",
        "QUIZTONIC_API_KEY_HASHES",
        "QUIZTONIC_APP_PASSWORD",
    }


def test_env_example_holds_only_the_secrets() -> None:
    # .env.example lists the credentials (commented or not); settings belong in quiztonic.toml.
    names = set(
        re.findall(r"^#?\s*([A-Z][A-Z0-9_]*)=", (ROOT / ".env.example").read_text(), re.MULTILINE)
    )
    secrets = {spec.env_name for spec in setting_specs() if spec.secret}
    langsmith = {
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_PROJECT",
        "LANGSMITH_ENDPOINT",
    }
    assert names == secrets | langsmith


def test_the_settings_file_is_ignored_by_git_and_docker() -> None:
    assert "quiztonic.toml" in (ROOT / ".gitignore").read_text().splitlines()
    assert "quiztonic.toml" in (ROOT / ".dockerignore").read_text().splitlines()
