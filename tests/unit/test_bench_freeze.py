"""The frozen benchmark versions (evals/datasets/bench-v*, DESIGN C-25) never change silently.

Two pins per version:

* ``RELEASES``: the SHA-256 of ``SHA256SUMS`` for each released version. Any change to a
  committed file of the folder, even its README, fails here. The fix is a new version: a new
  ``SHA256SUMS``, a new line below and a CHANGELOG entry, never an edit of an existing line.
* ``CORES``: the core digest for each MAJOR, what a run measures (documents, splits, options,
  SHA-256 of the files that run, tiers, gates). It never changes inside a MAJOR: a change there
  is a new folder ``bench-v<MAJOR+1>``.

Downloads are not in the repository; ``make bench-verify`` checks them where they are present.
"""

import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml

from evals.bench.annotate import (
    SELECTION_FILE,
    changed_verdicts,
    items_from_jsonl,
    load_selection,
)
from evals.bench.fetch import ALLOWED_HOSTS, downloads
from evals.bench.ingestion import current, recorded_path
from evals.bench.integrity import committed_files, core_digest, parse_sums, sums_digest, verify
from evals.bench.manifest import CURRENT, DATASETS_DIR, RUNNABLE_FORMATS, SUMS_NAME, Benchmark
from quiztonic.config import Settings

RELEASES: dict[str, dict[str, str]] = {
    "bench-v1": {
        "1.0.0": "0e1463ad6ad27342576c63702267cbb2ded521f261d6aa504ee2ccb59267550a",
        "1.1.0": "a690ab50714696c4b38ed8d228f5d820551c117050882fe7df3150af613291ef",
        "1.2.0": "450f055f4a31a899a50ee0287437784d01a757dd31fd39c6e7910363d00be6ba",
        "1.3.0": "2b235d0a289a964f3cd785657b3f41ded57321e0e53580bc180966130ec92043",
    },
}
CORES: dict[str, str] = {
    "bench-v1": "f650c78e05de48950675181fb44b4d4c17759caa99938156f669a8bc08ad2f4e",
}
ALLOWED_LICENSES = frozenset(
    {
        "CC0-1.0",
        "CC-BY-4.0",
        "CC-BY-SA-2.5",
        "Domaine public",
        "Licence Ouverte 1.0 (Etalab)",
        "Licence Ouverte 2.0 (Etalab)",
    }
)
VERSIONS = sorted(p.name for p in DATASETS_DIR.glob("bench-v*") if p.is_dir())


@pytest.fixture(params=VERSIONS)
def bench(request: pytest.FixtureRequest) -> Benchmark:
    return Benchmark.load(request.param)


def test_every_benchmark_folder_is_pinned() -> None:
    assert VERSIONS, "no benchmark folder found"
    assert set(VERSIONS) == set(RELEASES) == set(CORES)
    assert CURRENT in VERSIONS


def test_released_version_matches_its_pin(bench: Benchmark) -> None:
    version = bench.manifest.version
    assert version in RELEASES[bench.name], (
        f"{bench.name} {version} is not pinned: add its SHA256SUMS digest to RELEASES"
    )
    assert sums_digest(bench.folder) == RELEASES[bench.name][version], (
        f"{bench.name}/{SUMS_NAME} changed: a frozen version is never edited in place. "
        "Create a new version (README, Versions) instead."
    )


def test_folder_matches_sha256sums(bench: Benchmark) -> None:
    blocking = [p for p in verify(bench) if p.blocking]
    assert blocking == [], "\n".join(f"{p.path}: {p.message}" for p in blocking)


def test_core_is_stable_within_the_major(bench: Benchmark) -> None:
    assert core_digest(bench) == CORES[bench.name], (
        f"What {bench.name} measures changed (documents, splits, options, files that run, "
        "tiers or gates): that is a new MAJOR version, in a new folder."
    )


def test_folder_name_matches_the_major(bench: Benchmark) -> None:
    major = bench.manifest.version.split(".")[0]
    assert bench.name == f"bench-v{major}"
    assert bench.manifest.name == bench.name


def test_every_pinned_version_has_a_changelog_entry(bench: Benchmark) -> None:
    changelog = (bench.folder / "CHANGELOG.md").read_text(encoding="utf-8")
    for version in RELEASES[bench.name]:
        assert f"## {version} (" in changelog, f"CHANGELOG.md has no entry for {version}"


def test_sha256sums_lists_every_committed_file(bench: Benchmark) -> None:
    sums = parse_sums((bench.folder / SUMS_NAME).read_text(encoding="utf-8"))
    files = {p.relative_to(bench.folder).as_posix() for p in committed_files(bench.folder)}
    assert set(sums) == files
    for required in ("manifest.yaml", "README.md", "CHANGELOG.md", "LICENSE.md"):
        assert required in sums


def test_licences_are_allowed_and_attributed(bench: Benchmark) -> None:
    licence_file = (bench.folder / "LICENSE.md").read_text(encoding="utf-8")
    for document in bench.manifest.documents:
        assert document.license in ALLOWED_LICENSES, f"{document.id}: {document.license}"
        assert document.attribution.strip(), document.id
        assert f"`{document.id}`" in licence_file, f"{document.id} missing from LICENSE.md"


