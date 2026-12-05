"""ZIP packages: Word and PowerPoint by content types, OpenDocument and EPUB by mimetype,
archive checks before any parser (N-14, DESIGN sections 4.6 and 4.7)."""

import io
import struct
import zipfile

import pytest

from evals.corpus.ooxml import docx, docx_parts, pptx, write_zip, xlsx, zip_cap
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, PayloadTooLarge, UnsupportedMediaType
from quiztonic.ingestion.detect import ACCEPTED_FORMATS, detect_file
from quiztonic.ingestion.ooxml import (
    UnreadPackage,
    check_archive,
    markdown_table,
    package_format,
    parse_xml,
)
from quiztonic.ingestion.sources import FileSource, ingest
from tests.support.office import rezip
from tests.support.open_formats import epub, odt

DOCX, _ = docx("titre_styles")
PPTX, _ = pptx("notes_tables")


def test_word_and_powerpoint_by_their_content_types_whatever_the_name() -> None:
    assert package_format(DOCX, Limits()) == "docx"
    assert package_format(PPTX, Limits()) == "pptx"
    assert detect_file(DOCX, "cours.pdf").format == "docx"
    assert detect_file(PPTX, None).format == "pptx"


def _open_document(mimetype: bytes, *extra: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("mimetype", mimetype)  # stored first, as OpenDocument requires
        archive.writestr("content.xml", "<office:document-content/>")
        for name in extra:
            archive.writestr(name, "<x/>")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("mimetype", "expected"),
    [
        (b"application/vnd.oasis.opendocument.text", "odt"),
        (b"application/vnd.oasis.opendocument.presentation", "odp"),
        (b"application/epub+zip", "epub"),
    ],
)
def test_open_document_and_epub_by_their_mimetype_whatever_the_name(
    mimetype: bytes, expected: str
) -> None:
    assert package_format(_open_document(mimetype), Limits()) == expected
    assert detect_file(_open_document(mimetype), "cours.pdf").format == expected


def test_open_document_macros_are_415_but_empty_library_indexes_are_not() -> None:
    text = b"application/vnd.oasis.opendocument.text"
    for macro in ("Basic/Standard/Module1.xml", "Scripts/python/run.py"):
        with pytest.raises(UnreadPackage, match="macros") as error:
            package_format(_open_document(text, macro), Limits())
        assert error.value.advice == "save it without macros"
    library = _open_document(text, "Basic/script-lc.xml", "Basic/Standard/script-lb.xml")
    assert package_format(library, Limits()) == "odt"


@pytest.mark.parametrize(
    ("data", "named", "advice"),
    [
        (xlsx(), "Excel spreadsheet", None),
        (docx("macro")[0], "macro-enabled", "save it without macros"),
        (pptx("macro")[0], "macro-enabled", "save it without macros"),
        (zip_cap("plain_zip"), "a ZIP archive", None),
        (
            _open_document(b"application/vnd.oasis.opendocument.text-template"),
            "text template (.ott)",
            "save it as .odt",
        ),
        (
            _open_document(b"application/vnd.oasis.opendocument.presentation-template"),
            "(.otp)",
            "save it as .odp",
        ),
        (_open_document(b"application/vnd.oasis.opendocument.spreadsheet"), "spreadsheet", None),
        (_open_document(b"application/vnd.oasis.opendocument.graphics"), "OpenDocument", None),
        (_open_document(b"application/x-unknown"), "a ZIP archive", None),
    ],
    ids=["xlsx", "docm", "pptm", "plain-zip", "ott", "otp", "ods", "odg", "unknown-mimetype"],
)
def test_other_packages_are_415_naming_them(data: bytes, named: str, advice: str | None) -> None:
    with pytest.raises(UnsupportedMediaType) as error:
        detect_file(data, "cours.docx")
    assert named in error.value.detail and error.value.detail.endswith(ACCEPTED_FORMATS)
    if advice:
        assert advice in error.value.detail


def test_macros_are_found_by_content_not_by_name() -> None:
    # A macro project in a package whose main part claims to be a plain document.
    data = rezip(DOCX, {"word/vbaProject.bin": b"\xd0\xcf\x11\xe0inert"})
    with pytest.raises(UnreadPackage) as error:
        package_format(data, Limits())
    assert "macro" in error.value.what


