"""ZIP packages: format, archive safety and XML (N-14, docs/ingestion.md#caps, #upload-formats).

A DOCX or PPTX file is a ZIP archive of XML parts (Open Packaging Conventions); so are an
OpenDocument file (ODT, ODP) and an EPUB book, whose first entry ``mimetype`` names the format
(F-41). Nothing in a package is parsed before ``check_archive`` has bounded it: entry count
(from the end record, before the central directory is even read), names, bytes decompressed
counted while reading, compression ratio, nested archives, and DTDs (Office) or entity
declarations (OpenDocument and EPUB, whose XHTML and older manifests declare a document type).
Macros make the file a 415; OLE objects and external relationships are never opened nor
followed, and every XML part is parsed with lxml without resolving entities nor using the
network.
"""

import codecs
import io
import posixpath
import re
import struct
import zipfile
import zlib
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal

from lxml import etree

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, PayloadTooLarge

PackageFormat = Literal["docx", "pptx", "odt", "odp", "epub"]

_CONTENT_TYPES = "[Content_Types].xml"
_CT_NS = "{http://schemas.openxmlformats.org/package/2006/content-types}"
_MAIN_TYPES: dict[str, PackageFormat] = {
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
# The ``mimetype`` entry of the OpenDocument and EPUB packages read (F-41), matched exactly: a
# template's type extends the document's (``...opendocument.text-template``).
_MIMETYPES: dict[bytes, PackageFormat] = {
    b"application/vnd.oasis.opendocument.text": "odt",
    b"application/vnd.oasis.opendocument.presentation": "odp",
    b"application/epub+zip": "epub",
}
# The other ``mimetype`` values recognized, by prefix in this order: (prefix, what, advice).
_REFUSED_MIMETYPES: tuple[tuple[bytes, str, str | None], ...] = (
    (
        b"application/vnd.oasis.opendocument.text-template",
        "an OpenDocument text template (.ott)",
        "save it as .odt",
    ),
    (
        b"application/vnd.oasis.opendocument.presentation-template",
        "an OpenDocument presentation template (.otp)",
        "save it as .odp",
    ),
    (
        b"application/vnd.oasis.opendocument.text-master",
        "an OpenDocument master document (.odm)",
        "save it as .odt",
    ),
    (b"application/vnd.oasis.opendocument.spreadsheet", "an OpenDocument spreadsheet", None),
    (b"application/vnd.oasis.opendocument", "an OpenDocument file other than text or slides", None),
)
_ODF_MACROS = ("an OpenDocument file with macros", "save it without macros")
# Index files LibreOffice writes for its macro and dialog libraries, empty libraries included:
# not code. Any other entry under Basic/ is a macro module; any file under Scripts/ a script.
_ODF_LIBRARY_INDEXES = frozenset(
    {"script-lc.xml", "dialog-lc.xml", "script-lb.xml", "dialog-lb.xml"}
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
# The Office packages an OpenDocument file or an EPUB book may carry (a chart or an object
# converted from Office, the theme a Word export leaves in a book), never opened either.
_CARRIED_OFFICE_PACKAGE = re.compile(r"^(?:[^/]+/)*[^/]+\.(xlsx|docx|pptx|thmx)$", re.IGNORECASE)
_XML_SUFFIXES = (".xml", ".rels", ".vml")
_DTD_MARKERS = tuple(
    marker.encode(codec)
    for marker in ("<!DOCTYPE", "<!ENTITY")
    for codec in ("ascii", "utf-16-le", "utf-16-be")
)
# OpenDocument and EPUB files may declare a document type (``<!DOCTYPE html>`` in XHTML, the DTD
# of an older OpenOffice manifest): the parser never loads it. Only an entity declaration is
# refused, the one way to an entity bomb or an external entity.
_ENTITY_MARKERS = tuple("<!ENTITY".encode(codec) for codec in ("ascii", "utf-16-le", "utf-16-be"))
_DTD_WINDOW = 32  # bytes kept between chunks, so that a marker cut in two is still seen
# Office, OpenDocument and EPUB write their XML in UTF-8 or UTF-16 (ECMA-376, ODF, OCF). Any
# other declared encoding is refused: in UTF-7, hand-written "+ADw-" is a "<" that no count of
# the bytes sees (50,000 elements counted as one), and an exotic codec has nothing to do there.
# The XML declaration must end within the first bytes read (a real one is under 100 bytes), so
# that no padding pushes its encoding out of sight; a quoted value may hold "?>".
_XML_HEAD = 512
_XML_DECLARATION = re.compile(r"<\?xml(?:[^?\"']|\"[^\"]*\"|'[^']*'|\?(?!>))*\?>", re.IGNORECASE)
_XML_ENCODING_NAME = re.compile("encoding", re.IGNORECASE)
_XML_ENCODING_VALUE = re.compile(r"\s*=\s*([\"'])(.*?)\1")
_XML_LATE_DECLARATION = re.compile(r"<\?xml\s", re.IGNORECASE)
_XML_CODECS = frozenset({"utf-8", "utf-16", "utf-16-le", "utf-16-be", "ascii"})
_UTF_32_OR_EBCDIC = (
    b"\x00\x00\xfe\xff",
    b"\xff\xfe\x00\x00",
    b"\x00\x00\x00<",
    b"<\x00\x00\x00",
    b"Lo\xa7\x94",
)
_END_RECORD = b"PK\x05\x06"
_END_RECORD_SIZE = 22


class UnreadPackage(Exception):
    """A ZIP file that is none of the packages read: ``what`` names it for the 415, and
    ``advice`` says what to send instead when there is a better answer than the list."""

    def __init__(self, what: str, advice: str | None = None) -> None:
        super().__init__(what)
        self.what = what
        self.advice = advice


def _safe_parser() -> etree.XMLParser:
    """An XML parser that resolves no entity, loads no DTD and never uses the network."""
    return etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True)


def utf_xml(head: bytes) -> bool:
    """Whether an XML part whose first bytes are ``head`` is in UTF-8 or UTF-16, as libxml2
    will read it: its byte order mark or its first characters, then the encoding its XML
    declaration names, if any (none: UTF-8).

    The declaration must come first (after the byte order mark only) and end within ``head``,
    and each ``encoding`` in it must name UTF-8, UTF-16 or ASCII; a ``<?xml`` anywhere else
    in ``head``, or after blanks that may run past it, is refused too.
    """
    if head.startswith(_UTF_32_OR_EBCDIC):
        return False
    if head.startswith(codecs.BOM_UTF8):
        text = head[3:].decode("utf-8", "replace")
    elif head.startswith((codecs.BOM_UTF16_LE, b"<\x00?\x00")):
        text = head.decode("utf-16-le", "replace").lstrip("\ufeff")
    elif head.startswith((codecs.BOM_UTF16_BE, b"\x00<\x00?")):
        text = head.decode("utf-16-be", "replace").lstrip("\ufeff")
    else:
        text = head.decode("latin-1")
    if _XML_LATE_DECLARATION.search(text, 1):
        return False
    after_blanks = text.lstrip()
    if after_blanks != text and "<?xml".startswith(after_blanks[:5].lower()):
        return False  # blanks, then a declaration or the end of the head
    if not text[:5].lower().startswith("<?xml"):
        return True
    declaration = _XML_DECLARATION.match(text)
    if declaration is None:
        return False
    return all(
        (value := _XML_ENCODING_VALUE.match(declaration.group(), name.end())) is not None
        and _xml_codec(value.group(2))
        for name in _XML_ENCODING_NAME.finditer(declaration.group())
    )


def _xml_codec(label: str) -> bool:
    try:
        return codecs.lookup(label).name in _XML_CODECS
    except LookupError, ValueError:
        return False


def _other_encoding(name: str, advice: str) -> DocumentUnreadable:
    return _refused(f"{name} declares another encoding than UTF-8 or UTF-16", advice)


def parse_xml(blob: bytes, advice: str = _SAVE_AGAIN) -> etree._Element:
    """Parse an XML part with entities, DTDs and network off; a malformed part is damaged, and
    a part that declares an entity is refused, whatever its encoding (the archive check only
    sees ASCII and UTF-16), as is a part in another encoding than UTF-8 or UTF-16 (``utf_xml``).
    """
    if not utf_xml(blob[:_XML_HEAD]):
        raise _other_encoding("An XML part of the file", advice)
    try:
        root = etree.fromstring(blob, parser=_safe_parser())
    except etree.XMLSyntaxError as error:
        raise DocumentUnreadable(
            f"An XML part of the file is malformed: the file may be damaged; {advice}."
        ) from error
    dtd = root.getroottree().docinfo.internalDTD
    if dtd is not None and any(True for _ in dtd.iterentities()):
        raise _refused("An XML part of the file declares an entity", advice)
    return root


def _damaged(detail: str, advice: str = _SAVE_AGAIN) -> DocumentUnreadable:
    return DocumentUnreadable(f"{detail} The file may be damaged; {advice}.")


def _refused(detail: str, advice: str = _SAVE_AGAIN) -> DocumentUnreadable:
    return DocumentUnreadable(f"{detail}, refused for safety; {advice}.")


# default choice (F-41): the markup an OpenDocument file or an EPUB book may hold (each
# content part, or its whole reading order), and the nodes it may parse into, counted before
# any parser. libxml2 keeps about 130 bytes per element or text and 250 per attribute: 16 MiB
# of empty elements or attributes, which a 200 KB archive can hold, would take 0.5 to 0.7 GB.
# The count is an upper bound read from the markup: its "<" (each element, end tag or text
# needs one) and its attributes. The corpus' largest real file, a 2 MB presentation, counts
# about 77,000; at the cap, a file of empty elements or attributes takes about 100 MB.
# The same node cap holds for all the XML parts of a Word or PowerPoint file together, which
# python-docx and python-pptx parse at once, with no cap of their own: 100 MB of decompressed
# XML could hold 50 million nodes. The corpus' largest real ones count 64,000 (a Word file) and
# 250,000 (a deck of 355 slides, refused for its slides).
MARKUP_MAX_BYTES = 16 * 1024 * 1024
MARKUP_MAX_NODES = 400_000


def check_nodes(counted: int, maximum: int = MARKUP_MAX_NODES) -> int:
    """``counted``, or a 413 above ``maximum``."""
    if counted > maximum:
        raise PayloadTooLarge(
            f"The file holds more than {maximum} XML or HTML tags and attributes, the maximum. "
            "Send a shorter file, or its text as plain text or Markdown."
        )
    return counted


def count_xml_nodes(blob: bytes, counted: int = 0, maximum: int = MARKUP_MAX_NODES) -> int:
    """``counted`` plus the nodes of an XML part, before it is parsed: its "<" and its "=" (in
    XML, every attribute has one); above ``maximum``, 413."""
    return check_nodes(counted + blob.count(b"<") + blob.count(b"="), maximum)


@dataclass(frozen=True)
class ArchiveRules:
    """What ``check_archive`` refuses in a package beyond the bounds common to all of them.

    ``markers`` are refused in the entries ``scanned`` selects (``what`` names them in the
    message); ``embedded`` matches the nested archives allowed; ``advice`` ends the messages.
    ``xml_parts`` are the entries an XML parser reads, in UTF-8 or UTF-16 only; with
    ``typed_parts``, so are those ``[Content_Types].xml`` declares as XML, whatever their name,
    which are scanned too (python-docx and python-pptx parse a part by its declared type). With
    ``max_nodes``, the nodes of all these parts are counted in their bytes (``count_xml_nodes``)
    and bounded together.
    """

    markers: tuple[bytes, ...]
    scanned: Callable[[str], bool]
    what: str
    embedded: re.Pattern[str] | None
    advice: str
    xml_parts: Callable[[str], bool]
    typed_parts: bool = False
    max_nodes: int | None = None


def _xml_name(name: str) -> bool:
    return name.lower().endswith(_XML_SUFFIXES)


def _xml_type(content_type: str) -> bool:
    """Whether a declared content type is XML: it ends in ``xml``, its parameters left out
    (``application/xml``, ``...document.main+xml``, ``text/xml; charset=utf-8``)."""
    return content_type.split(";")[0].strip().lower().endswith("xml")


def office_xml_part(name: str, content_type: str) -> bool:
    """Whether ``check_archive`` bounds and checks the part ``name`` (its archive entry) of a
    Word or PowerPoint file, declared as ``content_type``, as XML: by its name or by its type.
    A reader parses no other part as XML: it would read nodes that nothing counted."""
    return _xml_name(name) or _xml_type(content_type)


OFFICE_RULES = ArchiveRules(
    markers=_DTD_MARKERS,
    scanned=_xml_name,
    what="declares a DTD or an entity, which Office never writes",
    embedded=_EMBEDDED_PACKAGE,
    advice=_SAVE_AGAIN,
    xml_parts=_xml_name,
    typed_parts=True,
    max_nodes=MARKUP_MAX_NODES,
)
# Every entry is scanned: a content document may have any name its manifest gives it.
OPEN_DOCUMENT_RULES = ArchiveRules(
    markers=_ENTITY_MARKERS,
    scanned=lambda name: True,
    what="declares an XML entity, which an OpenDocument file never needs",
    embedded=_CARRIED_OFFICE_PACKAGE,
    advice="save it again as PDF, .odt or .odp",
    xml_parts=lambda name: name.lower().endswith(".xml"),
)
EPUB_RULES = ArchiveRules(
    markers=_ENTITY_MARKERS,
    scanned=lambda name: True,
    what="declares an XML entity, which an EPUB book never needs",
    embedded=_CARRIED_OFFICE_PACKAGE,
    advice="send the book as PDF, or its text as plain text or Markdown",
    # Not the chapters: an EPUB 2 chapter may be in Windows-1252, read by ``decode_html``.
    xml_parts=lambda name: (
        (name.startswith("META-INF/") and name.lower().endswith(".xml"))
        or name.lower().endswith((".opf", ".ncx"))
    ),
)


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


def open_archive(data: bytes, limits: Limits, advice: str = _SAVE_AGAIN) -> zipfile.ZipFile:
    """The package as a ``ZipFile``, its entry count bounded before its directory is read."""
    # A ZIP64 archive writes 0xFFFF here: above the cap too, as it should be for an Office file.
    declared = _declared_entries(data)
    if declared is not None and declared > limits.max_archive_entries:
        raise _too_many_entries(declared, limits)
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, EOFError) as error:
        raise _damaged("The file starts like a ZIP archive but does not open.", advice) from error
    entries = len(archive.infolist())
    if entries > limits.max_archive_entries:
        archive.close()
        raise _too_many_entries(entries, limits)
    return archive


