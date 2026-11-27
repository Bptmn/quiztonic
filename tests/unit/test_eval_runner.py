import json
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
import yaml

import evals.langsmith_experiment as ls_module
from evals.report import SuiteReport
from evals.runner import load_manifest, run_suite
from quiztonic.config import Settings
from quiztonic.llm.port import StructuredModel
from tests.graph.conftest import SECTIONS, markdown_course
from tests.graph.test_graph import always_invalid_quote, always_pass
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel
from tests.support.service import CostedEmbeddings, CostedModel, build_service

TODAY = date(2026, 11, 27)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


@pytest.fixture
def datasets(tmp_path: Path) -> Path:
    """A one-document ``mini`` suite built from the fixture course."""
    suite_dir = tmp_path / "datasets" / "mini"
    suite_dir.mkdir(parents=True)
    (suite_dir / "course.md").write_text(markdown_course(SECTIONS), encoding="utf-8")
    manifest = [
        {
            "id": "course-fr",
            "path": "course.md",
            "format": "markdown",
            "language": "fr",
            "license": "CC0-1.0 (written for QuizTonic)",
            "source_url": None,
            "options": {"count": 2, "types": {"single": 0.5, "multiple": 0.5}},
        }
    ]
    (suite_dir / "manifest.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return tmp_path / "datasets"


def _judge() -> StructuredModel:
    return CostedModel("test/judge", always_pass, "judge")


async def _run(
    settings: Settings, datasets: Path, out: Path, *, gen: Any = None, **kwargs: Any
) -> SuiteReport:
    from tests.graph.test_graph import always_valid

    service = build_service(settings, gen=gen or always_valid)
    return await run_suite(
        "mini",
        service,
        _judge(),
        out,
        settings=settings,
        embeddings=CostedEmbeddings(),
        datasets_dir=datasets,
        today=TODAY,
        **kwargs,
    )


async def test_run_suite_writes_json_and_markdown(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    out = tmp_path / "results"
    report = await _run(settings, datasets, out)

    stem = f"2026-11-27_{report.config_hash}"
    assert len(report.config_hash) == 8
    assert {p.name for p in out.iterdir()} == {f"{stem}.json", f"{stem}.md"}

    raw = (out / f"{stem}.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    assert raw == json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    assert data["judge_calibrated"] is False
    assert set(data["averages"]) >= {"citations_valid", "delivery_rate", "coverage"}
    assert data["averages"]["delivery_rate"] == 1.0
    assert data["models"]["generation"] == settings.models.generation
    assert set(data["prompt_versions"]) == {
        "generation",
        "verification",
        "judge",
        "difficulty_rubric",
    }
    assert data["latency_p50_s"] >= 0 and data["latency_p95_s"] >= data["latency_p50_s"]
    document = data["documents"][0]
    assert document["delivered"] == 2 and document["judged"] == 2
    assert document["judge"]["key_exact"] == 1.0
    assert document["metrics"]["citations_valid"] == 1.0
    assert data["judge_cost_usd"] > 0 and data["total_cost_usd"] > data["generation_cost_usd"]

    markdown = (out / f"{stem}.md").read_text(encoding="utf-8")
    assert "juge non calibré" in markdown.lower()
    assert "Rejets par raison" in markdown


async def test_failing_document_is_recorded_and_does_not_abort(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    out = tmp_path / "results"
    report = await _run(settings, datasets, out, gen=always_invalid_quote)
    document = report.documents[0]
    assert document.error == "no_valid_question" and document.delivered == 0
    assert document.requested == 2 and document.metrics["delivery_rate"] == 0.0
    assert document.judged == 0
    assert report.totals.delivered == 0 and report.totals.requested == 2
    assert report.totals.rejections.get("citation_not_found", 0) > 0 or document.attempts == 0
    assert len(list(out.glob("*.json"))) == 1


async def test_rejections_by_reason_are_aggregated(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    from tests.graph.test_graph import valid_except_in

    # The first passage always yields an invalid quote, other passages are fine.
    report = await _run(settings, datasets, tmp_path / "r", gen=valid_except_in({"p-0001"}))
    document = report.documents[0]
    assert report.totals.first_pass_rejections == document.first_pass_rejections
    assert report.totals.rejections == document.rejections
    assert report.totals.attempts == document.attempts >= document.delivered


async def test_judge_error_is_counted_not_fatal(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    from evals.runner import run_suite as run
    from quiztonic.llm.port import ModelOutputError
    from tests.graph.test_graph import always_valid

    judge = ScriptedStructuredModel("test/judge", lambda *_: ModelOutputError("bad"))
    report = await run(
        "mini",
        build_service(settings, gen=always_valid),
        judge,
        tmp_path / "r",
        settings=settings,
        embeddings=FakeEmbeddings(),
        datasets_dir=datasets,
        today=TODAY,
    )
    document = report.documents[0]
    assert document.delivered == 2 and document.judged == 0 and document.judge_errors == 2
    assert document.judge == {}


def test_load_manifest_resolves_options(datasets: Path) -> None:
    (entry,) = load_manifest("mini", datasets)
    assert entry.id == "course-fr" and entry.options.count == 2
    assert entry.options.type_counts() == {"single": 1, "multiple": 1}


def test_shipped_mini_manifest_is_valid() -> None:
    entries = load_manifest("mini")
    assert [e.language for e in entries].count("fr") == 2
    assert sorted(e.format for e in entries) == ["markdown", "pdf", "pdf", "text"]
    for entry in entries:
        assert 8 <= entry.options.count <= 10
        assert entry.source_url is None and "CC0" in entry.license
    assert sum(e.options.type_counts()["multiple"] > 0 for e in entries) >= 2


async def test_langsmith_experiment_runs_target_and_evaluators(
    settings: Settings, datasets: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = MagicMock()
    client.has_dataset.return_value = False
    captured: dict[str, Any] = {}

    async def fake_aevaluate(
        target: Callable[[dict[str, Any]], Awaitable[dict[str, Any]]], **kwargs: Any
    ) -> None:
        captured.update(kwargs)
        inputs = client.create_examples.call_args.kwargs["inputs"]
        for example in inputs:
            outputs = await target(example)
            for evaluator in kwargs["evaluators"]:
                captured.setdefault("scores", []).append(evaluator(outputs))

    monkeypatch.setattr(ls_module, "aevaluate", fake_aevaluate)
    report = await _run(settings, datasets, tmp_path / "r", langsmith_client=client)

    assert captured["experiment_prefix"] == f"mini-{report.config_hash}"
    assert captured["max_concurrency"] == 0
    assert client.create_dataset.called
    assert report.documents[0].delivered == 2
    keys = {r["key"] for scores in captured["scores"] for r in scores["results"]}
    assert {"delivery_rate", "citations_valid", "judge_key_exact"} <= keys


async def test_run_suite_without_judge_skips_judging(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    from tests.graph.test_graph import always_valid

    out = tmp_path / "results"
    report = await run_suite(
        "mini",
        build_service(settings, gen=always_valid),
        None,
        out,
        settings=settings,
        embeddings=CostedEmbeddings(),
        datasets_dir=datasets,
        today=TODAY,
    )
    document = report.documents[0]
    assert document.delivered == 2
    assert document.judged == 0 and document.judge == {} and document.judge_cost_usd == 0.0
    assert report.judge_skipped is True
    assert report.judge_averages == {} and report.judge_cost_usd == 0.0
    # A run without judge never overwrites the judged report of the same configuration.
    stem = f"2026-11-27_{report.config_hash}_nojudge"
    assert {p.name for p in out.iterdir()} == {f"{stem}.json", f"{stem}.md"}
    markdown = (out / f"{stem}.md").read_text(encoding="utf-8")
    assert "Juge non exécuté (--no-judge)" in markdown


async def test_run_suite_with_judge_is_not_marked_skipped(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    report = await _run(settings, datasets, tmp_path / "r")
    assert report.judge_skipped is False


def test_eval_cli_no_judge_flag_disables_the_judge(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    import evals.runner as runner_module
    import quiztonic.cli as cli_module

    captured: dict[str, Any] = {}

    async def fake_run_eval(suite: str, out: Path, settings: Any, **kwargs: Any) -> Path:
        captured.update(kwargs, suite=suite, out=out)
        return out / "report.md"

    monkeypatch.setattr(runner_module, "run_eval", fake_run_eval)
    monkeypatch.setattr(cli_module, "_eval_settings", lambda: object())
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)

    result = CliRunner().invoke(
        cli_module.app, ["eval", "--suite", "mini", "--no-judge", "--no-langsmith"]
    )
    assert result.exit_code == 0, result.output
    assert captured["use_judge"] is False and captured["use_langsmith"] is False

    captured.clear()
    result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--no-langsmith"])
    assert result.exit_code == 0, result.output
    assert captured["use_judge"] is True


def test_config_hash_follows_the_difficulty_rubric(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quiztonic.generation.generator as generator
    from evals.runner import config_hash

    before = config_hash(settings)
    monkeypatch.setitem(generator.DIFFICULTY_DEFINITIONS, "hard", "something else")
    after_definition = config_hash(settings)
    monkeypatch.setattr(generator, "EASY_MULTIPLE_NOTE", "another note")
    after_note = config_hash(settings)
    assert len({before, after_definition, after_note}) == 3


async def test_report_stem_marks_runs_without_judge(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    from evals.report import report_stem

    report = await _run(settings, datasets, tmp_path / "r")
    assert report_stem(report) == f"2026-11-27_{report.config_hash}"
    skipped = report.model_copy(update={"judge_skipped": True})
    assert report_stem(skipped) == f"2026-11-27_{report.config_hash}_nojudge"
