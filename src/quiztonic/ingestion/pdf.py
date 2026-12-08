"""PDF text-layer extraction with pypdfium2, page by page (docs/ingestion.md#pdf).

Each page is audited as it is read: a short page with drawings has its content outside the
text layer (vector text, a scan, a figure), a text layer of unmapped glyphs is damaged, and a
scan's invisible OCR layer may read as garbage. Those pages are the ones OCR reads
(``select_ocr_pages``), rendered upright as a reader sees them.

The module also holds what every paged format shares (``PdfPage``, ``PagedFormat`` and its
instances for PDF pages, PowerPoint and OpenDocument slides and images), and the wording of
the messages that name skipped pages.
"""

import re
import threading
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    NoTextDetected,
    PayloadTooLarge,
    PdfNoTextLayer,
    PdfUnreadable,
    QuizTonicError,
    TooManyPages,
    UnsupportedMediaType,
)
from quiztonic.ingestion.layout import HYPHEN_MARKERS, mark_line_breaks, read_lines
from quiztonic.ingestion.render import render_page_png

# A page with fewer non-blank characters is checked for drawings: kept when nothing is drawn,
# skipped when its content is elsewhere than the text layer (docs/ingestion.md#pdf).
MIN_PAGE_CHARS = 50
# PDFium is not thread-safe, not even across different documents (pypdfium2 docs): two uploads
# ingested at once in worker threads must never call it together, or the process can crash.
_PDFIUM_LOCK = threading.Lock()
# A text layer is damaged when at least this share of its visible characters are glyphs
# without a Unicode value (control characters, U+FFFD, or the "(cid:N)" some producers write),
# as when a font lacks its ToUnicode table: normalization drops them, so accented letters
# vanish without this signal. The same 1 % sends the page to OCR: the OCR model misreads about
# 0.6 % of the characters of printed text (evals/results/OCR.md), so from 1 % it reads the page
# better than its text layer, and a higher routing threshold would keep worse text.
DAMAGED_TEXT_RATIO = 0.01
_CID = re.compile(r"\(cid:\d+\)")
# Drawing signals of a short page (thresholds of docs/research/formats.md, section 4.2).
_GLYPH_PATH_MAX_PT = 24  # a letter drawn as a path is at most about 24 pt high and wide
_VECTOR_TEXT_MIN_PATHS = 100
_IMAGE_PAGE_COVERAGE = 0.5
_FIGURE_COVERAGE = 0.1
_FIGURE_MIN_PATHS = 30
# A scanned page's invisible OCR layer reads as garbage when fewer than 60 % of its words look
# like words (2 to 25 letters, a vowel, a normal case) or at least 3 % of its tokens mix
# letters and digits ("n0yau", "ce11ule"): docs/research/formats.md, section 4.1. Scan noise
# is the third sign: at least 30 characters, under 10 % digits, and not one run of 4 lowercase
# Latin letters or of 4 non-ASCII letters, which any real sentence holds (RAGFlow's detector,
# docs/research/ingestion-oss.md, R2).
_PLAUSIBLE_WORD_MIN = 0.6
_MIXED_TOKEN_MAX = 0.03
_NOISE_MIN_CHARS = 30
_NOISE_MAX_DIGITS = 0.1
_WORD_RUN = re.compile(r"[a-z]{4}|[^\x00-\x7f\W\d_]{4}")
_LETTERS = re.compile(r"[^\W\d_]+")
_TOKEN = re.compile(r"\w+")
_MIXED_TOKEN = re.compile(r"\b(?=\w*[^\W\d_])(?=\w*\d)\w+\b")
_VOWELS = frozenset("aeiouyàâäéèêëîïôöùûüÿœæ")

_PDF_SIGNATURE = b"%PDF-"
# PDFium marks a generated hyphen (word cut at a line end) with U+0002 or U+FFFE and drops
# the line break; removing the marker rejoins the word.
_HYPHEN_MARKERS = str.maketrans("", "", HYPHEN_MARKERS)

SkipReason = Literal["vector_text", "image", "figure", "no_text"]
# Pages skipped for these reasons have their content outside the text layer: only OCR reads it.
OCR_SKIP_REASONS: frozenset[SkipReason] = frozenset({"vector_text", "image", "figure"})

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
class PagedFormat:
    """A format read page by page (PDF pages, presentation slides, an image as its one page):
    how its messages name the pages and the whole, its ``source_type`` and its error when no
    page has text. ``single`` marks a format of one page, whose messages name the whole only."""

    source_type: Literal["pdf", "pptx", "odp", "image"]
    unit: str
    whole: str
    # What a page lacks, without OCR and with it.
    usable: tuple[str, str]
    reasons: Mapping[SkipReason, tuple[str, str]]
    advice: str
    retry_advice: str
    no_text_error: type[QuizTonicError]
    single: bool = False