def read_entry(
    archive: zipfile.ZipFile, name: str, max_bytes: int, advice: str = _SAVE_AGAIN
) -> bytes:
    """An entry's bytes, at most ``max_bytes`` of them (above: 413); unreadable: damaged."""
    try:
        with archive.open(name) as handle:
            blob = handle.read(max_bytes + 1)
    except _READ_ERRORS as error:
        raise _damaged(f"The archive entry {name} cannot be read.", advice) from error
    if len(blob) > max_bytes:
        raise PayloadTooLarge(f"The archive entry {name} is above {max_bytes} bytes.")
    return blob


def _has_dtd(blob: bytes) -> bool:
    return any(marker in blob for marker in _DTD_MARKERS)


def _mimetype_format(kind: bytes) -> PackageFormat:
    """The OpenDocument or EPUB format a ``mimetype`` entry names, or ``UnreadPackage``."""
    if (found := _MIMETYPES.get(kind)) is not None:
        return found
    for prefix, what, advice in _REFUSED_MIMETYPES:
        if kind.startswith(prefix):
            raise UnreadPackage(what, advice)
    raise UnreadPackage("a ZIP archive")


def _has_odf_macros(names: Sequence[str]) -> bool:
    for name in names:
        path = PurePosixPath(name)
        top = path.parts[0] if path.parts else ""
        if name.endswith("/"):
            continue
        if top == "Scripts" or (top == "Basic" and path.name not in _ODF_LIBRARY_INDEXES):
            return True
    return False


