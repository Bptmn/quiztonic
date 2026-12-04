"""Names of the two measurement benches on the command line (DESIGN C-37)."""

import typer
from typer.core import TyperGroup
from typer.testing import CliRunner

from quiztonic.cli import app


def _group(*path: str) -> TyperGroup:
    """The command group of ``quiztonic <path>`` (asserted on directly: help text depends on
    the terminal, with ANSI codes and wrapping in CI)."""
    group = typer.main.get_command(app)
    for name in path:
        assert isinstance(group, TyperGroup)
        group = group.commands[name]
    assert isinstance(group, TyperGroup)
    return group


def _visible(*path: str) -> set[str]:
    return {name for name, cmd in _group(*path).commands.items() if not cmd.hidden}


def test_top_level_lists_the_quality_and_reading_benches_only() -> None:
    visible = _visible()
    assert {"quality", "reading"} <= visible
    assert not visible & {"bench", "eval", "benchmark"}
    hidden = _group().commands
    assert hidden["bench"].hidden and hidden["bench"].deprecated
    assert hidden["eval"].hidden and hidden["benchmark"].hidden


def test_quality_bench_runs_and_compares_and_reading_bench_checks() -> None:
    quality = _visible("quality")
    assert {"run", "compare", "estimate", "fetch", "verify"} <= quality
    assert "check" not in quality  # reading the files belongs to the reading bench
    assert _visible("reading") == {"check"}


def test_former_bench_name_still_reaches_every_command() -> None:
    bench = _group("bench").commands
    assert {"run", "compare", "check"} <= set(bench)
    assert "update" in {param.name for param in bench["check"].params}
    assert set(bench) == set(_group("quality").commands)


def test_retired_eval_points_to_the_quality_bench() -> None:
    result = CliRunner().invoke(app, ["eval", "--suite", "mini", "--repeat", "3"])
    assert result.exit_code == 2
    assert "quiztonic quality run --tier smoke" in result.output


def test_retired_model_benchmark_points_to_quality_compare() -> None:
    result = CliRunner().invoke(app, ["benchmark", "--task", "generation", "--budget-usd", "1"])
    assert result.exit_code == 2
    assert "quiztonic quality compare" in result.output
