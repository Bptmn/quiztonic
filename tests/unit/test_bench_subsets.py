"""Document subsets of a tier (C-60): the ``screen`` stage-1 run of the quality bench.

A subset runs a fixed share of a tier's documents; runs record it, ``compare`` pairs a subset run
with full runs only when told to restrict them (``--subset``), and the replays refuse to read a
subset run with a full run. Everything runs offline, on fake runs and on the real manifest.
"""

import json
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

import quiztonic.cli as cli_module
from evals.bench.compare import IncomparableRuns, compare, to_markdown
from evals.bench.manifest import Benchmark
from evals.bench.run import (
    BenchRun,
    append_history,
    estimate,
    history_row,
    load_run,
    read_history,
    run_stem,
    tier_documents,
    to_bench_markdown,
)
from evals.bench.subsets import (
    SCREEN,
    SUBSETS,
    DocumentSubset,
    check_one_subset,
    describe,
    get_subset,
    restrict,
    run_subsets,
    subset_of,
)
from evals.key_rules import check_inputs_profile
from evals.replay import read_reports
from quiztonic.cli.measure.common import SubsetName
from quiztonic.config import Settings
from tests.support.bench import bench_doc, bench_run, replay_of
from tests.support.cli import option_names
from tests.unit import test_bench_tooling as tooling

bench = tooling.bench  # the small benchmark fixture of the tooling tests

SCREEN_DOCS = SUBSETS[SCREEN].documents
OTHERS = ("mini-fr-revolution-francaise", "mdn-fr-redirections", "dinum-fr-guide-ia-agents")


def _full(delivery: float = 1.0, *, config: str = "cfg1", **changes: object) -> BenchRun:
    """A full dev run: the screen documents and a few others, every text pinned."""
    docs = (*SCREEN_DOCS, *OTHERS)
    texts = {d: f"sha-{d}" for d in docs}
    return bench_run(
        [bench_doc(d, delivery=delivery) for d in docs], config=config, ingestion=texts
    )


def _screen(delivery: float = 1.0, *, config: str = "cfg2") -> BenchRun:
    run = bench_run(
        [bench_doc(d, delivery=delivery) for d in SCREEN_DOCS],
        config=config,
        ingestion={d: f"sha-{d}" for d in SCREEN_DOCS},
    )
    return run.model_copy(update={"pins": run.pins.model_copy(update={"subset": SCREEN})})


def _write(tmp_path: Path, name: str, run: BenchRun) -> Path:
    path = tmp_path / f"{name}.json"
    path.write_text(run.model_dump_json(), encoding="utf-8")
    return path


# --- the subset -------------------------------------------------------------------------------


def test_subset_definitions_never_change() -> None:
    # A run names its subset, not its documents: changing the list would relabel old runs and
    # break the screen baseline. Another list is another name.
    assert {
        SCREEN: DocumentSubset(
            name=SCREEN,
            bench="bench-v1",
            tier="dev",
            documents=(
                "mini-fr-photosynthese",
                "mini-en-vaccines",
                "fiction-en-halvren-tide-clock",
                "long-fr-thiers-revolution",
                "hal-fr-magnetostatique",
                "anssi-fr-cybersecurite-startups",
            ),
            label=SUBSETS[SCREEN].label,
        )
    } == SUBSETS


def test_screen_is_a_stratified_part_of_bench_v1_dev() -> None:
    real = Benchmark.load("bench-v1")
    documents = tier_documents(real, "dev", SCREEN)
    assert [d.id for d in documents] == list(SCREEN_DOCS)  # the tier's order
    assert sum(d.options.count for d in documents) == 68
    assert {d.language for d in documents} == {"fr", "en"}
    assert any(d.id.startswith("fiction-") for d in documents)  # immune to world knowledge
    assert max(d.options.count for d in documents) == 20  # one long document
    assert len({d.genre for d in documents}) >= 4
    assert len({d.main.format for d in documents}) >= 2


def test_a_subset_runs_only_with_its_tier_and_bench(bench: Benchmark) -> None:
    real = Benchmark.load("bench-v1")
    with pytest.raises(ValueError, match="run it with --tier dev"):
        tier_documents(real, "smoke", SCREEN)
    with pytest.raises(ValueError, match="unknown document subset 'quick'"):
        tier_documents(real, "dev", "quick")
    with pytest.raises(ValueError, match="names documents outside dev"):
        tier_documents(bench, "dev", SCREEN)  # the fixture bench is also named bench-v1


def test_cli_choices_mirror_the_subsets() -> None:
    assert [s.value for s in SubsetName] == list(SUBSETS)
    for command in ("run", "estimate", "compare"):
        assert "--subset" in option_names(cli_module.app, "quality", command)