def test_templates_and_slide_shows_ask_to_save_as_docx_or_pptx() -> None:
    types = zipfile.ZipFile(io.BytesIO(DOCX)).read("[Content_Types].xml")
    template = types.replace(b"wordprocessingml.document.main", b"wordprocessingml.template.main")
    with pytest.raises(UnsupportedMediaType) as error:
        detect_file(rezip(DOCX, {"[Content_Types].xml": template}), "modele.dotx")
    assert (
        "Word template (.dotx)" in error.value.detail and "save it as .docx" in error.value.detail
    )


def test_broken_zip_is_unreadable_not_unsupported() -> None:
    with pytest.raises(DocumentUnreadable):
        detect_file(b"PK\x03\x04" + b"\x00" * 30, "cours.docx")
    with pytest.raises(DocumentUnreadable):
        detect_file(DOCX[: int(len(DOCX) * 0.6)], "cours.docx")  # cut short


def test_too_many_entries_is_413_before_the_central_directory_is_read() -> None:
    with pytest.raises(PayloadTooLarge, match="2012 entries"):
        check_archive(zip_cap("too_many_entries"), Limits())
    # The count of the end record is enough: the directory it points to is never parsed.
    fake_end = b"PK\x05\x06" + struct.pack("<HHHHIIH", 0, 0, 0xFFFF, 0xFFFF, 0, 0, 0)
    with pytest.raises(PayloadTooLarge, match="65535 entries"):
        package_format(b"PK\x03\x04" + fake_end, Limits())


def test_decompressed_bytes_are_counted_while_reading() -> None:
    parts, _ = docx_parts("titre_styles")
    big = rezip(write_zip(parts), {"word/media/a.bin": bytes(range(256)) * 4096})  # 1 MiB
    check_archive(big, Limits())
    with pytest.raises(PayloadTooLarge, match="more than 1 MB"):
        check_archive(big, Limits(max_archive_mb=1))


def test_declared_sizes_are_not_trusted() -> None:
    # An entry that claims 10 bytes but inflates to 2 MiB is still counted in full.
    data = bytearray(rezip(DOCX, {"word/media/z.bin": bytes(2 * 1024 * 1024)}))
    with zipfile.ZipFile(io.BytesIO(bytes(data))) as archive:
        info = archive.getinfo("word/media/z.bin")
    header = info.header_offset
    struct.pack_into("<I", data, header + 22, 10)  # local header: uncompressed size
    with pytest.raises((PayloadTooLarge, DocumentUnreadable)):
        check_archive(bytes(data), Limits(max_archive_mb=1))


def test_compression_ratio_above_100_is_413_for_a_big_entry_only() -> None:
    with pytest.raises(PayloadTooLarge, match="deflates more than 100 times"):
        check_archive(zip_cap("compression_ratio"), Limits())
    # A small entry may deflate a lot (repetitive XML): below 1 MiB, the ratio is not a sign.
    check_archive(rezip(DOCX, {"word/media/small.bin": bytes(500_000)}), Limits())


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (zip_cap("nested_archive"), "another archive"),
        (zip_cap("path_traversal"), "climbs out of the archive"),
        (write_zip({"[Content_Types].xml": b"<Types/>"}, ("/etc/passwd",)), "absolute path"),
        (docx("xxe")[0], "declares a DTD or an entity"),
        (docx("entity_expansion")[0], "declares a DTD or an entity"),
    ],
    ids=["nested", "traversal", "absolute", "xxe", "entity-expansion"],
)
def test_unsafe_archives_are_refused_before_parsing(data: bytes, reason: str) -> None:
    with pytest.raises(DocumentUnreadable, match="refused for safety") as error:
        check_archive(data, Limits())
    assert reason in error.value.detail


def test_dtd_hidden_in_utf16_or_cut_between_chunks_is_still_found() -> None:
    utf16 = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE r [<!ENTITY e "x">]><r/>'
    data = rezip(DOCX, {"word/custom.xml": utf16.encode("utf-16")})
    with pytest.raises(DocumentUnreadable, match="DTD"):
        check_archive(data, Limits())
    padded = b"<r>" + b" " * (65536 - 6) + b"<!DOCTYPE r><r/>"  # marker across two chunks
    with pytest.raises(DocumentUnreadable, match="DTD"):
        check_archive(rezip(DOCX, {"word/custom.xml": padded}), Limits())