def package_format(data: bytes, limits: Limits) -> PackageFormat:
    """Which package a ZIP file is: Word or PowerPoint by its declared content types,
    OpenDocument text or presentation, or EPUB, by its ``mimetype`` entry (F-39, F-41).

    Anything else raises ``UnreadPackage``, which names it: other OpenDocument files and
    templates, plain archive (no ``[Content_Types].xml`` and no ``mimetype``), macros (a
    ``vbaProject.bin`` entry or a macro-enabled main part; a macro module under ``Basic/`` or a
    script under ``Scripts/`` in an OpenDocument file), spreadsheet, template, slide show. Too
    many entries is a 413; a ZIP that does not open is damaged (422).
    """
    with open_archive(data, limits) as archive:
        names = archive.namelist()
        if "mimetype" in names:
            kind = read_entry(archive, "mimetype", 200).strip()
            declared = _mimetype_format(kind)
            if declared != "epub" and _has_odf_macros(names):
                raise UnreadPackage(*_ODF_MACROS)
            return declared
        if _CONTENT_TYPES not in names:
            raise UnreadPackage("a ZIP archive")
        if any(PurePosixPath(name).name.lower() == "vbaproject.bin" for name in names):
            raise UnreadPackage(*_MACROS)
        blob = read_entry(archive, _CONTENT_TYPES, _CONTENT_TYPES_MAX_BYTES)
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


