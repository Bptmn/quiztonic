"""PDF text-layer extraction with pypdfium2, page by page (DESIGN section 4.2)."""

import pypdfium2 as pdfium

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    PayloadTooLarge,
    PdfUnreadable,
    TooManyPages,
    UnsupportedMediaType,
)

MIN_PAGE_CHARS = 50
_PDF_SIGNATURE = b"%PDF-"
# PDFium marks a generated hyphen (word cut at a line end) with U+0002 or U+FFFE and drops
# the line break; removing the marker rejoins the word.
_HYPHEN_MARKERS = str.maketrans("", "", "\x02￾")


def _clean_page_text(raw: str) -> str:
    return raw.translate(_HYPHEN_MARKERS)


def extract_pdf_pages(data: bytes, limits: Limits) -> list[str | None]:
    """Return the raw text of each page, or ``None`` for a page without usable text."""
    if not data.startswith(_PDF_SIGNATURE):
        raise UnsupportedMediaType("The file does not start with the PDF signature '%PDF-'.")
    max_bytes = limits.max_file_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PayloadTooLarge(
            f"The PDF is {len(data)} bytes, above the maximum of {max_bytes} bytes "
            f"({limits.max_file_mb} MB)."
        )
    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as error:
        raise PdfUnreadable(
            "The PDF could not be opened (it may be encrypted, password-protected or corrupt)."
        ) from error
    try:
        page_count = len(pdf)
        if page_count > limits.max_pages:
            raise TooManyPages(
                f"The PDF has {page_count} pages, above the maximum of {limits.max_pages}."
            )
        return [_extract_page(pdf, index) for index in range(page_count)]
    except pdfium.PdfiumError as error:
        raise PdfUnreadable("The PDF text could not be read (the file may be corrupt).") from error
    finally:
        pdf.close()


def _extract_page(pdf: pdfium.PdfDocument, index: int) -> str | None:
    page = pdf[index]
    try:
        textpage = page.get_textpage()
        try:
            text = _clean_page_text(textpage.get_text_bounded())
        finally:
            textpage.close()
    finally:
        page.close()
    if sum(1 for char in text if not char.isspace()) < MIN_PAGE_CHARS:
        return None
    return text
