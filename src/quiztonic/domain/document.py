"""Ingested document: normalized text with page, section and passage spans."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from pydantic import Field

from quiztonic.domain.base import FrozenModel

TextOrigin = Literal["text_layer", "ocr"]
Language = Literal["fr", "en", "other"]


class Page(FrozenModel):
    number: int
    start: int
    end: int
    origin: TextOrigin


class Section(FrozenModel):
    id: str
    title: str | None
    level: int
    start: int
    end: int


class Passage(FrozenModel):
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
    """What the OCR of a PDF's pages returned, by page number (DESIGN section 4.2).

    ``texts`` holds the raw transcription of each page the model read text on; ``empty`` the
    pages it found no readable text on; ``failed`` the pages whose call failed or ran out of
    time. A page sent to OCR is in exactly one of the three.
    """

    texts: Mapping[int, str] = field(default_factory=dict)
    empty: frozenset[int] = frozenset()
    failed: frozenset[int] = frozenset()


class Document(FrozenModel):
    text: str
    # ``html``: a web page fetched by address (``url`` set, F-6), or HTML pasted as text and
    # converted (``url`` None, warning ``html_converted``).
    source_type: Literal["text", "markdown", "pdf", "docx", "pptx", "image", "html"]
    pages: list[Page]
    sections: list[Section]
    passages: list[Passage]
    language: Language
    fingerprint: str
    stats: DocumentStats
    # The address the page was read at, after redirects; the citations carry it (F-6).
    url: str | None = None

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