PDF = PagedFormat(
    source_type="pdf",
    unit="page",
    whole="the PDF",
    usable=("a usable text layer", "readable text"),
    reasons=_SKIP_REASONS,
    advice=(
        "Send a PDF exported with its text layer, or the text itself as plain text or Markdown "
        "to POST /v1/quizzes."
    ),
    retry_advice=(
        "or send fewer pages at a time, a PDF exported with its text layer, or the text itself "
        "as plain text or Markdown to POST /v1/quizzes."
    ),
    no_text_error=PdfNoTextLayer,
)
SLIDES = PagedFormat(
    source_type="pptx",
    unit="slide",
    whole="the presentation",
    usable=("readable text", "readable text"),
    reasons={
        **_SKIP_REASONS,
        "image": (
            "shows only a picture, whose text is not read",
            "show only pictures, whose text is not read",
        ),
    },
    advice=(
        "Send the presentation exported as PDF, or the text itself as plain text or Markdown "
        "to POST /v1/quizzes."
    ),
    retry_advice=(
        "or send fewer slides at a time, the presentation exported as PDF, or the text itself "
        "as plain text or Markdown to POST /v1/quizzes."
    ),
    no_text_error=NoTextDetected,
)
# OpenDocument slides (F-41): read as PowerPoint slides are, but OCR never reads their pictures.
ODP_SLIDES = replace(
    SLIDES,
    source_type="odp",
    reasons={
        **_SKIP_REASONS,
        "image": (
            "shows only a picture, whose text is not read in an OpenDocument presentation",
            "show only pictures, whose text is not read in an OpenDocument presentation",
        ),
    },
)
IMAGE = PagedFormat(
    source_type="image",
    unit="image",
    whole="the image",
    usable=("readable text", "readable text"),
    reasons={"image": ("is a picture: only OCR reads its text", "are pictures")},
    advice=(
        "Send a sharper photo or scan of the text, or the text itself as plain text or Markdown "
        "to POST /v1/quizzes."
    ),
    retry_advice="or send the text itself as plain text or Markdown to POST /v1/quizzes.",
    no_text_error=NoTextDetected,
    single=True,
)


@dataclass(frozen=True)
class PdfPage:
    """One page: its raw text, or ``None`` with the reason when it has no usable text.

    The raw text keeps PDFium's "\\r\\n" for wrapped lines; the breaks that carry structure are
    already ``LINE_BREAK`` or ``PARAGRAPH_BREAK`` (``layout.py``). ``image`` is the page
    rendered as PNG when it is sent to OCR (``extract_pdf_pages(..., ocr_side_px=...)``).
    """

    text: str | None
    skip_reason: SkipReason | None = None
    damaged: bool = False
    # No text and nothing drawn at all (no path, no image): a blank page, never sent to OCR.
    blank: bool = False
    # A scanned page whose invisible OCR layer reads as garbage (docs/ingestion.md#pdf).
    poor_ocr_layer: bool = False
    image: bytes | None = None

    @property
    def missing_text(self) -> bool:
        """The page has no usable text layer and something is drawn on it: only OCR reads it."""
        return self.skip_reason in OCR_SKIP_REASONS or (
            self.skip_reason == "no_text" and not self.blank
        )

    @property
    def unreliable_text(self) -> bool:
        """The text layer is kept but OCR reads the page better (damaged, or a poor OCR layer)."""
        return self.text is not None and (self.damaged or self.poor_ocr_layer)

    @property
    def text_expected(self) -> bool:
        """The audit saw text on the page (drawn as shapes, or in a bad text layer): an OCR
        answer without text is suspect, unlike on a photo or a figure."""
        return self.skip_reason == "vector_text" or self.unreliable_text


def expected_text_pages(pages: Sequence[PdfPage]) -> frozenset[int]:
    """The numbers of the pages sent to OCR on which the audit saw text."""
    return frozenset(
        n for n, page in enumerate(pages, start=1) if page.image is not None and page.text_expected
    )


def _clean_page_text(raw: str) -> str:
    return raw.translate(_HYPHEN_MARKERS)


