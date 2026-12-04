"""The test corpus (evals/datasets/corpus): manifest consistency, committed files, generators.

Downloads and generated files are not in the repository; ``make reading-check`` covers them.
"""

import io
import json
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from evals.corpus import check, fetch, generate, ooxml
from evals.corpus.manifest import CORPUS_DIR, Entry, load_manifest
from evals.corpus.ocr_truth import clean_text

ENTRIES = load_manifest()
ALLOWED_LICENSES = (
    "CC0 1.0",
    "CC BY 3.0",
    "CC BY 4.0",
    "CC BY-SA 2.5",
    "CC BY-SA 4.0",
    "Licence Ouverte 1.0 (Etalab)",
    "Licence Ouverte 2.0 (Etalab)",
    "Public domain",
)


def _entry(entry_id: str) -> Entry:
    return next(entry for entry in ENTRIES if entry.id == entry_id)


def test_manifest_has_every_kind_of_entry() -> None:
    origins = {entry.origin for entry in ENTRIES}
    assert origins == {"committed", "download", "generated", "listed"}
    assert len(ENTRIES) >= 100


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e.id)
def test_license_is_free_and_redistributable(entry: Entry) -> None:
    assert any(free in entry.license for free in ALLOWED_LICENSES), entry.license
    assert "NC" not in entry.license.split()
    assert "ND" not in entry.license.replace("-", " ").split()
    assert entry.attribution


@pytest.mark.parametrize(
    "entry", [e for e in ENTRIES if e.origin == "committed"], ids=lambda e: e.id
)
def test_committed_files_exist(entry: Entry) -> None:
    assert entry.file().is_file()


@pytest.mark.parametrize(
    "entry", [e for e in ENTRIES if e.origin == "download"], ids=lambda e: e.id
)
def test_downloads_are_pinned_to_allowed_hosts(entry: Entry) -> None:
    assert entry.download is not None
    url = urlsplit(entry.download.url)
    assert url.scheme == "https"
    assert url.hostname in fetch.ALLOWED_HOSTS
    assert entry.download.sha256 is not None and len(entry.download.sha256) == 64
    assert entry.download.bytes is not None and 0 < entry.download.bytes <= fetch.MAX_FILE_BYTES
    assert entry.path is not None and entry.path.startswith(f"downloads/{entry.id}/")


def test_downloads_fit_the_size_budget() -> None:
    total = sum(e.download.bytes or 0 for e in ENTRIES if e.download is not None)
    assert total <= fetch.MAX_RUN_BYTES


@pytest.mark.parametrize(
    "entry", [e for e in ENTRIES if e.origin == "generated"], ids=lambda e: e.id
)
def test_generated_entries_name_a_generator(entry: Entry) -> None:
    assert entry.generator in generate.GENERATORS
    assert entry.path is not None and entry.path.startswith("generated/")


def test_ocr_truth_files_exist_and_are_clean() -> None:
    ocr = [e for e in ENTRIES if e.ground_truth and e.ground_truth.startswith("ocr_truth/")]
    assert len(ocr) >= 19
    for entry in ocr:
        assert entry.ground_truth is not None
        text = (CORPUS_DIR / entry.ground_truth).read_text(encoding="utf-8")
        assert text.strip()
        assert clean_text(text) == text  # cleaning is idempotent: the file is already clean
        assert "↑" not in text


