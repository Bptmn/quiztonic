"""Ingestion side of F-35: which pages go to OCR, and how their transcripts join the document."""

import io
from pathlib import Path

import pypdfium2 as pdfium
import pytest

from quiztonic.config import Limits
from quiztonic.domain.document import OcrTranscripts
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort, PdfNoTextLayer, TooManyPages
from quiztonic.ingestion.normalize import find_quote
from quiztonic.ingestion.pdf import (
    PdfPage,
    _is_scan_noise,
    _reads_badly,
    _unmapped_ratio,
    expected_text_pages,
    extract_pdf_pages,
    select_ocr_pages,
)
from quiztonic.ingestion.sources import FileSource, build_pdf_document, ingest
from tests.support.timing import assert_fast

FIXTURES = Path(__file__).parent.parent / "fixtures" / "pdf"
RESEARCH = Path(__file__).parents[2] / "docs" / "research" / "fixtures"

# What a vision model reads on the three pages of drawn.pdf without a usable text layer.
OCR_TEXTS = {
    2: (
        "Les stomates sont de petites ouvertures situées sur la face inférieure des feuilles. "
        "Ils laissent entrer le dioxyde de carbone et sortir la vapeur d'eau."
    ),
    3: (
        "La phase sombre, ou cycle de Calvin, fixe le carbone dans le stroma du chloroplaste.\n"
        "Elle utilise l'ATP et le NADPH produits pendant la phase claire."
    ),
    4: "Schéma : lumière → chlorophylle → glucose",
}