def extract_pdf_pages(
    data: bytes, limits: Limits, *, ocr_side_px: int | None = None
) -> list[PdfPage]:
    """Return each page with its raw text, or without text and the reason it was skipped.

    With ``ocr_side_px``, the pages that OCR should read (``select_ocr_pages``) also carry their
    image, rendered with that longest side in pixels; more pages without a usable text layer than
    ``limits.max_ocr_pages`` raise ``TooManyPages`` before any page is rendered.
    """
    if not data.startswith(_PDF_SIGNATURE):
        raise UnsupportedMediaType(
            "The file is not a PDF: it does not start with the PDF signature '%PDF-'. "
            "This endpoint accepts PDF files; send plain text or Markdown as JSON to "
            "POST /v1/quizzes."
        )
    max_bytes = limits.max_file_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PayloadTooLarge(
            f"The PDF is {len(data)} bytes, above the maximum of {max_bytes} bytes "
            f"({limits.max_file_mb} MB)."
        )
    with _PDFIUM_LOCK:
        return _extract_locked(data, limits, ocr_side_px)


def _extract_locked(data: bytes, limits: Limits, ocr_side_px: int | None) -> list[PdfPage]:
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
        extracted = [_extract_page(pdf, index) for index in range(page_count)]
        pages = [page for page, _ in extracted]
        if ocr_side_px is None:
            return pages
        for number in select_ocr_pages(pages, limits.max_ocr_pages):
            rotation = extracted[number - 1][1]
            pages[number - 1] = replace(
                pages[number - 1], image=_render(pdf, number - 1, rotation, ocr_side_px)
            )
        return pages
    except pdfium.PdfiumError as error:
        raise PdfUnreadable("The PDF text could not be read (the file may be corrupt).") from error
    finally:
        pdf.close()


def _extract_page(pdf: pdfium.PdfDocument, index: int) -> tuple[PdfPage, int]:
    """The page, and its ``/Rotate`` (set to 0 for the extraction, restored for rendering)."""
    page = pdf[index]
    rotation = page.get_rotation()
    try:
        # On a page with /Rotate, PDFium returns the lines in reverse order: extract it upright.
        if rotation:
            page.set_rotation(0)
        textpage = page.get_textpage()
        try:
            text = _clean_page_text(textpage.get_text_bounded())
            text = mark_line_breaks(text, read_lines(textpage))
        finally:
            textpage.close()
        chars = sum(1 for char in text if not char.isspace())
        drawing: _Drawing | None = None
        if chars < MIN_PAGE_CHARS:
            # A short page is kept when nothing is drawn on it (a slide or section title):
            # its text is complete. With drawings, its real content is not in the text layer.
            drawing = _drawing(page)
            reason = drawing.reason(chars)
            if reason is None and chars == 0:
                return PdfPage(text=None, skip_reason="no_text", blank=drawing.empty), rotation
            if reason is not None:
                return PdfPage(text=None, skip_reason=reason), rotation
        # The objects are scanned only for text that reads badly: a good page never pays it.
        poor_layer = _reads_badly(text) and (drawing or _drawing(page)).scanned_with_invisible_text
    finally:
        page.close()
    damaged = _unmapped_ratio(text) >= DAMAGED_TEXT_RATIO
    return PdfPage(text=text, damaged=damaged, poor_ocr_layer=poor_layer), rotation


def _render(pdf: pdfium.PdfDocument, index: int, rotation: int, side_px: int) -> bytes:
    page = pdf[index]
    try:
        page.set_rotation(rotation)  # rendered as displayed, as a reader sees it
        return render_page_png(page, side_px)
    finally:
        page.close()


@dataclass(frozen=True)
class _Drawing:
    """What a page draws besides its text layer."""

    paths: int
    glyph_paths: int
    images: int
    image_coverage: float
    invisible_text: int

    @property
    def empty(self) -> bool:
        return self.paths == 0 and self.images == 0

    @property
    def scanned_with_invisible_text(self) -> bool:
        """A scan whose text layer is an invisible OCR layer, as a scanner writes it."""
        return self.invisible_text > 0 and self.image_coverage >= _IMAGE_PAGE_COVERAGE

    def reason(self, chars: int) -> SkipReason | None:
        """Why a short page has its content outside the text layer, or ``None``."""
        if self.glyph_paths >= _VECTOR_TEXT_MIN_PATHS and self.glyph_paths > chars:
            return "vector_text"
        if self.image_coverage >= _IMAGE_PAGE_COVERAGE:
            return "image"
        if self.image_coverage >= _FIGURE_COVERAGE or self.paths >= _FIGURE_MIN_PATHS:
            return "figure"
        return None


