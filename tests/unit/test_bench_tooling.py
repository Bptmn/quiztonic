"""The benchmark tooling (evals/bench): statistics, integrity, comparison, annotation, variants.

Everything runs offline on a small benchmark built in a temporary folder and on fake runs.
"""

import io
import json
import math
import zipfile
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from evals.bench import stats
from evals.bench.annotate import (
    ChangedVerdict,
    Focus,
    Item,
    agreement,
    build_page,
    candidate_keys,
    changed_verdicts,
    corrected_labels,
    defects_by_outcome,
    focus_items,
    human_defect,
    items_from_jsonl,
    items_to_jsonl,
    load_selection,
    rule_b_flags,
    select_items,
    verifier_scores,
)
from evals.bench.compare import IncomparableRuns, compare
from evals.bench.integrity import core_digest, record, seal, verify
from evals.bench.manifest import BenchManifest, Benchmark
from evals.bench.run import (
    BenchRun,
    Pins,
    SplitReadRefused,
    append_history,
    check_test_read,
    estimate,
    mark_reference,
    read_history,
    run_stem,
)
from evals.bench.variants import docx_file, html_page, markdown_from_text, parse_markdown, pptx_file
from evals.blind import BlindOutcome, BlindReport
from evals.key_rules import MissingBlindVerdict, candidate_key
from evals.report import AttemptRow, DocumentReport, SlotRecord, build_report
from evals.runner import config_hash
from quiztonic.config import Settings
from quiztonic.generation.schemas import CandidateQuestion

PLACEHOLDER = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
TEXT = "Un cours de test. " * 60


# --- a small benchmark in a temporary folder ------------------------------------------------


def _document(doc_id: str, split: str, *, count: int = 4, tuned: bool = False) -> str:
    return f"""  - id: {doc_id}
    split: {split}
    title: "Document {doc_id}"
    language: fr
    domain: "test"
    genre: course
    level: "lycée"
    license: "CC0-1.0"
    attribution: "Écrit pour les tests"
    source_url: null
    published: "2026-12"
    contamination: C0
    tuning_exposed: {"true" if tuned else "false"}
    origin: "tests"
    main: {{path: documents/{doc_id}/text.txt, format: text, sha256: {PLACEHOLDER}, bytes: 1}}
    options: {{count: {count}, seed: 3}}
"""


def _manifest(documents: str, *, tiers: str = "  smoke: [a]") -> str:
    return f"""kind: quiztonic-bench
name: bench-v1
version: 1.0.0
frozen: 2026-12-03
description: "Benchmark de test"
contamination_reference: "2026-06"
default_seed: 12
tiers:
{tiers}
test_reads_per_version: 2
gates:
  regressions:
    delivery_rate: {{direction: higher, threshold: 0.03}}
    coverage: {{direction: higher, threshold: 0.05}}
    judge_key_exact: {{direction: higher, threshold: 0.03}}
    cost_per_delivered_usd: {{direction: lower, relative: 0.10, blocking: false}}
components: {{}}
documents:
{documents}"""


@pytest.fixture
def bench(tmp_path: Path) -> Benchmark:
    folder = tmp_path / "datasets" / "bench-v1"
    for doc_id in ("a", "b", "c"):
        (folder / "documents" / doc_id).mkdir(parents=True)
        (folder / "documents" / doc_id / "text.txt").write_text(f"{doc_id}: {TEXT}")
    documents = _document("a", "dev", tuned=True) + _document("b", "dev") + _document("c", "test")
    (folder / "manifest.yaml").write_text(_manifest(documents), encoding="utf-8")
    (folder / "README.md").write_text("# Test\n", encoding="utf-8")
    record(Benchmark(folder))
    return Benchmark(folder)


def _validate(text: str) -> BenchManifest:
    import yaml

    return BenchManifest.model_validate(yaml.safe_load(text))


# --- statistics -----------------------------------------------------------------------------


def test_wilson_interval() -> None:
    assert stats.wilson(0, 0) == (0.0, 1.0)
    low, high = stats.wilson(5, 10)
    assert low == pytest.approx(0.2366, abs=1e-4)
    assert high == pytest.approx(0.7634, abs=1e-4)
    low, high = stats.wilson(10, 10)
    assert high == pytest.approx(1.0)
    assert 0.6 < low < 0.75


def test_mean_interval_uses_student_t() -> None:
    mean, _, high = stats.mean_ci([1.0, 2.0, 3.0])
    assert mean == 2.0
    assert high - mean == pytest.approx(4.303 / math.sqrt(3), rel=1e-3)
    assert stats.mean_ci([5.0])[1] == -math.inf
    assert stats.t_critical(1000) == pytest.approx(stats.Z95)


def test_bootstrap_is_reproducible_and_brackets_the_mean() -> None:
    values = [0.1, 0.4, 0.2, 0.5, 0.3]
    first = stats.bootstrap_ci(values, seed=1)
    assert first == stats.bootstrap_ci(values, seed=1)
    assert first[0] < 0.3 < first[1]


