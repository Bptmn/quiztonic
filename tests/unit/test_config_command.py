"""``quiztonic config``: tidying an old ``.env`` and reading a configured value (C-68).

start.sh runs ``check``, ``migrate`` and ``get``; it holds no default of its own.
"""

import re
import stat
import tomllib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from quiztonic.cli import app
from quiztonic.config import CONFIG_FILE_VARIABLE, Settings
from tests.support.cli import command_names, plain

ROOT = Path(__file__).resolve().parents[2]
OPENROUTER_VALUE = "sk-or-SECRETMARKER"
HASH = "c" * 64

# A .env as the former .env.example produced it, in short: comments, defaults, two settings of
# the user's own, and secrets.
OLD_ENV = f"""# OpenRouter key (required)
OPENROUTER_API_KEY={OPENROUTER_VALUE}
QUIZTONIC_API_KEY_HASHES={HASH}

# Model routing per task
QUIZTONIC_MODELS__GENERATION=mistralai/mistral-small-2603
QUIZTONIC_MODELS__VERIFICATION=openai/gpt-oss-120b
# QUIZTONIC_REASONING__GENERATION=
QUIZTONIC_ALLOW_SAME_FAMILY=false

# Generation
QUIZTONIC_GENERATION__DEADLINE_S=120
QUIZTONIC_GENERATION__MAX_CONCURRENCY=10
QUIZTONIC_CORS_ORIGINS=

# Quiz memory
# QUIZTONIC_MEMORY__SCOPE=key

# LangSmith
LANGSMITH_TRACING=false
QUIZTONIC_TRACE_CONTENT=masked
LANGSMITH_API_KEY=SECRETMARKER
"""


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A working directory with the old .env and the default settings file path."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv(CONFIG_FILE_VARIABLE)
    env = tmp_path / ".env"
    env.write_text(OLD_ENV, encoding="utf-8")
    env.chmod(0o600)
    return tmp_path


def _run(*args: str, stdin: str | None = None) -> tuple[int, str]:
    result = CliRunner().invoke(app, ["config", *args], input=stdin)
    return result.exit_code, result.output


def test_the_product_cli_has_the_config_commands() -> None:
    assert command_names(app, "config") == {"check", "migrate", "get"}


def test_check_lists_defaults_and_moves_by_name_only(folder: Path) -> None:
    code, output = _run("check")
    assert code == 3
    assert "SECRETMARKER" not in output and HASH not in output
    # Names only: neither a value of .env nor a credential's name.
    assert "mistral" not in output and "OPENROUTER_API_KEY" not in output
    text = plain(output)
    for name in (
        "QUIZTONIC_MODELS__VERIFICATION",
        "QUIZTONIC_ALLOW_SAME_FAMILY",
        "QUIZTONIC_GENERATION__DEADLINE_S",
        "QUIZTONIC_CORS_ORIGINS",
        "QUIZTONIC_TRACE_CONTENT",
    ):
        assert name in text
    assert "QUIZTONIC_MODELS__GENERATION -> [models] generation" in text
    assert "QUIZTONIC_GENERATION__MAX_CONCURRENCY -> [generation] max_concurrency" in text


def test_migrate_needs_a_yes_and_changes_nothing_without_it(folder: Path) -> None:
    code, output = _run("migrate", stdin="n\n")
    assert code == 0 and "Left as it is" in output
    assert (folder / ".env").read_text() == OLD_ENV
    assert not (folder / "quiztonic.toml").exists()
    assert not list(folder.glob(".env.backup-*"))


