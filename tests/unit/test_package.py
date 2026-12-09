"""ZIP packages: Word and PowerPoint by content types, OpenDocument and EPUB by mimetype,
archive checks before any parser (N-14, docs/ingestion.md#caps and #upload-formats)."""

import io
import random
import struct
import zipfile

import pytest

from evals.corpus.ooxml import docx, docx_parts, pptx, write_zip, xlsx, zip_cap
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, PayloadTooLarge, UnsupportedMediaType
from quiztonic.ingestion.detect import ACCEPTED_FORMATS, detect_file
from quiztonic.ingestion.package import (
    UnreadPackage,
    check_archive,
    markdown_table,
    office_xml_part,
    package_format,
    parse_xml,
)
from quiztonic.ingestion.sources import FileSource, ingest
from tests.support.office import docx_bytes, rezip
from tests.support.open_formats import epub, odt
from tests.support.timing import assert_fast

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


# python-docx and python-pptx parse every XML part of the package at once, with no cap of their
# own: a 6 MB Word file of 1,000,000 paragraphs took 360 MB, and the 100 MB an archive may
# decompress to would hold 50 million nodes. The node count reads the bytes: each "<" and "=".
_NODES = b"<" * 410_000  # under 1 MiB: no ratio check, only the node count refuses it
_CONTENT_TYPES = "[Content_Types].xml"


