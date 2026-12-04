"""What a client sends to be quizzed: plain text or Markdown, or the bytes of a PDF."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TextSource:
    text: str
    format: Literal["plain", "markdown"]


@dataclass(frozen=True)
class PdfSource:
    data: bytes
    filename: str | None = None


Source = TextSource | PdfSource
