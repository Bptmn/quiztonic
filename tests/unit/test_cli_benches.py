"""Names of the two measurement benches on the command line (DESIGN C-37)."""

import re

from typer.testing import CliRunner

from quiztonic.cli import app


def _commands(*args: str) -> set[str]:
    """Command names listed by ``--help`` (Rich box rows start with ``│ <name> ``)."""
    result = CliRunner().invoke(app, [*args, "--help"], env={"COLUMNS": "200", "NO_COLOR": "1"})
    assert result.exit_code == 0, result.output
    return set(re.findall(r"^│ ([a-z][a-z-]*)\s", result.output, flags=re.MULTILINE))


def test_top_level_lists_the_quality_and_reading_benches_only() -> None:
    commands = _commands()
    assert {"quality", "reading"} <= commands
    assert not commands & {"bench", "eval", "benchmark"}


def test_quality_bench_runs_and_compares_and_reading_bench_checks() -> None:
    quality = _commands("quality")
    assert {"run", "compare", "estimate", "fetch", "verify"} <= quality
    assert "check" not in quality  # reading the files belongs to the reading bench
    assert _commands("reading") == {"check"}


def test_former_bench_name_still_reaches_every_command() -> None:
    result = CliRunner().invoke(app, ["bench", "check", "--help"])
    assert result.exit_code == 0, result.output
    assert "--update" in result.output
    assert {"run", "compare"} <= _commands("bench")


def test_retired_eval_points_to_the_quality_bench() -> None:
    result = CliRunner().invoke(app, ["eval", "--suite", "mini", "--repeat", "3"])
    assert result.exit_code == 2
    assert "quiztonic quality run --tier smoke" in result.output


def test_retired_model_benchmark_points_to_quality_compare() -> None:
    result = CliRunner().invoke(app, ["benchmark", "--task", "generation", "--budget-usd", "1"])
    assert result.exit_code == 2
    assert "quiztonic quality compare" in result.output