def _with_types(data: bytes, *declarations: str, changes: dict[str, bytes] | None = None) -> bytes:
    """``data`` with ``declarations`` (``<Override>``, ``<Default>``) added to its content types
    and ``changes`` made to its entries."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        types = archive.read(_CONTENT_TYPES).decode()
    types = types.replace("</Types>", "".join(declarations) + "</Types>")
    return rezip(data, {_CONTENT_TYPES: types.encode(), **(changes or {})})


def test_word_and_powerpoint_xml_past_the_node_cap_are_413_before_any_parser() -> None:
    rng = random.Random(5)  # noqa: S311 - deterministic test RNG
    # Paragraphs of random revision ids: 4 times smaller deflated, under the ratio check.
    body = "".join(f'<w:p w:rsidR="{rng.getrandbits(32):08X}"/>' for _ in range(210_000))
    word = docx_bytes(body)
    with pytest.raises(PayloadTooLarge, match="more than 400000 XML or HTML tags"):
        assert_fast(lambda: check_archive(word, Limits()), before="360 MB for 1,000,000")
    with pytest.raises(PayloadTooLarge, match="more than 400000"):
        ingest(FileSource(data=word, filename="cours.docx"), Limits())
    slides = rezip(
        PPTX, {f"ppt/slides/slide{n}.xml": b"<p:sld/>" + _NODES[:100_000] for n in (1, 2, 3, 4, 5)}
    )
    with pytest.raises(PayloadTooLarge, match="more than 400000"):
        ingest(FileSource(data=slides, filename="cours.pptx"), Limits())


def test_the_node_cap_holds_for_all_the_xml_parts_together() -> None:
    parts = {f"word/part{n}.xml": _NODES[:100_000] for n in range(3)}
    check_archive(rezip(DOCX, parts), Limits())  # 300,000 and the parts of the file itself
    parts["word/part3.xml"] = _NODES[:100_000]
    with pytest.raises(PayloadTooLarge, match="more than 400000"):
        check_archive(rezip(DOCX, parts), Limits())


_MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"


def _renamed_main_part(new_name: str) -> bytes:
    """The Word file of the corpus with its main part moved to ``new_name``, as python-docx
    still reads it: the relationship and the content type follow the part."""
    with zipfile.ZipFile(io.BytesIO(DOCX)) as archive:
        document = archive.read("word/document.xml")
        rels = archive.read("_rels/.rels").decode()
        types = archive.read(_CONTENT_TYPES).decode()
    rels = rels.replace('Target="word/document.xml"', f'Target="{new_name}"')
    types = types.replace('PartName="/word/document.xml"', f'PartName="/{new_name.upper()}"')
    return rezip(
        DOCX,
        {
            "word/document.xml": None,
            new_name: document + b"<!--" + _NODES + b"-->",
            "_rels/.rels": rels.encode(),
            _CONTENT_TYPES: types.encode(),
        },
    )


@pytest.mark.parametrize(
    "data",
    [
        _renamed_main_part("word/document.bin"),
        _with_types(
            DOCX,
            '<Default Extension="BIN" ContentType="application/xml"/>',
            changes={"word/extra.bin": _NODES},
        ),
        _with_types(
            DOCX,
            '<Override PartName="/word/extra.dat" ContentType="text/xml; charset=utf-8"/>',
            changes={"word/extra.dat": _NODES},
        ),
    ],
    ids=["main-part-renamed", "default-by-extension", "override-with-parameter"],
)
def test_a_part_declared_as_xml_counts_whatever_its_name(data: bytes) -> None:
    # python-docx and python-pptx parse a part by the type its content types declare.
    with pytest.raises(PayloadTooLarge, match="more than 400000"):
        check_archive(data, Limits())


@pytest.mark.parametrize(
    ("name", "declarations", "content_type", "xml"),
    [
        (
            "word/f.bin",
            ['<Default Extension="bin" ContentType="application/octet-stream"/>'],
            "application/octet-stream",
            False,
        ),
        (
            "word/f.bin",
            ['<Default Extension="BIN" ContentType="application/xml"/>'],
            "application/xml",
            True,
        ),
        (
            "word/f.bin",
            ['<Override PartName="/WORD/F.BIN" ContentType="text/xml; charset=utf-8"/>'],
            "text/xml; charset=utf-8",
            True,
        ),
        (
            "word/f.bin",
            [
                '<Override PartName="/word/f.bin" ContentType="image/png"/>',
                '<Default Extension="bin" ContentType="application/xml"/>',
            ],
            "image/png",
            False,
        ),
        (
            "word/f.XML",
            ['<Override PartName="/word/f.XML" ContentType="image/png"/>'],
            "image/png",
            True,
        ),
    ],
)
def test_the_parts_a_reader_may_parse_are_the_parts_check_archive_counts(
    name: str, declarations: list[str], content_type: str, xml: bool
) -> None:
    # word.py parses a part python-docx leaves as bytes only if office_xml_part says so: the
    # same rule must make check_archive count its nodes, or a reader parses what nothing bounded.
    assert office_xml_part(name, content_type) is xml
    flooded = _with_types(DOCX, *declarations, changes={name: _NODES})
    if xml:
        with pytest.raises(PayloadTooLarge, match="more than 400000"):
            check_archive(flooded, Limits())
    else:
        check_archive(flooded, Limits())


def test_the_main_part_renamed_is_still_read_as_python_docx_reads_it() -> None:
    renamed = _renamed_main_part("word/document.bin")
    with zipfile.ZipFile(io.BytesIO(renamed)) as archive:
        document = archive.read("word/document.bin")
    smaller = rezip(renamed, {"word/document.bin": document.split(b"<!--")[0]})
    check_archive(smaller, Limits())
    text = ingest(FileSource(data=smaller, filename="cours.docx"), Limits()).text
    assert text.startswith("Les listes en Python")


def test_parts_not_declared_as_xml_are_not_counted() -> None:
    # A picture holds "<" bytes by chance; python-docx and python-pptx never parse it.
    picture = _with_types(DOCX, changes={"word/media/image1.png": _NODES * 2})
    check_archive(picture, Limits())
    # The type declared for the part's name wins over its extension's, as in python-docx.
    overridden = _with_types(
        DOCX,
        '<Default Extension="bin" ContentType="application/xml"/>',
        '<Override PartName="/word/extra.bin" ContentType="image/png"/>',
        changes={"word/extra.bin": _NODES},
    )
    check_archive(overridden, Limits())


def test_a_part_declared_as_xml_is_checked_like_an_xml_part_whatever_its_name() -> None:
    typed = '<Override PartName="/word/extra.bin" ContentType="application/xml"/>'
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        check_archive(_with_types(DOCX, typed, changes={"word/extra.bin": UTF7}), Limits())
    dtd = b'<!DOCTYPE r [<!ENTITY a "a">]><r/>'
    with pytest.raises(DocumentUnreadable, match="declares a DTD"):
        check_archive(_with_types(DOCX, typed, changes={"word/extra.bin": dtd}), Limits())
    # Not declared as XML: never parsed, so neither checked.
    check_archive(_with_types(DOCX, changes={"word/extra.bin": dtd + UTF7}), Limits())


def test_the_corpus_word_and_powerpoint_files_stay_below_the_node_cap() -> None:
    word = docx_bytes(
        "".join(f"<w:p>{'<w:r><w:t>mot</w:t></w:r>' * 20}</w:p>" for _ in range(2_000))
    )
    check_archive(word, Limits())  # 2,000 paragraphs of 20 runs: about 130,000 nodes
    check_archive(DOCX, Limits())
    check_archive(PPTX, Limits())
