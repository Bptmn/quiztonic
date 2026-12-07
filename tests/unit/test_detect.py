"""Upload format detection by content (docs/ingestion.md#upload-formats, F-40)."""

import pytest

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentTooShort, UnsupportedMediaType
from quiztonic.ingestion.detect import ACCEPTED_FORMATS, detect_file
from quiztonic.ingestion.sources import FileSource, TextSource, ingest

COURSE = (
    "# La photosynthèse\n\n"
    + "Les plantes vertes transforment la lumière du soleil en énergie chimique. " * 8
    + "\n\n## La phase claire\n\n"
    + "La chlorophylle absorbe les photons et produit de l'ATP et du NADPH. " * 8
)
PLAIN = "Les plantes vertes transforment la lumière en énergie chimique.\n" * 12


def refused(data: bytes, filename: str | None) -> str:
    with pytest.raises(UnsupportedMediaType) as error:
        detect_file(data, filename)
    assert error.value.detail.endswith(ACCEPTED_FORMATS)
    return error.value.detail


def test_pdf_by_signature_whatever_the_name() -> None:
    assert detect_file(b"%PDF-1.7\n...", "notes.txt").format == "pdf"
    assert detect_file(b"%PDF-1.7\n...", None).text is None


@pytest.mark.parametrize("name", ["cours.md", "COURS.MD", "cours.markdown"])
def test_markdown_file_by_extension(name: str) -> None:
    detected = detect_file(PLAIN.encode(), name)
    assert detected.format == "markdown" and detected.text == PLAIN


def test_text_file_is_plain_text_unless_it_has_atx_headings() -> None:
    assert detect_file(PLAIN.encode(), "notes.txt").format == "text"
    assert detect_file(COURSE.encode(), "notes.txt").format == "markdown"
    # A heading inside a fenced code block is code, not a heading.
    fenced = "```\n# a shell comment\n```\n" + PLAIN
    assert detect_file(fenced.encode(), "notes.txt").format == "text"


@pytest.mark.parametrize(
    "data",
    [
        b"\xef\xbb\xbf" + COURSE.encode(),
        b"\xff\xfe" + COURSE.encode("utf-16-le"),
        b"\xfe\xff" + COURSE.encode("utf-16-be"),
    ],
    ids=["utf-8-bom", "utf-16-le-bom", "utf-16-be-bom"],
)
def test_byte_order_marks_are_read_and_removed(data: bytes) -> None:
    assert detect_file(data, "cours.md").text == COURSE


def test_text_starting_like_a_bmp_header_is_still_text() -> None:
    text = "BMW et Renault sont des constructeurs automobiles européens.\n" * 10
    assert detect_file(text.encode(), "notes.txt").format == "text"