def test_migrate_keeps_the_same_effective_settings(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = Settings(_env_file=folder / ".env")
    code, output = _run("migrate", stdin="y\n")
    assert code == 0, output
    assert "SECRETMARKER" not in output
    after = Settings(_env_file=folder / ".env")
    assert after == before
    assert after.models.generation == "mistralai/mistral-small-2603"
    assert after.generation.max_concurrency == 10


def test_migrate_leaves_the_secrets_and_moves_the_settings(folder: Path) -> None:
    _run("migrate", "--yes")
    env = (folder / ".env").read_text()
    assert env == (
        "# OpenRouter key (required)\n"
        f"OPENROUTER_API_KEY={OPENROUTER_VALUE}\n"
        f"QUIZTONIC_API_KEY_HASHES={HASH}\n"
        "\n"
        "# LangSmith\n"
        "LANGSMITH_TRACING=false\n"
        "LANGSMITH_API_KEY=SECRETMARKER\n"
    )
    toml = tomllib.loads((folder / "quiztonic.toml").read_text())
    assert toml == {
        "models": {"generation": "mistralai/mistral-small-2603"},
        "generation": {"max_concurrency": 10},
    }


def test_migrate_keeps_a_private_backup_and_a_private_env(folder: Path) -> None:
    _run("migrate", "--yes")
    [backup] = folder.glob(".env.backup-*")
    assert backup.read_text() == OLD_ENV
    for path in (backup, folder / ".env"):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_a_tidy_env_has_nothing_left_to_do(folder: Path) -> None:
    _run("migrate", "--yes")
    assert _run("check") == (0, "")
    assert _run("migrate") == (0, "")


def test_an_existing_settings_file_is_never_rewritten(folder: Path) -> None:
    toml = folder / "quiztonic.toml"
    toml.write_text("# mine\n[models]\nverification = 'openai/gpt-oss-120b'\n")
    code, output = _run("check")
    text = plain(output)
    # Defaults are still removed; settings of the user's own stay, to be moved by hand.
    assert code == 3
    assert "QUIZTONIC_MODELS__GENERATION (add it to the settings file)" in text
    # A .env value equal to the default still overrides a different value of the settings file.
    assert "QUIZTONIC_MODELS__VERIFICATION (overrides the settings file)" in text
    _run("migrate", "--yes")
    assert toml.read_text() == "# mine\n[models]\nverification = 'openai/gpt-oss-120b'\n"
    env = (folder / ".env").read_text()
    assert "QUIZTONIC_MODELS__GENERATION=" in env and "QUIZTONIC_MODELS__VERIFICATION=" in env
    assert "QUIZTONIC_GENERATION__DEADLINE_S" not in env


def test_unknown_names_and_bad_values_are_reported_and_kept(folder: Path) -> None:
    (folder / ".env").write_text(
        "QUIZTONIC_MODLES__GENERATION=x\nQUIZTONIC_GENERATION__DEADLINE_S=soon\n"
    )
    code, output = _run("check")
    text = plain(output)
    assert code == 0
    assert "QUIZTONIC_MODLES__GENERATION (no such setting)" in text
    assert "QUIZTONIC_GENERATION__DEADLINE_S (invalid value)" in text


def test_the_compose_address_is_left_alone(folder: Path) -> None:
    """compose.yaml reads QUIZTONIC_ADDRESS from .env; it is no setting of the app."""
    (folder / ".env").write_text("QUIZTONIC_ADDRESS=127.0.0.1:\n")
    code, output = _run("check")
    assert code == 0
    assert "QUIZTONIC_ADDRESS" not in plain(output)
    assert (folder / ".env").read_text() == "QUIZTONIC_ADDRESS=127.0.0.1:\n"


def test_former_demo_names_are_renamed_removed_or_moved(folder: Path) -> None:
    (folder / ".env").write_text(
        f"OPENROUTER_API_KEY={OPENROUTER_VALUE}\n"
        "QUIZTONIC_DEMO_ENABLED=true\n"
        "export QUIZTONIC_DEMO__REVIEW_DIR=/somewhere/reviews\n"
    )
    (folder / "quiztonic.toml").write_text("# mine\n")
    code, output = _run("check")
    text = plain(output)
    assert code == 3
    assert "QUIZTONIC_DEMO__REVIEW_DIR -> QUIZTONIC_APP__REVIEW_DIR" in text
    assert "/somewhere" not in text
    _run("migrate", "--yes")
    env = (folder / ".env").read_text()
    # The default goes; the setting of the user's own keeps its value under the new name.
    assert "DEMO" not in env
    assert "export QUIZTONIC_APP__REVIEW_DIR=/somewhere/reviews\n" in env
    assert Settings().app.review_dir == Path("/somewhere/reviews")


def test_a_former_demo_name_moves_to_a_new_settings_file_under_its_new_place(
    folder: Path,
) -> None:
    (folder / ".env").write_text("QUIZTONIC_DEMO__REVIEW_DIR=/somewhere/reviews\n")
    _run("migrate", "--yes")
    toml = tomllib.loads((folder / "quiztonic.toml").read_text())
    assert toml["app"]["review_dir"] == "/somewhere/reviews"
    assert "DEMO" not in (folder / ".env").read_text()


def test_a_value_the_settings_file_cannot_hold_stays_in_env(folder: Path) -> None:
    # TOML has no null: an empty effort that overrides the blind check's `low` stays in .env.
    (folder / ".env").write_text("QUIZTONIC_REASONING__BLIND=\n")
    code, output = _run("check")
    assert code == 0
    assert "QUIZTONIC_REASONING__BLIND (the settings file cannot hold it)" in plain(output)


def test_no_settings_file_means_nothing_moves(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CONFIG_FILE_VARIABLE, "")
    _run("migrate", "--yes")
    assert "QUIZTONIC_MODELS__GENERATION=" in (folder / ".env").read_text()
    assert not (folder / "quiztonic.toml").exists()


def test_a_missing_named_settings_file_is_a_short_error(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CONFIG_FILE_VARIABLE, str(folder / "missing.toml"))
    code, output = _run("check")
    assert code == 2 and "Configuration error" in output and "Traceback" not in output


def test_get_reads_environment_then_env_then_settings_file(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (folder / ".env").write_text("QUIZTONIC_MEMORY__SCOPE=key\n")
    (folder / "quiztonic.toml").write_text(
        "[memory]\nscope = 'instance'\npath = 'elsewhere.sqlite'\nenabled = false\n"
    )
    monkeypatch.setenv("QUIZTONIC_MEMORY__ENABLED", "true")
    # conftest points the memory path at a temporary file; this test reads it from the file.
    monkeypatch.delenv("QUIZTONIC_MEMORY__PATH")
    code, output = _run("get", "memory.path", "memory.scope", "memory.enabled", "web.max_mb")
    assert code == 0
    assert output.splitlines() == ["elsewhere.sqlite", "key", "true", ""]


def test_get_refuses_credentials(folder: Path) -> None:
    code, output = _run("get", "openrouter_api_key")
    assert code == 2 and "SECRETMARKER" not in output


def test_start_sh_reads_no_setting_from_env_but_the_key() -> None:
    # The shell repeats no default and reads .env for the OpenRouter key only (C-68).
    script = (ROOT / "start.sh").read_text()
    assert "cp .env.example" not in script
    assert re.findall(r"\benv_value (\w+)", script) == ["OPENROUTER_API_KEY"]
    assert "quiztonic config migrate" in script and "quiztonic config get" in script