def test_full_runs_read_as_no_subset(tmp_path: Path) -> None:
    data = _full().model_dump(mode="json")
    del data["pins"]["subset"]  # a run recorded before subsets
    path = tmp_path / "old.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert load_run(path).pins.subset is None
    assert subset_of(data) is None
    assert subset_of(data["report"]) is None
    assert subset_of({"pins": {"subset": SCREEN}}) == SCREEN
    assert "subset unknown" in describe("quick")
    assert describe(None).startswith("none")


# --- the run record ---------------------------------------------------------------------------


def test_run_stem_names_the_subset_before_the_profile() -> None:
    day = date(2026, 12, 8)
    pins = _screen().pins
    assert run_stem(pins, day, None) == "2026-12-08_dev-screen_cfg2_nojudge"
    easy = pins.model_copy(update={"profile": "easy-single"})
    assert run_stem(easy, day, 2) == "2026-12-08_dev-screen-easy-single_cfg2_nojudge_r2"
    assert run_stem(_full().pins, day, None) == "2026-12-08_dev_cfg1_nojudge"


def test_report_header_and_history_carry_the_subset(bench: Benchmark, tmp_path: Path) -> None:
    real = Benchmark.load("bench-v1")  # the report reads each document's strata
    page = to_bench_markdown(_screen(), real)
    assert page.startswith("# Benchmark bench-v1 1.0.0: tier dev, subset screen\n")
    assert "- Document subset: `screen` (6 stratified dev documents" in page
    assert "- Document subset: none" in to_bench_markdown(_full(), real)

    results = tmp_path / "results"
    old = history_row(_full(), "old")
    del old["subset"]  # a row written before subsets
    append_history(bench, old, results)
    append_history(bench, history_row(_screen(), "new"), results)
    assert [row.get("subset") for row in read_history(bench, results)] == [None, SCREEN]
    table = (results / "bench-v1" / "HISTORY.md").read_text(encoding="utf-8")
    assert "| `old` | 1.0.0 | dev | mixed |" in table
    assert "| `new` | 1.0.0 | dev (screen) | mixed |" in table


# --- comparison -------------------------------------------------------------------------------


def test_compare_refuses_a_screen_run_against_a_full_run(bench: Benchmark) -> None:
    with pytest.raises(IncomparableRuns, match="Pass --subset screen"):
        compare(bench.manifest, [_full()], [_screen()])
    with pytest.raises(IncomparableRuns, match="different documents"):
        compare(bench.manifest, [_screen(), _full()], [_screen()])


def test_compare_subset_restricts_a_full_baseline_for_free(bench: Benchmark) -> None:
    # The baseline is worse on the other documents only: restricted, it matches the candidate.
    baseline = _full()
    poor = [
        d if d.id in SCREEN_DOCS else bench_doc(d.id, delivery=0.5)
        for d in baseline.report.documents
    ]
    baseline = baseline.model_copy(
        update={"report": baseline.report.model_copy(update={"documents": poor})}
    )
    result = compare(bench.manifest, [baseline], [_screen()], subset=SCREEN)
    assert result.subset == SCREEN
    assert result.restricted_runs == 1
    assert result.ingestion_sha256 is not None  # the restricted texts match the screen run's
    delivery = next(m for m in result.metrics if m.metric == "delivery_rate")
    assert delivery.documents == 6
    assert delivery.verdict == "stable"
    markdown = to_markdown(result, ["base"], ["cand"])
    assert "- Document subset: `screen`" in markdown
    assert "1 full-tier run(s) restricted to its documents" in markdown


def test_restrict_rebuilds_the_report_and_the_text_pin() -> None:
    restricted = restrict(_full(delivery=0.9), get_subset(SCREEN))
    assert restricted.pins.subset == SCREEN
    assert restricted.pins.documents == list(SCREEN_DOCS)
    assert [d.id for d in restricted.report.documents] == list(SCREEN_DOCS)
    assert restricted.report.totals.requested == 60
    assert restricted.pins.ingestion is not None
    assert restricted.pins.ingestion.sha256 == _screen().pins.ingestion.sha256  # type: ignore[union-attr]
    with pytest.raises(ValueError, match="part of dev, not of test"):
        restrict(bench_run([bench_doc("a", delivery=1.0)], tier="test"), get_subset(SCREEN))


def test_compare_refuses_another_text_after_restriction(bench: Benchmark) -> None:
    candidate = _screen()
    pin = candidate.pins.ingestion
    assert pin is not None
    moved = {**pin.texts, "mini-en-vaccines": "sha-other"}
    candidate = candidate.model_copy(
        update={
            "pins": candidate.pins.model_copy(
                update={"ingestion": pin.model_copy(update={"texts": moved, "sha256": "x" * 64})}
            )
        }
    )
    with pytest.raises(IncomparableRuns, match="mini-en-vaccines"):
        compare(bench.manifest, [_full()], [candidate], subset=SCREEN)


