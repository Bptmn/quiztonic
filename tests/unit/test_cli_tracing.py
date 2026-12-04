"""CLI commands never trace unless given ``--langsmith`` (DESIGN section 14).

Every test runs with ``LANGSMITH_TRACING=true`` and a key in the environment, as in Baptiste's
``.env`` loaded by the make targets. The commands' paid work is replaced by a few model calls
made the way the tools make them (LangChain runnables outside any quiz), each of which becomes
a root trace when nothing stops it.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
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
import quiztonic.cli as cli_module
import quiztonic.observability.logging as logging_module
import quiztonic.wiring as wiring_module
from evals.runner import _Evaluator, load_manifest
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


QUALITY_RUN = ["quality", "run", "--tier", "smoke", "--budget-usd", "0.2"]


@pytest.fixture
def fake_run(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """``quiztonic quality run`` with its paid work replaced by a few model calls."""
    captured: dict[str, Any] = {}

    async def run_tier(*args: Any, **kwargs: Any) -> list[Path]:
        captured.update(kwargs)
        await model_calls()
        return []

    monkeypatch.setattr(bench_run_module, "run_tier", run_tier)
    return captured


async def test_model_calls_trace_by_default_with_the_env_on() -> None:
    """The control: without the CLI guard, each call is its own trace."""
    with capture_runs(from_env=True) as client:
        await model_calls()
    assert len(client.roots()) == CALLS


@pytest.mark.parametrize("flag", [[], ["--no-langsmith"]])
def test_quality_run_sends_no_run_without_langsmith(
    fake_run: dict[str, Any], flag: list[str]
) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, [*QUALITY_RUN, *flag])
    assert result.exit_code == 0, result.output
    assert client.created == []
    assert fake_run["use_judge"] is False and fake_run["repeat"] == 1


def test_quality_run_with_langsmith_traces(fake_run: dict[str, Any]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, [*QUALITY_RUN, "--langsmith"])
    assert result.exit_code == 0, result.output
    assert len(client.created) == CALLS


def test_langsmith_without_a_key_is_refused(fake_run: dict[str, Any]) -> None:
    with capture_runs() as client:  # tests/conftest.py removed LANGSMITH_API_KEY
        result = CliRunner().invoke(cli_module.app, [*QUALITY_RUN, "--langsmith"])
    assert result.exit_code == 2
    assert "LANGSMITH_API_KEY" in result.output
    assert fake_run == {} and client.created == []


def test_deprecated_bench_alias_sends_no_run_without_langsmith(fake_run: dict[str, Any]) -> None:
    with capture_runs(from_env=True) as client:
        result = CliRunner().invoke(cli_module.app, ["bench", *QUALITY_RUN[1:]])
    assert result.exit_code == 0, result.output
    assert client.created == []
    assert fake_run["use_judge"] is False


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
    assert roots[0]["inputs"] == {"model": "x/y", "suite": "bench-v1", "sources": ["run.json"]}
    assert client.trace_ids() == {str(roots[0]["id"])}
    assert len(client.created) == CALLS + 1


async def test_quality_run_trace_is_one_per_document_with_its_quiz_and_judge(
    settings: Settings, datasets: Path
) -> None:
    """What ``--langsmith`` gives on quality bench runs: one trace per document."""
    manifest = datasets / "mini" / "manifest.yaml"
    entries = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    manifest.write_text(yaml.safe_dump([*entries, {**entries[0], "id": "course-bis"}]))
    judge = TracedModel("test/judge", always_pass, "judge")

    evaluate = _Evaluator(
        service=build_service(settings, traced=True),
        judge=judge,
        settings=settings,
        embeddings=CostedEmbeddings(),
        suite_dir=datasets / "mini",
    )

    with capture_runs() as client:
        documents = [await evaluate(entry) for entry in load_manifest("mini", datasets)]

    assert [d.delivered for d in documents] == [2, 2]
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
