"""What a client sends to be quizzed: plain text or Markdown, or an uploaded file."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TextSource:
    text: str
    format: Literal["plain", "markdown"]


@dataclass(frozen=True)
class FileSource:
    """An uploaded file. Its format comes from its content, never from its declared type; the
    name only tells Markdown from plain text (DESIGN section 4.7)."""

    data: bytes
    filename: str | None = None


Source = TextSource | FileSource
