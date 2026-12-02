from pathlib import Path

import pytest

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    DocumentTooShort,
    PayloadTooLarge,
    PdfNoTextLayer,
    PdfUnreadable,
    TooManyPages,
    UnsupportedMediaType,
)
from quiztonic.ingestion.pdf import extract_pdf_pages, format_page_numbers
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


def test_extract_pdf_pages_marks_pages_without_text():
    pages = extract_pdf_pages(read("mixed.pdf"), Limits())
    assert pages[1].text is None and pages[1].skip_reason == "no_text"
    assert pages[0].text is not None and pages[2].text is not None
    assert pages[0].skip_reason is None


def test_short_pages_with_nothing_drawn_are_kept():
    # Slide or section titles: below 50 characters, but their text is complete.
    doc = ingest(PdfSource(data=read("short_pages.pdf")), Limits())
    assert doc.stats.skipped_pages == []
    assert [p.number for p in doc.pages] == [1, 2, 3, 4]
    assert doc.text.startswith("Chapitre 1 : la photosynthèse")


def test_skip_reason_comes_from_what_is_drawn_on_the_page():
    pages = extract_pdf_pages(read("drawn.pdf"), Limits())
    assert [p.skip_reason for p in pages] == [None, "vector_text", "image", "figure"]
    assert pages[0].text is not None
    assert all(p.text is None for p in pages[1:])  # the figure caption is not kept alone


def test_too_little_text_names_the_pages_and_their_cause():
    with pytest.raises(PdfNoTextLayer) as error:
        ingest(PdfSource(data=read("drawn.pdf")), Limits())
    detail = error.value.detail
    assert "Only page 1 of 4 has a usable text layer" in detail
    assert "below the minimum of 500" in detail
    assert "Page 2 has its text drawn as vector shapes" in detail
    assert "Page 3 is an image without a text layer" in detail
    assert "Page 4 holds a figure or drawing" in detail
    assert "POST /v1/quizzes" in detail  # what to do instead


def test_pdf_without_any_text_names_its_pages():
    with pytest.raises(PdfNoTextLayer) as error:
        ingest(PdfSource(data=read("no_text.pdf")), Limits())
    assert "None of the 2 pages" in error.value.detail
    assert "Pages 1, 2 have no text." in error.value.detail


def test_too_short_with_only_empty_pages_skipped_is_document_too_short():
    # The skipped page holds no text at all: the text pages are simply too short.
    with pytest.raises(DocumentTooShort):
        ingest(PdfSource(data=read("mixed.pdf")), Limits(min_chars=1000))


def test_rotated_page_is_read_in_line_order():
    # Without set_rotation(0), PDFium returns the lines of a /Rotate 90 page from the last one.
    doc = ingest(PdfSource(data=read("rotated.pdf")), Limits())
    assert doc.text.startswith("La photosynthèse est le processus")
    assert doc.text.index("La chlorophylle") < doc.text.index("Chaque feuille")


def test_damaged_text_layer_is_reported_by_page():
    # Fonts without ToUnicode: accented letters come out as control characters.
    damaged = ingest(PdfSource(data=read("no_tounicode.pdf")), Limits())
    assert damaged.stats.damaged_pages == [1, 2]
    assert damaged.stats.skipped_pages == []
    clean = ingest(PdfSource(data=read("text_3_pages.pdf")), Limits())
    assert clean.stats.damaged_pages == []


@pytest.mark.parametrize(
    ("numbers", "expected"),
    [([4], "4"), ([1, 2], "1, 2"), ([1, 2, 3, 5, 8, 9], "1-3, 5, 8, 9"), ([9, 1, 3, 2], "1-3, 9")],
)
def test_format_page_numbers(numbers, expected):
    assert format_page_numbers(numbers) == expected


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


def test_non_pdf_bytes_rejected_with_the_accepted_formats():
    with pytest.raises(UnsupportedMediaType) as error:
        ingest(PdfSource(data=b"PK\x03\x04docx..."), Limits())
    assert "PDF" in error.value.detail
    assert "plain text or Markdown" in error.value.detail
    assert "POST /v1/quizzes" in error.value.detail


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
