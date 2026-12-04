import json
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
import yaml

import evals.langsmith_experiment as ls_module
from evals.report import CALIBRATED_JUDGE, SuiteReport, build_report, judge_is_calibrated
from evals.runner import DATASETS_DIR, load_manifest, run_suite
from quiztonic.config import Settings
from quiztonic.llm.catalog import CatalogCheck
from quiztonic.llm.port import StructuredModel
from tests.graph.test_graph import always_invalid_quote, always_pass
from tests.support.fakes import FakeEmbeddings, ScriptedStructuredModel
from tests.support.service import CostedEmbeddings, CostedModel, build_service

TODAY = date(2026, 11, 27)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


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
    # The default judge, reasoning and judge.md are the calibrated configuration.
    assert data["judge_calibrated"] is True
    assert set(data["averages"]) >= {"citations_valid", "delivery_rate", "coverage"}
    assert data["averages"]["delivery_rate"] == 1.0
    assert data["models"]["generation"] == settings.models.generation
    assert data["reasoning"] == {
        "generation": None,
        "verification": None,
        "judge": None,
        "blind": "low",
    }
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
    assert "juge calibré pour la clé exacte et la fidélité" in markdown.lower()
    assert "## Juge (calibré : clé exacte, fidélité)" in markdown
    assert "Rejets par raison" in markdown
    assert (
        "- Raisonnement : generation = défaut du modèle, verification = défaut du modèle, "
        "judge = défaut du modèle" in markdown
    )


async def test_failing_document_is_recorded_and_does_not_abort(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    out = tmp_path / "results"
    report = await _run(settings, datasets, out, gen=always_invalid_quote)
    document = report.documents[0]
    assert document.error == "no_valid_question" and document.delivered == 0
    assert document.requested == 2 and document.metrics["delivery_rate"] == 0.0
    assert document.judged == 0
    # The rejected attempts of a failed document stay in the report.
    assert document.slots and all(s.history for s in document.slots)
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


def test_only_the_calibrated_judge_configuration_is_marked_calibrated() -> None:
    model, reasoning, prompt = CALIBRATED_JUDGE
    models = {"generation": "anthropic/x", "judge": model}
    assert judge_is_calibrated(models, {"judge": reasoning}, {"judge": prompt})
    assert judge_is_calibrated(models, {}, {"judge": prompt})
    assert not judge_is_calibrated({"judge": "mistralai/other"}, {}, {"judge": prompt})
    assert not judge_is_calibrated(models, {"judge": "low"}, {"judge": prompt})
    assert not judge_is_calibrated(models, {}, {"judge": "000000000000"})

    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={"judge": "mistralai/other"},
        prompt_versions={"judge": prompt},
        documents=[],
    )
    assert not report.judge_calibrated
    assert report.judge_note.startswith("Juge non calibré")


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


def test_shipped_fiction_manifest_is_valid() -> None:
    entries = load_manifest("fiction")
    assert sorted(e.language for e in entries) == ["en", "fr"]
    for entry in entries:
        assert entry.options.count == 10
        assert entry.source_url is None and "CC0" in entry.license and "invented" in entry.license
        assert (DATASETS_DIR / "fiction" / entry.path).is_file()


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
    assert "Juge non exécuté : désactivé par défaut" in markdown
    assert "> **Juge non exécuté" in markdown  # the banner says so too, not the calibration
    assert "Cache des réponses | non utilisé" in markdown


async def test_run_suite_with_judge_is_not_marked_skipped(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    report = await _run(settings, datasets, tmp_path / "r")
    assert report.judge_skipped is False


def test_eval_cli_judge_is_opt_in_and_cache_on_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typer.testing import CliRunner

    import evals.runner as runner_module
    import quiztonic.cli as cli_module
    from quiztonic.llm.cache import ResponseCache

    captured: dict[str, Any] = {}

    async def fake_run_eval(suite: str, out: Path, settings: Any, **kwargs: Any) -> Path:
        captured.update(kwargs, suite=suite, out=out)
        return out / "report.md"

    monkeypatch.setattr(runner_module, "run_eval", fake_run_eval)
    monkeypatch.setattr(cli_module, "_eval_settings", lambda: object())
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)

    result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--no-langsmith"])
    assert result.exit_code == 0, result.output
    assert captured["use_judge"] is False and captured["use_langsmith"] is False
    assert isinstance(captured["cache"], ResponseCache)
    assert "Response cache: 0/0 model calls" in result.output

    for args, judge in ((["--judge"], True), (["--no-judge"], False)):  # --no-judge: a no-op
        captured.clear()
        result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", *args])
        assert result.exit_code == 0, result.output
        assert captured["use_judge"] is judge

    captured.clear()
    result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--no-cache"])
    assert result.exit_code == 0, result.output
    assert captured["cache"] is None
    assert "Response cache: off" in result.output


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


