"""CLI commands never trace unless given ``--langsmith`` (DESIGN section 14).

Every test runs with ``LANGSMITH_TRACING=true`` and a key in the environment, as in Baptiste's
``.env`` loaded by the make targets. The commands' paid work is replaced by a few model calls
made the way the tools make them (LangChain runnables outside any quiz), each of which becomes
a root trace when nothing stops it.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import typer
import yaml
from langchain_core.runnables import RunnableLambda
from typer.testing import CliRunner

import evals.bench.run as bench_run_module
import evals.replay as replay_module
import evals.runner as runner_module
import quiztonic.cli as cli_module
import quiztonic.observability.logging as logging_module
import quiztonic.wiring as wiring_module
from evals.runner import run_suite
from quiztonic.config import Settings
from tests.graph.test_graph import always_pass
from tests.support.service import CostedEmbeddings, TracedModel, build_service
from tests.support.tracing import capture_runs

CALLS = 3


async def model_calls() -> None:
    """Three model calls as the replay tools make them, outside any quiz."""
    for k in range(CALLS):
        await RunnableLambda(lambda x: x, name="model-call").ainvoke(
            k, config={"tags": ["task:verification"]}
        )


@pytest.fixture(autouse=True)
def quiet(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)
    monkeypatch.setattr(logging_module, "configure_logging", lambda: None)
    monkeypatch.setattr(cli_module, "_eval_settings", lambda: settings)


@pytest.fixture
def fake_eval(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    captured: dict[str, Any] = {}

    async def run_eval(suite: str, out: Path, settings: Settings, **kwargs: Any) -> Path:
        captured.update(kwargs)
        await model_calls()
        return out / "report.md"

    monkeypatch.setattr(runner_module, "run_eval", run_eval)
    return captured


async def test_model_calls_trace_by_default_with_the_env_on() -> None:
    """The control: without the CLI guard, each call is its own trace."""
    with capture_runs(from_env=True) as client:
        await model_calls()
    assert len(client.roots()) == CALLS


@pytest.mark.parametrize("flag", [[], ["--no-langsmith"]])
def test_eval_sends_no_run_without_langsmith(fake_eval: dict[str, Any], flag: list[str]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", *flag])
    assert result.exit_code == 0, result.output
    assert client.created == []
    assert fake_eval["use_langsmith"] is False  # and no experiment upload


def test_eval_with_langsmith_traces_and_uploads(fake_eval: dict[str, Any]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--langsmith"])
    assert result.exit_code == 0, result.output
    assert len(client.created) == CALLS
    assert fake_eval["use_langsmith"] is True


def test_langsmith_without_a_key_is_refused(fake_eval: dict[str, Any]) -> None:
    with capture_runs() as client:  # tests/conftest.py removed LANGSMITH_API_KEY
        result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--langsmith"])
    assert result.exit_code == 2
    assert "LANGSMITH_API_KEY" in result.output
    assert fake_eval == {} and client.created == []


def test_bench_subcommands_send_no_run_without_langsmith(monkeypatch: pytest.MonkeyPatch) -> None:
    async def run_tier(*args: Any, **kwargs: Any) -> list[Path]:
        assert kwargs["use_langsmith"] is False
        await model_calls()
        return []

    monkeypatch.setattr(bench_run_module, "run_tier", run_tier)
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(
            cli_module.app, ["bench", "run", "--tier", "smoke", "--budget-usd", "0.2"]
        )
    assert result.exit_code == 0, result.output
    assert client.created == []


@pytest.fixture
def fake_replay(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    """``replay-verifier`` up to its model calls, then a clean stop."""

    @asynccontextmanager
    async def open_wiring(settings: Settings) -> AsyncIterator[object]:
        async def current() -> object:
            return SimpleNamespace(ok=True, errors=[])

        yield SimpleNamespace(
            catalog=SimpleNamespace(current=current),
            models=SimpleNamespace(verification=None),
            embeddings=None,
        )

    async def run_replay(**kwargs: Any) -> object:
        await model_calls()
        raise typer.Exit(code=0)

    monkeypatch.setattr(wiring_module, "open_wiring", open_wiring)
    monkeypatch.setattr(replay_module, "run_replay", run_replay)
    source = tmp_path / "run.json"
    source.write_text("{}", encoding="utf-8")
    return ["replay-verifier", "--from", str(source), "--model", "x/y", "--budget-usd", "1"]


def test_replay_sends_no_run_without_langsmith(fake_replay: list[str]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, fake_replay)
    assert result.exit_code == 0, result.output
    assert client.created == []


def test_replay_with_langsmith_is_one_trace_per_command(fake_replay: list[str]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, [*fake_replay, "--langsmith"])
    assert result.exit_code == 0, result.output
    roots = client.roots()
    assert [run["name"] for run in roots] == ["replay-verifier"]
    assert roots[0]["inputs"] == {"model": "x/y", "suite": "mini", "sources": ["run.json"]}
    assert client.trace_ids() == {str(roots[0]["id"])}
    assert len(client.created) == CALLS + 1


async def test_eval_trace_is_one_per_document_with_its_quiz_and_judge(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    """What ``--langsmith`` gives on eval and bench runs: one trace per document."""
    manifest = datasets / "mini" / "manifest.yaml"
    entries = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    manifest.write_text(yaml.safe_dump([*entries, {**entries[0], "id": "course-bis"}]))
    judge = TracedModel("test/judge", always_pass, "judge")

    with capture_runs() as client:
        report = await run_suite(
            "mini",
            build_service(settings, traced=True),
            judge,
            tmp_path,
            settings=settings,
            embeddings=CostedEmbeddings(),
            datasets_dir=datasets,
            today=date(2026, 12, 4),
        )

    assert [d.delivered for d in report.documents] == [2, 2]
    roots = client.roots()
    assert [run["name"] for run in roots] == ["eval_document", "eval_document"]
    assert [run["inputs"]["document_id"] for run in roots] == ["course-fr", "course-bis"]
    assert client.trace_ids() == {str(run["id"]) for run in roots}
    for root in roots:
        in_trace = [r for r in client.created if str(r["trace_id"]) == str(root["id"])]
        names = {r["name"] for r in in_trace}
        assert {"quiz_generation", "judge", "test/judge"} <= names
    assert "task:judge" in client.tags()
    ended = next(u for u in client.updated if str(u["run_id"]) == str(roots[0]["id"]))
    assert set(ended["outputs"]) == {"delivered", "requested", "error", "cost_usd"}