def test_minimum_detectable_effect() -> None:
    plain = stats.mde(0.95, 158)
    assert plain == pytest.approx(0.069, abs=0.002)
    assert stats.mde(0.95, 158, correlation=0.5) < plain
    assert stats.mde(0.95, 158, design_effect=1.9) > plain
    assert stats.mde(0.5, 0) == math.inf


def test_agreement_statistics() -> None:
    a, b = [1, 1, 0, 0], [1, 0, 0, 0]
    assert stats.percent_agreement(a, b) == 0.75
    assert stats.cohen_kappa(a, b) == pytest.approx(0.5)
    assert stats.cohen_kappa(a, a) == 1.0
    # A rare class: high agreement, kappa collapses, AC1 does not.
    rare_a = [False] * 95 + [True] * 5
    rare_b = [False] * 94 + [True] + [False] + [True] * 4
    assert stats.gwet_ac1(rare_a, rare_b) > stats.cohen_kappa(rare_a, rare_b)
    with pytest.raises(ValueError, match="same length"):
        stats.percent_agreement([1], [1, 2])


def test_detection_rates_and_rogan_gladen() -> None:
    tpr, tnr = stats.detection_rates([True, True, False, False], [True, False, False, True])
    assert (tpr, tnr) == (0.5, 0.5)
    assert stats.rogan_gladen(0.3, 0.8, 0.9) == pytest.approx(0.2 / 0.7)
    assert math.isnan(stats.rogan_gladen(0.3, 0.5, 0.5))


# --- manifest and integrity -----------------------------------------------------------------


def test_manifest_refuses_a_tuned_document_in_test() -> None:
    with pytest.raises(ValidationError, match="seen while tuning"):
        _validate(_manifest(_document("a", "test", tuned=True)))


def test_manifest_refuses_implicit_and_unknown_tiers() -> None:
    with pytest.raises(ValidationError, match="implicit"):
        _validate(_manifest(_document("a", "dev"), tiers="  dev: [a]"))
    with pytest.raises(ValidationError, match="unknown documents"):
        _validate(_manifest(_document("a", "dev"), tiers="  smoke: [zz]"))


def test_manifest_keeps_downloads_in_their_folder() -> None:
    bad = _document("a", "dev").replace(
        "main: {path: documents/a/text.txt,", "main: {url: https://example.org/a, path: a.txt,"
    )
    with pytest.raises(ValidationError, match="downloads/"):
        _validate(_manifest(bad))


def test_tiers_and_splits(bench: Benchmark) -> None:
    manifest = bench.manifest
    assert [d.id for d in manifest.documents_for("smoke")] == ["a"]
    assert [d.id for d in manifest.documents_for("dev")] == ["a", "b"]
    assert [d.id for d in manifest.documents_for("test")] == ["c"]
    assert len(manifest.documents_for("full")) == 3
    with pytest.raises(KeyError):
        manifest.documents_for("nightly")


def test_record_seal_and_verify(bench: Benchmark) -> None:
    assert [p.message for p in verify(bench)] == ["missing: the version is not sealed"]
    digest = seal(bench)
    assert len(digest) == 64
    assert verify(bench) == []
    with pytest.raises(RuntimeError, match="sealed"):
        record(bench)
    with pytest.raises(RuntimeError, match="already sealed"):
        seal(bench)


def test_verify_catches_a_silent_edit_and_a_new_file(bench: Benchmark) -> None:
    seal(bench)
    (bench.folder / "documents" / "b" / "text.txt").write_text("changed", encoding="utf-8")
    (bench.folder / "documents" / "b" / "extra.md").write_text("new", encoding="utf-8")
    messages = {(p.path, p.message) for p in verify(bench)}
    assert ("documents/b/text.txt", "content differs from SHA256SUMS") in messages
    assert ("documents/b/extra.md", "not listed in SHA256SUMS") in messages
    assert ("documents/b/text.txt", "b: SHA-256 differs from manifest") in messages


def test_release_archive_carries_the_licences_and_is_reproducible(
    bench: Benchmark, tmp_path: Path
) -> None:
    import tarfile

    from evals.bench.fetch import pack

    (bench.folder / "LICENSE.md").write_text("# Licences\n", encoding="utf-8")
    first = pack(bench, tmp_path / "one").read_bytes()
    second = pack(bench, tmp_path / "two")
    assert second.read_bytes() == first
    with tarfile.open(second) as archive:
        assert archive.getnames()[0] == "LICENSE.md"


def test_missing_download_blocks_only_on_request(bench: Benchmark) -> None:
    variant = (
        "    variants:\n"
        f"      - {{path: downloads/b/b.pdf, format: pdf, kind: native, sha256: {PLACEHOLDER}, "
        "bytes: 10, url: https://hal.science/b}\n"
    )
    text = bench.manifest_path.read_text(encoding="utf-8")
    anchor = "    options: {count: 4, seed: 3}\n  - id: c"
    bench.manifest_path.write_text(text.replace(anchor, variant + anchor), encoding="utf-8")
    fresh = Benchmark(bench.folder)
    seal(fresh)
    missing = [p for p in verify(fresh) if "not downloaded" in p.message]
    assert len(missing) == 1
    assert not missing[0].blocking
    assert all(p.blocking for p in verify(fresh, require_downloads=True))