@pytest.mark.parametrize(
    ("data", "named"),
    [
        (b"{\\rtf1\\ansi Bonjour}", "RTF"),
        (b'<?xml version="1.0"?><root/>', "XML or SVG"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'><text>Bonjour</text></svg>", "XML or SVG"),
        (b"<!DOCTYPE html><html><body>Bonjour</body></html>", "HTML page"),
        (b"<HTML><body>Bonjour</body></HTML>", "HTML page"),
        (b"\xef\xbb\xbf\n\n  {\\rtf1 Bonjour}", "RTF"),
        (b"\xff\xfe" + "\n<html><body>Bonjour</body></html>".encode("utf-16-le"), "HTML page"),
    ],
    ids=["rtf", "xml", "svg", "html", "html-upper", "rtf-bom", "html-utf16"],
)
def test_known_text_formats_are_refused_even_named_txt(data: bytes, named: str) -> None:
    assert named in refused(data, "notes.txt")


@pytest.mark.parametrize(
    "data",
    [
        b"WEBVTT\n\n00:00.000 --> 00:01.000\nBonjour",
        b"WEBVTT",
        b"\xef\xbb\xbf\n1\n00:00:01,000 --> 00:00:02,000\nBonjour\n",
        b"\xff\xfe"
        + "WEBVTT - titre\r\n\r\n00:01.000 --> 00:02.000\r\nBonjour".encode("utf-16-le"),
    ],
    ids=["webvtt", "webvtt-empty", "srt-bom", "webvtt-utf16"],
)
def test_subtitles_are_read_by_their_content_whatever_the_name(data: bytes) -> None:
    for name in ("notes.txt", "video.srt", None):
        detected = detect_file(data, name)
        assert detected.format == "subtitles" and detected.text is not None
        assert detected.text_source() is None  # read by its own adapter, not as text


def test_subtitles_in_another_encoding_than_utf8_are_415() -> None:
    srt = "1\n00:00:01,000 --> 00:00:02,000\nÉcole\n".encode("cp1252")
    assert "save it as UTF-8" in refused(srt, "video.srt")
    # "WEBVTTX" is not the signature: a .txt file that starts so is text.
    assert detect_file(b"WEBVTTX notes", "notes.txt").format == "text"


@pytest.mark.parametrize(
    ("data", "named", "advice"),
    [
        (b"PK\x05\x06" + b"\x00" * 18, "empty ZIP archive", None),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 30, "old Microsoft Office", None),
        (b"GIF89a" + b"\x00" * 30, "GIF image", "save it as PNG or JPEG"),
        (b"II*\x00" + b"\x00" * 30, "TIFF image", "save it as PNG or JPEG"),
        (b"BM\x36\x00\x0c\x00\x00\x00\x00\x00" + b"\x00" * 30, "BMP image", "PNG or JPEG"),
        (b"\x00\x00\x00\x18ftypheic" + b"\x00" * 30, "HEIC", "send it as JPEG"),
    ],
    ids=["zip", "ole", "gif", "tiff", "bmp", "heic"],
)
def test_binary_formats_are_named(data: bytes, named: str, advice: str | None) -> None:
    detail = refused(data, "notes.txt")
    assert named in detail and detail.endswith(ACCEPTED_FORMATS)
    if advice:
        assert advice in detail


@pytest.mark.parametrize(
    "data",
    [
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 30,
        b"\xff\xd8\xff\xe0" + b"\x00" * 30,
        b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 30,
    ],
    ids=["png", "jpeg", "webp"],
)
def test_png_jpeg_and_webp_are_images_whatever_the_name(data: bytes) -> None:
    # F-36: read by OCR; the content decides, never the name or the declared type.
    assert detect_file(data, "notes.txt").format == "image"
    assert detect_file(data, None).format == "image"


def test_text_needs_a_text_extension() -> None:
    assert "only files named .md (Markdown) or .txt" in refused(PLAIN.encode(), "notes.csv")
    assert "only files named .md" in refused(PLAIN.encode(), None)
    assert "not recognized" in refused(bytes(range(256)) * 4, "data.bin")


def test_null_bytes_and_legacy_encodings_are_refused_with_advice() -> None:
    assert "null bytes" in refused(PLAIN.encode() + b"\x00" + PLAIN.encode(), "notes.txt")
    assert "save it as UTF-8" in refused(PLAIN.encode("cp1252"), "notes.txt")
    # A UTF-32 file reads as UTF-16 with null characters.
    assert "null characters" in refused(b"\xff\xfe\x00\x00" + PLAIN.encode("utf-32-le"), "a.txt")


def test_empty_text_file_is_too_short_not_unsupported() -> None:
    assert detect_file(b"", "vide.txt").text == ""
    with pytest.raises(DocumentTooShort):
        ingest(FileSource(data=b"", filename="vide.txt"), Limits())
    assert "not recognized" in refused(b"", "vide.pdf")


def test_uploaded_text_reads_like_the_same_text_sent_as_json() -> None:
    for text, data, name, kind in [
        (COURSE, b"\xfe\xff" + COURSE.encode("utf-16-be"), "cours.md", "markdown"),
        (PLAIN, PLAIN.encode(), "notes.txt", "plain"),
    ]:
        uploaded = ingest(FileSource(data=data, filename=name), Limits(min_chars=100))
        sent = ingest(TextSource(text=text, format=kind), Limits(min_chars=100))
        assert uploaded == sent


def test_markdown_upload_headings_become_sections() -> None:
    document = ingest(FileSource(data=COURSE.encode(), filename="cours.md"), Limits())
    assert document.source_type == "markdown"
    assert [s.title for s in document.sections] == ["La photosynthèse", "La phase claire"]
