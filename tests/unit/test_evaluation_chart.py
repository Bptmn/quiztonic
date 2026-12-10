"""The chart of EVALUATION.md is the one its script draws from the recorded comparison."""

import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "make_evaluation_chart", ROOT / "scripts/make_evaluation_chart.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_committed_chart_matches_the_recorded_comparison() -> None:
    script = _script()
    expected = script.render(script.read_systems())
    committed = (ROOT / "docs/images/evaluation-chart.svg").read_text(encoding="utf-8")
    assert committed == expected, "run: uv run python scripts/make_evaluation_chart.py"


def test_chart_reads_the_published_figures() -> None:
    systems = {s.name: s for s in _script().read_systems()}
    assert systems["QuizTonic"].compliant == 182
    assert systems["Opus 5.5 alone"].compliant == 160
    assert systems["QuizTonic"].coverage == 94.0