def _drawing(page: pdfium.PdfPage) -> _Drawing:
    width, height = page.get_size()
    page_area = max(width * height, 1.0)
    paths = glyph_paths = images = invisible = 0
    image_area = 0.0
    for obj in page.get_objects():
        if obj.type == pdfium_c.FPDF_PAGEOBJ_TEXT:
            mode = pdfium_c.FPDFTextObj_GetTextRenderMode(obj.raw)
            invisible += mode == pdfium_c.FPDF_TEXTRENDERMODE_INVISIBLE
            continue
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
            images += 1
            image_area += max(object_width, 0.0) * max(object_height, 0.0)
    return _Drawing(
        paths=paths,
        glyph_paths=glyph_paths,
        images=images,
        image_coverage=min(image_area / page_area, 1.0),
        invisible_text=invisible,
    )


def _is_scan_noise(text: str) -> bool:
    """Characters without a single word in them, as a bad OCR layer reads a dirty scan."""
    visible = [char for char in text if not char.isspace()]
    if len(visible) < _NOISE_MIN_CHARS:
        return False
    digits = sum(char.isdigit() for char in visible)
    return digits / len(visible) < _NOISE_MAX_DIGITS and _WORD_RUN.search(text) is None


def _reads_badly(text: str) -> bool:
    """Too few plausible words, too many letter-digit tokens, or scan noise: an OCR layer gone
    wrong."""
    words = _LETTERS.findall(text)
    if not words or _is_scan_noise(text):
        return True
    plausible = sum(
        1
        for word in words
        if 2 <= len(word) <= 25
        and any(char in _VOWELS for char in word.lower())
        and (word.islower() or word.isupper() or word.istitle())
    )
    tokens = _TOKEN.findall(text)
    mixed = len(_MIXED_TOKEN.findall(text))
    return plausible / len(words) < _PLAUSIBLE_WORD_MIN or mixed / len(tokens) >= _MIXED_TOKEN_MAX


def select_ocr_pages(pages: Sequence[PdfPage], max_pages: int) -> list[int]:
    """The numbers of the pages OCR should read, at most ``max_pages`` (docs/ingestion.md#pdf).

    Every page without a usable text layer goes first; above ``max_pages`` of them, the request
    is refused before any spend (413 ``too_many_pages``). Pages whose text layer is kept but
    unreliable (damaged, or a poor OCR layer) take the places left, in page order; the others
    keep their text layer.
    """
    missing = [n for n, page in enumerate(pages, start=1) if page.missing_text]
    if len(missing) > max_pages:
        raise TooManyPages(
            f"{len(missing)} pages of the PDF ({format_page_numbers(missing)}) have no usable "
            f"text layer and need OCR, above the maximum of {max_pages} pages read by OCR per "
            "request. Send fewer pages at a time, a PDF exported with its text layer, or the "
            "text itself as plain text or Markdown to POST /v1/quizzes."
        )
    unreliable = [n for n, page in enumerate(pages, start=1) if page.unreliable_text]
    return sorted(missing + unreliable[: max_pages - len(missing)])


def _unmapped_ratio(text: str) -> float:
    """The share of visible glyphs without a Unicode value; a "(cid:N)" counts as one glyph."""
    cids = len(_CID.findall(text))
    visible = [char for char in _CID.sub("", text) if not char.isspace()]
    if not visible and not cids:
        return 0.0
    unmapped = sum(1 for c in visible if c == "\ufffd" or unicodedata.category(c) == "Cc")
    return (unmapped + cids) / (len(visible) + cids)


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


def pages_phrase(numbers: Sequence[int], unit: str = "page") -> str:
    """``"page 4"`` or ``"pages 1-3, 5"`` (``"slides 2, 3"`` with ``unit="slide"``)."""
    return f"{unit if len(numbers) == 1 else unit + 's'} {format_page_numbers(numbers)}"


def describe_skipped_pages(pages: Sequence[PdfPage], paged: PagedFormat = PDF) -> str:
    """One sentence per skip reason, naming the pages, e.g. "Pages 1-5 are images ..."."""
    sentences: list[str] = []
    for reason, (singular, plural) in paged.reasons.items():
        numbers = [n for n, page in enumerate(pages, start=1) if page.skip_reason == reason]
        if numbers:
            verb = singular if len(numbers) == 1 else plural
            sentences.append(f"{pages_phrase(numbers, paged.unit).capitalize()} {verb}.")
    return " ".join(sentences)
