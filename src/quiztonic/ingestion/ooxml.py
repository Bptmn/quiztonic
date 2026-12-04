"""Word and PowerPoint packages: format, archive safety and XML (N-14, DESIGN sections 4.6, 4.7).

A DOCX or PPTX file is a ZIP archive of XML parts (Open Packaging Conventions). Nothing in it is
parsed before ``check_archive`` has bounded it: entry count (from the end record, before the
central directory is even read), names, bytes decompressed counted while reading, compression
ratio, nested archives and DTDs. Macros make the file a 415; OLE objects and external
relationships are never opened nor followed, and python-docx and python-pptx parse XML with
lxml without resolving entities nor using the network.
"""

import io
import re
import struct
import zipfile
import zlib
from collections.abc import Iterator, Sequence
from pathlib import PurePosixPath
from typing import Literal

from lxml import etree

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, PayloadTooLarge

OfficeFormat = Literal["docx", "pptx"]

_CONTENT_TYPES = "[Content_Types].xml"
_CT_NS = "{http://schemas.openxmlformats.org/package/2006/content-types}"
_MAIN_TYPES: dict[str, OfficeFormat] = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml": "docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml": "pptx",
}
_MACROS = ("a macro-enabled Office file (.docm, .pptm or .xlsm)", "save it without macros")
# Main parts of the OOXML files recognized but not read, by content type fragment:
# (fragment, what the file is, what to do).
_REFUSED_TYPES: tuple[tuple[str, str, str | None], ...] = (
    ("macroEnabled", *_MACROS),
    ("spreadsheetml", "an Excel spreadsheet", None),
    ("wordprocessingml.template", "a Word template (.dotx)", "save it as .docx"),
    ("presentationml.template", "a PowerPoint template (.potx)", "save it as .pptx"),
    ("presentationml.slideshow", "a PowerPoint slide show (.ppsx)", "save it as .pptx"),
)
_OPEN_DOCUMENT = (
    (b"application/vnd.oasis.opendocument.text", "an OpenDocument text (.odt)", ".docx"),
    (
        b"application/vnd.oasis.opendocument.presentation",
        "an OpenDocument presentation (.odp)",
        ".pptx",
    ),
    (b"application/vnd.oasis.opendocument", "an OpenDocument file", None),
    (b"application/epub+zip", "an EPUB book", None),
)
_SAVE_AGAIN = "save it again as PDF, .docx or .pptx"

_READ_CHUNK = 1 << 16
# The compression ratio is a sign of a bomb only on entries big enough to matter: a small,
# repetitive XML part may deflate more than 100 times.
_RATIO_MIN_BYTES = 1 << 20
_CONTENT_TYPES_MAX_BYTES = 1 << 20
# What reading a damaged entry raises: a CRC mismatch, a truncated or invalid deflate stream,
# an encrypted entry (RuntimeError) or an unknown compression method.
_READ_ERRORS = (
    zipfile.BadZipFile,
    zlib.error,
    EOFError,
    OSError,
    ValueError,
    RuntimeError,
    NotImplementedError,
)
# Archives nested in the package are refused, except the Office packages that charts and
# embedded objects carry under embeddings/: python-docx and python-pptx never open them.
_ARCHIVE_SIGNATURES = (
    b"PK\x03\x04",
    b"PK\x05\x06",
    b"\x1f\x8b",
    b"7z\xbc\xaf\x27\x1c",
    b"Rar!\x1a\x07",
    b"\xfd7zXZ\x00",
    b"BZh",
)
_EMBEDDED_PACKAGE = re.compile(r"^(word|ppt)/embeddings/[^/]+\.(xlsx|docx|pptx)$", re.IGNORECASE)
_XML_SUFFIXES = (".xml", ".rels", ".vml")
_DTD_MARKERS = tuple(
    marker.encode(codec)
    for marker in ("<!DOCTYPE", "<!ENTITY")
    for codec in ("ascii", "utf-16-le", "utf-16-be")
)
_DTD_WINDOW = 32  # bytes kept between chunks, so that a marker cut in two is still seen
_END_RECORD = b"PK\x05\x06"
_END_RECORD_SIZE = 22


class UnreadPackage(Exception):
    """A ZIP file that is not a Word nor a PowerPoint file: ``what`` names it for the 415, and
    ``advice`` says what to send instead when there is a better answer than the list."""

    def __init__(self, what: str, advice: str | None = None) -> None:
        super().__init__(what)
        self.what = what
        self.advice = advice


