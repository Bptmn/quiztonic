"""Names of the two measurement benches on the command line (C-37)."""

import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from quiztonic.cli import app
from tests.support.cli import command_names, plain


def test_top_level_lists_the_quality_and_reading_benches() -> None:
    assert {"quality", "reading"} <= command_names(app)


def test_quality_bench_runs_and_compares_and_reading_bench_checks() -> None:
    quality = command_names(app, "quality")
    assert {"run", "compare", "estimate", "fetch", "verify"} <= quality
    assert "check" not in quality  # reading the files belongs to the reading bench
    assert command_names(app, "reading") == {"check"}


@pytest.mark.parametrize(
    "args",
    [
        ["bench", "verify"],  # former name of `quality`
        ["quality", "check"],  # former `bench check`, now `reading check`
        ["eval", "--suite", "mini"],  # retired eval suites
        ["benchmark", "--task", "generation"],  # retired model comparison
    ],
    ids=["bench", "quality-check", "eval", "benchmark"],
)
def test_the_former_names_are_gone(args: list[str]) -> None:
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 2  # Typer's usage error: no such command
    assert "No such command" in plain(result.output)


def test_the_former_make_targets_are_gone() -> None:
    makefile = (Path(__file__).resolve().parents[2] / "Makefile").read_text(encoding="utf-8")
    targets = set(re.findall(r"^([a-z][\w-]*):", makefile, re.MULTILINE))
    assert {"quality-smoke", "reading-check", "reading-fetch"} <= targets
    former = {"eval", "corpus", "corpus-check", "bench-fetch", "bench-verify", "bench-check"}
    former |= {"bench-estimate", "bench-smoke", "bench-dev", "bench-test", "bench-compare"}
    assert not targets & former
    assert "deprecated" not in makefile