def _entries(archive: zipfile.ZipFile, advice: str) -> Iterator[zipfile.ZipInfo]:
    seen: set[str] = set()
    for info in archive.infolist():
        if (unsafe := _unsafe_name(info.filename)) is not None:
            raise _refused(f"The archive holds an entry with {unsafe}", advice)
        # Part names are case-insensitive (Open Packaging Conventions; EPUB asks for names
        # unique after case folding): two would be ambiguous.
        key = info.filename.lower()
        if key in seen:
            raise _refused(f"The archive holds two entries named {info.filename!r}", advice)
        seen.add(key)
        yield info


def _extension(name: str) -> str:
    """The extension of a part name, as the Open Packaging libraries read it: none for
    ``_rels/.rels``, ``xml`` for ``word/document.xml``."""
    return posixpath.splitext("/" + name)[1].removeprefix(".").lower()


def _typed_xml_parts(archive: zipfile.ZipFile, names: Iterable[str], advice: str) -> list[str]:
    """The entries among ``names`` that ``[Content_Types].xml`` declares as XML, as python-docx
    and python-pptx read it: the type declared for the part's name, case ignored, else for its
    extension. An XML type ends in ``xml`` (``application/xml``, ``...main+xml``)."""
    if _CONTENT_TYPES not in archive.namelist():
        return []  # python-docx and python-pptx open no package without it
    root = parse_xml(read_entry(archive, _CONTENT_TYPES, _CONTENT_TYPES_MAX_BYTES, advice), advice)
    overrides = {
        override.get("PartName", "").lower(): override.get("ContentType", "")
        for override in root.iter(f"{_CT_NS}Override")
    }
    defaults = {
        default.get("Extension", "").lower(): default.get("ContentType", "")
        for default in root.iter(f"{_CT_NS}Default")
    }
    typed = []
    for name in names:
        kind = overrides.get("/" + name.lower())
        if kind is None:
            kind = defaults.get(_extension(name))
        if kind is not None and _xml_type(kind):
            typed.append(name)
    return typed


