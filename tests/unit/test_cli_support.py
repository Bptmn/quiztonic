"""The CLI test helpers read the command tree, not the terminal (tests/support/cli.py)."""

import pytest
from typer.testing import CliRunner

from quiztonic.cli import app
from tests.support.cli import command_names, option_names, plain


def test_command_names_follow_the_click_tree() -> None:
    assert {"quality", "reading", "hash-key"} <= command_names(app)
    assert {"run", "compare"} <= command_names(app, "quality")
    assert command_names(app, "reading") == {"check"}


def test_option_names_include_the_negative_forms() -> None:
    assert {"--dataset", "--update", "--no-update"} <= option_names(app, "reading", "check")
    assert option_names(app, "hash-key") == {"--plain"}


def test_an_unknown_command_path_fails_with_its_name() -> None:
    with pytest.raises(AssertionError, match="no command 'nope'"):
        command_names(app, "nope")
    with pytest.raises(AssertionError, match="not a command group"):
        command_names(app, "hash-key")


def test_plain_drops_styling_borders_and_wrapping() -> None:
    boxed = (
        "\x1b[31m╭─ Error ──────────────╮\x1b[0m\n"
        "│ use quiztonic quality │\n"
        "│ run --tier smoke      │\n"
        "╰───────────────────────╯\n"
    )
    assert plain(boxed) == "Error use quiztonic quality run --tier smoke"


def test_plain_reads_a_real_usage_error() -> None:
    result = CliRunner().invoke(app, ["no-such-command"])
    assert result.exit_code == 2
    assert "No such command 'no-such-command'" in plain(result.output)
