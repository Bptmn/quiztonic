"""``quiztonic quality publish``: a recorded run mirrored into a LangSmith experiment.

Built from versioned run files, so the tests read real reports; the LangSmith endpoint is
mocked with respx and nothing is ever generated.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from typer.testing import CliRunner

from evals.bench.publish import (
    UPLOAD_PATH,
    experiment_body,
    experiment_url,
    row_id,
    web_origin,
)
from evals.bench.run import load_run
from quiztonic.cli import app
from tests.support.cli import plain
from tests.support.tracing import capture_runs

RUNS = Path(__file__).resolve().parents[2] / "evals" / "results" / "bench-v1" / "runs"
HEDGE = RUNS / "2026-12-07_dev_801e2fcf_nojudge.json"
REFERENCE = RUNS / "2026-12-07_dev_47c6db2c_nojudge.json"
EU = "https://eu.api.smith.langchain.com"


def _body(path: Path) -> dict[str, Any]:
    return experiment_body(load_run(path), path)


def test_one_row_per_document_with_stable_ids_across_runs() -> None:
    hedge, reference = _body(HEDGE), _body(REFERENCE)
    run = load_run(HEDGE)
    assert len(hedge["results"]) == len(run.report.documents) == 16
    ids = [row["row_id"] for row in hedge["results"]]
    assert len(set(ids)) == 16
    # Same bench documents, same examples: the comparison view lines the runs up.
    assert ids == [row["row_id"] for row in reference["results"]]
    assert ids[0] == row_id(run, run.report.documents[0].id)
    assert hedge["dataset_name"] == reference["dataset_name"] == "quiztonic-bench-v1-dev"
    assert hedge["experiment_name"] == HEDGE.stem


def test_rows_carry_scores_counts_and_questions_but_no_document_text() -> None:
    body = _body(HEDGE)
    document = load_run(HEDGE).report.documents[0]
    row = body["results"][0]
    assert row["inputs"] == {
        "document": document.id,
        "language": document.language,
        "format": document.format,
        "requested": document.requested,
    }
    scores = {score["key"]: score["score"] for score in row["evaluation_scores"]}
    assert scores["delivered"] == document.delivered
    assert scores["coverage"] == pytest.approx(document.metrics["coverage"], abs=1e-4)
    # LangSmith takes 4 decimals at most: dollars go in thousandths.
    assert scores["cost_musd"] == pytest.approx(document.metrics["cost_usd"] * 1000, abs=1e-4)
    assert "cost_usd" not in scores
    questions = row["actual_outputs"]["questions"]
    assert len(questions) == document.delivered
    assert set(questions[0]) == {"id", "type", "difficulty", "stem", "options", "correct_indices"}
    assert row["run_metadata"]["config_hash"] == "801e2fcf"
    assert body["experiment_metadata"]["config_hash"] == "801e2fcf"
    summary = {score["key"] for score in body["summary_experiment_scores"]}
    assert {"delivery_rate", "latency_p95_s", "total_cost_musd"} <= summary
    every = [*body["summary_experiment_scores"]]
    every += [score for row in body["results"] for score in row["evaluation_scores"]]
    assert all(round(score["score"], 4) == score["score"] for score in every)


def test_row_times_fall_in_the_experiment_window_and_keep_the_latencies() -> None:
    body = _body(HEDGE)
    start = datetime.fromisoformat(body["experiment_start_time"])
    end = datetime.fromisoformat(body["experiment_end_time"])
    for row, document in zip(body["results"], load_run(HEDGE).report.documents, strict=True):
        row_start = datetime.fromisoformat(row["start_time"])
        row_end = datetime.fromisoformat(row["end_time"])
        assert start <= row_start < row_end <= end
        assert (row_end - row_start).total_seconds() == pytest.approx(document.latency_s)


def test_the_body_is_json_and_names_no_secret_field() -> None:
    text = json.dumps(_body(HEDGE))
    assert "api_key" not in text and "lsv2" not in text


def test_web_origin_and_experiment_url() -> None:
    assert web_origin(EU) == "https://eu.smith.langchain.com"
    assert web_origin("https://api.smith.langchain.com/") == "https://smith.langchain.com"
    response = {"dataset": {"tenant_id": "t-1", "id": "d-1"}, "experiment": {"id": "e-1"}}
    assert experiment_url(EU, response) == (
        "https://eu.smith.langchain.com/o/t-1/datasets/d-1/compare?selectedSessions=e-1"
    )


def _invoke(*args: str) -> Any:
    return CliRunner().invoke(app, ["quality", "publish", *args])


@pytest.fixture
def langsmith_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGSMITH_API_KEY", "lsv2-test-not-a-key")
    monkeypatch.setenv("LANGSMITH_ENDPOINT", EU)


@respx.mock(assert_all_called=False)
def test_dry_run_sends_nothing_and_counts_the_traces(
    respx_mock: respx.MockRouter, langsmith_env: None
) -> None:
    route = respx_mock.route(host="eu.api.smith.langchain.com")
    result = _invoke(str(HEDGE), str(REFERENCE))
    assert result.exit_code == 0, result.output
    assert "Dry run: 32 traces would be sent" in plain(result.output)
    assert not route.called


def test_sending_needs_the_langsmith_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    result = _invoke(str(HEDGE), "--yes")
    assert result.exit_code == 2
    assert "needs LANGSMITH_API_KEY" in plain(result.output)


@respx.mock
def test_yes_uploads_each_run_and_prints_its_url(
    respx_mock: respx.MockRouter, langsmith_env: None
) -> None:
    respx_mock.get(f"{EU}/api/v1/sessions").mock(return_value=httpx.Response(200, json=[]))
    upload = respx_mock.post(f"{EU}{UPLOAD_PATH}").mock(
        return_value=httpx.Response(
            200, json={"dataset": {"tenant_id": "t-1", "id": "d-1"}, "experiment": {"id": "e-1"}}
        )
    )
    result = _invoke(str(HEDGE), "--yes")
    assert result.exit_code == 0, result.output
    assert upload.call_count == 1
    request = upload.calls.last.request
    assert request.headers["x-api-key"] == "lsv2-test-not-a-key"
    assert json.loads(request.content)["experiment_name"] == HEDGE.stem
    assert "https://eu.smith.langchain.com/o/t-1/datasets/d-1/compare" in plain(result.output)


@respx.mock
def test_an_experiment_already_in_langsmith_is_refused(
    respx_mock: respx.MockRouter, langsmith_env: None
) -> None:
    respx_mock.get(f"{EU}/api/v1/sessions").mock(
        return_value=httpx.Response(200, json=[{"id": "e-0", "name": HEDGE.stem}])
    )
    upload = respx_mock.post(f"{EU}{UPLOAD_PATH}")
    result = _invoke(str(HEDGE), "--yes")
    assert result.exit_code == 2
    assert "already exists" in plain(result.output)
    assert not upload.called


@respx.mock(assert_all_called=False)
def test_publish_sends_no_trace_and_calls_no_model(
    respx_mock: respx.MockRouter, langsmith_env: None
) -> None:
    with capture_runs(from_env=True) as client:  # LANGSMITH_TRACING=true, as in .env
        result = _invoke(str(HEDGE))
    assert result.exit_code == 0, result.output
    assert client.created == []