def test_duplicate_names_are_refused() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<a/>")
        archive.writestr("Word/Document.xml", "<b/>")
    with pytest.raises(DocumentUnreadable, match="two entries"):
        check_archive(buffer.getvalue(), Limits())


def test_corrupt_entry_is_damaged() -> None:
    data = bytearray(DOCX)
    with zipfile.ZipFile(io.BytesIO(DOCX)) as archive:
        info = archive.getinfo("word/document.xml")
    start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
    data[start + 10] ^= 0xFF  # one byte of the compressed body
    with pytest.raises(DocumentUnreadable, match="cannot be read"):
        check_archive(bytes(data), Limits())


def test_embedded_office_packages_and_ole_objects_are_allowed_never_opened() -> None:
    chart = rezip(DOCX, {"word/embeddings/Microsoft_Excel_Worksheet.xlsx": xlsx()})
    check_archive(chart, Limits())
    check_archive(docx("ole_object")[0], Limits())


def test_file_above_the_size_cap_is_413() -> None:
    with pytest.raises(PayloadTooLarge, match="above the maximum"):
        check_archive(DOCX + bytes(1024 * 1024), Limits(max_file_mb=1))


def test_parser_refuses_entity_declarations_in_any_encoding_and_loads_no_dtd() -> None:
    with pytest.raises(DocumentUnreadable, match="declares an entity"):
        parse_xml(b'<!DOCTYPE r [<!ENTITY e "EXPANDED">]><r>&e;</r>')
    utf16 = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE r [<!ENTITY e "x">]><r/>'
    with pytest.raises(DocumentUnreadable, match="declares an entity"):
        parse_xml(utf16.encode("utf-16"))
    utf32 = '<?xml version="1.0" encoding="UTF-32"?><!DOCTYPE r [<!ENTITY e "x">]><r/>'
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        parse_xml(utf32.encode("utf-32"))
    # A document type without entities is read, its DTD never fetched (an XHTML file).
    external = b'<!DOCTYPE r SYSTEM "http://127.0.0.1:9/never.dtd"><r>text</r>'
    assert parse_xml(external).text == "text"
    with pytest.raises(DocumentUnreadable, match="malformed"):
        parse_xml(b"<r><unclosed></r>")


def test_markdown_table_pads_rows_and_keeps_each_row_on_one_line() -> None:
    assert markdown_table([["A", "B"], ["a | b"], ["x\ny", "z"]]) == [
        "| A | B |",
        "|---|---|",
        "| a \\| b | |",
        "| x y | z |",
    ]
    assert markdown_table([]) == []


# Hand-written UTF-7: "+ADw-" is a "<" that no count of the bytes sees, 50,000 elements
# counted as one before the parser.
UTF7 = b'<?xml version="1.0" encoding="UTF-7"?>+ADw-r+AD4-' + b"+ADw-a/+AD4-" * 50_000


@pytest.mark.parametrize(
    "part",
    [
        UTF7,
        b'<?xml version="1.0" encoding="windows-1252"?><r>\xe9</r>',
        b"<?xml version='1.0' encoding='x-unknown'?><r/>",
        "<r/>".encode("utf-32"),
        '<?xml version="1.0" encoding="UTF-7"?><r/>'.encode("utf-16-le"),
    ],
    ids=["utf-7", "windows-1252", "unknown", "utf-32", "utf-7-in-utf-16"],
)
def test_xml_parts_in_another_encoding_than_utf8_or_utf16_are_refused(part: bytes) -> None:
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        check_archive(rezip(DOCX, {"word/custom.xml": part}), Limits())
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        parse_xml(part)


UTF7_ELEMENTS = b"+ADw-r+AD4-" + b"+ADw-a/+AD4-" * 50_000 + b"+ADw-/r+AD4-"


