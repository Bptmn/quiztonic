"""Ingestion entry point: raw source to normalized, segmented ``Document``.

``ingest`` reads text and uploads offline, without OCR. The service composes the lower-level
pieces itself when a request needs more: ``read_pages`` then ``build_paged_document`` with the
OCR transcripts of the pages that lack a text layer (F-35), and ``ingest_page`` for a web page
it has fetched (F-6). The checks that turn a document into a 413 or a 422 (too long, too short,
too many pages lost to OCR) live here, so that every source fails the same way.
"""

import hashlib
from collections.abc import Callable
from typing import Literal

from quiztonic.config import Limits
from quiztonic.domain.document import (
    Chapter,
    CueSpan,
    Document,
    DocumentStats,
    OcrTranscripts,
    Page,
    Section,
    TextOrigin,
)
from quiztonic.domain.errors import (
    DocumentTooLong,
    DocumentTooShort,
    DocumentUnreadable,
    QuizTonicError,
)
from quiztonic.domain.sources import FileSource as FileSource
from quiztonic.domain.sources import Source as Source
from quiztonic.domain.sources import TextSource as TextSource
from quiztonic.domain.sources import UrlSource as UrlSource
from quiztonic.ingestion.detect import FileFormat, detect_file
from quiztonic.ingestion.epub import read_epub
from quiztonic.ingestion.html import decode_html, html_to_markdown, looks_like_html
from quiztonic.ingestion.image import read_image
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.lines import mark_text_line_breaks
from quiztonic.ingestion.normalize import (
    check_length_before_normalizing,
    check_texts_before_normalizing,
    normalize_text,
)
from quiztonic.ingestion.opendocument import read_odp, read_odt
from quiztonic.ingestion.pdf import (
    IMAGE,
    ODP_SLIDES,
    PDF,
    SLIDES,
    PagedFormat,
    PdfPage,
    describe_skipped_pages,
    extract_pdf_pages,
    pages_phrase,
)
from quiztonic.ingestion.powerpoint import read_pptx
from quiztonic.ingestion.segment import build_passages, single_section, split_markdown_sections
from quiztonic.ingestion.subtitles import paragraphs, read_subtitles
from quiztonic.ingestion.web import WebPage
from quiztonic.ingestion.word import read_docx

_PAGE_SEPARATOR = "\n\n"
_PARAGRAPH_SEPARATOR = "\n\n"


def _check_length(text: str, limits: Limits) -> None:
    if len(text) < limits.min_chars:
        raise DocumentTooShort(
            f"The document has {len(text)} characters, below the minimum of {limits.min_chars}."
        )
    if len(text) > limits.max_chars:
        raise DocumentTooLong(
            f"The document has {len(text)} characters, above the maximum of {limits.max_chars}."
        )


def _no_text_layer(
    pages: list[PdfPage],
    text: str,
    kept: list[int],
    limits: Limits,
    ocr: OcrTranscripts | None,
    unread: list[PdfPage],
    paged: PagedFormat,
) -> QuizTonicError:
    """The 422 that names the pages without usable text, their likely cause and what to do.

    ``kept`` are the pages whose text was read; ``unread`` holds, for each page, the page when
    its cause is worth naming, else a page without skip reason (``describe_skipped_pages``).
    """
    if paged.single:
        return _single_page_without_text(ocr, paged)
    usable = paged.usable[0] if ocr is None else paged.usable[1]
    unit = paged.unit
    if not kept:
        intro = f"None of the {len(pages)} {unit}s of {paged.whole} has {usable}."
    else:
        verb = "has" if len(kept) == 1 else "have"
        intro = (
            f"Only {pages_phrase(kept, unit)} of {len(pages)} {verb} {usable} "
            f"({len(text)} characters, below the minimum of {limits.min_chars})."
        )
    parts = [intro]
    if ocr is not None:
        if ocr.texts:
            parts.append(f"OCR read {pages_phrase(sorted(ocr.texts), unit)}.")
        if ocr.empty:
            parts.append(f"OCR found no readable text on {pages_phrase(sorted(ocr.empty), unit)}.")
        if ocr.failed:
            parts.append(
                f"OCR failed or ran out of time on {pages_phrase(sorted(ocr.failed), unit)}; "
                "a new request may read them."
            )
    if skipped := describe_skipped_pages(unread, paged):
        parts.append(skipped)
    parts.append(paged.advice)
    return paged.no_text_error(" ".join(parts))