def _safe_parser() -> etree.XMLParser:
    """An XML parser that resolves no entity, loads no DTD and never uses the network."""
    return etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)


def parse_xml(blob: bytes) -> etree._Element:
    """Parse an XML part with entities, DTDs and network off; a malformed part is damaged."""
    try:
        return etree.fromstring(blob, parser=_safe_parser())
    except etree.XMLSyntaxError as error:
        raise DocumentUnreadable(
            f"An XML part of the file is malformed: the file may be damaged; {_SAVE_AGAIN}."
        ) from error


def _damaged(detail: str) -> DocumentUnreadable:
    return DocumentUnreadable(f"{detail} The file may be damaged; {_SAVE_AGAIN}.")


def _refused(detail: str) -> DocumentUnreadable:
    return DocumentUnreadable(f"{detail}, refused for safety; {_SAVE_AGAIN}.")


def _declared_entries(data: bytes) -> int | None:
    """The entry count of the end record, read before ``zipfile`` loads the central directory
    (None without an end record: ``zipfile`` then decides whether the file opens)."""
    start = data.rfind(_END_RECORD, max(0, len(data) - _END_RECORD_SIZE - 0xFFFF))
    if start < 0 or start + _END_RECORD_SIZE > len(data):
        return None
    total: int = struct.unpack_from("<H", data, start + 10)[0]
    return total


def _too_many_entries(entries: int, limits: Limits) -> PayloadTooLarge:
    return PayloadTooLarge(
        f"The archive holds {entries} entries, above the maximum of {limits.max_archive_entries}."
    )


def _open(data: bytes, limits: Limits) -> zipfile.ZipFile:
    # A ZIP64 archive writes 0xFFFF here: above the cap too, as it should be for an Office file.
    declared = _declared_entries(data)
    if declared is not None and declared > limits.max_archive_entries:
        raise _too_many_entries(declared, limits)
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, EOFError) as error:
        raise _damaged("The file starts like a ZIP archive but does not open.") from error
    entries = len(archive.infolist())
    if entries > limits.max_archive_entries:
        archive.close()
        raise _too_many_entries(entries, limits)
    return archive


def _read_bounded(archive: zipfile.ZipFile, name: str, max_bytes: int) -> bytes:
    try:
        with archive.open(name) as handle:
            blob = handle.read(max_bytes + 1)
    except _READ_ERRORS as error:
        raise _damaged(f"The archive entry {name} cannot be read.") from error
    if len(blob) > max_bytes:
        raise PayloadTooLarge(f"The archive entry {name} is above {max_bytes} bytes.")
    return blob


def _has_dtd(blob: bytes) -> bool:
    return any(marker in blob for marker in _DTD_MARKERS)


def office_format(data: bytes, limits: Limits) -> OfficeFormat:
    """Whether a ZIP file is a Word or a PowerPoint file, from its declared content types.

    Anything else raises ``UnreadPackage``, which names it: OpenDocument or EPUB (``mimetype``
    entry), plain archive (no ``[Content_Types].xml``), macros (a ``vbaProject.bin`` entry, or
    a macro-enabled main part), spreadsheet, template, slide show. Too many entries is a 413; a
    ZIP that does not open is damaged (422).
    """
    with _open(data, limits) as archive:
        names = archive.namelist()
        if names and names[0] == "mimetype":
            kind = _read_bounded(archive, "mimetype", 200).strip()
            for prefix, what, extension in _OPEN_DOCUMENT:
                if kind.startswith(prefix):
                    raise UnreadPackage(what, extension and f"save it as {extension} or PDF")
        if _CONTENT_TYPES not in names:
            raise UnreadPackage("a ZIP archive")
        if any(PurePosixPath(name).name.lower() == "vbaproject.bin" for name in names):
            raise UnreadPackage(*_MACROS)
        blob = _read_bounded(archive, _CONTENT_TYPES, _CONTENT_TYPES_MAX_BYTES)
    if _has_dtd(blob):
        raise _refused("The content types of the archive declare a DTD, which Office never writes")
    types = [
        override.get("ContentType", "") for override in parse_xml(blob).iter(f"{_CT_NS}Override")
    ]
    for content_type in types:
        if (found := _MAIN_TYPES.get(content_type)) is not None:
            return found
    for fragment, what, advice in _REFUSED_TYPES:
        if any(fragment in content_type for content_type in types):
            raise UnreadPackage(what, advice)
    raise UnreadPackage("an Office Open XML package that is neither a Word nor a PowerPoint file")