def test_core_digest_ignores_descriptions_but_not_options(bench: Benchmark) -> None:
    before = core_digest(bench)
    path = bench.manifest_path
    path.write_text(path.read_text().replace('title: "Document b"', 'title: "Autre"'))
    assert core_digest(Benchmark(bench.folder)) == before
    anchor = "count: 4, seed: 3}\n  - id: c"
    path.write_text(path.read_text().replace(anchor, anchor.replace("4", "5")))
    assert core_digest(Benchmark(bench.folder)) != before


# --- runs, history and comparison -----------------------------------------------------------


def _doc(doc_id: str, *, delivery: float, coverage: float = 1.0, judged: int = 0) -> DocumentReport:
    requested = 10
    delivered = round(delivery * requested)
    return DocumentReport(
        id=doc_id,
        language="fr",
        format="text",
        requested=requested,
        delivered=delivered,
        cost_by_task={"generation": 0.03},
        latency_s=40.0,
        metrics={
            "delivery_rate": delivery,
            "coverage": coverage,
            "citations_valid": 1.0,
            "first_pass_rejection_rate": 0.2,
            "cost_per_delivered_usd": 0.03 / max(delivered, 1),
        },
        judge={"key_exact": 0.9} if judged else {},
        judged=judged,
    )


def _run(
    documents: list[DocumentReport],
    *,
    core: str = "c" * 64,
    tier: str = "dev",
    config: str = "cfg1",
) -> BenchRun:
    pins = Pins(
        bench="bench-v1", version="1.0.0", manifest_sha256="m" * 64, sums_sha256="s" * 64,
        core_sha256=core, commit="0123456789abcdef", dirty=False, tier=tier,
        documents=[d.id for d in documents], config_hash=config, models={"generation": "x/y"},
        reasoning={}, prompt_versions={"generate": "v1"}, seed=12, judge=False,
        started_at="2026-12-03T10:00:00+00:00",
    )  # fmt: skip
    report = build_report(
        suite="bench-v1:dev", day=date(2026, 12, 3), config_hash=config,
        models=pins.models, prompt_versions=pins.prompt_versions, documents=documents,
        judge_skipped=True,
    )  # fmt: skip
    return BenchRun(
        pins=pins, budget_usd=1.0, spent_usd=0.15, stopped_for_budget=False, report=report
    )


DOCS = ("a", "b", "c", "d", "e")


def test_compare_flags_a_consistent_regression(bench: Benchmark) -> None:
    baseline = [_run([_doc(d, delivery=1.0) for d in DOCS])]
    candidate = [_run([_doc(d, delivery=0.9) for d in DOCS], config="cfg2")]
    result = compare(bench.manifest, baseline, candidate)
    verdicts = {m.metric: m.verdict for m in result.metrics}
    assert verdicts["delivery_rate"] == "régression"
    assert verdicts["coverage"] == "stable"
    assert verdicts["judge_key_exact"] == "non mesuré"
    assert "delivery_rate" in result.blocking_failures
    assert not result.same_configuration


def test_compare_asks_for_more_runs_when_noise_hides_the_change(bench: Benchmark) -> None:
    baseline = [_run([_doc(d, delivery=1.0) for d in DOCS])]
    noisy = [1.0, 0.7, 1.0, 1.0, 0.9]
    candidate = [_run([_doc(d, delivery=v) for d, v in zip(DOCS, noisy, strict=True)])]
    verdicts = {m.metric: m.verdict for m in compare(bench.manifest, baseline, candidate).metrics}
    assert verdicts["delivery_rate"] == "à confirmer"


def test_compare_passes_identical_runs_and_checks_hard_gates(bench: Benchmark) -> None:
    runs = [_run([_doc(d, delivery=0.9) for d in DOCS])]
    result = compare(bench.manifest, runs, runs)
    assert result.same_configuration
    assert all(m.verdict in ("stable", "non mesuré") for m in result.metrics)
    gates = {g.name: g.passed for g in result.gates}
    assert gates == {"citations_valid": True, "delivery_rate": False, "document_errors": True}
    assert result.blocking_failures == ["delivery_rate"]


def test_compare_refuses_other_cores_and_tiers(bench: Benchmark) -> None:
    baseline = [_run([_doc("a", delivery=1.0)])]
    with pytest.raises(IncomparableRuns, match="cores"):
        compare(bench.manifest, baseline, [_run([_doc("a", delivery=1.0)], core="d" * 64)])
    with pytest.raises(IncomparableRuns, match="tiers"):
        compare(bench.manifest, baseline, [_run([_doc("a", delivery=1.0)], tier="smoke")])


def test_run_stem_names_tier_config_judge_and_repeat() -> None:
    pins = _run([_doc("a", delivery=1.0)]).pins
    assert run_stem(pins, date(2026, 12, 3), None) == "2026-12-03_dev_cfg1_nojudge"
    assert run_stem(pins, date(2026, 12, 3), 2) == "2026-12-03_dev_cfg1_nojudge_r2"


