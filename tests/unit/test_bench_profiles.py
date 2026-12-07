"""Run-level request profiles of the quality bench (DESIGN C-39).

A profile overrides the difficulty and type mix of every document for a whole run, without
touching the frozen manifest; runs record it, and the comparison and the replays refuse to mix
two profiles. Everything runs offline, on fake runs and on the real manifest's options.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import quiztonic.cli as cli_module
from evals.bench.compare import IncomparableRuns, compare, to_markdown
from evals.bench.manifest import Benchmark
from evals.bench.profiles import MIXED, PROFILES, RequestProfile, describe, get_profile, profile_of
from evals.bench.run import (
    BenchRun,
    append_history,
    estimate,
    history_row,
    load_run,
    read_history,
    run_stem,
    to_bench_markdown,
)
from evals.key_rules import check_inputs_profile
from evals.replay import (
    ReplayMetrics,
    ReplayReport,
    check_one_profile,
    read_reports,
    run_profiles,
)
from evals.runner import config_hash
from quiztonic.cli.measure.common import ProfileName
from quiztonic.config import Settings
from quiztonic.domain.options import Focus, QuizOptions
from tests.support.cli import option_names
from tests.unit import test_bench_tooling as tooling
from tests.unit.test_bench_tooling import DOCS, _doc, _run

EASY = "easy-single"
bench = tooling.bench  # the small benchmark fixture of the tooling tests


def _profiled(profile: str, docs: tuple[str, ...] = DOCS, **changes: Any) -> BenchRun:
    run = _run([_doc(d, delivery=1.0) for d in docs], **changes)
    return run.model_copy(update={"pins": run.pins.model_copy(update={"profile": profile})})


def _write(tmp_path: Path, name: str, run: BenchRun) -> Path:
    path = tmp_path / f"{name}.json"
    path.write_text(run.model_dump_json(), encoding="utf-8")
    return path


# --- the profiles -----------------------------------------------------------------------------


def test_profile_definitions_never_change() -> None:
    # A run names its profile, not its mix: changing a definition would relabel old runs.
    # Another mix is another name.
    assert {
        MIXED: RequestProfile(name=MIXED, label=PROFILES[MIXED].label),
        EASY: RequestProfile(
            name=EASY,
            label=PROFILES[EASY].label,
            difficulty={"easy": 1.0},
            types={"single": 1.0},
        ),
        "medium-single": RequestProfile(
            name="medium-single",
            label=PROFILES["medium-single"].label,
            difficulty={"medium": 1.0},
            types={"single": 1.0},
        ),
        "hard-single": RequestProfile(
            name="hard-single",
            label=PROFILES["hard-single"].label,
            difficulty={"hard": 1.0},
            types={"single": 1.0},
        ),
    } == PROFILES


def test_easy_single_keeps_count_focus_language_and_seed() -> None:
    options = QuizOptions(
        count=7,
        difficulty={"easy": 0.2, "medium": 0.5, "hard": 0.3},
        types={"single": 0.7, "multiple": 0.3},
        focus=Focus(sections=["Bilan"]),
        language="fr",
        seed=12,
    )
    easy = get_profile(EASY).apply(options)
    assert easy.difficulty_counts() == {"easy": 7, "medium": 0, "hard": 0}
    assert easy.type_counts() == {"single": 7, "multiple": 0}
    assert (easy.count, easy.focus, easy.language, easy.seed) == (7, options.focus, "fr", 12)
    assert get_profile(MIXED).apply(options) is options


@pytest.mark.parametrize(
    ("name", "level"), [(EASY, "easy"), ("medium-single", "medium"), ("hard-single", "hard")]
)
def test_single_level_profiles_fit_every_bench_v1_document(name: str, level: str) -> None:
    manifest = Benchmark.load().manifest
    profile = get_profile(name)
    for document in manifest.documents:
        options = profile.apply(document.options)
        assert options.count == document.options.count
        assert options.seed == document.options.seed
        assert options.focus == document.options.focus
        assert options.difficulty_counts()[level] == options.count  # type: ignore[index]
        assert options.type_counts()["single"] == options.count


def test_unknown_profile_names_the_known_ones() -> None:
    with pytest.raises(ValueError, match=r"unknown request profile 'hard-multi' \(known: mixed"):
        get_profile("hard-multi")


def test_cli_choices_mirror_the_profiles() -> None:
    assert [p.value for p in ProfileName] == list(PROFILES)
    assert "--profile" in option_names(cli_module.app, "quality", "run")
    assert "--profile" in option_names(cli_module.app, "quality", "estimate")


def test_runs_recorded_before_profiles_read_as_mixed(tmp_path: Path) -> None:
    data = _run([_doc("a", delivery=1.0)]).model_dump(mode="json")
    del data["pins"]["profile"]
    path = tmp_path / "old.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert load_run(path).pins.profile == MIXED
    assert profile_of(data) == MIXED
    assert profile_of(data["report"]) == MIXED  # a suite report without pins
    assert profile_of({"pins": {"profile": EASY}}) == EASY
    assert "profil inconnu" in describe("hard-multiple")


# --- the run record ---------------------------------------------------------------------------


def test_run_stem_names_a_profile_other_than_mixed() -> None:
    day = date(2026, 12, 4)
    assert run_stem(_profiled(MIXED).pins, day, None) == "2026-12-04_dev_cfg1_nojudge"
    assert run_stem(_profiled(EASY).pins, day, 2) == "2026-12-04_dev-easy-single_cfg1_nojudge_r2"


def test_report_header_and_history_carry_the_profile(bench: Benchmark, tmp_path: Path) -> None:
    run = _profiled(EASY, ("a", "b", "c"), ingestion={d: d * 64 for d in "abc"})
    page = to_bench_markdown(run, bench)
    assert page.startswith("# Benchmark bench-v1 1.0.0 : niveau dev, profil easy-single\n")
    assert "- Profil de requête : `easy-single` (toutes les questions faciles" in page

    results = tmp_path / "results"
    old = history_row(_profiled(MIXED), "old")
    del old["profile"]  # a row written before profiles
    append_history(bench, old, results)
    append_history(bench, history_row(run, "new"), results)
    assert [row.get("profile") for row in read_history(bench, results)] == [None, EASY]
    table = (results / "bench-v1" / "HISTORY.md").read_text(encoding="utf-8")
    assert "| Niveau | Profil | Config |" in table
    assert "| `old` | 1.0.0 | dev | mixed | `cfg1` |" in table
    assert "| `new` | 1.0.0 | dev | easy-single | `cfg1` |" in table


# --- comparison -------------------------------------------------------------------------------


def test_compare_refuses_two_profiles(bench: Benchmark) -> None:
    with pytest.raises(IncomparableRuns, match=r"request profiles \['easy-single', 'mixed'\]"):
        compare(bench.manifest, [_profiled(MIXED)], [_profiled(EASY, config="cfg2")])
    # Repeats of one side must agree too.
    with pytest.raises(IncomparableRuns, match="request profiles"):
        compare(bench.manifest, [_profiled(EASY), _profiled(MIXED)], [_profiled(EASY)])


def test_compare_names_the_shared_profile(bench: Benchmark) -> None:
    result = compare(bench.manifest, [_profiled(EASY)], [_profiled(EASY, config="cfg2")])
    assert result.profile == EASY
    markdown = to_markdown(result, ["base"], ["cand"])
    assert "- Profil de requête : `easy-single`" in markdown


def test_compare_command_refuses_two_profiles(tmp_path: Path) -> None:
    base = _write(tmp_path, "base", _profiled(MIXED))
    cand = _write(tmp_path, "cand", _profiled(EASY))
    result = CliRunner().invoke(
        cli_module.app,
        ["quality", "compare", "--baseline", str(base), "--candidate", str(cand)],
    )
    assert result.exit_code == 2
    assert "Refused: the runs ask different questions" in result.stderr


# --- estimate ---------------------------------------------------------------------------------


def test_estimate_prices_a_profile_from_its_own_runs_first(
    bench: Benchmark, tmp_path: Path
) -> None:
    settings = Settings(_env_file=None, openrouter_api_key="unused-offline", api_key_hashes=[])
    results = tmp_path / "results"
    digest = config_hash(settings)

    def row(profile: str, cost: float) -> dict[str, Any]:
        values = history_row(_profiled(profile), f"r-{profile}")
        values.update(config_hash=digest, generation_cost_usd=cost, delivered=10)
        return values

    append_history(bench, row(MIXED, 0.10), results)
    fallback = estimate(bench, "dev", judge=False, settings=settings, results_dir=results,
                        profile=EASY)  # fmt: skip
    assert fallback.questions == 8  # counts are kept
    assert fallback.generation_usd == pytest.approx(8 * 0.01)
    assert f"profile mixed: no run of {digest} as easy-single yet" in fallback.basis

    append_history(bench, row(EASY, 0.05), results)
    own = estimate(bench, "dev", judge=False, settings=settings, results_dir=results, profile=EASY)
    assert own.generation_usd == pytest.approx(8 * 0.005)
    assert "no run" not in own.basis
    mixed = estimate(bench, "dev", judge=False, settings=settings, results_dir=results)
    assert mixed.generation_usd == pytest.approx(8 * 0.01)  # its own profile, not the latest row
    with pytest.raises(ValueError, match="unknown request profile"):
        estimate(bench, "dev", judge=False, settings=settings, results_dir=results, profile="x")


def test_estimate_command_takes_the_profile() -> None:
    result = CliRunner().invoke(
        cli_module.app, ["quality", "estimate", "--tier", "smoke", "--profile", EASY]
    )
    assert result.exit_code == 0, result.output
    assert result.output.startswith("smoke (easy-single): 28 questions x 1 run(s)")
    refused = CliRunner().invoke(
        cli_module.app, ["quality", "estimate", "--tier", "smoke", "--profile", "hard"]
    )
    assert refused.exit_code == 2


# --- replays ----------------------------------------------------------------------------------


def test_replays_refuse_runs_of_two_profiles(tmp_path: Path) -> None:
    mixed = _write(tmp_path, "mixed", _profiled(MIXED))
    easy = _write(tmp_path, "easy", _profiled(EASY))
    easy_again = _write(tmp_path, "easy-2", _profiled(EASY))
    stems, reports = read_reports([easy, easy_again])
    assert stems == ["easy", "easy-2"]
    assert len(reports) == 2
    with pytest.raises(ValueError, match=r"different request profiles \(easy-single: easy; mixed"):
        read_reports([easy, mixed])
    assert run_profiles([mixed, easy]) == [("mixed", MIXED), ("easy", EASY)]
    # Two files of one stem in different folders still count twice.
    with pytest.raises(ValueError, match="different request profiles"):
        check_one_profile([("r", MIXED), ("r", EASY)])


def _replay_of(tmp_path: Path, source: Path) -> Path:
    metrics = ReplayMetrics(
        items=0, errors=0, invalid_outputs=0, agreement=None, reference_rejected=0,
        caught_by_code={}, missed_critical=0, extra_rejections=0, extra_by_code={},
    )  # fmt: skip
    report = ReplayReport(
        date="2026-12-04", suite="bench-v1", model="x/y", reasoning=None, sources=[source.stem],
        budget_usd=0.1, spent_usd=0.0, stopped_by_budget=False, cost_per_verification_usd=None,
        output_tokens_per_call=None, metrics=metrics, outcomes=[],
    )  # fmt: skip
    path = tmp_path / f"replay-{source.stem}.json"
    path.write_text(report.model_dump_json(), encoding="utf-8")
    return path


def test_runs_and_replays_must_share_a_profile(tmp_path: Path) -> None:
    results = tmp_path / "results"
    (results / "bench-v1").mkdir(parents=True)
    easy = _write(results / "bench-v1", "easy", _profiled(EASY))
    mixed = _write(tmp_path, "mixed", _profiled(MIXED))
    replay = _replay_of(tmp_path, easy)  # its profile is the profile of the run it read
    check_inputs_profile([easy], [replay], results)
    with pytest.raises(ValueError, match="different request profiles"):
        check_inputs_profile([mixed], [replay], results)
    blind = CliRunner().invoke(
        cli_module.app,
        ["blind-solve", "--model", "mistralai/mistral-small", "--budget-usd", "0.1", "--dry-run",
         "--runs", str(mixed), "--replay", str(replay), "--results-dir", str(results)],
    )  # fmt: skip
    assert blind.exit_code == 2, blind.output
    assert "Refused: the runs were recorded under different request profiles" in blind.stderr


@pytest.mark.parametrize(
    "command",
    [
        ["answer-check", "--model", "openai/gpt-oss-120b", "--budget-usd", "0.1"],
        ["replay-verifier", "--model", "openai/gpt-oss-120b", "--budget-usd", "0.1"],
        ["retrieval-check"],
    ],
)
def test_replay_commands_refuse_two_profiles_before_any_call(
    tmp_path: Path, command: list[str]
) -> None:
    mixed = _write(tmp_path, "mixed", _profiled(MIXED))
    easy = _write(tmp_path, "easy", _profiled(EASY))
    result = CliRunner().invoke(
        cli_module.app, [*command, "--from", str(mixed), "--from", str(easy)]
    )
    assert result.exit_code == 2, result.output
    assert "Refused: the runs were recorded under different request profiles" in result.stderr


def test_key_rules_and_baseline_compare_refuse_two_profiles(tmp_path: Path) -> None:
    mixed = _write(tmp_path, "mixed", _profiled(MIXED))
    easy = _write(tmp_path, "easy", _profiled(EASY))
    key_rules = CliRunner().invoke(
        cli_module.app,
        ["key-rules", "--runs", str(mixed), "--runs", str(easy), "--out", str(tmp_path)],
    )
    assert key_rules.exit_code == 2, key_rules.output
    assert "different request profiles" in key_rules.stderr
    table = CliRunner().invoke(
        cli_module.app, ["quality", "baseline-compare", "--run", str(mixed), "--run", str(easy)]
    )
    assert table.exit_code == 2, table.output
    assert "Refused: the runs were recorded under different request profiles" in table.stderr