def _unsafe_name(name: str) -> str | None:
    path = name.replace("\\", "/")
    if path.startswith("/") or re.match(r"[A-Za-z]:", path):
        return "an absolute path"
    if ".." in path.split("/"):
        return "a path that climbs out of the archive (..)"
    return None


def _entries(archive: zipfile.ZipFile) -> Iterator[zipfile.ZipInfo]:
    seen: set[str] = set()
    for info in archive.infolist():
        if (unsafe := _unsafe_name(info.filename)) is not None:
            raise _refused(f"The archive holds an entry with {unsafe}")
        # Part names are case-insensitive (Open Packaging Conventions): two would be ambiguous.
        key = info.filename.lower()
        if key in seen:
            raise _refused(f"The archive holds two entries named {info.filename!r}")
        seen.add(key)
        yield info


def check_archive(data: bytes, limits: Limits) -> None:
    """Bound a DOCX or PPTX archive before any parser opens it (N-14, DESIGN section 4.6).

    Every entry is read once and its decompressed bytes are counted as they come (the sizes
    the archive declares are not trusted): above ``max_archive_mb`` in all, or for an entry
    above 1 MiB that deflated more than ``max_archive_ratio`` times, the file is a 413. An
    entry that fails its CRC or cannot be read makes the file damaged (422). Absolute or ``..``
    names, duplicate names, an archive nested in the package (other than an embedded Office
    package) and an XML part that declares a DTD or an entity are refused (422
    ``document_unreadable``).
    """
    max_bytes = limits.max_file_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PayloadTooLarge(
            f"The file is {len(data)} bytes, above the maximum of {max_bytes} bytes "
            f"({limits.max_file_mb} MB)."
        )
    budget = limits.max_archive_mb * 1024 * 1024
    total = 0
    with _open(data, limits) as archive:
        for info in _entries(archive):
            if info.is_dir():
                continue
            xml = info.filename.lower().endswith(_XML_SUFFIXES)
            read, head, tail = 0, b"", b""
            try:
                with archive.open(info) as handle:
                    while chunk := handle.read(_READ_CHUNK):
                        read += len(chunk)
                        total += len(chunk)
                        if total > budget:
                            raise PayloadTooLarge(
                                f"The archive decompresses to more than {limits.max_archive_mb} "
                                "MB, the maximum."
                            )
                        if read > _RATIO_MIN_BYTES and read > limits.max_archive_ratio * max(
                            info.compress_size, 1
                        ):
                            raise PayloadTooLarge(
                                f"The archive entry {info.filename} deflates more than "
                                f"{limits.max_archive_ratio} times, the maximum."
                            )
                        head = head or chunk[:16]
                        if xml:
                            window = tail + chunk
                            if _has_dtd(window):
                                raise _refused(
                                    f"The XML part {info.filename} declares a DTD or an entity, "
                                    "which Office never writes"
                                )
                            tail = window[-_DTD_WINDOW:]
            except _READ_ERRORS as error:
                raise _damaged(f"The archive entry {info.filename} cannot be read.") from error
            if head.startswith(_ARCHIVE_SIGNATURES) and not _EMBEDDED_PACKAGE.match(info.filename):
                raise _refused(f"The archive holds another archive ({info.filename})")


def markdown_table(rows: Sequence[Sequence[str]]) -> list[str]:
    """Rows of cell texts as Markdown table lines, the first row as header.

    Short rows are padded with empty cells; ``|`` in a cell is escaped and whitespace,
    line breaks included, is collapsed, so that each row stays one line.
    """
    width = max((len(row) for row in rows), default=0)
    if width == 0:
        return []

    def line(cells: Sequence[str]) -> str:
        padded = [*cells, *[""] * (width - len(cells))]
        clean = [" ".join(cell.split()).replace("|", "\\|") for cell in padded]
        return "|" + "".join(f" {cell} |" if cell else " |" for cell in clean)

    return [line(rows[0]), "|" + "---|" * width, *(line(row) for row in rows[1:])]