@pytest.mark.parametrize(
    "declaration",
    [
        b'<?xml version="1.0"' + b" " * 300 + b'encoding="UTF-7"?>',
        b'<?xml version="1.0" encoding' + b" " * 20 + b'= "UTF-7"?>',
        b'<?xml version="1.0"' + b" " * 600 + b'encoding="UTF-7"?>',  # ends past the head
        b" " * 600 + b'<?xml version="1.0" encoding="UTF-7"?>',
        b" " * 500 + b'<?xml version="1.0" encoding="UTF-7"?>',  # "<?xm" cut by the head
        b'\n<?xml version="1.0" encoding="UTF-7"?>',
        b'\xef\xbb\xbf <?xml version="1.0" encoding="UTF-7"?>',
        b'<!-- a --><?xml version="1.0" encoding="UTF-7"?>',
        b"<?xml version='1.0' encoding='UTF-7'?>",
        b'<?xml\tversion="1.0"\nencoding="UTF-7"?>',
        b'<?xml version="1.0?>" encoding="UTF-7"?>',
        b'<?xml version="1.0" encoding="UTF-8" encoding="UTF-7"?>',
        b'<?xml version="1.0" ENCODING="UTF-7"?>',
        b'<?xml version="1.0" encoding=UTF-7?>',
        b'<?xml version="1.0" encoding=""?>',
        b'<?xml version="1.0" encoding="utf\x008"?>',
    ],
    ids=[
        "300-blanks-before-encoding",
        "20-blanks-before-equals",
        "declaration-ending-past-the-head",
        "600-blanks-before",
        "blanks-up-to-the-head-end",
        "newline-before",
        "bom-then-blank",
        "comment-before",
        "single-quotes",
        "tab-and-newline",
        "end-inside-a-value",
        "two-encodings",
        "upper-case",
        "unquoted",
        "empty",
        "nul-in-the-label",
    ],
)
def test_xml_declarations_padded_or_moved_to_hide_their_encoding_are_refused(
    declaration: bytes,
) -> None:
    # The first three passed the round-3 check, and libxml2 built 50,001 elements in UTF-7.
    part = declaration + UTF7_ELEMENTS
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        check_archive(rezip(DOCX, {"word/custom.xml": part}), Limits())
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        parse_xml(part)


NUL_LABEL = b'<?xml version="1.0" encoding="utf\x008"?><a/>'
BODY = "<text:p>La cellule est l'unité de base du vivant et elle se divise par mitose.</text:p>"


@pytest.mark.parametrize(
    ("filename", "data"),
    [
        ("a.docx", rezip(DOCX, {"word/custom.xml": NUL_LABEL})),
        ("a.pptx", rezip(PPTX, {"ppt/custom.xml": NUL_LABEL})),
        ("a.odt", odt(BODY * 20, extra={"custom.xml": NUL_LABEL})),
        ("a.epub", epub({"ch1.xhtml": "<p>Texte.</p>"}, extra={"META-INF/custom.xml": NUL_LABEL})),
    ],
    ids=["docx", "pptx", "odt", "epub"],
)
def test_an_xml_part_whose_encoding_label_holds_a_nul_is_422_never_500(
    filename: str, data: bytes
) -> None:
    # codecs.lookup raises ValueError on a NUL; round 3 caught LookupError only, and the archive
    # check runs before the readers turn other errors into a 422.
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        ingest(FileSource(data=data, filename=filename), Limits())


@pytest.mark.parametrize(
    "part",
    [
        b"<r/>",
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><r/>',
        b"\xef\xbb\xbf<?xml version='1.0' encoding='utf-8'?><r/>",
        b'<?xml version="1.0" encoding="US-ASCII"?><r/>',
        '<?xml version="1.0" encoding="UTF-16"?><r/>'.encode("utf-16"),
        '<?xml version="1.0" encoding="UTF-16"?><r/>'.encode("utf-16-le"),
        b'<?xml version="1.0"?><r/>',
        b"<?xml version='1.0'\tencoding = 'UTF-8'\nstandalone='no' ?><r/>",
        b'<?xml version="1.0" encoding="UTF-8"?><?xml-stylesheet href="a.xsl"?><r/>',
        b"\n<r/>",
    ],
    ids=[
        "none",
        "utf-8",
        "bom",
        "ascii",
        "utf-16",
        "utf-16-without-bom",
        "no-encoding",
        "blanks-inside",
        "stylesheet",
        "newline-before-the-root",
    ],
)
def test_xml_parts_in_utf8_or_utf16_are_read(part: bytes) -> None:
    check_archive(rezip(DOCX, {"word/custom.xml": part}), Limits())
    assert parse_xml(part).tag == "r"
