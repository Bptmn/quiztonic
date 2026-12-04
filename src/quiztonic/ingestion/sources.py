"""Ingestion entry point: raw source to normalized, segmented ``Document``."""

import hashlib
from dataclasses import dataclass
from typing import Literal

from quiztonic.config import Limits
from quiztonic.domain.document import Document, DocumentStats, Page
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort, PdfNoTextLayer
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.lines import mark_text_line_breaks
from quiztonic.ingestion.normalize import normalize_text
from quiztonic.ingestion.pdf import (
    PdfPage,
    describe_skipped_pages,
    extract_pdf_pages,
    pages_phrase,
)
from quiztonic.ingestion.segment import build_passages, single_section, split_markdown_sections


@dataclass(frozen=True)
class TextSource:
    text: str
    format: Literal["plain", "markdown"]


@dataclass(frozen=True)
class PdfSource:
    data: bytes
    filename: str | None = None


Source = TextSource | PdfSource


_PAGE_SEPARATOR = "\n\n"


def _check_length(text: str, limits: Limits) -> None:
    if len(text) < limits.min_chars:
        raise DocumentTooShort(
            f"The document has {len(text)} characters, below the minimum of {limits.min_chars}."
        )
    if len(text) > limits.max_chars:
        raise DocumentTooLong(
            f"The document has {len(text)} characters, above the maximum of {limits.max_chars}."
        )


_NO_TEXT_ADVICE = (
    "Send a PDF exported with its text layer, or the text itself as plain text or Markdown "
    "to POST /v1/quizzes."
)


def _no_text_layer(pages: list[PdfPage], text: str | None, limits: Limits) -> PdfNoTextLayer:
    """The 422 that names the pages without usable text, their likely cause and what to do."""
    kept = [n for n, page in enumerate(pages, start=1) if page.text is not None]
    if text is None:
        intro = f"None of the {len(pages)} pages of the PDF has a usable text layer."
    else:
        verb = "has" if len(kept) == 1 else "have"
        intro = (
            f"Only {pages_phrase(kept)} of {len(pages)} {verb} a usable text layer "
            f"({len(text)} characters, below the minimum of {limits.min_chars})."
        )
    return PdfNoTextLayer(f"{intro} {describe_skipped_pages(pages)} {_NO_TEXT_ADVICE}")


def _ingest_pdf(source: PdfSource, limits: Limits) -> Document:
    raw_pages = extract_pdf_pages(source.data, limits)
    skipped = [number for number, page in enumerate(raw_pages, start=1) if page.text is None]
    if len(skipped) == len(raw_pages):
        raise _no_text_layer(raw_pages, None, limits)

    parts: list[str] = []
    pages: list[Page] = []
    offset = 0
    for number, raw in enumerate(raw_pages, start=1):
        if raw.text is None:
            continue
        page_text = normalize_text(raw.text)
        if parts:
            offset += len(_PAGE_SEPARATOR)
        pages.append(
            Page(number=number, start=offset, end=offset + len(page_text), origin="text_layer")
        )
        parts.append(page_text)
        offset += len(page_text)
    text = _PAGE_SEPARATOR.join(parts)
    # Too short because pages hold their content outside the text layer (not merely blank):
    # say which pages and why, rather than a bare "document too short".
    if len(text) < limits.min_chars and any(
        page.skip_reason not in (None, "no_text") for page in raw_pages
    ):
        raise _no_text_layer(raw_pages, text, limits)
    _check_length(text, limits)

    sections = single_section(text)
    damaged = [n for n, page in enumerate(raw_pages, start=1) if page.damaged]
    return Document(
        text=text,
        source_type="pdf",
        pages=pages,
        sections=sections,
        passages=build_passages(text, sections, pages),
        language=detect_language(text),
        fingerprint=hashlib.sha256(source.data).hexdigest(),
        stats=DocumentStats(
            pages=len(raw_pages), chars=len(text), skipped_pages=skipped, damaged_pages=damaged
        ),
    )


def ingest(source: Source, limits: Limits) -> Document:
    if isinstance(source, PdfSource):
        return _ingest_pdf(source, limits)

    markdown = source.format == "markdown"
    if markdown:
        text = normalize_text(source.text, keep_line_breaks=True)
    else:
        text = normalize_text(mark_text_line_breaks(source.text))
    _check_length(text, limits)

    sections = split_markdown_sections(text) if markdown else single_section(text)
    return Document(
        text=text,
        source_type="markdown" if markdown else "text",
        pages=[],
        sections=sections,
        passages=build_passages(text, sections, pages=[]),
        language=detect_language(text),
        # "surrogatepass": the raw text may hold lone surrogates (replaced only in ``text``).
        fingerprint=hashlib.sha256(source.text.encode("utf-8", "surrogatepass")).hexdigest(),
        stats=DocumentStats(pages=0, chars=len(text), skipped_pages=[]),
    )
