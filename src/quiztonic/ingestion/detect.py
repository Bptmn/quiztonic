"""Format of an uploaded file, read from its content (docs/ingestion.md#upload-formats, C-22).

The declared ``Content-Type`` is ignored and the file name never decides the format: it only
tells Markdown from plain text, and lets a text file in. Known signatures come first, so that a
format QuizTonic recognizes but does not read (RTF, XML or SVG, HTML, other archives, other
images) gets a 415 that names it; a ZIP file is a Word or PowerPoint file when its declared
content types say so (F-39), an OpenDocument text or presentation or an EPUB book when its
``mimetype`` entry does (F-41); a PNG, JPEG or WebP file is an image of text, read by OCR
(F-36); a file that starts like WebVTT or SRT is subtitles, whatever its name (F-41); text
comes last, for ``.md`` and ``.txt`` files only (F-40).
"""

import re
from dataclasses import dataclass
from pathlib import PurePath
from typing import Literal

from quiztonic.config import Limits
from quiztonic.domain.errors import UnsupportedMediaType
from quiztonic.domain.sources import TextSource
from quiztonic.ingestion.package import UnreadPackage, package_format
from quiztonic.ingestion.segment import has_atx_heading

FileFormat = Literal[
    "pdf", "docx", "pptx", "odt", "odp", "epub", "image", "subtitles", "markdown", "text"
]

ACCEPTED_FORMATS = (
    "Accepted files: PDF, Word (.docx), PowerPoint (.pptx), OpenDocument text and presentations "
    "(.odt, .odp), EPUB books, subtitles (.srt, .vtt), images of text (PNG, JPEG, WebP), "
    "Markdown (.md) and plain text (.txt), the text in UTF-8 or in UTF-16 with a byte order "
    "mark; plain text or Markdown can also be sent as JSON to POST /v1/quizzes."
)

MARKDOWN_EXTENSIONS = frozenset({".md", ".markdown"})
TEXT_EXTENSIONS = MARKDOWN_EXTENSIONS | {".txt"}

_UTF8_BOM = b"\xef\xbb\xbf"
_UTF16_BOMS = (b"\xff\xfe", b"\xfe\xff")
# Enough of the start of a file to read a text signature after a BOM and blank lines.
_SNIFF_BYTES = 4096

# (prefix, description) of binary formats recognized but not read, checked in order.
_BINARY_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"PK\x05\x06", "an empty ZIP archive"),
    (
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",
        "an old Microsoft Office document (.doc, .ppt or .xls)",
    ),
    (b"GIF87a", "a GIF image"),
    (b"GIF89a", "a GIF image"),
    (b"II*\x00", "a TIFF image"),
    (b"MM\x00*", "a TIFF image"),
)
_IMAGE_ADVICE = "save it as PNG or JPEG"
# ISO base media brands of HEIC and AVIF photos ("....ftypheic").
_HEIF_BRANDS = frozenset({b"heic", b"heix", b"heim", b"heis", b"hevc", b"mif1", b"msf1", b"avif"})
_SRT_BLOCK = re.compile(r"\d+[ \t]*\r?\n\d{1,2}:\d{2}:\d{2}[,.]\d{3}[ \t]*-->")
_WEBVTT = re.compile(r"WEBVTT(?:[ \t\r\n]|$)")


@dataclass(frozen=True)
class DetectedFile:
    """The format of an upload, and its decoded text when it is Markdown, plain text or
    subtitles."""

    format: FileFormat
    text: str | None = None

    def text_source(self) -> TextSource | None:
        """The text an upload carries, as the JSON route would build it (None for a file read
        by its own adapter: PDF, Word, PowerPoint, OpenDocument, EPUB, image, subtitles)."""
        if self.text is None or self.format not in ("markdown", "text"):
            return None
        return TextSource(
            text=self.text, format="markdown" if self.format == "markdown" else "plain"
        )


def _refuse(what: str) -> UnsupportedMediaType:
    return UnsupportedMediaType(f"{what} {ACCEPTED_FORMATS}")


def is_image(data: bytes) -> bool:
    """A PNG, JPEG or WebP file, the images of text QuizTonic reads (F-36)."""
    return data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")) or (
        data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    )


def _binary_format(data: bytes) -> str | None:
    """What a binary format QuizTonic recognizes but does not read is, and what to do; or
    None."""
    for prefix, description in _BINARY_SIGNATURES:
        if data.startswith(prefix):
            if "image" in description:
                return f"{description}, which this endpoint does not read: {_IMAGE_ADVICE}."
            return f"{description}, which this endpoint does not read."
    # "BM", the file size, then 4 reserved zero bytes: no text file holds them.
    if data[:2] == b"BM" and data[6:10] == b"\x00\x00\x00\x00":
        return f"a BMP image, which this endpoint does not read: {_IMAGE_ADVICE}."
    if data[4:8] == b"ftyp" and data[8:12] in _HEIF_BRANDS:
        return (
            "a HEIC or AVIF photo, which this endpoint does not read: send it as JPEG (on an "
            "iPhone, share it as JPEG, or set Camera > Formats to Most Compatible)."
        )
    return None


