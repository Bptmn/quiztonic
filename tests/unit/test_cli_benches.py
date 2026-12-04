"""Names of the two measurement benches on the command line (DESIGN C-37)."""

from typer.testing import CliRunner

from quiztonic.cli import app
from tests.support.cli import command, command_names, option_names, plain


def test_top_level_lists_the_quality_and_reading_benches_only() -> None:
    visible = command_names(app)
    assert {"quality", "reading"} <= visible
    assert not visible & {"bench", "eval", "benchmark"}
    assert command(app, "bench").hidden and command(app, "bench").deprecated
    assert command(app, "eval").hidden and command(app, "benchmark").hidden


def test_quality_bench_runs_and_compares_and_reading_bench_checks() -> None:
    quality = command_names(app, "quality")
    assert {"run", "compare", "estimate", "fetch", "verify"} <= quality
    assert "check" not in quality  # reading the files belongs to the reading bench
    assert command_names(app, "reading") == {"check"}


def test_former_bench_name_still_reaches_every_command() -> None:
    assert command_names(app, "bench") == command_names(app, "quality")
    assert command(app, "bench", "check").hidden  # reachable, no longer listed
    assert "--update" in option_names(app, "bench", "check")


def test_retired_eval_points_to_the_quality_bench() -> None:
    result = CliRunner().invoke(app, ["eval", "--suite", "mini", "--repeat", "3"])
    assert result.exit_code == 2
    assert "quiztonic quality run --tier smoke" in plain(result.output)


def test_retired_model_benchmark_points_to_quality_compare() -> None:
    result = CliRunner().invoke(app, ["benchmark", "--task", "generation", "--budget-usd", "1"])
    assert result.exit_code == 2
    assert "quiztonic quality compare" in plain(result.output)