def read(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def with_blank_page(data: bytes) -> bytes:
    """``data`` with a blank page appended: no text, nothing drawn."""
    pdf = pdfium.PdfDocument(data)
    pdf.new_page(595, 842)
    buffer = io.BytesIO()
    pdf.save(buffer)
    pdf.close()
    return buffer.getvalue()


# --- routing --------------------------------------------------------------------------------


def test_pages_without_usable_text_are_routed_to_ocr():
    pages = extract_pdf_pages(read("drawn.pdf"), Limits())
    # Vector text, scanned image and figure: only OCR reads them.
    assert [p.missing_text for p in pages] == [False, True, True, True]
    assert select_ocr_pages(pages, 30) == [2, 3, 4]


def test_a_page_without_text_goes_to_ocr_only_if_something_is_drawn():
    pages = extract_pdf_pages(with_blank_page(read("mixed.pdf")), Limits())
    assert [p.skip_reason for p in pages] == [None, "no_text", None, "no_text"]
    assert pages[1].missing_text and not pages[1].blank  # shapes are drawn on it
    assert pages[3].blank and not pages[3].missing_text  # a blank page is never sent
    assert select_ocr_pages(pages, 30) == [2]


def test_damaged_and_poor_ocr_layers_are_unreliable():
    damaged = extract_pdf_pages(read("no_tounicode.pdf"), Limits())
    assert [p.unreliable_text for p in damaged] == [True, True]
    sandwich = extract_pdf_pages((RESEARCH / "sandwich_bad_ocr.pdf").read_bytes(), Limits())
    assert sandwich[0].poor_ocr_layer and sandwich[0].text is not None
    good = extract_pdf_pages(read("text_3_pages.pdf"), Limits())
    assert not any(p.unreliable_text or p.missing_text for p in good)


def test_too_many_pages_without_text_is_a_413_naming_them():
    pages = extract_pdf_pages(read("drawn.pdf"), Limits())
    with pytest.raises(TooManyPages) as error:
        select_ocr_pages(pages, 2)
    detail = error.value.detail
    assert "3 pages of the PDF (2-4) have no usable text layer and need OCR" in detail
    assert "above the maximum of 2 pages read by OCR per request" in detail
    assert "POST /v1/quizzes" in detail
    assert error.value.status == 413 and error.value.code == "too_many_pages"


def test_unreliable_pages_only_take_the_places_left():
    # A damaged text layer never makes a request fail: it keeps its text beyond the cap.
    pages = extract_pdf_pages(read("no_tounicode.pdf"), Limits())
    assert select_ocr_pages(pages, 1) == [1]
    assert select_ocr_pages(pages, 30) == [1, 2]


def test_only_the_pages_sent_to_ocr_are_rendered():
    pages = extract_pdf_pages(read("drawn.pdf"), Limits(), ocr_side_px=1200)
    assert pages[0].image is None
    assert all(p.image is not None and p.image.startswith(b"\x89PNG") for p in pages[1:])
    assert all(p.image is None for p in extract_pdf_pages(read("drawn.pdf"), Limits()))


def test_the_ocr_cap_is_checked_before_any_rendering():
    with pytest.raises(TooManyPages):
        extract_pdf_pages(read("drawn.pdf"), Limits(max_ocr_pages=2), ocr_side_px=1754)


def test_cid_markers_count_as_glyphs_without_unicode():
    # Some producers write "(cid:N)" for a glyph without a Unicode value.
    assert _unmapped_ratio("abcdef (cid:12)(cid:7)") == pytest.approx(2 / 8)
    assert _unmapped_ratio("abc\ufffd") == pytest.approx(1 / 4)
    assert _unmapped_ratio("") == 0.0


def test_scan_noise_reads_badly():
    noise = "Il|l !I. ;: ,. lI Il| .; I! l: II ll ,. ;; I| .I l; !! Il"
    assert _is_scan_noise(noise) and _reads_badly(noise)
    assert not _is_scan_noise("Le cours de géographie physique, chapitre premier.")
    assert not _is_scan_noise("Il|l !I. ;:")  # too short to judge
    assert not _is_scan_noise("12 3,4 | 56 7.8 | 90 1,2 | 34 5.6 | 78 9,0 | 12 3.4")  # a table


def test_the_pages_where_the_audit_saw_text_are_known():
    pages = extract_pdf_pages(read("drawn.pdf"), Limits(), ocr_side_px=1200)
    # Page 2 draws its text as shapes; page 3 is a scan, page 4 a figure: no text expected.
    assert expected_text_pages(pages) == {2}


# --- joining the transcripts ----------------------------------------------------------------


def build(name: str, ocr: OcrTranscripts | None, **limits: int):
    pages = extract_pdf_pages(read(name), Limits(**limits))
    return build_pdf_document(pages, "f" * 64, Limits(**limits), ocr)


def test_ocr_pages_join_the_document_with_their_origin():
    doc = build("drawn.pdf", OcrTranscripts(texts=OCR_TEXTS), min_chars=100)
    assert [(p.number, p.origin) for p in doc.pages] == [
        (1, "text_layer"),
        (2, "ocr"),
        (3, "ocr"),
        (4, "ocr"),
    ]
    assert doc.stats.ocr_pages == [2, 3, 4]
    assert doc.stats.skipped_pages == [] and doc.stats.ocr_failed_pages == []
    assert doc.text[doc.pages[1].start :].startswith("Les stomates sont")


def test_a_quote_from_an_ocr_page_resolves_to_an_ocr_passage():
    doc = build("drawn.pdf", OcrTranscripts(texts=OCR_TEXTS), min_chars=100)
    span = find_quote(doc.text, "fixe le carbone dans le stroma du chloroplaste")
    assert span is not None
    assert doc.page_at(span[0]) == 3
    passage = next(p for p in doc.passages if p.start <= span[0] < p.end)
    assert passage.origin == "ocr"
    assert passage.page_start is not None and passage.page_end is not None
    assert passage.page_start <= 3 <= passage.page_end


def test_passages_never_cross_a_change_of_origin():
    doc = build("drawn.pdf", OcrTranscripts(texts=OCR_TEXTS), min_chars=100)
    first_ocr = doc.pages[1].start
    for passage in doc.passages:
        origins = {p.origin for p in doc.pages if p.start < passage.end and passage.start < p.end}
        assert len(origins) == 1, passage
        assert origins == {passage.origin}
        assert not passage.start < first_ocr < passage.end - 2  # the "\n\n" may end a run
    assert {p.origin for p in doc.passages} == {"text_layer", "ocr"}


def test_ocr_text_is_normalized_like_plain_text():
    # Wrapped lines joined, a cut word rejoined, typographic quotes folded, list items kept.
    raw = (
        "La photosynthèse produit du glucose et du dioxygène à partir de la lumière, "
        "de l\u2019eau\n"
        "et du dioxyde de carbone. Elle se déroule dans les chloro-\n"
        "plastes des cellules végétales, qui contiennent la chlorophylle.\n"
        "\n"
        "Étapes :\n"
        "- la phase claire\n"
        "- la phase sombre\n"
    )
    doc = build("drawn.pdf", OcrTranscripts(texts={2: raw}), min_chars=100)
    page = doc.text[doc.pages[1].start : doc.pages[1].end]
    assert "de l'eau et du dioxyde" in page
    assert "chloroplastes" in page
    assert "Étapes :\n- la phase claire\n- la phase sombre" in page
    assert not any(char in doc.text for char in "\u2028\u2029\r")


def test_a_failed_page_without_text_layer_is_skipped_and_reported():
    texts = {2: OCR_TEXTS[2] * 3, 3: OCR_TEXTS[3] * 3}
    doc = build("drawn.pdf", OcrTranscripts(texts=texts, failed=frozenset({4})))
    assert doc.stats.ocr_pages == [2, 3]
    assert doc.stats.ocr_failed_pages == [4]
    assert doc.stats.skipped_pages == [4]


def test_a_failed_damaged_page_keeps_its_text_layer():
    ocr = OcrTranscripts(texts={1: OCR_TEXTS[2]}, failed=frozenset({2}))
    doc = build("no_tounicode.pdf", ocr, min_chars=100)
    assert [(p.number, p.origin) for p in doc.pages] == [(1, "ocr"), (2, "text_layer")]
    assert doc.stats.damaged_pages == [2]  # page 1 was read again by OCR: no longer damaged
    assert doc.stats.ocr_failed_pages == [2]
    assert doc.stats.skipped_pages == []


def test_a_page_ocr_finds_empty_is_skipped():
    texts = {2: OCR_TEXTS[2] * 4}
    doc = build("drawn.pdf", OcrTranscripts(texts=texts, empty=frozenset({3, 4})))
    assert doc.stats.ocr_pages == [2]
    assert doc.stats.skipped_pages == [3, 4]
    assert doc.stats.ocr_failed_pages == []


def test_too_little_text_after_ocr_failures_names_them():
    with pytest.raises(PdfNoTextLayer) as error:
        build("drawn.pdf", OcrTranscripts(texts={2: OCR_TEXTS[2]}, failed=frozenset({3, 4})))
    detail = error.value.detail
    assert "Only pages 1, 2 of 4 have readable text" in detail
    assert "OCR read page 2." in detail
    assert "OCR failed or ran out of time on pages 3, 4" in detail
    assert "Page 3 is an image without a text layer" in detail


def test_short_text_once_every_page_is_read_is_a_short_document():
    # Every page was read (text layer, OCR, or OCR found no text): the document is just short.
    with pytest.raises(DocumentTooShort):
        build("drawn.pdf", OcrTranscripts(texts={2: OCR_TEXTS[2]}, empty=frozenset({3, 4})))


def test_no_text_anywhere_after_ocr_says_so():
    with pytest.raises(PdfNoTextLayer) as error:
        build("no_text.pdf", OcrTranscripts(empty=frozenset({1, 2})))
    detail = error.value.detail
    assert "None of the 2 pages of the PDF has readable text." in detail
    assert "OCR found no readable text on pages 1, 2." in detail


def test_ingest_without_ocr_is_unchanged():
    # The offline ingestion (benchmark, corpus check) never reads pages by OCR.
    doc = ingest(FileSource(data=read("mixed.pdf")), Limits(min_chars=100))
    assert doc.stats.skipped_pages == [2]
    assert doc.stats.ocr_pages == [] and doc.stats.ocr_failed_pages == []
    assert all(p.origin == "text_layer" for p in doc.passages)


def test_more_than_half_of_the_pages_lost_to_ocr_fails_the_request():
    # A quiz on page 1 alone would miss most of the document (docs/research/ingestion-oss.md).
    with pytest.raises(PdfNoTextLayer) as error:
        build("drawn.pdf", OcrTranscripts(failed=frozenset({2, 3, 4})), min_chars=10)
    detail = error.value.detail
    assert "OCR failed or ran out of time on pages 2-4, 3 of the 4 pages" in detail
    assert "made from the rest (page 1)" in detail
    assert "A new request may read them" in detail


def test_half_of_the_pages_lost_still_makes_a_quiz():
    texts = {2: OCR_TEXTS[2] * 3}
    doc = build("drawn.pdf", OcrTranscripts(texts=texts, failed=frozenset({3, 4})), min_chars=10)
    assert doc.stats.ocr_failed_pages == [3, 4] and doc.stats.ocr_pages == [2]


# --- bounding the page texts before normalization ------------------------------------------


def _pdf(pages: list[PdfPage], ocr: OcrTranscripts | None = None):
    return build_pdf_document(pages, "f" * 64, Limits(), ocr)


@pytest.mark.parametrize(
    ("pages", "ocr", "message"),
    [
        # 4,000,000 characters, the most a text may hold before cleaning; 72 million in NFKC.
        ([PdfPage(text="ﷺ" * 40_000)] * 100, None, "compatibility characters"),
        ([PdfPage(text="mot " * 62_500)] * 20, None, "more than 4000000 characters before"),
        (
            [PdfPage(text=None, skip_reason="image")] * 30,
            OcrTranscripts(texts=dict.fromkeys(range(1, 31), "ﷺ" * 10000)),
            "compatibility characters",
        ),
    ],
    ids=["text-layers-expanding", "text-layers-long", "transcripts-expanding"],
)
def test_page_texts_are_bounded_together_before_any_is_normalized(
    pages: list[PdfPage], ocr: OcrTranscripts | None, message: str
) -> None:
    # Each page was normalized before the length check: 100 pages of 40,000 U+FDFA (a ligated
    # word, 18 characters in NFKC) took 9 s and grew to 72 million characters.
    with pytest.raises(DocumentTooLong, match=f"The text of the PDF holds .*{message}"):
        assert_fast(lambda: _pdf(pages, ocr), before="9 s for 100 pages of 40,000")


def test_a_long_pdf_with_ligatures_is_read() -> None:
    page = "La réﬂexion du maître était déjà commencée. " * 54  # one ligature a sentence
    document = _pdf([PdfPage(text=page)] * 100)
    assert len(document.pages) == 100
    assert 240_000 < document.stats.chars <= 250_000
    assert "réflexion" in document.text