def _single_page_without_text(ocr: OcrTranscripts | None, paged: PagedFormat) -> QuizTonicError:
    """The 422 of an image without text: OCR off, OCR failed, or OCR found no text."""
    whole = paged.whole[0].upper() + paged.whole[1:]
    if ocr is None:
        return paged.no_text_error(
            f"{whole} has no text layer: only OCR reads it, and OCR is not enabled on this "
            "server. Send the text itself as plain text or Markdown to POST /v1/quizzes."
        )
    if ocr.failed:
        return paged.no_text_error(
            f"OCR failed or ran out of time on {paged.whole}; a new request may read it, "
            f"{paged.retry_advice}"
        )
    return paged.no_text_error(f"OCR found no readable text in {paged.whole}. {paged.advice}")


# A request fails rather than make a quiz from the rest when OCR lost (failed, with no text
# layer to keep) more than this share of the pages that hold text (default choice, to
# measure; docs/research/ingestion-oss.md, R1).
MAX_LOST_PAGE_SHARE = 0.5


def _too_many_lost(kept: list[int], lost: list[int], paged: PagedFormat) -> QuizTonicError:
    with_text = len(kept) + len(lost)
    unit = paged.unit
    return paged.no_text_error(
        f"OCR failed or ran out of time on {pages_phrase(lost, unit)}, {len(lost)} of the "
        f"{with_text} {unit}s of {paged.whole} that hold text: a quiz made from the rest "
        f"({pages_phrase(kept, unit)}) would miss most of the document. A new request may read "
        f"them; {paged.retry_advice}"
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
    """Join the pages of a PDF into a ``Document`` (``build_paged_document``)."""
    return build_paged_document(pages, fingerprint, limits, ocr, paged=PDF)


def build_paged_document(
    pages: list[PdfPage],
    fingerprint: str,
    limits: Limits,
    ocr: OcrTranscripts | None = None,
    *,
    paged: PagedFormat,
) -> Document:
    """Join the pages read into a ``Document``: text layer, or OCR transcript (F-35).

    A page is a PDF page or a presentation slide (``paged``, which names them in messages and
    sets ``source_type``); a slide's "text layer" is the text of its shapes.

    A page with an OCR transcript takes it, normalized like plain text (``mark_text_line_breaks``
    then ``normalize_text``), with ``origin="ocr"``. A page OCR did not read keeps its text
    layer when it has one (damaged or poor, but better than nothing), else is skipped.

    Every text that may be normalized, transcripts and text layers, is bounded together before
    the first is (``check_texts_before_normalizing``, 413 ``document_too_long``): a page of
    ligated words (U+FDFA, 18 characters once normalized) costs no more than its length allows.
    """
    transcripts = ocr or OcrTranscripts()
    check_texts_before_normalizing(
        [transcripts.texts[n] for n in range(1, len(pages) + 1) if n in transcripts.texts]
        + [raw.text for raw in pages if raw.text is not None],
        limits.max_chars,
        what=f"The text of {paged.whole}",
    )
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
        raise _no_text_layer(pages, text, kept, limits, ocr, unread, paged)
    if len(lost_pages) > MAX_LOST_PAGE_SHARE * (len(kept) + len(lost_pages)):
        raise _too_many_lost(kept, lost_pages, paged)
    _check_length(text, limits)

    sections = single_section(text)
    return Document(
        text=text,
        source_type=paged.source_type,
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
    """The SHA-256 of the upload's bytes: the ``Document.fingerprint`` of every file format."""
    return hashlib.sha256(source.data).hexdigest()


def _ingest_markdown_file(
    source: FileSource,
    markdown: str,
    source_type: Literal["docx", "odt", "epub"],
    limits: Limits,
) -> Document:
    """A Word, OpenDocument text or EPUB file read as Markdown: its headings make the
    sections, without pages (F-39, F-41)."""
    return _text_document(
        markdown,
        markdown=True,
        source_type=source_type,
        fingerprint=file_fingerprint(source),
        limits=limits,
    )


def book_chapters(sections: list[Section]) -> list[Chapter]:
    """The chapters a citation names in a book: each titled section, under its heading (the
    nearest heading above a quote is its chapter or section title, F-41)."""
    return [
        Chapter(title=section.title, start=section.start, end=section.end)
        for section in sections
        if section.title
    ]


def _ingest_epub(source: FileSource, limits: Limits) -> Document:
    """An EPUB book, read as Markdown; the citations name the chapter of the quote (F-41)."""
    document = _ingest_markdown_file(source, read_epub(source.data, limits), "epub", limits)
    return document.model_copy(update={"chapters": book_chapters(document.sections)})


def build_subtitle_document(text: str, fingerprint: str, limits: Limits) -> Document:
    """A subtitle file as paragraphs of cues, each cue keeping its start time (F-41).

    Each cue's text is normalized on its own, then cues are joined by a space within a
    paragraph and by a blank line between paragraphs (``subtitles.paragraphs``), so that the
    span of every cue in the text is exact; a paragraph starts with its speaker's name when
    the file gives one. Without a single cue of text: 422 ``document_too_short``.
    """
    parts: list[str] = []
    cues: list[CueSpan] = []
    offset = 0
    subtitles = read_subtitles(text, limits.max_chars)
    # The cues' text is at most twice max_chars (``read_subtitles``): so is its NFKC form.
    check_length_before_normalizing(
        "".join(cue.text for cue in subtitles), limits.max_chars, factor=2
    )
    for paragraph in paragraphs(subtitles):
        pieces: list[str] = []
        for index, cue in enumerate(paragraph.cues):
            speaker = f"{paragraph.speaker}: " if index == 0 and paragraph.speaker else ""
            piece = normalize_text(speaker + cue.text).strip()
            if not piece:
                continue
            if pieces:
                offset += 1  # the space between two cues
            elif parts:
                offset += len(_PARAGRAPH_SEPARATOR)
            cues.append(CueSpan(start=offset, end=offset + len(piece), time_ms=cue.start_ms))
            pieces.append(piece)
            offset += len(piece)
        if pieces:
            parts.append(" ".join(pieces))
    joined = _PARAGRAPH_SEPARATOR.join(parts)
    _check_length(joined, limits)
    sections = single_section(joined)
    return Document(
        text=joined,
        source_type="subtitles",
        pages=[],
        sections=sections,
        passages=build_passages(joined, sections, pages=[]),
        language=detect_language(joined),
        fingerprint=fingerprint,
        stats=DocumentStats(pages=0, chars=len(joined), skipped_pages=[]),
        cues=cues,
    )


def _ingest_file(
    source: FileSource, file_format: FileFormat, text: str | None, limits: Limits
) -> Document:
    """An upload read by its own adapter, without OCR (pages without text are skipped)."""
    if file_format == "docx":
        return _ingest_markdown_file(source, read_docx(source.data, limits), "docx", limits)
    if file_format == "odt":
        return _ingest_markdown_file(source, read_odt(source.data, limits), "odt", limits)
    if file_format == "epub":
        return _ingest_epub(source, limits)
    if file_format == "subtitles" and text is not None:
        return build_subtitle_document(text, file_fingerprint(source), limits)
    pages, paged = read_pages(source, file_format, limits)
    return build_paged_document(pages, file_fingerprint(source), limits, paged=paged)


# The upload formats read page by page, whose pages without text OCR can read (F-35, F-36,
# F-39); the pictures of OpenDocument slides are not read (F-41).
PAGED_FORMATS: dict[FileFormat, PagedFormat] = {
    "pdf": PDF,
    "pptx": SLIDES,
    "odp": ODP_SLIDES,
    "image": IMAGE,
}


def read_pages(
    source: FileSource,
    file_format: FileFormat,
    limits: Limits,
    *,
    ocr_side_px: int | None = None,
) -> tuple[list[PdfPage], PagedFormat]:
    """The pages of a PDF, a presentation or an image; with ``ocr_side_px``, those OCR should
    read also carry their page image (``extract_pdf_pages``, ``read_pptx``, ``read_image``;
    never for an OpenDocument presentation, ``read_odp``)."""
    if file_format == "pdf":
        return extract_pdf_pages(source.data, limits, ocr_side_px=ocr_side_px), PDF
    if file_format == "pptx":
        return read_pptx(source.data, limits, ocr_side_px=ocr_side_px), SLIDES
    if file_format == "odp":
        return read_odp(source.data, limits, ocr_side_px=ocr_side_px), ODP_SLIDES
    if file_format == "image":
        return read_image(source.data, limits, ocr_side_px=ocr_side_px), IMAGE
    raise ValueError(f"{file_format} is not read page by page")


_JAVASCRIPT_ADVICE = (
    "The page holds little text once its menus, banners and footer are set aside. If it builds "
    "its content with JavaScript in the browser, QuizTonic cannot read it: copy the page's text "
    "and send it, or print the page to PDF and send the file."
)


def _html_markdown(read: Callable[[], str], what: str) -> str:
    """The Markdown of untrusted HTML: any failure of the decoder or of the extractor is a 422
    ``document_unreadable``, never a 500; a refusal of its own (a 413 for markup built to cost)
    keeps its status."""
    try:
        return read()
    except QuizTonicError:
        raise
    except Exception as error:  # untrusted HTML: lxml, trafilatura or a codec may fail
        raise DocumentUnreadable(
            f"{what} could not be read as HTML: copy its text and send it as plain text or "
            "Markdown."
        ) from error


def ingest_page(page: WebPage, limits: Limits) -> Document:
    """A web page fetched by address (F-6): its main text as Markdown, whose headings make the
    sections, without pages; the fingerprint is the SHA-256 of the page as received."""
    markdown = _html_markdown(
        lambda: html_to_markdown(decode_html(page.body, page.charset)), "The web page"
    )
    try:
        return _text_document(
            markdown,
            markdown=True,
            source_type="html",
            fingerprint=hashlib.sha256(page.body).hexdigest(),
            limits=limits,
            url=page.url,
        )
    except DocumentTooShort as exc:
        raise DocumentTooShort(f"{exc.detail} {_JAVASCRIPT_ADVICE}") from None


def ingest(source: Source, limits: Limits) -> Document:
    """Ingest without OCR: offline, free and deterministic (the service adds OCR, F-35).

    An upload's format comes from its content (``detect_file``): a Markdown or plain-text file
    is read exactly as the same text sent as JSON (F-40); a Word, PowerPoint, OpenDocument,
    EPUB or subtitle file by its adapter (F-39, F-41); an image, whose text only OCR reads, is
    a 422 ``no_text_detected`` (F-36). A web page is fetched by the service (``PageFetcher``),
    then read by ``ingest_page``.
    """
    if isinstance(source, UrlSource):
        raise TypeError("a web page is fetched first (PageFetcher), then read by ingest_page")
    if isinstance(source, FileSource):
        detected = detect_file(source.data, source.filename, limits)
        text_source = detected.text_source()
        if text_source is None:  # a file read by its own adapter
            return _ingest_file(source, detected.format, detected.text, limits)
        source = text_source
    return _ingest_text(source, limits)


def _ingest_text(source: TextSource, limits: Limits) -> Document:
    """Text sent as JSON, or a text file (F-40). A text that is in fact HTML
    (docs/ingestion.md#upload-formats: pasted from an editor or a page's source) goes through the
    extractor of web pages, and the report warns ``html_converted``."""
    # "surrogatepass": the raw text may hold lone surrogates (replaced only in ``text``).
    fingerprint = hashlib.sha256(source.text.encode("utf-8", "surrogatepass")).hexdigest()
    # HTML is judged on its extracted text, as a fetched page is (``_text_document``): a page
    # saved whole, its pictures inline, may hold far more markup than text.
    if looks_like_html(source.text):
        return _text_document(
            _html_markdown(lambda: html_to_markdown(source.text), "The text"),
            markdown=True,
            source_type="html",
            fingerprint=fingerprint,
            limits=limits,
        )
    return _text_document(
        source.text,
        markdown=source.format == "markdown",
        source_type=source.format if source.format == "markdown" else "text",
        fingerprint=fingerprint,
        limits=limits,
    )


def _text_document(
    raw: str,
    *,
    markdown: bool,
    source_type: Literal["text", "markdown", "docx", "odt", "epub", "html"],
    fingerprint: str,
    limits: Limits,
    url: str | None = None,
) -> Document:
    check_length_before_normalizing(raw, limits.max_chars)
    if markdown:
        text = normalize_text(raw, keep_line_breaks=True)
    else:
        text = normalize_text(mark_text_line_breaks(raw))
    _check_length(text, limits)

    sections = split_markdown_sections(text) if markdown else single_section(text)
    return Document(
        text=text,
        source_type=source_type,
        pages=[],
        sections=sections,
        passages=build_passages(text, sections, pages=[]),
        language=detect_language(text),
        fingerprint=fingerprint,
        stats=DocumentStats(pages=0, chars=len(text), skipped_pages=[]),
        url=url,
    )