def _text_head(data: bytes) -> str:
    """The start of the file as text, after a BOM and leading blanks (for signatures only)."""
    head = data[:_SNIFF_BYTES]
    if head.startswith(_UTF16_BOMS):
        decoded = head.decode("utf-16", errors="ignore")
    else:
        decoded = head.removeprefix(_UTF8_BOM).decode("utf-8", errors="ignore")
    return decoded.lstrip("﻿ \t\r\n")


def _text_format(head: str) -> str | None:
    """The description of a text format QuizTonic recognizes but does not read, or None."""
    lowered = head[:64].lower()
    if head.startswith("{\\rtf"):
        return "an RTF document (Rich Text Format): save it as PDF or plain text."
    if lowered.startswith(("<?xml", "<svg")):
        return "an XML or SVG file, which this endpoint does not read."
    if lowered.startswith(("<!doctype html", "<html")):
        return "an HTML page: save it as PDF, or send its text."
    return None


def _is_subtitles(head: str) -> bool:
    """WebVTT (``WEBVTT`` then a blank, or nothing) or SRT (a number, then a timing line)."""
    return bool(_WEBVTT.match(head) or _SRT_BLOCK.match(head))


def _decode(data: bytes) -> str:
    """The text of a UTF-8 file (BOM optional) or a UTF-16 file with BOM, else a 415."""
    if data.startswith(_UTF16_BOMS):
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError:
            raise _refuse(
                "The file starts with a UTF-16 byte order mark but is not valid UTF-16."
            ) from None
    else:
        if b"\x00" in data:
            raise _refuse(
                "The file holds null bytes: it is binary, or text in another encoding than "
                "UTF-8 or UTF-16 with a byte order mark."
            )
        try:
            text = data.removeprefix(_UTF8_BOM).decode("utf-8")
        except UnicodeDecodeError:
            raise _refuse(
                "The file is not UTF-8 text, nor UTF-16 with a byte order mark (it may be "
                "Windows-1252 or Latin-1): save it as UTF-8."
            ) from None
    if "\x00" in text:
        raise _refuse("The file holds null characters: it is not a text file.")
    return text


def _looks_like_text(data: bytes) -> bool:
    try:
        _decode(data)
    except UnsupportedMediaType:
        return False
    return True


def detect_file(data: bytes, filename: str | None, limits: Limits | None = None) -> DetectedFile:
    """The format of an upload from its content, its decoded text for a text file; else 415.

    Order (docs/ingestion.md#upload-formats): the PDF signature; a ZIP file, Word or PowerPoint by
    its declared content types, OpenDocument or EPUB by its ``mimetype`` entry (``package_format``:
    other packages are a 415 that names them, a ZIP that does not open is a 422, too many
    entries a 413); binary formats recognized but not read (old Office files, GIF, TIFF, BMP
    and HEIC images, after the PNG, JPEG and WebP images read by OCR); text formats recognized
    but not read (RTF, XML or SVG, HTML), after a BOM and leading blanks; subtitles (WebVTT,
    SRT), decoded as text is; then text, only for a file named ``.md``, ``.markdown`` or
    ``.txt``. A text file is Markdown when its name says so or when it has ATX headings
    (``# Title``), plain text otherwise.
    """
    if data.startswith(b"%PDF-"):
        return DetectedFile("pdf")
    if data.startswith(b"PK\x03\x04"):
        try:
            return DetectedFile(package_format(data, limits or Limits()))
        except UnreadPackage as unread:
            advice = f": {unread.advice}" if unread.advice else ""
            raise _refuse(
                f"The file is {unread.what}, which this endpoint does not read{advice}."
            ) from None
    if is_image(data):
        return DetectedFile("image")
    if (binary := _binary_format(data)) is not None:
        raise _refuse(f"The file is {binary}")
    head = _text_head(data)
    if (known := _text_format(head)) is not None:
        raise _refuse(f"The file is {known}")
    if _is_subtitles(head):
        return DetectedFile("subtitles", _decode(data))
    extension = PurePath(filename or "").suffix.lower()
    if extension not in TEXT_EXTENSIONS:
        if data and _looks_like_text(data):
            raise _refuse(
                "The file is text, but only files named .md (Markdown) or .txt (plain text) "
                "are read as text."
            )
        raise _refuse("The file format was not recognized.")
    text = _decode(data)
    markdown = extension in MARKDOWN_EXTENSIONS or has_atx_heading(text)
    return DetectedFile("markdown" if markdown else "text", text)
