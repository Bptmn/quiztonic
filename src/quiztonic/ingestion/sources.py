"""Ingestion entry point: raw source to normalized, segmented ``Document``."""

import hashlib

from quiztonic.config import Limits
from quiztonic.domain.document import Document, DocumentStats, OcrTranscripts, Page, TextOrigin
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort, PdfNoTextLayer
from quiztonic.domain.sources import FileSource as FileSource
from quiztonic.domain.sources import Source as Source
from quiztonic.domain.sources import TextSource as TextSource
from quiztonic.ingestion.detect import detect_file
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


def _no_text_layer(
    pages: list[PdfPage],
    text: str,
    kept: list[int],
    limits: Limits,
    ocr: OcrTranscripts | None,
    unread: list[PdfPage],
) -> PdfNoTextLayer:
    """The 422 that names the pages without usable text, their likely cause and what to do.

    ``kept`` are the pages whose text was read; ``unread`` holds, for each page, the page when
    its cause is worth naming, else a page without skip reason (``describe_skipped_pages``).
    """
    usable = "a usable text layer" if ocr is None else "readable text"
    if not kept:
        intro = f"None of the {len(pages)} pages of the PDF has {usable}."
    else:
        verb = "has" if len(kept) == 1 else "have"
        intro = (
            f"Only {pages_phrase(kept)} of {len(pages)} {verb} {usable} "
            f"({len(text)} characters, below the minimum of {limits.min_chars})."
        )
    parts = [intro]
    if ocr is not None:
        if ocr.texts:
            parts.append(f"OCR read {pages_phrase(sorted(ocr.texts))}.")
        if ocr.empty:
            parts.append(f"OCR found no readable text on {pages_phrase(sorted(ocr.empty))}.")
        if ocr.failed:
            parts.append(
                f"OCR failed or ran out of time on {pages_phrase(sorted(ocr.failed))}; "
                "a new request may read them."
            )
    if skipped := describe_skipped_pages(unread):
        parts.append(skipped)
    parts.append(_NO_TEXT_ADVICE)
    return PdfNoTextLayer(" ".join(parts))


# A request fails rather than make a quiz from the rest when OCR lost (failed, with no text
# layer to keep) more than this share of the pages that hold text (choix par défaut, to
# measure; docs/research/INGESTION_OSS.md, R1).
MAX_LOST_PAGE_SHARE = 0.5


def _too_many_lost(pages: list[PdfPage], kept: list[int], lost: list[int]) -> PdfNoTextLayer:
    with_text = len(kept) + len(lost)
    return PdfNoTextLayer(
        f"OCR failed or ran out of time on {pages_phrase(lost)}, {len(lost)} of the "
        f"{with_text} pages of the PDF that hold text: a quiz made from the rest "
        f"({pages_phrase(kept)}) would miss most of the document. A new request may read them; "
        "or send fewer "
        "pages at a time, a PDF exported with its text layer, or the text itself as plain "
        "text or Markdown to POST /v1/quizzes."
    )


def normalize_ocr_text(transcript: str) -> str:
    """A page transcript normalized like plain text: its line structure kept (C-32), then NFKC."""
    return normalize_text(mark_text_line_breaks(transcript)).strip()


def build_pdf_document(
    pages: list[PdfPage],
    fingerprint: str,
    limits: Limits,
    ocr: OcrTranscripts | None = None,
) -> Document:
    """Join the pages read into a ``Document``: text layer, or OCR transcript (F-35).

    A page with an OCR transcript takes it, normalized like plain text (``mark_text_line_breaks``
    then ``normalize_text``), with ``origin="ocr"``. A page OCR did not read keeps its text
    layer when it has one (damaged or poor, but better than nothing), else is skipped.
    """
    transcripts = ocr or OcrTranscripts()
    parts: list[str] = []
    spans: list[Page] = []
    offset = 0
    skipped: list[int] = []
    for number, raw in enumerate(pages, start=1):
        page_text = ""
        origin: TextOrigin = "text_layer"
        if number in transcripts.texts:
            page_text = normalize_ocr_text(transcripts.texts[number])
            origin = "ocr"
        if not page_text and raw.text is not None:
            page_text, origin = normalize_text(raw.text), "text_layer"
        if not page_text:
            skipped.append(number)
            continue
        if parts:
            offset += len(_PAGE_SEPARATOR)
        spans.append(Page(number=number, start=offset, end=offset + len(page_text), origin=origin))
        parts.append(page_text)
        offset += len(page_text)
    text = _PAGE_SEPARATOR.join(parts)
    kept = [span.number for span in spans]
    read_by_ocr = [span.number for span in spans if span.origin == "ocr"]

    # The cause of a skipped page is worth naming unless OCR looked at it and found no text.
    unread = [
        page if n in skipped and n not in transcripts.empty else PdfPage(text="")
        for n, page in enumerate(pages, start=1)
    ]
    # No text at all, or too little because pages holding content outside the text layer were
    # not read (not merely blank, nor found empty by OCR): say which pages and why.
    not_read = any(page.skip_reason not in (None, "no_text") for page in unread)
    lost_pages = [n for n in skipped if n in transcripts.failed]  # OCR failed, no text layer
    if not text or (len(text) < limits.min_chars and (not_read or lost_pages)):
        raise _no_text_layer(pages, text, kept, limits, ocr, unread)
    if len(lost_pages) > MAX_LOST_PAGE_SHARE * (len(kept) + len(lost_pages)):
        raise _too_many_lost(pages, kept, lost_pages)
    _check_length(text, limits)

    sections = single_section(text)
    return Document(
        text=text,
        source_type="pdf",
        pages=spans,
        sections=sections,
        passages=build_passages(text, sections, spans),
        language=detect_language(text),
        fingerprint=fingerprint,
        stats=DocumentStats(
            pages=len(pages),
            chars=len(text),
            skipped_pages=skipped,
            damaged_pages=[
                span.number
                for span in spans
                if span.origin == "text_layer" and pages[span.number - 1].damaged
            ],
            ocr_pages=read_by_ocr,
            ocr_failed_pages=sorted(transcripts.failed),
        ),
    )


def file_fingerprint(source: FileSource) -> str:
    return hashlib.sha256(source.data).hexdigest()


def _ingest_pdf(source: FileSource, limits: Limits) -> Document:
    """The PDF's text layer alone, without OCR (pages without usable text are skipped)."""
    pages = extract_pdf_pages(source.data, limits)
    return build_pdf_document(pages, file_fingerprint(source), limits)


def ingest(source: Source, limits: Limits) -> Document:
    """Ingest without OCR: offline, free and deterministic (the service adds OCR, F-35).

    An upload's format comes from its content (``detect_file``): a Markdown or plain-text file
    is read exactly as the same text sent as JSON (F-40).
    """
    if isinstance(source, FileSource):
        detected = detect_file(source.data, source.filename)
        text_source = detected.text_source()
        if text_source is None:
            return _ingest_pdf(source, limits)
        source = text_source
    return _ingest_text(source, limits)


def _ingest_text(source: TextSource, limits: Limits) -> Document:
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
