from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from evals.benchmark import (
    BenchmarkReport,
    Candidate,
    ConfigRow,
    Decision,
    apply_candidate,
    apply_guardrails,
    benchmark_stem,
    benchmark_to_json,
    benchmark_to_markdown,
    candidate_exclusion,
    decide,
    load_candidates,
    run_benchmark,
    summarize_config,
)
from evals.report import DocumentReport, MetricSpread, SuiteReport, build_report, to_json
from evals.runner import CatalogCheckFailed
from quiztonic.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def test_load_candidates_reads_the_task_table(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text(
        '[[generation]]\nmodel = "a/x"\n'
        '[[generation]]\nmodel = "a/x"\nreasoning = "low"\n'
        '[[verification]]\nmodel = "b/y"\n'
    )
    assert [c.label for c in load_candidates(path, "generation")] == ["a/x", "a/x@low"]
    assert [c.label for c in load_candidates(path, "verification")] == ["b/y"]


def test_load_candidates_returns_empty_for_a_missing_task(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n')
    assert load_candidates(path, "verification") == []


def test_load_candidates_rejects_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\ntemperature = 0.2\n')
    with pytest.raises(ValidationError):
        load_candidates(path, "generation")


def test_load_candidates_rejects_duplicate_labels(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n[[generation]]\nmodel = "a/x"\n')
    with pytest.raises(ValueError, match="a/x"):
        load_candidates(path, "generation")


def test_apply_candidate_overrides_model_and_clears_inherited_effort() -> None:
    settings = Settings(
        _env_file=None,
        api_key_hashes=[],
        openrouter_api_key="k",
        reasoning={"generation": "high"},  # type: ignore[arg-type]
    )
    out = apply_candidate(settings, "generation", Candidate(model="deepseek/m"))
    assert out.models.generation == "deepseek/m" and out.reasoning.generation is None
    assert settings.models.generation == "anthropic/claude-haiku-5.5"
    assert settings.reasoning.generation == "high"


def test_apply_candidate_sets_the_candidate_effort(settings: Settings) -> None:
    out = apply_candidate(settings, "verification", Candidate(model="b/y", reasoning="low"))
    assert out.models.verification == "b/y" and out.reasoning.verification == "low"


def test_candidate_exclusion_family_rules(settings: Settings) -> None:
    assert candidate_exclusion(settings, "generation", Candidate(model="openai/z")) is not None
    assert candidate_exclusion(settings, "generation", Candidate(model="google/g")) is not None
    assert candidate_exclusion(settings, "verification", Candidate(model="anthropic/h")) is not None
    assert candidate_exclusion(settings, "verification", Candidate(model="google/h")) is not None
    assert candidate_exclusion(settings, "generation", Candidate(model="deepseek/m")) is None


def test_candidate_exclusion_honours_allow_same_family() -> None:
    settings = Settings(
        _env_file=None,
        openrouter_api_key="k",
        api_key_hashes=["0" * 64],
        allow_same_family=True,
    )
    assert candidate_exclusion(settings, "generation", Candidate(model="openai/z")) is None


def test_shipped_candidate_files_are_valid(settings: Settings) -> None:
    paths = sorted(Path("evals/benchmark").glob("*.toml"))
    assert paths
    for path in paths:
        for task in ("generation", "verification"):
            candidates = load_candidates(path, task)
            if task == "generation":
                assert candidates, path
            for candidate in candidates:
                assert candidate_exclusion(settings, task, candidate) is None, (path, candidate)


def _report(
    cost_per_q: float,
    delivery: float = 1.0,
    p95: float = 30.0,
    judge: dict[str, float] | None = None,
    citations: float = 1.0,
    total_cost: float = 0.1,
) -> SuiteReport:
    delivered = round(delivery * 10)
    document = DocumentReport(
        id="doc",
        language="fr",
        format="pdf",
        requested=10,
        delivered=delivered,
        cost_by_task={"generation": cost_per_q * delivered},
        latency_s=p95,
        metrics={"citations_valid": citations},
        judge=judge or {},
        judged=delivered if judge else 0,
    )
    report = build_report(
        suite="s",
        day=date(2026, 12, 2),
        config_hash="abc",
        models={"generation": "a/x"},
        prompt_versions={},
        documents=[document],
        judge_skipped=judge is None,
    )
    return report.model_copy(update={"total_cost_usd": total_cost})


JUDGE_OK = {
    "faithfulness": 0.97,
    "key_exact": 0.97,
    "distractors_plausible": 0.80,
    "difficulty_matches": 0.80,
    "self_contained": 0.90,
}


def _spread(mean: float, low: float | None = None, high: float | None = None) -> MetricSpread:
    return MetricSpread(
        mean=mean, min=mean if low is None else low, max=mean if high is None else high
    )


def _row(
    label: str,
    cost: float,
    *,
    low: float | None = None,
    high: float | None = None,
    judged: bool = True,
    faithfulness: float = 0.97,
    key_exact: float = 0.97,
    difficulty: float = 0.80,
    distractors: float = 0.80,
    delivery: float = 1.0,
    p95: float = 30.0,
    citations: float = 1.0,
    eligible: bool | None = None,
) -> ConfigRow:
    metrics = {
        "cost_per_delivered_usd": _spread(cost, low, high),
        "delivery_rate": _spread(delivery),
        "latency_p95_s": _spread(p95),
    }
    if judged:
        metrics |= {
            "faithfulness": _spread(faithfulness),
            "key_exact": _spread(key_exact),
            "difficulty_matches": _spread(difficulty),
            "distractors_plausible": _spread(distractors),
        }
    return ConfigRow(
        label=label,
        models={"generation": label},
        reasoning={"generation": None},
        status="measured",
        runs=1,
        metrics=metrics,
        judged=judged,
        citations_valid_min=citations,
        eligible=eligible,
    )


def _guarded(row: ConfigRow, reference: ConfigRow | None = None) -> ConfigRow:
    return apply_guardrails(row, reference)


def test_summarize_config_aggregates_runs() -> None:
    reports = [_report(0.0010), _report(0.0012), _report(0.0014)]
    row = summarize_config("a/x", reports)
    assert row.status == "measured"
    assert row.metrics["cost_per_delivered_usd"].mean == pytest.approx(0.0012)
    assert row.runs == 3
    assert row.spent_usd == pytest.approx(0.3)
    assert row.citations_valid_min == 1.0
    assert row.judged is False
    assert len(row.report_stems) == 3


def test_guardrails_unmeasured_without_judge() -> None:
    row = _guarded(_row("a", 0.001, judged=False))
    by_name = {g.name: g for g in row.guardrails}
    assert by_name["faithfulness"].passed is None
    assert by_name["delivery_rate"].passed is True
    assert row.eligible is None
    assert _guarded(_row("a", 0.001, judged=False, delivery=0.90)).eligible is False


def test_guardrails_distractors_relative_to_reference() -> None:
    reference = _row("ref", 0.002, distractors=0.80)
    assert _guarded(_row("a", 0.001, distractors=0.74), reference).eligible is True
    assert _guarded(_row("a", 0.001, distractors=0.72), reference).eligible is False


def test_guardrails_citations_must_all_be_valid() -> None:
    reference = _row("ref", 0.002)
    assert _guarded(_row("a", 0.001, citations=0.98), reference).eligible is False
    assert _guarded(_row("a", 0.001), reference).eligible is True


def test_decide_picks_cheapest_eligible() -> None:
    reference = _row("ref", 0.002)
    rows = [_guarded(_row(n, c), reference) for n, c in [("a", 0.0015), ("b", 0.0008)]]
    decision = decide(rows, reference)
    assert decision.choice == "b"
    assert decision.provisional is False


def test_decide_tie_breaks_on_quality_when_ranges_overlap() -> None:
    reference = _row("ref", 0.002)
    rows = [
        _guarded(_row("cheap", 0.0008, low=0.0007, high=0.0011, faithfulness=0.96), reference),
        _guarded(_row("good", 0.0010, low=0.0009, high=0.0012, faithfulness=0.99), reference),
        _guarded(_row("far", 0.0013, low=0.0013, high=0.0014, faithfulness=1.0), reference),
    ]
    assert decide(rows, reference).choice == "good"


def test_decide_keeps_reference_when_nothing_is_cheaper() -> None:
    reference = _row("ref", 0.0010)
    rows = [_guarded(_row("a", 0.0012), reference)]
    decision = decide(rows, reference)
    assert decision.choice == "ref"
    assert decision.provisional is False


def test_decide_is_provisional_without_judge() -> None:
    reference = _row("ref", 0.002)
    rows = [_guarded(_row("a", 0.0008, judged=False), reference)]
    decision = decide(rows, reference)
    assert decision.choice == "a"
    assert decision.provisional is True


def test_decide_without_eligible_row_keeps_reference() -> None:
    reference = _row("ref", 0.002)
    rows = [_guarded(_row("a", 0.0008, delivery=0.5), reference)]
    assert decide(rows, reference).choice == "ref"
    assert decide(rows, None).choice is None


def test_row_without_cost_is_never_eligible() -> None:
    row = _row("a", 0.001)
    row.metrics.pop("cost_per_delivered_usd")
    assert _guarded(row).eligible is False


def test_decide_reports_cost_target() -> None:
    reference = _row("ref", 0.002)
    cheap = decide([_guarded(_row("a", 0.0009), reference)], reference)
    dear = decide([_guarded(_row("a", 0.0015), reference)], reference)
    assert cheap.meets_cost_target is True
    assert dear.meets_cost_target is False


def _benchmark(rows: list[ConfigRow], reference: ConfigRow | None) -> BenchmarkReport:
    return BenchmarkReport(
        date="2026-12-02",
        suite="s",
        task="generation",
        candidates_file="c.toml",
        candidates_sha256="deadbeef",
        base_models={"generation": "ref"},
        budget_usd=5.0,
        spent_usd=1.0,
        reference=reference,
        rows=rows,
        decision=decide(rows, reference),
    )


def test_benchmark_markdown_lists_rows_by_cost() -> None:
    reference = _guarded(_row("ref", 0.002))
    dear = _guarded(_row("dear", 0.0015), reference)
    cheap = _guarded(_row("cheap", 0.0008), reference)
    skipped = ConfigRow(
        label="skipped",
        models={"generation": "skipped"},
        reasoning={"generation": None},
        status="budget_skipped",
        reason="budget épuisé",
    )
    report = _benchmark([dear, skipped, cheap], reference)
    md = benchmark_to_markdown(report)
    assert md.index("`cheap`") < md.index("`dear`") < md.index("`skipped`")
    assert "non mesuré" in md
    reference_line = next(line for line in md.splitlines() if line.startswith("| `ref`"))
    assert reference_line.endswith("| référence |")
    assert "non évalué" not in reference_line
    assert report.decision.reason in md
    assert "0.001" in md
    assert benchmark_stem(report) == "2026-12-02_generation_deadbeef"
    assert isinstance(report.decision, Decision)


def test_benchmark_json_is_sorted_and_newline_terminated() -> None:
    out = benchmark_to_json(_benchmark([_guarded(_row("a", 0.001))], None))
    assert out.endswith("}\n")
    assert out.index('"base_models"') < out.index('"decision"')


@pytest.mark.parametrize(
    ("winner_kwargs", "loser_kwargs"),
    [
        ({"key_exact": 0.99}, {"key_exact": 0.96}),
        ({"faithfulness": 0.99}, {"faithfulness": 0.96}),
        ({"difficulty": 0.90}, {"difficulty": 0.80}),
        ({"distractors": 0.90}, {"distractors": 0.80}),
        ({"p95": 20.0}, {"p95": 60.0}),
    ],
)
def test_decide_tie_break_each_key_alone(
    winner_kwargs: dict[str, float], loser_kwargs: dict[str, float]
) -> None:
    reference = _row("ref", 0.002)
    # the loser is the cheaper row, so only the tie-break can make the other one win
    rows = [
        _guarded(_row("loser", 0.0009, low=0.0008, high=0.0011, **loser_kwargs), reference),
        _guarded(_row("winner", 0.0010, low=0.0009, high=0.0012, **winner_kwargs), reference),
    ]
    assert decide(rows, reference).choice == "winner"
    assert decide(rows[::-1], reference).choice == "winner"


def test_decide_tie_break_order_is_quality_mean_then_difficulty_then_distractors_then_latency() -> (
    None
):
    reference = _row("ref", 0.002)

    def pair(strong: dict[str, float], weak: dict[str, float]) -> str | None:
        rows = [
            _guarded(_row("weak", 0.0009, low=0.0008, high=0.0011, **weak), reference),
            _guarded(_row("strong", 0.0010, low=0.0009, high=0.0012, **strong), reference),
        ]
        return decide(rows, reference).choice

    # higher faithfulness/key_exact mean beats every lower-priority key
    assert (
        pair(
            {"faithfulness": 0.98, "key_exact": 0.98, "difficulty": 0.76, "distractors": 0.75},
            {"faithfulness": 0.96, "key_exact": 0.96, "difficulty": 0.95, "distractors": 0.95},
        )
        == "strong"
    )
    # equal quality mean: difficulty beats distractors and latency
    assert (
        pair(
            {"difficulty": 0.90, "distractors": 0.75, "p95": 80.0},
            {"difficulty": 0.80, "distractors": 0.95, "p95": 10.0},
        )
        == "strong"
    )
    # equal quality and difficulty: distractors beat latency
    assert pair({"distractors": 0.90, "p95": 80.0}, {"distractors": 0.80, "p95": 10.0}) == "strong"


def test_decide_tie_group_is_anchored_on_the_cheapest_row() -> None:
    reference = _row("ref", 0.002)
    rows = [
        _guarded(_row("a", 0.0008, low=0.0007, high=0.0010, faithfulness=0.96), reference),
        _guarded(_row("b", 0.0011, low=0.0009, high=0.0013, faithfulness=0.97), reference),
        # overlaps only b, not the cheapest row a
        _guarded(_row("c", 0.0015, low=0.0012, high=0.0017, faithfulness=0.99), reference),
    ]
    assert decide(rows, reference).choice == "b"


def test_decide_pricier_row_wins_the_group_over_cheaper_lower_quality() -> None:
    reference = _row("ref", 0.002)
    rows = [
        _guarded(_row("cheap", 0.0008, low=0.0007, high=0.0011, faithfulness=0.96), reference),
        _guarded(_row("pricey", 0.0010, low=0.0009, high=0.0012, faithfulness=0.99), reference),
    ]
    assert decide(rows, reference).choice == "pricey"


def _canned(settings: Settings, costs: dict[str, float]) -> Any:
    """Fake ``evaluate``: one canned report per generation model id, recording the calls."""
    calls: list[str] = []

    async def evaluate(
        suite: str, out_dir: Path, candidate_settings: Settings, **kwargs: Any
    ) -> list[SuiteReport]:
        model = candidate_settings.models.generation
        calls.append(model)
        if model not in costs:
            raise CatalogCheckFailed([f"{model}: unknown"])
        report = _report(0.001, judge=JUDGE_OK, total_cost=costs[model])
        return [
            report.model_copy(
                update={
                    "models": candidate_settings.models.model_dump(),
                    "reasoning": candidate_settings.reasoning.model_dump(),
                }
            )
        ]

    evaluate.calls = calls  # type: ignore[attr-defined]
    return evaluate


def _candidates_file(tmp_path: Path, *models: str) -> Path:
    path = tmp_path / "c.toml"
    path.write_text("".join(f'[[generation]]\nmodel = "{m}"\n' for m in models))
    return path


async def _run(
    settings: Settings, tmp_path: Path, candidates: Path, evaluate: Any, **kwargs: Any
) -> BenchmarkReport:
    options: dict[str, Any] = {
        "suite": "mini",
        "task": "generation",
        "candidates_path": candidates,
        "settings": settings,
        "repeat": 1,
        "budget_usd": 10.0,
        "use_judge": True,
        "use_langsmith": False,
        "reference_paths": [],
        "results_dir": tmp_path / "results",
        "out_dir": tmp_path / "out",
        "today": date(2026, 12, 2),
        "evaluate": evaluate,
    }
    options.update(kwargs)
    return await run_benchmark(**options)


async def test_run_benchmark_measures_each_candidate_in_order(
    settings: Settings, tmp_path: Path
) -> None:
    evaluate = _canned(settings, {"mistralai/a": 0.1, "qwen/b": 0.1})
    path = _candidates_file(tmp_path, "mistralai/a", "qwen/b")
    report = await _run(settings, tmp_path, path, evaluate)
    assert [(r.label, r.status) for r in report.rows] == [
        ("mistralai/a", "measured"),
        ("qwen/b", "measured"),
    ]
    assert evaluate.calls == ["mistralai/a", "qwen/b"]
    assert report.reference is None
    assert report.date == "2026-12-02"
    assert report.spent_usd == pytest.approx(0.2)
    assert report.base_models == settings.models.model_dump()
    stem = benchmark_stem(report)
    assert (tmp_path / "out" / f"{stem}.json").exists()
    assert (tmp_path / "out" / f"{stem}.md").exists()


async def test_run_benchmark_records_catalog_rejection_and_continues(
    settings: Settings, tmp_path: Path
) -> None:
    evaluate = _canned(settings, {"qwen/b": 0.1})
    path = _candidates_file(tmp_path, "mistralai/a", "qwen/b")
    report = await _run(settings, tmp_path, path, evaluate)
    first, second = report.rows
    assert first.status == "catalog_rejected"
    assert first.reason is not None and "mistralai/a: unknown" in first.reason
    assert first.models["generation"] == "mistralai/a"
    assert first.spent_usd == 0.0
    assert second.status == "measured"


async def test_run_benchmark_marks_other_failures_without_leaking_the_message(
    settings: Settings, tmp_path: Path
) -> None:
    async def evaluate(*args: Any, **kwargs: Any) -> list[SuiteReport]:
        raise RuntimeError("sk-or-secret")

    path = _candidates_file(tmp_path, "mistralai/a")
    report = await _run(settings, tmp_path, path, evaluate)
    row = report.rows[0]
    assert row.status == "failed"
    assert row.reason is not None and "RuntimeError" in row.reason
    assert "sk-or-secret" not in row.reason


async def test_run_benchmark_stops_before_exceeding_the_budget(
    settings: Settings, tmp_path: Path
) -> None:
    evaluate = _canned(settings, {"mistralai/a": 0.4, "qwen/b": 0.4, "x-ai/c": 0.4})
    path = _candidates_file(tmp_path, "mistralai/a", "qwen/b", "x-ai/c")
    report = await _run(settings, tmp_path, path, evaluate, budget_usd=1.0)
    assert [r.status for r in report.rows] == ["measured", "measured", "budget_skipped"]
    assert evaluate.calls == ["mistralai/a", "qwen/b"]
    assert report.rows[2].reason is not None


async def test_run_benchmark_excludes_same_family_candidates_without_running_them(
    settings: Settings, tmp_path: Path
) -> None:
    evaluate = _canned(settings, {"qwen/b": 0.1})
    path = _candidates_file(tmp_path, "openai/z", "qwen/b")
    report = await _run(settings, tmp_path, path, evaluate)
    assert report.rows[0].status == "excluded"
    assert report.rows[0].reason
    assert evaluate.calls == ["qwen/b"]


async def test_run_benchmark_reads_reference_reports(settings: Settings, tmp_path: Path) -> None:
    ref = _report(0.002, judge=JUDGE_OK, total_cost=0.3)
    ref_path = tmp_path / "ref.json"
    ref_path.write_text(to_json(ref))
    evaluate = _canned(settings, {"qwen/b": 0.1})
    path = _candidates_file(tmp_path, "qwen/b")
    report = await _run(settings, tmp_path, path, evaluate, reference_paths=[ref_path])
    assert report.reference is not None
    assert report.reference.label == "référence"
    assert report.reference.status == "measured"
    assert report.reference not in report.rows
    assert report.spent_usd == pytest.approx(0.1)
    assert report.decision.choice == "qwen/b"


def _fake_benchmark_report() -> BenchmarkReport:
    return BenchmarkReport(
        date="2026-12-02",
        suite="mini",
        task="generation",
        candidates_file="c.toml",
        candidates_sha256="abcd1234",
        base_models={},
        budget_usd=1.0,
        spent_usd=0.0,
        reference=None,
        rows=[],
        decision=Decision(choice="a/x", provisional=False, meets_cost_target=True, reason="r"),
    )


def test_benchmark_cli_requires_a_budget(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    import quiztonic.cli as cli_module

    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n')
    result = CliRunner().invoke(
        cli_module.app, ["benchmark", "--task", "generation", "--candidates", str(path)]
    )
    assert result.exit_code != 0
    result = CliRunner().invoke(
        cli_module.app,
        ["benchmark", "--task", "generation", "--candidates", str(path), "--budget-usd", "0"],
    )
    assert result.exit_code != 0


def test_benchmark_cli_passes_options(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    import evals.benchmark as benchmark_module
    import quiztonic.cli as cli_module

    captured: dict[str, Any] = {}

    async def fake_run_benchmark(**kwargs: Any) -> BenchmarkReport:
        captured.update(kwargs)
        return _fake_benchmark_report()

    monkeypatch.setattr(benchmark_module, "run_benchmark", fake_run_benchmark)
    monkeypatch.setattr(cli_module, "_eval_settings", lambda: object())
    monkeypatch.setattr(cli_module, "configure_logging", lambda: None)
    path = tmp_path / "c.toml"
    path.write_text('[[generation]]\nmodel = "a/x"\n')
    ref = tmp_path / "ref.json"
    out = tmp_path / "out"
    result = CliRunner().invoke(
        cli_module.app,
        [
            "benchmark", "--task", "generation", "--candidates", str(path),
            "--budget-usd", "2.5", "--repeat", "2", "--no-judge", "--no-langsmith",
            "--reference", str(ref), "--out", str(out),
        ],
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert captured["task"] == "generation"
    assert captured["budget_usd"] == 2.5
    assert captured["repeat"] == 2
    assert captured["use_judge"] is False
    assert captured["use_langsmith"] is False
    assert captured["reference_paths"] == [ref]
    assert captured["out_dir"] == out
    assert captured["suite"] == "mini"
    assert "2026-12-02_generation_abcd1234.md" in result.output
    assert "a/x" in result.output