def test_config_hash_unchanged_when_reasoning_unset_and_changed_when_set(
    settings: Settings,
) -> None:
    import hashlib

    from evals.runner import config_hash, prompt_versions

    legacy = {
        "models": sorted(settings.models.model_dump().values()),
        "prompts": sorted(f"{name}={version}" for name, version in prompt_versions().items()),
    }
    legacy_hash = hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()[:8]
    unset = settings.model_copy(deep=True)
    unset.reasoning.blind = None  # the only effort set by default (blind check, ``low``)
    assert config_hash(unset) == legacy_hash
    tuned = unset.model_copy(deep=True)
    tuned.reasoning.verification = "low"
    other = unset.model_copy(deep=True)
    other.reasoning.judge = "low"
    hashes = {legacy_hash, config_hash(tuned), config_hash(other), config_hash(settings)}
    assert len(hashes) == 4


async def test_report_stem_marks_runs_without_judge(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    from evals.report import report_stem

    report = await _run(settings, datasets, tmp_path / "r")
    assert report_stem(report) == f"2026-11-27_{report.config_hash}"
    skipped = report.model_copy(update={"judge_skipped": True})
    assert report_stem(skipped) == f"2026-11-27_{report.config_hash}_nojudge"


def _write_manifest_options(datasets: Path, options: dict[str, Any]) -> None:
    path = datasets / "mini" / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
    manifest[0]["options"] = options
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")


def _fail_once_on_difficulty() -> Any:
    from tests.graph.test_graph import verdict

    seen: list[int] = []

    def script(schema: Any, messages: Any, tags: Any) -> Any:
        if not seen:
            seen.append(1)
            return verdict(messages, failing=("difficulty_matches",))
        return verdict(messages)

    return script


async def _run_medium_rejected_once(
    settings: Settings, datasets: Path, out: Path, *, judge: bool = True
) -> SuiteReport:
    from tests.graph.test_graph import always_valid

    _write_manifest_options(
        datasets, {"count": 1, "types": {"single": 1.0}, "difficulty": {"medium": 1.0}}
    )
    return await run_suite(
        "mini",
        build_service(settings, gen=always_valid, ver=_fail_once_on_difficulty()),
        _judge() if judge else None,
        out,
        settings=settings,
        embeddings=CostedEmbeddings(),
        datasets_dir=datasets,
        today=TODAY,
    )


async def test_document_report_records_slots_and_questions(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    out = tmp_path / "results"
    report = await _run_medium_rejected_once(settings, datasets, out)
    (path,) = out.glob("*.json")
    document = json.loads(path.read_text(encoding="utf-8"))["documents"][0]

    (slot,) = document["slots"]
    assert slot["difficulty"] == "medium" and slot["status"] == "accepted"
    assert slot["replacement_of"] is None and slot["attempts"] == 2
    (row,) = slot["history"]
    assert row["attempt"] == 1
    assert row["failures"][0]["code"] == "difficulty_matches"
    assert isinstance(row["failures"][0]["detail"], str)
    assert row["candidate"]["stem"] and row["candidate"]["citations"]

    (question,) = document["questions"]
    assert question["stem"] and question["difficulty"] == "medium"
    assert set(document["usage_by_task"]["generation"]) == {
        "input_tokens",
        "output_tokens",
        "calls",
        "cost_usd",
    }
    assert report.documents[0].usage_by_task["generation"]["calls"] == 2


async def test_totals_break_rejections_down_by_difficulty(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    report = await _run_medium_rejected_once(settings, datasets, tmp_path / "r", judge=False)
    totals = report.totals
    assert totals.rejections_by_difficulty["medium"]["difficulty_matches"] == 1
    assert totals.first_pass_by_difficulty["medium"] == {"slots": 1, "rejected": 1}
    assert totals.cost_per_delivered_usd == pytest.approx(report.generation_cost_usd)
    assert totals.tokens_by_task["generation"]["calls"] == 2
    markdown = (next((tmp_path / "r").glob("*.md"))).read_text(encoding="utf-8")
    for heading in (
        "Coût par question livrée",
        "Rejet au premier passage par difficulté",
        "Rejets par motif et par difficulté",
        "Tokens par tâche",
    ):
        assert heading in markdown


async def test_cost_per_delivered_is_absent_when_nothing_is_delivered(
    settings: Settings, datasets: Path, tmp_path: Path
) -> None:
    report = await _run(settings, datasets, tmp_path / "r", gen=always_invalid_quote)
    assert report.totals.delivered == 0
    assert report.totals.cost_per_delivered_usd is None
    assert "cost_per_delivered_usd" not in report.documents[0].metrics


async def test_repeat_writes_one_report_per_run_and_a_summary(
    settings: Settings, datasets: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import evals.runner as runner_module

    rates = iter([0.0, 0.5, 1.0])

    async def fake_run_suite(*args: Any, run: int | None = None, **kwargs: Any) -> SuiteReport:
        from evals.report import DocumentReport, build_report

        rate = next(rates)
        document = DocumentReport(
            id="d",
            language="fr",
            format="text",
            requested=2,
            delivered=2,
            attempts=2,
            first_pass_rejections=int(rate * 2),
            metrics={"first_pass_rejection_rate": rate, "delivery_rate": 1.0},
        )
        report = build_report(
            suite="mini",
            day=TODAY,
            config_hash="abcd1234",
            models={},
            prompt_versions={},
            documents=[document],
            judge_skipped=True,
        )
        runner_module.write_reports(report, args[3], run=run)
        return report

    class FakeMonitor:
        async def current(self) -> CatalogCheck:
            return CatalogCheck(ok=True)

    class FakeWiring:
        service = None
        embeddings = None
        models = type("M", (), {"judge": None})()
        catalog = FakeMonitor()

    class FakeContext:
        async def __aenter__(self) -> FakeWiring:
            return FakeWiring()

        async def __aexit__(self, *exc: object) -> None:
            return None

    import quiztonic.wiring as wiring_module

    monkeypatch.setattr(runner_module, "run_suite", fake_run_suite)
    monkeypatch.setattr(wiring_module, "open_wiring", lambda settings, **_: FakeContext())

    out = tmp_path / "results"
    path = await runner_module.run_eval(
        "mini", out, settings, use_langsmith=False, use_judge=False, repeat=3
    )
    base = "2026-11-27_abcd1234_nojudge"
    assert {p.name for p in out.iterdir()} == {
        f"{base}_{suffix}.{ext}" for suffix in ("r1", "r2", "r3", "x3") for ext in ("json", "md")
    }
    assert path == out / f"{base}_x3.md"
    summary = json.loads((out / f"{base}_x3.json").read_text(encoding="utf-8"))
    assert summary["runs"] == 3
    assert summary["report_stems"] == [f"{base}_r1", f"{base}_r2", f"{base}_r3"]
    spread = summary["metrics"]["first_pass_rejection_rate"]
    assert spread == {"mean": 0.5, "min": 0.0, "max": 1.0}
    markdown = path.read_text(encoding="utf-8")
    assert "first_pass_rejection_rate" in markdown


def test_summary_tolerates_a_failed_document_in_one_run() -> None:
    from evals.report import DocumentReport, build_report, summarize_runs

    def doc(delivered: int, cost: float, error: str | None = None) -> DocumentReport:
        metrics = (
            {"delivery_rate": 0.0}
            if error
            else {"delivery_rate": 1.0, "first_pass_rejection_rate": 0.25}
        )
        return DocumentReport(
            id="d",
            language="fr",
            format="text",
            requested=4,
            delivered=delivered,
            attempts=delivered,
            error=error,
            cost_by_task={"generation": cost},
            metrics=metrics,
        )

    def report(documents: list[DocumentReport]) -> SuiteReport:
        return build_report(
            suite="mini",
            day=TODAY,
            config_hash="abcd1234",
            models={},
            prompt_versions={},
            documents=documents,
            judge_skipped=True,
        )

    ok = report([doc(4, 0.4)])
    failed = report([doc(0, 0.0, error="no_valid_question")])
    summary = summarize_runs([ok, failed])
    assert summary.runs == 2
    # The failed run has no cost per delivered question and no first-pass rate: left out.
    assert summary.metrics["cost_per_delivered_usd"].mean == pytest.approx(0.1)
    assert summary.metrics["first_pass_rejection_rate"].min == 0.25
    assert "attempts_per_delivered" in summary.metrics
    assert summary.metrics["attempts_per_delivered"].max == 1.0
    assert summary.metrics["delivery_rate"].min == 0.0
    only_failed = summarize_runs([failed])
    assert "cost_per_delivered_usd" not in only_failed.metrics
    assert "attempts_per_delivered" not in only_failed.metrics


def test_eval_cli_repeat_option(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    import evals.runner as runner_module
    import quiztonic.cli as cli_module

    captured: dict[str, Any] = {}

    async def fake_run_eval(suite: str, out: Path, settings: Any, **kwargs: Any) -> Path:
        captured.update(kwargs)
        return out / "report.md"

    monkeypatch.setattr(runner_module, "run_eval", fake_run_eval)
    monkeypatch.setattr(cli_module, "_eval_settings", lambda: object())
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)

    result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--repeat", "3"])
    assert result.exit_code == 0, result.output
    assert captured["repeat"] == 3

    captured.clear()
    result = CliRunner().invoke(cli_module.app, ["eval", "--suite", "mini", "--repeat", "0"])
    assert result.exit_code != 0 and not captured


async def test_run_eval_aborts_when_the_catalog_check_fails(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import evals.runner as runner_module
    import quiztonic.wiring as wiring_module

    calls: list[object] = []

    async def fake_run_suite(*args: Any, **kwargs: Any) -> SuiteReport:
        calls.append(args)
        raise AssertionError("run_suite must not be called")

    class FakeMonitor:
        async def current(self) -> CatalogCheck:
            return CatalogCheck(
                ok=False, errors=["generation: reasoning effort 'low' unsupported by model x/y"]
            )

    class FakeWiring:
        service = None
        embeddings = None
        models = type("M", (), {"judge": None})()
        catalog = FakeMonitor()

    class FakeContext:
        async def __aenter__(self) -> FakeWiring:
            return FakeWiring()

        async def __aexit__(self, *exc: object) -> None:
            return None

    monkeypatch.setattr(runner_module, "run_suite", fake_run_suite)
    monkeypatch.setattr(wiring_module, "open_wiring", lambda settings, **_: FakeContext())

    with pytest.raises(runner_module.CatalogCheckFailed) as caught:
        await runner_module.run_eval(
            "mini", tmp_path, settings, use_langsmith=False, use_judge=False
        )
    assert "reasoning effort 'low'" in str(caught.value)
    assert not calls


async def test_run_eval_delegates_to_evaluate_configuration(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import evals.runner as runner_module
    from evals.report import summary_stem

    report = build_report(
        suite="mini",
        day=date(2026, 12, 2),
        config_hash="abc12345",
        models={"generation": "a/x"},
        prompt_versions={},
        documents=[],
        judge_skipped=True,
    )
    seen: list[dict[str, Any]] = []

    async def fake_evaluate(
        suite: str, out_dir: Path, cfg: Settings, **kwargs: Any
    ) -> list[SuiteReport]:
        seen.append(kwargs)
        return [report] * kwargs["repeat"]

    monkeypatch.setattr(runner_module, "evaluate_configuration", fake_evaluate)

    path = await runner_module.run_eval("mini", tmp_path, settings, use_langsmith=False)
    assert path == tmp_path / f"{runner_module.report_stem(report)}.md"
    path = await runner_module.run_eval("mini", tmp_path, settings, use_langsmith=False, repeat=3)
    summary = runner_module.summarize_runs([report] * 3)
    assert path == tmp_path / f"{summary_stem(summary)}.md"
    assert [s["repeat"] for s in seen] == [1, 3]


def test_markdown_shows_correct_answer_position_distribution() -> None:
    from evals.report import DocumentReport, build_report, to_markdown

    def single(options: list[str], correct: int) -> dict[str, Any]:
        return {"type": "single", "options": options, "correct_indices": [correct]}

    document = DocumentReport(
        id="d",
        language="fr",
        format="text",
        requested=4,
        delivered=4,
        questions=[
            single(["bb", "a", "c", "d"], 0),
            single(["a", "bbb", "c", "d"], 1),
            single(["a", "b", "cc", "d"], 1),
            {"type": "multiple", "options": ["a", "b", "c", "d"], "correct_indices": [0, 3]},
        ],
    )
    report = build_report(
        suite="mini",
        day=TODAY,
        config_hash="abcd1234",
        models={},
        prompt_versions={},
        documents=[document],
        judge_skipped=True,
    )
    markdown = to_markdown(report)
    assert "## Position de la bonne réponse (réponse unique)" in markdown
    assert "| A | 1 | 33.3 % |" in markdown
    assert "| B | 2 | 66.7 % |" in markdown
    assert "| C | 0 | 0.0 % |" in markdown
    assert "Bonne réponse la plus longue : 2 / 3 (66.7 %)" in markdown