def test_test_split_needs_a_reason_and_has_a_read_budget(bench: Benchmark, tmp_path: Path) -> None:
    results = tmp_path / "results"
    check_test_read(bench, "dev", None, results)
    with pytest.raises(SplitReadRefused, match="reason"):
        check_test_read(bench, "test", None, results)
    check_test_read(bench, "full", "nouveau modèle", results)
    for n in range(2):
        run = _run([_doc("c", delivery=1.0)], tier="test")
        append_history(bench, {**_history(run), "run": f"r{n}"}, results)
    with pytest.raises(SplitReadRefused, match="2 test reads"):
        check_test_read(bench, "test", "encore", results)


def _history(run: BenchRun) -> dict[str, Any]:
    from evals.bench.run import history_row

    return history_row(run, "2026-12-03_dev_cfg1_nojudge")


def test_history_and_reference(bench: Benchmark, tmp_path: Path) -> None:
    results = tmp_path / "results"
    append_history(bench, _history(_run([_doc(d, delivery=1.0) for d in DOCS])), results)
    rows = read_history(bench, results)
    assert rows[0]["delivered"] == 50
    assert rows[0]["reference"] is False
    mark_reference(bench, rows[0]["run"], results)
    page = (results / "bench-v1" / "HISTORY.md").read_text(encoding="utf-8")
    assert "`2026-12-03_dev_cfg1_nojudge`" in page
    assert "| oui |" in page
    with pytest.raises(KeyError):
        mark_reference(bench, "missing", results)


def test_estimate_uses_the_last_run_of_the_same_configuration(
    bench: Benchmark, tmp_path: Path
) -> None:
    settings = Settings(openrouter_api_key="unused-offline", api_key_hashes=[])
    results = tmp_path / "results"
    default = estimate(bench, "dev", judge=False, settings=settings, results_dir=results)
    assert default.questions == 8
    assert default.total_usd == pytest.approx(8 * 0.0035)
    row = {**_history(_run([_doc("a", delivery=1.0)])), "config_hash": config_hash(settings)}
    row.update(generation_cost_usd=0.10, delivered=10)
    append_history(bench, row, results)
    measured = estimate(bench, "dev", judge=True, settings=settings, results_dir=results)
    assert measured.generation_usd == pytest.approx(8 * 0.01)
    assert measured.judge_usd > 0


# --- annotation -----------------------------------------------------------------------------


def _item(**changes: Any) -> Item:
    base: dict[str, Any] = {
        "item": "v1-0001", "document": "a", "split": "dev", "language": "fr", "run": "r",
        "slot": "s1", "type": "single", "stem": "Quand ?", "options": ["1789", "1790", "1791"],
        "key": [0], "citations": [{"quote": "en 1789"}], "accepted": True, "codes": [],
    }  # fmt: skip
    return Item(**{**base, **changes})


def test_human_defect() -> None:
    item = _item()
    assert human_defect(item, {"options": ["true", "false", "false"]}) is False
    assert human_defect(item, {"options": ["true", "undetermined", "false"]}) is True
    assert human_defect(item, {"options": ["false", "false", "false"]}) is True
    assert human_defect(item, {"options": ["true", None, "false"]}) is None


def test_agreement_and_verifier_scores() -> None:
    items = [_item(item="v1-0001"), _item(item="v1-0002", accepted=False)]
    sound = {"options": ["true", "false", "false"]}
    broken = {"options": ["true", "true", "false"]}
    labels = {"labels": {"v1-0001": sound, "v1-0002": broken}}
    same = agreement(items, labels, labels)
    assert same.percent == 1.0
    assert same.items == 2
    scores = verifier_scores(items, labels)
    assert (scores.defects, scores.tpr, scores.tnr) == (1, 1.0, 1.0)
    assert (scores.caught, scores.kept) == (1, 1)
    assert (same.option_matches, same.defect_matches) == (6, 2)
    flipped = verifier_scores(items, labels, {"v1-0001": True, "v1-0002": False})
    assert (flipped.caught, flipped.kept, flipped.tpr, flipped.tnr) == (0, 0, 0.0, 0.0)


def _annotation_run() -> BenchRun:
    documents = []
    for doc_id in DOCS:
        doc = _doc(doc_id, delivery=1.0)
        doc.questions = [
            {"id": f"{doc_id}-q{k}", "type": "single", "stem": f"Q{k}", "options": ["x", "y"],
             "correct_indices": [0], "citations": [{"quote": "x"}]}
            for k in range(3)
        ]  # fmt: skip
        doc.slots = [
            SlotRecord(
                id=f"{doc_id}-s{k}",
                zone_id=k,
                difficulty="easy",
                type="single",
                replacement_of=None,
                status="accepted",
                attempts=2,
                history=[
                    AttemptRow(
                        attempt=1,
                        candidate={"stem": "R", "options": ["x", "y"], "correct_indices": [1]},
                        failures=[{"code": code}],
                    )
                ],
            )
            for k, code in enumerate(["key_exact", "answer_unsupported", "citation_invalid"])
        ]
        documents.append(doc)
    return _run(documents)


