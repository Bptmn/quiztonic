from pathlib import Path

import pytest

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    PayloadTooLarge,
    PdfNoTextLayer,
    PdfUnreadable,
    TooManyPages,
    UnsupportedMediaType,
)
from quiztonic.ingestion.pdf import extract_pdf_pages
from quiztonic.ingestion.sources import PdfSource, ingest

FIXTURES = Path(__file__).parent.parent / "fixtures" / "pdf"


def read(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_text_pdf_has_pages_and_offsets():
    doc = ingest(PdfSource(data=read("text_3_pages.pdf")), Limits())
    assert doc.source_type == "pdf"
    assert [p.number for p in doc.pages] == [1, 2, 3]
    assert all(p.origin == "text_layer" for p in doc.pages)
    assert doc.page_at(doc.pages[1].start) == 2
    assert doc.page_at(doc.pages[0].end - 1) == 1
    assert doc.pages[1].start == doc.pages[0].end + 2  # "\n\n" separator
    assert doc.text[doc.pages[1].start :].startswith("Pour enregistrer")
    assert doc.pages[2].end == len(doc.text)
    assert all(p.page_start is not None for p in doc.passages)
    assert doc.stats.pages == 3 and doc.stats.skipped_pages == []
    assert doc.language == "fr"


def test_pdf_ligature_and_cut_word_are_normalized():
    doc = ingest(PdfSource(data=read("text_3_pages.pdf")), Limits())
    assert "fichier" in doc.text  # "fi" ligature (U+FB01) folded by NFKC
    assert "ﬁ" not in doc.text
    assert "photosynthèse, se déroule" in doc.text  # word cut at a line end is rejoined
    assert not any(char in doc.text for char in "\x02￾\r")


def test_pdf_fingerprint_is_sha256_of_bytes():
    import hashlib

    data = read("text_3_pages.pdf")
    doc = ingest(PdfSource(data=data), Limits())
    assert doc.fingerprint == hashlib.sha256(data).hexdigest()


def test_mixed_pdf_skips_empty_page():
    doc = ingest(PdfSource(data=read("mixed.pdf")), Limits(min_chars=100))
    assert doc.stats.skipped_pages == [2]
    assert doc.stats.pages == 3
    assert [p.number for p in doc.pages] == [1, 3]
    assert doc.page_at(doc.pages[1].start) == 3


def test_extract_pdf_pages_marks_pages_without_text_as_none():
    pages = extract_pdf_pages(read("mixed.pdf"), Limits())
    assert pages[1] is None
    assert pages[0] is not None and pages[2] is not None


@pytest.mark.parametrize(
    ("name", "exc"),
    [
        ("no_text.pdf", PdfNoTextLayer),
        ("encrypted.pdf", PdfUnreadable),
        ("corrupt.pdf", PdfUnreadable),
    ],
)
def test_pdf_errors(name, exc):
    with pytest.raises(exc):
        ingest(PdfSource(data=read(name)), Limits())


def test_non_pdf_bytes_rejected():
    with pytest.raises(UnsupportedMediaType):
        ingest(PdfSource(data=b"PK\x03\x04docx..."), Limits())


def test_page_limit_states_value_and_limit():
    with pytest.raises(TooManyPages) as error:
        ingest(PdfSource(data=read("text_3_pages.pdf")), Limits(max_pages=2))
    assert "3" in error.value.detail and "2" in error.value.detail


def test_size_limit_states_value_and_limit():
    data = b"%PDF-" + b"0" * (1024 * 1024)
    with pytest.raises(PayloadTooLarge) as error:
        ingest(PdfSource(data=data), Limits(max_file_mb=1))
    assert str(len(data)) in error.value.detail and "1048576" in error.value.detail


def test_size_is_checked_before_opening():
    # Garbage after the signature would be PdfUnreadable if it were opened.
    with pytest.raises(PayloadTooLarge):
        extract_pdf_pages(b"%PDF-" + b"x" * (1024 * 1024 + 1), Limits(max_file_mb=1))


def test_extracted_text_too_long_after_pdf_extraction():
    from quiztonic.domain.errors import DocumentTooLong

    with pytest.raises(DocumentTooLong):
        ingest(PdfSource(data=read("text_3_pages.pdf")), Limits(max_chars=600, min_chars=100))
