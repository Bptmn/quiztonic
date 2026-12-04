"""A run keeps how it read each document, and the replays read the same text (review point 3).

The OCR text of a PDF's pages comes from a model: without it, a replay read the file without
OCR, numbered the passages differently and checked the questions against other passages.
"""

import shutil
import uuid
from datetime import date
from pathlib import Path

import pytest
import yaml

from evals.replay import recorded_documents
from evals.report import DocumentReading, DocumentReport, SuiteReport, build_report, text_sha256
from evals.runner import _Evaluator, load_manifest
from quiztonic.config import Limits, Settings
from quiztonic.domain.document import Document, OcrTranscripts
from quiztonic.domain.options import QuizOptions
from quiztonic.ingestion.sources import FileSource, ingest
from quiztonic.service import QuizService
from tests.support.fakes import ScriptedVisionModel, transcribe
from tests.support.service import build_service
from tests.unit.test_service_ocr import OCR_TEXTS, PDF_DIR

DOC = "drawn-fr"


@pytest.fixture
def settings() -> Settings:
    # Page 1 alone (314 characters) passes too: the file can be read without OCR.
    return Settings(
        _env_file=None,
        openrouter_api_key="sk-or-test",
        api_key_hashes=["0" * 64],
        limits=Limits(min_chars=200),
    )


@pytest.fixture
def drawn_suite(tmp_path: Path) -> Path:
    """A one-PDF suite: page 1 has a text layer, pages 2-4 only OCR reads (``drawn.pdf``)."""
    suite_dir = tmp_path / "datasets" / "scans"
    suite_dir.mkdir(parents=True)
    shutil.copy(PDF_DIR / "drawn.pdf", suite_dir / "drawn.pdf")
    entry = {
        "id": DOC,
        "path": "drawn.pdf",
        "format": "pdf",
        "language": "fr",
        "license": "CC0-1.0 (written for QuizTonic)",
        "source_url": None,
        "options": {"count": 2},
    }
    (suite_dir / "manifest.yaml").write_text(yaml.safe_dump([entry]), encoding="utf-8")
    return tmp_path / "datasets"


def _service(settings: Settings) -> QuizService:
    return build_service(settings, ocr=ScriptedVisionModel("vendor/vision", transcribe(OCR_TEXTS)))


async def _read_by_service(settings: Settings) -> tuple[Document, OcrTranscripts | None]:
    read: list[tuple[Document, OcrTranscripts | None]] = []
    await _service(settings).generate(
        FileSource(data=(PDF_DIR / "drawn.pdf").read_bytes(), filename="drawn.pdf"),
        QuizOptions(count=2, seed=5),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
        on_document=lambda document, ocr: read.append((document, ocr)),
    )
    assert len(read) == 1
    return read[0]


def _run(*documents: DocumentReport) -> SuiteReport:
    return build_report(
        suite="scans",
        day=date(2026, 12, 4),
        config_hash="h",
        models={},
        prompt_versions={},
        documents=list(documents),
    )


def _document(**update: object) -> DocumentReport:
    return DocumentReport(id=DOC, language="fr", format="pdf", requested=2).model_copy(
        update=update
    )


async def test_the_service_hands_over_the_document_with_its_ocr_transcripts(
    settings: Settings,
) -> None:
    document, ocr = await _read_by_service(settings)
    assert ocr is not None and sorted(ocr.texts) == [2, 3, 4]
    assert document.stats.ocr_pages == [2, 3, 4]


async def test_a_text_document_is_handed_over_without_transcripts(settings: Settings) -> None:
    from quiztonic.ingestion.sources import TextSource

    read: list[tuple[Document, OcrTranscripts | None]] = []
    await _service(settings).generate(
        TextSource(text="La photosynthèse a lieu dans les chloroplastes. " * 40, format="plain"),
        QuizOptions(count=1, seed=5),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
        on_document=lambda document, ocr: read.append((document, ocr)),
    )
    assert [ocr for _, ocr in read] == [None]


async def test_the_reading_survives_the_run_json(settings: Settings) -> None:
    document, ocr = await _read_by_service(settings)
    reading = DocumentReading.of(document, ocr)
    stored = DocumentReading.model_validate_json(reading.model_dump_json())
    assert stored == reading and stored.text_sha256 == text_sha256(document.text)
    assert stored.ocr is not None and stored.ocr.transcripts() == ocr


async def test_a_run_records_the_reading_and_measures_the_ocr_text(
    settings: Settings, drawn_suite: Path
) -> None:
    evaluate = _Evaluator(
        service=_service(settings),
        judge=None,
        settings=settings,
        embeddings=None,  # type: ignore[arg-type]  # the judge is off: no evidence to embed
        suite_dir=drawn_suite / "scans",
    )
    [entry] = load_manifest("scans", drawn_suite)
    report = await evaluate(entry)
    document, ocr = await _read_by_service(settings)
    assert report.reading == DocumentReading.of(document, ocr)
    assert report.reading.ocr is not None and sorted(report.reading.ocr.texts) == [2, 3, 4]
    # The metrics resolve the citations of OCR pages: the run measured the text it generated from.
    assert any(c["origin"] == "ocr" for q in report.questions for c in q["citations"])


async def test_a_replay_reads_the_ocr_pages_as_the_run_did(
    settings: Settings, drawn_suite: Path
) -> None:
    document, ocr = await _read_by_service(settings)
    run = _run(_document(reading=DocumentReading.of(document, ocr)))
    replayed = recorded_documents([run], [DOC], "scans", settings, drawn_suite)[DOC]
    assert replayed == document
    # Without the record, the file read today has no OCR pages: other text, other passages.
    assert ingest(FileSource(data=(PDF_DIR / "drawn.pdf").read_bytes()), settings.limits).text != (
        document.text
    )


def test_a_replay_refuses_a_text_the_ingestion_now_reads_differently(
    settings: Settings, drawn_suite: Path
) -> None:
    run = _run(_document(reading=DocumentReading(text_sha256="0" * 64)))
    with pytest.raises(ValueError, match="another text than the run did"):
        recorded_documents([run], [DOC], "scans", settings, drawn_suite)


def test_a_replay_refuses_an_older_run_whose_ocr_text_is_lost(
    settings: Settings, drawn_suite: Path
) -> None:
    run = _run(_document(cost_by_task={"ocr": 0.0015, "generation": 0.01}))
    with pytest.raises(ValueError, match="OCR read pages of it"):
        recorded_documents([run], [DOC], "scans", settings, drawn_suite)


async def test_a_replay_refuses_runs_that_read_two_texts(
    settings: Settings, drawn_suite: Path
) -> None:
    document, ocr = await _read_by_service(settings)
    with_ocr = _run(_document(reading=DocumentReading.of(document, ocr)))
    text_layer = ingest(FileSource(data=(PDF_DIR / "drawn.pdf").read_bytes()), settings.limits)
    without = _run(_document(reading=DocumentReading.of(text_layer, None)))
    with pytest.raises(ValueError, match="different texts"):
        recorded_documents([with_ocr, without], [DOC], "scans", settings, drawn_suite)


def test_an_older_run_without_ocr_is_read_with_todays_ingestion(
    settings: Settings, drawn_suite: Path
) -> None:
    replayed = recorded_documents([_run(_document())], [DOC], "scans", settings, drawn_suite)
    expected = ingest(FileSource(data=(PDF_DIR / "drawn.pdf").read_bytes()), settings.limits)
    assert replayed[DOC] == expected
