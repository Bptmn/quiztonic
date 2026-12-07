"""Ingested document: normalized text with page, section and passage spans.

Every span (``start``, ``end``) is an absolute, end-exclusive character offset in
``Document.text``; citations resolve against the same offsets, so the text is never changed once
the document is built.
"""

import bisect
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from quiztonic.domain.base import FrozenModel

TextOrigin = Literal["text_layer", "ocr"]
Language = Literal["fr", "en", "other"]


class Page(FrozenModel):
    """A page (PDF page, slide, image) and whether its text came from OCR."""

    number: int
    start: int
    end: int
    origin: TextOrigin


class Section(FrozenModel):
    """A part of the document under one heading (Markdown, Word, HTML...); passages never cross
    a section boundary (docs/ingestion.md#sections-and-passages)."""

    id: str
    title: str | None
    level: int
    start: int
    end: int


def format_timestamp(milliseconds: int) -> str:
    """``HH:MM:SS.mmm``, as WebVTT writes a time (hours may have more than two digits)."""
    seconds, millis = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


class CueSpan(FrozenModel):
    """The text of one subtitle cue, and when the cue starts in the video (F-41)."""

    start: int
    end: int
    time_ms: int


class Chapter(FrozenModel):
    """A chapter of a book: its title and where it lies in the text (F-41)."""

    title: str
    start: int
    end: int


class Passage(FrozenModel):
    """The unit of retrieval and citation: about 1,200 characters, overlapping its neighbours
    inside a section (docs/ingestion.md#sections-and-passages)."""

    id: str
    start: int
    end: int
    page_start: int | None
    page_end: int | None
    section_id: str
    origin: TextOrigin


class DocumentStats(FrozenModel):
    pages: int
    chars: int
    skipped_pages: list[int]
    # Kept pages whose text layer lost characters (glyphs without a Unicode value).
    damaged_pages: list[int] = Field(default_factory=list)
    # Pages whose text comes from OCR, and pages whose OCR failed or ran out of time (F-35).
    ocr_pages: list[int] = Field(default_factory=list)
    ocr_failed_pages: list[int] = Field(default_factory=list)


@dataclass(frozen=True)
class OcrTranscripts:
    """What the OCR of a paged document's pages returned, by page number (docs/ingestion.md#pdf).

    ``texts`` holds the raw transcription of each page the model read text on; ``empty`` the
    pages it found no readable text on; ``failed`` the pages whose call failed or ran out of
    time. A page sent to OCR is in exactly one of the three.
    """

    texts: Mapping[int, str] = field(default_factory=dict)
    empty: frozenset[int] = frozenset()
    failed: frozenset[int] = frozenset()


class Document(FrozenModel):
    """A source read and cut up: text, pages, sections, passages, language and fingerprint."""

    text: str
    # ``html``: a web page fetched by address (``url`` set, F-6), or HTML pasted as text and
    # converted (``url`` None, warning ``html_converted``).
    source_type: Literal[
        "text",
        "markdown",
        "pdf",
        "docx",
        "pptx",
        "image",
        "html",
        "odt",
        "odp",
        "epub",
        "subtitles",
    ]
    pages: list[Page]
    sections: list[Section]
    passages: list[Passage]
    language: Language
    fingerprint: str
    stats: DocumentStats
    # The address the page was read at, after redirects; the citations carry it (F-6).
    url: str | None = None
    # A subtitle file's cues, in text order, and a book's chapters: the citations say when and
    # where (F-41). Empty for any other source.
    cues: list[CueSpan] = Field(default_factory=list)
    chapters: list[Chapter] = Field(default_factory=list)

    def passage(self, passage_id: str) -> Passage:
        for passage in self.passages:
            if passage.id == passage_id:
                return passage
        raise KeyError(passage_id)

    def passage_text(self, passage_id: str) -> str:
        passage = self.passage(passage_id)
        return self.text[passage.start : passage.end]

    def page_at(self, offset: int) -> int | None:
        """Return the number of the page containing ``offset`` (spans are end-exclusive)."""
        for page in self.pages:
            if page.start <= offset < page.end:
                return page.number
        return None

    def time_at(self, offset: int) -> int | None:
        """When the subtitle cue holding ``offset`` starts, in milliseconds: the last cue that
        starts at or before it (a space between two cues belongs to the first); None without
        cues or before the first one."""
        at = bisect.bisect_right([cue.start for cue in self.cues], offset) - 1
        return self.cues[at].time_ms if at >= 0 else None

    def timestamp_at(self, offset: int) -> str | None:
        """``time_at`` as ``HH:MM:SS.mmm`` (``format_timestamp``), the citations' form."""
        time_ms = self.time_at(offset)
        return None if time_ms is None else format_timestamp(time_ms)

    def chapter_at(self, offset: int) -> str | None:
        """The title of the chapter holding ``offset``, or None (no chapters, front matter)."""
        for chapter in self.chapters:
            if chapter.start <= offset < chapter.end:
                return chapter.title
        return None