def test_ssrf_list_holds_only_test_strings() -> None:
    lines = [
        line.split(" # ")[0]
        for line in (CORPUS_DIR / "files" / "web" / "ssrf_urls.txt").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert len(lines) >= 30
    assert any("169.254.169.254" in line for line in lines)


def test_record_fills_a_null_hash(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        '- id: a\n  download: {url: "https://zenodo.org/x", sha256: null}\n'
        '- id: b\n  download: {url: "https://zenodo.org/y", sha256: null}\n'
    )
    fetch.record("b", "f" * 64, 12, manifest)
    lines = manifest.read_text().splitlines()
    assert lines[1].endswith("sha256: null}")
    assert lines[3].endswith(f"sha256: {'f' * 64}, bytes: 12}}")


def test_signature_check_refuses_a_disguised_file() -> None:
    pdf = _entry("acl-en-bert-pdf")
    fetch.check_signature(pdf, b"%PDF-1.5\n")
    with pytest.raises(fetch.FetchError):
        fetch.check_signature(pdf, b"MZ\x90\x00")  # a Windows executable, not a PDF


@pytest.mark.parametrize(
    ("encoding", "prefix"),
    [
        ("utf-16-le-bom", b"\xff\xfe"),
        ("utf-16-be-bom", b"\xfe\xff"),
        ("utf-8-bom", b"\xef\xbb\xbf"),
    ],
)
def test_text_encodings_carry_their_bom(encoding: str, prefix: bytes) -> None:
    entry = _entry("gen-fr-utf8-bom-md").model_copy(
        update={
            "params": {"source": "files/text/original-fr-listes-python.md", "encoding": encoding}
        }
    )
    assert generate.text_encoding(entry).data.startswith(prefix)


def test_docx_with_translated_styles_keeps_heading_names() -> None:
    data, truth = ooxml.docx("titre_styles")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        styles = archive.read("word/styles.xml").decode()
        document = archive.read("word/document.xml").decode()
    assert 'w:styleId="Titre1"><w:name w:val="heading 1"/>' in styles
    assert "<mc:Fallback>" in document  # the text box is stored twice, as Word does
    assert truth is not None and "| notes[1:3] | [15.5, 9] | indices 1 et 2 |" in truth


def test_archive_cases_break_exactly_their_rule() -> None:
    def infos(variant: str) -> list[zipfile.ZipInfo]:
        with zipfile.ZipFile(io.BytesIO(ooxml.zip_cap(variant))) as archive:
            return archive.infolist()

    assert len(infos("too_many_entries")) > 2000
    ratio = infos("compression_ratio")
    assert max(i.file_size / max(i.compress_size, 1) for i in ratio) > 100
    names = [i.filename for i in infos("path_traversal")]
    assert any(n.startswith("../") for n in names) and any(n.startswith("/") for n in names)


def test_pptx_has_notes_and_a_table() -> None:
    data, truth = ooxml.pptx("notes_tables")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        slide3 = archive.read("ppt/slides/slide3.xml").decode()
    assert "ppt/notesSlides/notesSlide1.xml" in names
    assert "ppt/notesSlides/notesSlide4.xml" not in names  # the last slide has no notes
    assert "<a:tbl>" in slide3
    assert truth is not None and json.dumps(truth)


def test_committed_texts_match_today_expectations() -> None:
    entries = [
        e for e in ENTRIES if e.origin == "committed" and e.submit in ("json_text", "json_markdown")
    ]
    rows = check.check(entries, with_audit=False)
    assert rows
    assert [(r.entry.id, r.differences) for r in rows if r.status != "ok"] == []


def test_a_cer_limit_needs_a_ground_truth_in_a_compared_form() -> None:
    for entry in ENTRIES:
        if entry.expected.today.max_cer is None:
            continue
        truth = entry.ground_truth or ""
        if truth.startswith("generated/"):
            # Not in the repository: its generator must produce it, as text or as pages.
            assert truth.endswith((".truth.txt", ".truth.json")), entry.id
            assert entry.generator is not None, entry.id
            produced = generate.GENERATORS[entry.generator](entry).truth
            assert isinstance(produced, str if truth.endswith(".txt") else dict), entry.id
        else:
            assert check.truth_text(entry), entry.id


def test_truth_pages_are_joined_in_page_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "doc.truth.json").write_text(json.dumps({"10": "dix", "2": "deux", "1": "un"}))
    monkeypatch.setattr(check, "CORPUS_DIR", tmp_path)
    entry = _entry("gen-fr-pptx-notes-tables").model_copy(update={"ground_truth": "doc.truth.json"})
    assert check.truth_text(entry) == "un\n\ndeux\n\ndix"


def test_cer_above_its_limit_is_a_difference() -> None:
    entry = _entry("gen-fr-utf8-bom-md")
    observed = check.Observed("accepted", language="fr", cer=0.02)
    assert check.compare(entry, observed) == ["CER 2.0 %, attendu au plus 0.0 %"]
    assert check.compare(entry, check.Observed("accepted", language="fr", cer=0.0)) == []