def test_compare_command_refuses_then_restricts(tmp_path: Path) -> None:
    base = _write(tmp_path, "base", _full())
    cand = _write(tmp_path, "cand", _screen())
    args = ["quality", "compare", "--baseline", str(base), "--candidate", str(cand)]
    refused = CliRunner().invoke(cli_module.app, args)
    assert refused.exit_code == 2
    assert "Refused: the runs read different documents" in refused.stderr
    restricted = CliRunner().invoke(cli_module.app, [*args, "--subset", SCREEN])
    assert restricted.exit_code == 0, restricted.output
    assert "- Document subset: `screen`" in restricted.output


# --- estimate ---------------------------------------------------------------------------------


def test_estimate_prices_the_subset_documents_only() -> None:
    settings = Settings(_env_file=None, openrouter_api_key="unused-offline", api_key_hashes=[])
    real = Benchmark.load("bench-v1")
    full = estimate(real, "dev", judge=False, settings=settings)
    screen = estimate(real, "dev", judge=False, settings=settings, subset=SCREEN)
    assert (full.questions, screen.questions) == (182, 68)
    assert screen.generation_usd == pytest.approx(full.generation_usd * 68 / 182)


def test_estimate_command_takes_the_subset() -> None:
    result = CliRunner().invoke(
        cli_module.app, ["quality", "estimate", "--tier", "dev", "--subset", SCREEN]
    )
    assert result.exit_code == 0, result.output
    assert result.output.startswith("dev, subset screen (mixed): 68 questions x 1 run(s)")
    wrong = CliRunner().invoke(
        cli_module.app, ["quality", "estimate", "--tier", "smoke", "--subset", SCREEN]
    )
    assert wrong.exit_code == 2
    assert "--tier dev" in wrong.output


def test_run_command_refuses_a_subset_of_another_tier_before_any_call() -> None:
    result = CliRunner().invoke(
        cli_module.app,
        ["quality", "run", "--tier", "smoke", "--subset", SCREEN, "--budget-usd", "0.1"],
    )
    assert result.exit_code == 2
    assert "--tier dev" in result.output


# --- replays ----------------------------------------------------------------------------------


def test_replays_refuse_a_screen_run_with_a_full_run(tmp_path: Path) -> None:
    full = _write(tmp_path, "full", _full())
    screen = _write(tmp_path, "screen", _screen())
    screen_again = _write(tmp_path, "screen-2", _screen())
    stems, _ = read_reports([screen, screen_again])
    assert stems == ["screen", "screen-2"]
    with pytest.raises(ValueError, match=r"different document subsets \(full tier: full; screen"):
        read_reports([screen, full])
    assert run_subsets([full, screen]) == [("full", None), ("screen", SCREEN)]
    with pytest.raises(ValueError, match="different document subsets"):
        check_one_subset([("r", None), ("r", SCREEN)])


def test_runs_and_replays_must_share_a_subset(tmp_path: Path) -> None:
    results = tmp_path / "results"
    (results / "bench-v1").mkdir(parents=True)
    screen = _write(results / "bench-v1", "screen", _screen())
    full = _write(tmp_path, "full", _full())
    replay = replay_of(tmp_path, screen)  # its subset is the subset of the run it read
    check_inputs_profile([screen], [replay], results)
    with pytest.raises(ValueError, match="different document subsets"):
        check_inputs_profile([full], [replay], results)


@pytest.mark.parametrize(
    "command",
    [
        ["answer-check", "--model", "openai/gpt-oss-120b", "--budget-usd", "0.1"],
        ["replay-verifier", "--model", "openai/gpt-oss-120b", "--budget-usd", "0.1"],
        ["retrieval-check"],
    ],
)
def test_replay_commands_refuse_two_subsets_before_any_call(
    tmp_path: Path, command: list[str]
) -> None:
    full = _write(tmp_path, "full", _full())
    screen = _write(tmp_path, "screen", _screen())
    result = CliRunner().invoke(
        cli_module.app, [*command, "--from", str(full), "--from", str(screen)]
    )
    assert result.exit_code == 2, result.output
    assert "Refused: the runs read different document subsets" in result.stderr


def test_key_rules_and_baseline_compare_refuse_two_subsets(tmp_path: Path) -> None:
    full = _write(tmp_path, "full", _full())
    screen = _write(tmp_path, "screen", _screen())
    key_rules = CliRunner().invoke(
        cli_module.app,
        ["key-rules", "--runs", str(full), "--runs", str(screen), "--out", str(tmp_path)],
    )
    assert key_rules.exit_code == 2, key_rules.output
    assert "different document subsets" in key_rules.stderr
    table = CliRunner().invoke(
        cli_module.app, ["quality", "baseline-compare", "--run", str(full), "--run", str(screen)]
    )
    assert table.exit_code == 2, table.output
    assert "Refused: the runs read different document subsets" in table.stderr