def test_select_items_balances_verdicts_and_hides_the_key() -> None:
    items = select_items({"r1": _annotation_run()}, {d: "dev" for d in DOCS}, count=10, seed=0)
    assert len(items) == 10
    assert min(i.item for i in items) == "v1-0001"
    rejected = [i for i in items if not i.accepted]
    assert len(rejected) == 5
    assert all("key_exact" in i.codes for i in rejected)
    assert {i.document for i in items} == set(DOCS)
    assert items_from_jsonl(items_to_jsonl(items)) == items
    blind = items[0].blind()
    assert "key" not in blind
    assert "accepted" not in blind
    assert "codes" not in blind


def test_select_items_draws_a_subset_with_its_own_ids() -> None:
    items = select_items(
        {"r1": _annotation_run()},
        {d: "dev" for d in DOCS},
        count=6,
        seed=0,
        documents={"a", "b"},
        prefix="v1-h",
    )
    assert {i.document for i in items} == {"a", "b"}
    assert sorted(i.item for i in items)[0] == "v1-h-0001"


def test_selection_gives_the_rest_to_one_subset(tmp_path: Path) -> None:
    path = tmp_path / "selection.yaml"
    path.write_text(
        "seed: 3\n"
        "subsets:\n"
        "  human: {prefix: v1-h, count: 4, annotators: [baptiste, claude], documents: [a, c]}\n"
        "  llm: {prefix: v1-l, count: 4, annotators: [claude], documents: rest}\n",
        encoding="utf-8",
    )
    seed, subsets = load_selection(path, DOCS)
    assert seed == 3
    assert subsets["human"].documents == ["a", "c"]
    assert subsets["llm"].documents == ["b", "d", "e"]
    assert subsets["llm"].annotators == ["claude"]
    path.write_text(path.read_text().replace("[a, c]", "[a, z]"), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown documents"):
        load_selection(path, DOCS)


def test_items_carry_the_verifier_detail_of_a_key_rejection() -> None:
    run = _annotation_run()
    run.report.documents[0].slots[0].history[0].failures = [
        {"code": "key_exact", "detail": "not determinable: options [0]"}
    ]
    run.report.documents[1].slots[0].history[0].failures = [
        {"code": "key_exact", "detail": "verifier disagrees on options [0, 1]"}
    ]
    items = select_items({"r1": run}, {d: "dev" for d in DOCS}, count=20, seed=0)
    by_doc = {i.document: i for i in items if not i.accepted and "key_exact" in i.codes}
    assert by_doc["a"].undetermined == [0] and by_doc["a"].disputed == []
    assert by_doc["a"].rule_b_case()
    assert by_doc["b"].disputed == [0, 1] and not by_doc["b"].rule_b_case()
    assert "undetermined" not in by_doc["a"].blind()


def test_focus_keeps_the_ids_and_puts_undetermined_rejections_first() -> None:
    def rejected(n: int, **changes: Any) -> Item:
        return _item(
            **{"item": f"v1-h-{n:04d}", "accepted": False, "codes": ["key_exact"], **changes}
        )

    items = [
        rejected(1, undetermined=[2]),
        rejected(2, undetermined=[1]),
        rejected(3, disputed=[0, 1]),
        rejected(4, undetermined=[1], codes=["distractors_plausible", "key_exact"]),
        *[_item(item=f"v1-h-{n:04d}", document=d) for n, d in ((5, "a"), (6, "a"), (7, "b"))],
    ]
    chosen = focus_items(items, Focus(annotator="baptiste", count=5, delivered=2), seed=0)
    ids = [i.item for i in chosen]
    assert ids == sorted(ids)
    assert {"v1-h-0001", "v1-h-0002", "v1-h-0003"} <= set(ids)
    assert "v1-h-0004" not in ids  # undetermined plus another failure comes last
    assert {i.document for i in chosen if i.accepted} == {"a", "b"}  # one document after another
    assert focus_items(items, Focus("baptiste", 5, 2), seed=0) == chosen


def test_selection_focus_is_checked(tmp_path: Path) -> None:
    path = tmp_path / "selection.yaml"
    focus = "focus: {annotator: baptiste, count: 2, delivered: 1}"
    path.write_text(
        "seed: 0\n"
        "subsets:\n"
        "  human: {prefix: v1-h, count: 4, annotators: [baptiste, claude], documents: [a],\n"
        f"    {focus}}}\n"
        "  llm: {prefix: v1-l, count: 4, annotators: [claude], documents: rest}\n",
        encoding="utf-8",
    )
    _, subsets = load_selection(path, DOCS)
    assert subsets["human"].focus == Focus("baptiste", 2, 1)
    assert subsets["llm"].focus is None
    path.write_text(
        path.read_text().replace("annotator: baptiste", "annotator: x"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="not an annotator"):
        load_selection(path, DOCS)


def test_annotation_page_is_blind_and_safe() -> None:
    item = _item(stem="</script><b>Quand ?")
    page = build_page("bench-v1", [item], {"a": "Texte </script> du document"})
    assert "</script><b>" not in page
    assert "correct_indices" not in page
    assert '"accepted"' not in page
    assert '"key"' not in page
    # The page still works where the browser refuses storage, and says so.
    assert "localStorage.getItem" not in page
    assert "refuse la sauvegarde automatique" in page


# --- component commands on recorded runs ------------------------------------------------------


def test_component_commands_read_benchmark_runs(bench: Benchmark, tmp_path: Path) -> None:
    from evals.replay import read_report
    from evals.runner import is_benchmark, load_manifest

    datasets = bench.folder.parent
    assert is_benchmark("bench-v1:dev", datasets)
    entries = load_manifest("bench-v1:dev", datasets)
    assert [e.id for e in entries] == ["a", "b", "c"]
    assert entries[0].path == "documents/a/text.txt"
    run = _run([_doc(d, delivery=1.0) for d in DOCS])
    path = tmp_path / "run.json"
    path.write_text(run.model_dump_json(), encoding="utf-8")
    assert read_report(path) == run.report


# --- variants -------------------------------------------------------------------------------

COURSE = """# Les glaciers

Un glacier avance de **quelques mètres** par an.

## Régime juridique

- Premier principe.
- Second principe.

1. Étape une.

| Commune | Surface |
|---|---|
| Valdes | 12 ha |
"""


def test_parse_markdown_blocks() -> None:
    kinds = [b.kind for b in parse_markdown(COURSE)]
    assert kinds == ["title", "p", "h1", "ul", "ul", "ol", "table"]
    table = parse_markdown(COURSE)[-1]
    assert table.rows == (("Commune", "Surface"), ("Valdes", "12 ha"))


def test_markdown_from_text() -> None:
    text = "La photosynthèse\n\nIntroduction\nLes plantes captent la lumière.\n# Bilan\n"
    assert markdown_from_text(text) == (
        "# La photosynthèse\n\n## Introduction\nLes plantes captent la lumière.\n## Bilan\n"
    )


def test_office_and_html_variants_are_well_formed() -> None:
    docx = zipfile.ZipFile(io.BytesIO(docx_file(COURSE, title="Les glaciers", language="fr").data))
    assert "word/document.xml" in docx.namelist()
    assert "quelques mètres" in docx.read("word/document.xml").decode("utf-8")
    pptx = pptx_file(COURSE, title="Les glaciers", language="fr")
    archive = zipfile.ZipFile(io.BytesIO(pptx.data))
    assert "ppt/presentation.xml" in archive.namelist()
    assert any(name.startswith("ppt/slides/slide") for name in archive.namelist())
    page = html_page(COURSE, title="Les glaciers", language="fr")
    html = page.data.decode("utf-8")
    assert "<article" in html
    assert "<table" in html
    assert page.truth == COURSE


# --- the paid command, offline --------------------------------------------------------------


async def test_run_tier_records_a_run_with_its_pins(
    bench: Benchmark, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    import quiztonic.wiring as wiring_module
    from evals.bench.run import BudgetExceeded, load_run, run_tier
    from quiztonic.llm.catalog import CatalogCheck
    from tests.graph.conftest import SECTIONS, markdown_course
    from tests.support.service import CostedEmbeddings, build_service

    settings = Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])
    for doc_id in ("a", "b", "c"):
        path = bench.folder / "documents" / doc_id / "text.txt"
        path.write_text(markdown_course(SECTIONS), encoding="utf-8")
    record(bench)
    fresh = Benchmark(bench.folder)

    class _Catalog:
        async def current(self) -> CatalogCheck:
            return CatalogCheck(ok=True)

    @asynccontextmanager
    async def fake_wiring(_: Settings) -> Any:
        yield SimpleNamespace(
            service=build_service(settings),
            models=SimpleNamespace(judge=None),
            embeddings=CostedEmbeddings(),
            catalog=_Catalog(),
        )

    monkeypatch.setattr(wiring_module, "open_wiring", fake_wiring)
    results = tmp_path / "results"
    common: dict[str, Any] = {"use_judge": False, "use_langsmith": False, "results_dir": results}

    written = await run_tier(fresh, "smoke", settings, budget_usd=0.5, **common)

    assert [p.suffix for p in written] == [".md"]
    run = load_run(written[0].with_suffix(".json"))
    assert run.pins.tier == "smoke"
    assert run.pins.documents == ["a"]
    assert run.pins.core_sha256 == core_digest(fresh)
    assert run.pins.sums_sha256 is None
    assert run.pins.seed == 12
    assert run.report.totals.requested == 4
    assert read_history(fresh, results)[0]["run"] == written[0].stem
    assert "| Split |" in written[0].read_text(encoding="utf-8")
    with pytest.raises(BudgetExceeded):
        await run_tier(fresh, "dev", settings, budget_usd=0.0001, **common)
    with pytest.raises(SplitReadRefused):
        await run_tier(fresh, "test", settings, budget_usd=1.0, **common)


def test_defects_are_counted_per_verifier_outcome() -> None:
    items = [
        _item(item="v1-0001"),  # delivered, labelled sound
        _item(item="v1-0002", accepted=False, codes=["key_exact"], undetermined=[2]),  # rule b
        _item(item="v1-0003", accepted=False, codes=["key_exact"], disputed=[1]),
        _item(item="v1-0004", accepted=False, codes=["self_contained"]),
        _item(item="v1-0005"),  # not labelled
    ]
    sound = {"options": ["true", "false", "false"], "support": "yes", "comment": ""}
    undetermined = {"options": ["true", "false", "undetermined"], "support": "yes", "comment": ""}
    labels = {
        "labels": {
            "v1-0001": sound,
            "v1-0002": undetermined,
            "v1-0003": sound,
            "v1-0004": sound,
        }
    }
    assert defects_by_outcome(items, labels) == {
        "delivered": (1, 0),
        "rule_b": (1, 1),
        "key_disputed": (1, 0),
        "other_criteria": (1, 0),
    }


def test_reference_labels_follow_the_fixed_confidence_rule() -> None:
    from evals.bench.annotate import disputed_items, reference_labels

    items = [
        _ref_item("v1-h-0001"),
        _ref_item("v1-h-0002"),
        _ref_item("v1-h-0003"),
        _ref_item("v1-h-0004"),
        _ref_item("v1-h-0005"),
    ]
    sound = ["false", "true", "false", "false"]
    loose = ["undetermined", "true", "false", "false"]
    primary = {
        "labels": {
            "v1-h-0001": {"options": sound, "support": "yes", "rationale": "a"},
            "v1-h-0002": {"options": loose, "support": "yes"},
            "v1-h-0003": {"options": sound, "support": "yes"},
            "v1-h-0004": {"options": sound, "support": "yes"},
            "v1-h-0005": {"options": sound, "support": "yes"},
        }
    }
    second = {
        "labels": {
            "v1-h-0001": {"options": sound, "support": "partial"},
            "v1-h-0002": {"options": ["false", "true", "undetermined", "false"]},
            "v1-h-0003": {"options": loose},
            "v1-h-0005": {"options": loose},
        }
    }
    assert disputed_items(items, primary, second) == ["v1-h-0003", "v1-h-0005"]
    arbitrated = {"labels": {"v1-h-0003": {"options": loose, "support": "no", "comment": "c"}}}
    found = reference_labels(items, primary, second, arbitrated)
    assert {k: (v["confidence"], v["source"]) for k, v in found.items()} == {
        "v1-h-0001": ("high", "agreement"),
        "v1-h-0002": ("medium", "primary"),
        "v1-h-0003": ("low", "arbitration"),
        "v1-h-0004": ("medium", "primary_only"),
    }
    assert found["v1-h-0001"]["support"] == "yes" and found["v1-h-0001"]["rationale"] == "a"
    assert found["v1-h-0003"]["options"] == loose and found["v1-h-0003"]["comment"] == "c"


def _ref_item(item: str) -> Item:
    return _item(item=item, options=["A", "B", "C", "D"], key=[1])


# --- human spot check and rule (b) on the reference (bench-v1 1.3.0) --------------------------

SOUND = ["true", "false", "false"]
LOOSE = ["true", "false", "undetermined"]


def _candidate(stem: str) -> dict[str, Any]:
    return {
        "type": "single", "stem": stem, "options": ["1789", "1790", "1791"],
        "correct_indices": [0], "explanation": "e", "citations": [],
    }  # fmt: skip


def _spot_run() -> BenchRun:
    """Document ``a``: slot s0 rejected once for an undetermined option (rule b case), slot s1
    rejected once on a disputed key, slot s2 rejected for an undetermined option twice."""
    doc = _doc("a", delivery=1.0)
    undetermined = {"code": "key_exact", "detail": "not determinable: options [2]"}
    disputed = {"code": "key_exact", "detail": "verifier disagrees on options [0, 1]"}
    rows = {
        "a-s0": [(1, "Q0", undetermined)],
        "a-s1": [(1, "Q1", disputed)],
        "a-s2": [(1, "Q2", undetermined), (2, "Q3", undetermined)],
    }
    doc.slots = [
        SlotRecord(
            id=slot_id,
            zone_id=k,
            difficulty="easy",
            type="single",
            replacement_of=None,
            status="accepted",
            attempts=len(history) + 1,
            history=[
                AttemptRow(attempt=n, candidate=_candidate(stem), failures=[failure])
                for n, stem, failure in history
            ],
        )
        for k, (slot_id, history) in enumerate(rows.items())
    ]
    return _run([doc])


def _spot_items() -> list[Item]:
    common = {"document": "a", "run": "r1", "type": "single", "options": ["1789", "1790", "1791"]}
    return [
        _item(item="v1-h-0001", slot="a-s0#1", stem="Q0", accepted=False, codes=["key_exact"],
              undetermined=[2], **common),
        _item(item="v1-h-0002", slot="a-s1#1", stem="Q1", accepted=False, codes=["key_exact"],
              disputed=[0, 1], **common),
        _item(item="v1-h-0003", slot="a-s2#2", stem="Q3", accepted=False, codes=["key_exact"],
              undetermined=[2], **common),
        _item(item="v1-h-0004", slot="a-q0", stem="Q4", **common),
    ]  # fmt: skip


def _key(stem: str) -> str:
    return candidate_key("a", CandidateQuestion.model_validate(_candidate(stem)))


def test_candidate_keys_find_the_recorded_attempt() -> None:
    keys = candidate_keys(_spot_items(), {"r1": _spot_run()})
    assert keys == {"v1-h-0001": _key("Q0"), "v1-h-0002": _key("Q1"), "v1-h-0003": _key("Q3")}
    with pytest.raises(KeyError, match="not loaded"):
        candidate_keys(_spot_items(), {})
    lost = Item(**{**_spot_items()[0].__dict__, "slot": "a-s0#9"})
    with pytest.raises(KeyError, match="not found"):
        candidate_keys([lost], {"r1": _spot_run()})


def test_rule_b_flags_take_the_blind_decision_only_for_rule_b_cases() -> None:
    items = _spot_items()
    keys = candidate_keys(items, {"r1": _spot_run()})
    flags = rule_b_flags(items, keys, {_key("Q0"): True, _key("Q3"): None})
    # Accepted by the solver; disputed key stays rejected; failed call rejects; delivered stays.
    assert flags == {"v1-h-0001": False, "v1-h-0002": True, "v1-h-0003": True, "v1-h-0004": False}
    assert rule_b_flags(items, keys, {_key("Q0"): False, _key("Q3"): True})["v1-h-0001"] is True
    with pytest.raises(MissingBlindVerdict, match="v1-h-0003"):
        rule_b_flags(items, keys, {_key("Q0"): True})


def test_corrected_labels_let_complete_spot_check_labels_win() -> None:
    items = _spot_items()
    reference = {
        "annotator": "ref",
        "labels": {i.item: {"options": LOOSE, "support": "yes"} for i in items},
    }
    spot = {
        "annotator": "Baptiste",
        "labels": {
            "v1-h-0001": {"options": SOUND, "support": "yes"},
            "v1-h-0002": {"options": LOOSE, "support": None},
            "v1-h-0003": {"options": [None, None, None], "support": None},
        },
    }
    corrected = corrected_labels(items, reference, spot)
    assert corrected["labels"]["v1-h-0001"]["options"] == SOUND
    assert corrected["labels"]["v1-h-0003"]["options"] == LOOSE  # incomplete: reference kept
    assert corrected["annotator"] == "ref + Baptiste"
    assert reference["labels"]["v1-h-0001"]["options"] == LOOSE  # the reference is untouched
    assert changed_verdicts(items, reference, corrected) == [
        ChangedVerdict(item="v1-h-0001", before=True, after=False)
    ]
    assert changed_verdicts(items, reference, spot) == changed_verdicts(items, reference, corrected)


def test_agreement_cli_scores_both_labellings_under_both_rules(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from quiztonic.cli import app

    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "r1.json").write_text(_spot_run().model_dump_json(), encoding="utf-8")
    items = tmp_path / "items.jsonl"
    items.write_text(items_to_jsonl(_spot_items()), encoding="utf-8")
    loose = {i.item: {"options": LOOSE, "support": "yes"} for i in _spot_items()}
    reference = tmp_path / "reference.json"
    reference.write_text(json.dumps({"annotator": "ref", "labels": loose}), encoding="utf-8")
    spot = tmp_path / "spot.json"
    spot.write_text(
        json.dumps({"annotator": "B", "labels": {"v1-h-0001": {"options": SOUND}}}),
        encoding="utf-8",
    )
    outcome = {
        "origin": "run", "source": "r1", "suite": "bench-v1:dev", "document_id": "a",
        "type": "single", "stem": "Q", "options": ["1789", "1790", "1791"],
        "correct_indices": [0], "undetermined": [2], "rationales": [],
    }  # fmt: skip
    blind = BlindReport(
        date="2026-12-04", model="v/solver", reasoning=None, seed=0, budget_usd=1.0,
        spent_usd=0.0, stopped_by_budget=False, cost_per_call_usd=None,
        input_tokens_per_call=None, output_tokens_per_call=None,
        outcomes=[
            BlindOutcome(key=_key("Q0"), defensible=[0], accepted=True, error=None, **outcome),
            BlindOutcome(key=_key("Q3"), defensible=None, accepted=None, error="x", **outcome),
        ],
    )  # fmt: skip
    blind_path = tmp_path / "blind.json"
    blind_path.write_text(blind.model_dump_json(), encoding="utf-8")
    base = ["bench", "agreement", "--items", str(items), "--labels", str(reference)]
    result = CliRunner().invoke(
        app,
        [*base, "--corrected-by", str(spot), "--blind", str(blind_path),
         "--results-dir", str(runs)],
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert "reference.json, strict: 4 labelled items, 4 defects; TPR 75% (3/4" in result.output
    assert "reference.json, rule (b): 4 labelled items, 4 defects; TPR 50% (2/4" in result.output
    assert "Contested by spot.json (1): v1-h-0001 defect -> sound" in lines
    assert any(
        line.startswith("reference.json corrected by spot.json, rule (b): 4 labelled items, "
                        "3 defects; TPR 67% (2/3") and "TNR 100% (1/1" in line
        for line in lines
    )  # fmt: skip
    assert "option labels 67% (2/3" in result.output
    missing = CliRunner().invoke(app, [*base, "--blind", str(blind_path), "--results-dir", "nope"])
    assert missing.exit_code == 2
    assert CliRunner().invoke(app, [*base, "--labels", str(spot), "--labels", str(spot)]).exit_code
