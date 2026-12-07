"""What a client sends to be quizzed: plain text or Markdown, an uploaded file, or the address
of a web page."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TextSource:
    """Text sent in the JSON body; ``format`` says whether Markdown headings make sections."""

    text: str
    format: Literal["plain", "markdown"]


@dataclass(frozen=True)
class FileSource:
    """An uploaded file. Its format comes from its content, never from its declared type; the
    name only tells Markdown from plain text (docs/ingestion.md#upload-formats)."""

    data: bytes
    filename: str | None = None


@dataclass(frozen=True)
class UrlSource:
    """A web page the server fetches itself, behind the SSRF guards of ``ingestion/web.py``
    (F-6, docs/ingestion.md#web-pages)."""

    url: str


Source = TextSource | FileSource | UrlSource
