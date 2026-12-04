"""PDF text-layer extraction with pypdfium2, page by page (DESIGN section 4.2)."""

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    PayloadTooLarge,
    PdfUnreadable,
    TooManyPages,
    UnsupportedMediaType,
)
from quiztonic.ingestion.layout import mark_line_breaks, read_lines

MIN_PAGE_CHARS = 50
# A text layer is damaged when at least this share of its visible characters are glyphs
# without a Unicode value (control characters or U+FFFD), as when a font lacks its ToUnicode
# table: normalization drops them, so accented letters vanish without this signal.
DAMAGED_TEXT_RATIO = 0.01
# Drawing signals of a short page (thresholds of docs/research/FORMATS.md, section 4.2).
_GLYPH_PATH_MAX_PT = 24  # a letter drawn as a path is at most about 24 pt high and wide
_VECTOR_TEXT_MIN_PATHS = 100
_IMAGE_PAGE_COVERAGE = 0.5
_FIGURE_COVERAGE = 0.1
_FIGURE_MIN_PATHS = 30

_PDF_SIGNATURE = b"%PDF-"
# PDFium marks a generated hyphen (word cut at a line end) with U+0002 or U+FFFE and drops
# the line break; removing the marker rejoins the word.
_HYPHEN_MARKERS = str.maketrans("", "", "\x02￾")

SkipReason = Literal["vector_text", "image", "figure", "no_text"]

_SKIP_REASONS: dict[SkipReason, tuple[str, str]] = {
    "vector_text": (
        "has its text drawn as vector shapes, as in some print-to-PDF exports",
        "have their text drawn as vector shapes, as in some print-to-PDF exports",
    ),
    "image": (
        "is an image without a text layer (scanned page or photo)",
        "are images without a text layer (scanned pages or photos)",
    ),
    "figure": (
        "holds a figure or drawing with little or no text",
        "hold figures or drawings with little or no text",
    ),
    "no_text": ("has no text", "have no text"),
}


@dataclass(frozen=True)
class PdfPage:
    """One page: its raw text, or ``None`` with the reason when it has no usable text.

    The raw text keeps PDFium's "\\r\\n" for wrapped lines; the breaks that carry structure are
    already ``LINE_BREAK`` or ``PARAGRAPH_BREAK`` (``layout.py``).
    """

    text: str | None
    skip_reason: SkipReason | None = None
    damaged: bool = False


def _clean_page_text(raw: str) -> str:
    return raw.translate(_HYPHEN_MARKERS)


def extract_pdf_pages(data: bytes, limits: Limits) -> list[PdfPage]:
    """Return each page with its raw text, or without text and the reason it was skipped."""
    if not data.startswith(_PDF_SIGNATURE):
        raise UnsupportedMediaType(
            "The file is not a PDF: it does not start with the PDF signature '%PDF-'. "
            "This endpoint accepts PDF files with a text layer; send plain text or Markdown "
            "as JSON to POST /v1/quizzes."
        )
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


def _extract_page(pdf: pdfium.PdfDocument, index: int) -> PdfPage:
    page = pdf[index]
    try:
        # On a page with /Rotate, PDFium returns the lines in reverse order: extract it upright.
        if page.get_rotation():
            page.set_rotation(0)
        textpage = page.get_textpage()
        try:
            text = _clean_page_text(textpage.get_text_bounded())
            text = mark_line_breaks(text, read_lines(textpage))
        finally:
            textpage.close()
        chars = sum(1 for char in text if not char.isspace())
        if chars < MIN_PAGE_CHARS:
            # A short page is kept when nothing is drawn on it (a slide or section title):
            # its text is complete. With drawings, its real content is not in the text layer.
            reason = _drawing_reason(page, chars)
            if reason is None and chars == 0:
                reason = "no_text"
            if reason is not None:
                return PdfPage(text=None, skip_reason=reason)
    finally:
        page.close()
    return PdfPage(text=text, damaged=_is_damaged(text))


def _drawing_reason(page: pdfium.PdfPage, chars: int) -> SkipReason | None:
    """Why a short page has its content outside the text layer, or ``None`` if nothing is drawn."""
    width, height = page.get_size()
    page_area = max(width * height, 1.0)
    paths = glyph_paths = 0
    image_area = 0.0
    for obj in page.get_objects():
        if obj.type not in (pdfium_c.FPDF_PAGEOBJ_PATH, pdfium_c.FPDF_PAGEOBJ_IMAGE):
            continue
        try:
            left, bottom, right, top = obj.get_bounds()
        except pdfium.PdfiumError:  # a heuristic must never make the PDF unreadable
            continue
        object_width, object_height = right - left, top - bottom
        if obj.type == pdfium_c.FPDF_PAGEOBJ_PATH:
            paths += 1
            if 0 < object_width <= _GLYPH_PATH_MAX_PT and 0 < object_height <= _GLYPH_PATH_MAX_PT:
                glyph_paths += 1
        else:
            image_area += max(object_width, 0.0) * max(object_height, 0.0)
    coverage = min(image_area / page_area, 1.0)
    if glyph_paths >= _VECTOR_TEXT_MIN_PATHS and glyph_paths > chars:
        return "vector_text"
    if coverage >= _IMAGE_PAGE_COVERAGE:
        return "image"
    if coverage >= _FIGURE_COVERAGE or paths >= _FIGURE_MIN_PATHS:
        return "figure"
    return None


def _is_damaged(text: str) -> bool:
    visible = [char for char in text if not char.isspace()]
    if not visible:
        return False
    unmapped = sum(1 for c in visible if c == "�" or unicodedata.category(c) == "Cc")
    return unmapped / len(visible) >= DAMAGED_TEXT_RATIO


def format_page_numbers(numbers: Sequence[int]) -> str:
    """``[1, 2, 3, 5, 8, 9]`` -> ``"1-3, 5, 8, 9"``: runs of three pages or more become ranges."""
    runs: list[list[int]] = []
    for number in sorted(numbers):
        if runs and number == runs[-1][-1] + 1:
            runs[-1].append(number)
        else:
            runs.append([number])
    parts: list[str] = []
    for run in runs:
        if len(run) >= 3:
            parts.append(f"{run[0]}-{run[-1]}")
        else:
            parts.extend(str(number) for number in run)
    return ", ".join(parts)


def pages_phrase(numbers: Sequence[int]) -> str:
    """``"page 4"`` or ``"pages 1-3, 5"``."""
    return f"{'page' if len(numbers) == 1 else 'pages'} {format_page_numbers(numbers)}"


def describe_skipped_pages(pages: Sequence[PdfPage]) -> str:
    """One sentence per skip reason, naming the pages, e.g. "Pages 1-5 are images ..."."""
    sentences: list[str] = []
    for reason, (singular, plural) in _SKIP_REASONS.items():
        numbers = [n for n, page in enumerate(pages, start=1) if page.skip_reason == reason]
        if numbers:
            verb = singular if len(numbers) == 1 else plural
            sentences.append(f"{pages_phrase(numbers).capitalize()} {verb}.")
    return " ".join(sentences)