def test_test_split_was_never_seen_while_tuning(bench: Benchmark) -> None:
    for document in bench.manifest.documents_for("test"):
        assert not document.tuning_exposed, document.id
    assert bench.manifest.documents_for("test"), "an empty test split"


def test_smoke_tier_stays_in_dev(bench: Benchmark) -> None:
    smoke = bench.manifest.documents_for("smoke")
    assert smoke
    assert all(d.split == "dev" for d in smoke)


def test_documents_are_mostly_french(bench: Benchmark) -> None:
    documents = bench.manifest.documents
    french = sum(d.options.count for d in documents if d.language == "fr")
    assert french / sum(d.options.count for d in documents) >= 0.65


def test_downloads_are_pinned_on_allowed_hosts(bench: Benchmark) -> None:
    files = downloads(bench)
    assert files
    for file in files:
        assert file.url.startswith("https://"), file.path
        assert urlsplit(file.url).hostname in ALLOWED_HOSTS, file.url
        assert len(file.sha256) == 64, file.path
        assert file.path.startswith("downloads/"), file.path


def test_component_truths_are_committed(bench: Benchmark) -> None:
    component = bench.manifest.components.get("ocr")
    if component is None or component.path is None:
        pytest.skip("no OCR component")
    pages = yaml.safe_load((bench.folder / component.path / "pages.yaml").read_text())["pages"]
    sums = parse_sums((bench.folder / SUMS_NAME).read_text(encoding="utf-8"))
    for page in pages:
        assert f"{component.path}/{page['truth']}" in sums, page["id"]


def test_annotation_selection_covers_every_document_once(bench: Benchmark) -> None:
    """The human subset is fixed before any run; Claude labels every subset."""
    component = bench.manifest.components.get("verifier")
    if component is None or component.path is None:
        pytest.skip("no verifier component")
    ids = [d.id for d in bench.manifest.documents]
    _, subsets = load_selection(bench.folder / component.path / SELECTION_FILE, ids)
    assert sorted(d for s in subsets.values() for d in s.documents) == sorted(ids)
    human = subsets["human"]
    assert {"baptiste", "claude"} <= set(human.annotators)
    assert all("claude" in s.annotators for s in subsets.values())
    assert {bench.manifest.document(d).split for d in human.documents} == {"dev", "test"}


SPOTCHECK_FILE = "labels-human-spotcheck.json"


def test_human_spotcheck_names_its_contested_items(bench: Benchmark) -> None:
    """A person's spot check never overrides the model reference silently (bench-v1 1.3.0).

    Its labels stay in their own file; ``contested`` must name exactly the items whose defect
    verdict differs from ``labels-final.json``, and only items the person was asked or labelled.
    """
    component = bench.manifest.components.get("verifier")
    folder = bench.folder / str(component.path) if component and component.path else None
    if folder is None or not (folder / SPOTCHECK_FILE).exists():
        pytest.skip("no human spot check")
    spot = json.loads((folder / SPOTCHECK_FILE).read_text(encoding="utf-8"))
    reference = json.loads((folder / "labels-final.json").read_text(encoding="utf-8"))
    items = [
        item
        for name in ("items-human.jsonl", "items-llm.jsonl")
        for item in items_from_jsonl((folder / name).read_text(encoding="utf-8"))
    ]
    assert spot["source"] == "human"
    assert set(spot["labels"]) <= {i.item for i in items}
    assert set(spot["asked"]) <= set(spot["labels"])
    for label in spot["labels"].values():
        assert all(v in (None, "true", "false", "undetermined") for v in label["options"])
    changed = changed_verdicts(items, reference, spot)
    assert sorted(spot["contested"]) == sorted(c.item for c in changed)


def test_recorded_ingestion_matches_today_for_committed_files(bench: Benchmark) -> None:
    """The ingestion still extracts the same text from every committed runnable file.

    A failure means the ingestion code changed: runs before and after no longer read the same
    text. Check the difference with ``make bench-check``, then record it with
    ``uv run quiztonic bench check --update`` and say so in the PR.
    """
    recorded = json.loads(recorded_path(bench).read_text(encoding="utf-8"))
    settings = Settings(openrouter_api_key="unused-offline", api_key_hashes=[])
    now = current(bench, settings)
    committed = {
        f.path
        for d in bench.manifest.documents
        for f in d.files
        if f.committed and f.format in RUNNABLE_FORMATS
    }
    assert committed <= set(recorded), sorted(committed - set(recorded))
    changed = sorted(path for path in committed if recorded[path] != now[path])
    assert changed == [], f"ingestion output changed for {changed}"


def test_runs_record_their_pins() -> None:
    """Every recorded run names its version, core, commit, models and prompts."""
    runs = sorted(Path(DATASETS_DIR.parent / "results").glob("bench-v*/runs/*.json"))
    for path in runs:
        pins = json.loads(path.read_text(encoding="utf-8"))["pins"]
        for key in ("version", "core_sha256", "commit", "models", "prompt_versions", "seed"):
            assert pins.get(key) not in (None, "", {}), f"{path.name}: {key}"
