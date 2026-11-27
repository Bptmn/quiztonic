"""Ingestion entry point: raw source to normalized, segmented ``Document``."""

import hashlib
from dataclasses import dataclass
from typing import Literal

from quiztonic.config import Limits
from quiztonic.domain.document import Document, DocumentStats
from quiztonic.domain.errors import DocumentTooLong, DocumentTooShort
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.normalize import normalize_text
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


def ingest(source: Source, limits: Limits) -> Document:
    if isinstance(source, PdfSource):
        raise NotImplementedError("PDF ingestion is implemented in Task 5")

    markdown = source.format == "markdown"
    text = normalize_text(source.text, keep_line_breaks=markdown)
    if len(text) < limits.min_chars:
        raise DocumentTooShort(
            f"The document has {len(text)} characters, below the minimum of {limits.min_chars}."
        )
    if len(text) > limits.max_chars:
        raise DocumentTooLong(
            f"The document has {len(text)} characters, above the maximum of {limits.max_chars}."
        )

    sections = split_markdown_sections(text) if markdown else single_section(text)
    return Document(
        text=text,
        source_type="markdown" if markdown else "text",
        pages=[],
        sections=sections,
        passages=build_passages(text, sections, pages=[]),
        language=detect_language(text),
        fingerprint=hashlib.sha256(source.text.encode("utf-8")).hexdigest(),
        stats=DocumentStats(pages=0, chars=len(text), skipped_pages=[]),
    )