def check_archive(data: bytes, limits: Limits, rules: ArchiveRules = OFFICE_RULES) -> None:
    """Bound a package before any parser opens it (N-14, docs/ingestion.md#caps).

    Every entry is read once and its decompressed bytes are counted as they come (the sizes
    the archive declares are not trusted): above ``max_archive_mb`` in all, or for an entry
    above 1 MiB that deflated more than ``max_archive_ratio`` times, the file is a 413. An
    entry that fails its CRC or cannot be read makes the file damaged (422). Absolute or ``..``
    names, duplicate names, an archive nested in the package (other than an embedded Office
    package in a Word or PowerPoint file) and a scanned entry that holds one of the ``rules``'
    markers (a DTD or an entity in Office XML, an entity declaration anywhere in an
    OpenDocument file or an EPUB book) are refused (422 ``document_unreadable``).

    In a Word or PowerPoint file, an entry its content types declare as XML is an XML part
    whatever its name, and the nodes of all the XML parts together are bounded by
    ``rules.max_nodes`` (413), counted in their bytes as they are read (``ArchiveRules``).
    """
    max_bytes = limits.max_file_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PayloadTooLarge(
            f"The file is {len(data)} bytes, above the maximum of {max_bytes} bytes "
            f"({limits.max_file_mb} MB)."
        )
    budget = limits.max_archive_mb * 1024 * 1024
    total = 0
    advice = rules.advice
    max_nodes = rules.max_nodes
    nodes = 0  # of the XML parts read so far
    # The other entries of a package whose content types say which are XML, until they do:
    # first bytes, nodes counted, whether a marker was seen.
    pending: dict[str, tuple[bytes, int, bool]] = {}
    with open_archive(data, limits, advice) as archive:
        for info in _entries(archive, advice):
            if info.is_dir():
                continue
            scanned = rules.scanned(info.filename)
            xml_part = rules.xml_parts(info.filename)
            looked = scanned or rules.typed_parts
            read, head, tail, counted, marked = 0, b"", b"", 0, False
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
                        head = head or chunk[:_XML_HEAD]
                        if max_nodes is not None:
                            counted += chunk.count(b"<") + chunk.count(b"=")
                            if xml_part:
                                check_nodes(nodes + counted, max_nodes)
                        if looked and not marked:
                            window = tail + chunk
                            if any(marker in window for marker in rules.markers):
                                if scanned:
                                    raise _refused(
                                        f"The archive entry {info.filename} {rules.what}", advice
                                    )
                                marked = True  # refused if its content type is XML
                            tail = window[-_DTD_WINDOW:]
            except _READ_ERRORS as error:
                raise _damaged(f"The archive entry {info.filename} cannot be read.", advice) from (
                    error
                )
            if xml_part:
                if head and not utf_xml(head):
                    raise _other_encoding(f"The archive entry {info.filename}", advice)
                nodes += counted
            elif rules.typed_parts:
                pending[info.filename] = (head, counted, marked)
            embedded = rules.embedded is not None and rules.embedded.match(info.filename)
            if head.startswith(_ARCHIVE_SIGNATURES) and not embedded:
                raise _refused(f"The archive holds another archive ({info.filename})", advice)
        typed = _typed_xml_parts(archive, pending, advice) if rules.typed_parts else []
    for name in typed:
        head, counted, marked = pending[name]
        if marked:
            raise _refused(f"The archive entry {name} {rules.what}", advice)
        if head and not utf_xml(head):
            raise _other_encoding(f"The archive entry {name}", advice)
        nodes += counted
    if max_nodes is not None:
        check_nodes(nodes, max_nodes)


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
