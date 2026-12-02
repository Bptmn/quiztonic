"""Ingested document: normalized text with page, section and passage spans."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TextOrigin = Literal["text_layer", "ocr"]
Language = Literal["fr", "en", "other"]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Page(_Frozen):
    number: int
    start: int
    end: int
    origin: TextOrigin


class Section(_Frozen):
    id: str
    title: str | None
    level: int
    start: int
    end: int


class Passage(_Frozen):
    id: str
    start: int
    end: int
    page_start: int | None
    page_end: int | None
    section_id: str
    origin: TextOrigin


class DocumentStats(_Frozen):
    pages: int
    chars: int
    skipped_pages: list[int]
    # Kept pages whose text layer lost characters (glyphs without a Unicode value).
    damaged_pages: list[int] = Field(default_factory=list)


class Document(_Frozen):
    text: str
    source_type: Literal["text", "markdown", "pdf"]
    pages: list[Page]
    sections: list[Section]
    passages: list[Passage]
    language: Language
    fingerprint: str
    stats: DocumentStats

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
