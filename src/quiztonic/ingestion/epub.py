"""EPUB books read as Markdown, their chapters as sections (F-41, DESIGN section 4.7).

An EPUB is a ZIP package: ``META-INF/container.xml`` names the package document (OPF), whose
manifest lists the files and whose spine gives the reading order. Once ``check_archive`` has
bounded the archive (``EPUB_RULES``: an entity declaration anywhere is refused, a document type
is not, since XHTML declares one), the reader:

- refuses a book under DRM (``META-INF/rights.xml``, or ``META-INF/encryption.xml`` listing
  anything but obfuscated fonts): its content documents are encrypted;
- reads the spine in order, each document once; more entries than ``max_archive_entries`` is a
  413. Left out: the navigation document (EPUB 3 ``nav``, or the ``toc`` of the EPUB 2 guide),
  which repeats the headings, ``linear="no"`` documents (auxiliary content), documents that are
  neither XHTML nor HTML, and any reference outside the package (an address, or a path that
  climbs out of it): nothing is fetched, no style sheet, font or script is loaded;
- turns each document into Markdown (``book_markdown``), so that the chapter headings make the
  sections of the document; the book's chapters are its headings of one level (sources.py).

The documents are parsed by libxml2's HTML parser (``html.parse_html``: no network, no external
entity) and cleaned as web pages are (``html.clean``: scripts, hidden elements), but not
through trafilatura: its search for the main content of a web page dropped chapter headings
placed inside a list (Google Docs exports) and is not needed in a book, where everything is
content.
"""

import posixpath
import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from urllib.parse import unquote

import lxml.html
from lxml import etree

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    DocumentTooLong,
    DocumentUnreadable,
    PayloadTooLarge,
    QuizTonicError,
)
from quiztonic.ingestion.html import clean, decode_html, parse_html
from quiztonic.ingestion.ooxml import (
    EPUB_RULES,
    check_archive,
    markdown_table,
    open_archive,
    parse_xml,
    read_entry,
)

_ADVICE = EPUB_RULES.advice
_CONTAINER = "META-INF/container.xml"
_ENCRYPTION = "META-INF/encryption.xml"
_DRM_MARKERS = ("META-INF/rights.xml", "META-INF/sinf.xml")
# Font obfuscation (IDPF, Adobe) "encrypts" fonts only, so that they are not reused: not DRM.
_FONT_OBFUSCATION = frozenset(
    {"http://www.idpf.org/2008/embedding", "http://ns.adobe.com/pdf/enc#RC"}
)
_PACKAGE_MAX_BYTES = 8 << 20
_CONTENT_TYPES = frozenset({"application/xhtml+xml", "text/html", "text/x-oeb1-document"})
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

_HEADINGS = {f"h{level}": level for level in range(1, 7)}
_LISTS = frozenset({"ul", "ol"})
# Containers of blocks: their inline content between blocks makes paragraphs.
_BLOCKS = frozenset(
    {
        "address",
        "article",
        "aside",
        "blockquote",
        "body",
        "dd",
        "details",
        "div",
        "dl",
        "dt",
        "figcaption",
        "figure",
        "footer",
        "header",
        "hgroup",
        "main",
        "p",
        "section",
        "summary",
        "caption",
        "center",
        "li",
    }
)
# Never text of the book: pictures, the navigation, ruby annotations, page-break markers.
_SKIPPED = frozenset({"img", "image", "nav", "rt", "rp", "map", "audio", "video", "head"})
_SPACES = re.compile(r"[ \t\f\v\u00a0]+")
_MAX_SPAN = 64
# choix par défaut (F-41): a document holding at least this many links to other documents of
# the book, which make up this share of its visible characters, is a table of contents.
_TOC_MIN_LINKS = 5
_TOC_LINKED_SHARE = 0.8


@dataclass(frozen=True)
class _Block:
    kind: str  # paragraph, item, table
    text: str


def _local(tag: object) -> str:
    return etree.QName(tag).localname.lower() if isinstance(tag, str) else ""


def _skipped(element: lxml.html.HtmlElement) -> bool:
    if _local(element.tag) in _SKIPPED:
        return True
    kinds = (element.get("epub:type") or element.get("type") or "").split()
    return "pagebreak" in kinds


def _one_line(text: str) -> str:
    return " ".join(text.split())


class _Writer:
    """Blocks of a document's body, in order (``book_markdown``)."""

    def __init__(self) -> None:
        self.blocks: list[_Block] = []

    def _inline(self, element: lxml.html.HtmlElement, out: list[str]) -> None:
        """The text of an element read inline: its text, its children's, their tails."""
        if element.text:
            out.append(element.text)
        for child in element:
            tag = _local(child.tag)
            if tag == "br":
                out.append("\n")
            elif tag and not _skipped(child):
                self._inline(child, out)
                if tag in _BLOCKS or tag in _HEADINGS:
                    out.append(" ")
            if child.tail:
                out.append(child.tail)

    def inline_text(self, element: lxml.html.HtmlElement) -> str:
        out: list[str] = []
        self._inline(element, out)
        lines = (_SPACES.sub(" ", line).strip() for line in "".join(out).split("\n"))
        return "\n".join(line for line in lines if line)

    def _paragraph(self, parts: list[str]) -> None:
        lines = (_SPACES.sub(" ", line).strip() for line in "".join(parts).split("\n"))
        text = "\n".join(line for line in lines if line)
        if text:
            self.blocks.append(_Block("paragraph", text))
        parts.clear()

    def container(self, element: lxml.html.HtmlElement) -> None:
        """A container of blocks: headings, lists, tables and nested containers become blocks,
        the inline content between them paragraphs."""
        parts: list[str] = [element.text or ""]
        for child in element:
            tag = _local(child.tag)
            if not tag or _skipped(child):
                pass
            elif tag in _HEADINGS:
                self._paragraph(parts)
                self.heading(child, _HEADINGS[tag])
            elif tag in _LISTS:
                self._paragraph(parts)
                self.list(child, 0)
            elif tag == "table":
                self._paragraph(parts)
                self.table(child)
            elif tag == "pre":
                self._paragraph(parts)
                text = child.text_content().strip("\n")
                if text.strip():
                    self.blocks.append(_Block("paragraph", text))
            elif tag == "hr":
                self._paragraph(parts)
            elif tag in _BLOCKS:
                self._paragraph(parts)
                self.container(child)
            elif tag == "br":
                parts.append("\n")
            else:
                self._inline(child, parts)
            if child.tail:
                parts.append(child.tail)
        self._paragraph(parts)

    def heading(self, element: lxml.html.HtmlElement, level: int) -> None:
        text = _one_line(self.inline_text(element))
        if text:
            self.blocks.append(_Block("paragraph", "#" * level + " " + text))

    def list(self, element: lxml.html.HtmlElement, level: int) -> None:
        ordered = _local(element.tag) == "ol"
        try:
            number = int(element.get("start") or 1)
        except ValueError:
            number = 1
        for item in element:
            tag = _local(item.tag)
            if not tag or _skipped(item):
                continue
            if tag != "li":
                if tag in _LISTS:
                    self.list(item, level + 1)
                else:
                    self.container(item)
                continue
            marker = f"{number}. " if ordered else "- "
            number += 1
            self._item(item, level, marker)

    def _item(self, item: lxml.html.HtmlElement, level: int, marker: str) -> None:
        """A list item: its text after the marker; a nested list, a heading (Google Docs puts
        chapter headings in a numbered list) or a table after it, as their own blocks."""
        parts: list[str] = [item.text or ""]

        def flush() -> None:
            nonlocal marker
            text = _one_line("".join(parts))
            if text:
                self.blocks.append(_Block("item", "  " * level + marker + text))
                marker = "  " * len(marker)  # a later paragraph of the item: no new marker
            parts.clear()

        for child in item:
            tag = _local(child.tag)
            if not tag or _skipped(child):
                pass
            elif tag in _HEADINGS:
                flush()
                self.heading(child, _HEADINGS[tag])
            elif tag in _LISTS:
                flush()
                self.list(child, level + 1)
            elif tag == "table":
                flush()
                self.table(child)
            else:
                self._inline(child, parts)
                parts.append(" ")
            if child.tail:
                parts.append(child.tail)
        flush()

    def _rows(self, table: lxml.html.HtmlElement) -> Iterator[lxml.html.HtmlElement]:
        for child in table:
            tag = _local(child.tag)
            if tag == "tr":
                yield child
            elif tag in ("thead", "tbody", "tfoot"):
                yield from (row for row in child if _local(row.tag) == "tr")

    def table(self, table: lxml.html.HtmlElement) -> None:
        rows: list[list[str]] = []
        for row in self._rows(table):
            cells: list[str] = []
            for cell in row:
                if _local(cell.tag) not in ("td", "th"):
                    continue
                cells.append(_one_line(self.inline_text(cell)))
                try:
                    span = int(cell.get("colspan") or 1)
                except ValueError:
                    span = 1
                cells.extend([""] * (min(max(span, 1), _MAX_SPAN) - 1))
            if any(cells):
                rows.append(cells)
        if not rows:
            return
        if max(len(row) for row in rows) == 1:  # a frame around text, not a table
            self.blocks.extend(_Block("paragraph", row[0]) for row in rows)
            return
        self.blocks.append(_Block("table", "\n".join(markdown_table(rows))))


def join_blocks(blocks: list[_Block]) -> str:
    """Blocks separated by a blank line; list items by a line break."""
    parts: list[str] = []
    previous: _Block | None = None
    for block in blocks:
        if previous is not None:
            parts.append("\n" if previous.kind == block.kind == "item" else "\n\n")
        parts.append(block.text)
        previous = block
    return "".join(parts)


def _visible(text: str) -> int:
    return sum(1 for char in text if not char.isspace())


def _table_of_contents(body: lxml.html.HtmlElement) -> bool:
    """A page that is a list of links to the book's other documents: a table of contents left
    in the reading order without the ``nav`` mark (it would repeat the headings)."""
    links = [
        link
        for link in body.iter("a")
        if (href := (link.get("href") or "").strip())
        and not href.startswith("#")
        and not _SCHEME.match(href)
    ]
    if len(links) < _TOC_MIN_LINKS:
        return False
    linked = sum(_visible(link.text_content()) for link in links)
    return linked >= _TOC_LINKED_SHARE * _visible(body.text_content())


def book_markdown(html: str) -> str:
    """The Markdown of one content document of a book: headings, paragraphs, lists (``- ``,
    ``1. ``), tables; pictures, the navigation and ruby annotations left out. A table of
    contents (``_table_of_contents``) gives nothing."""
    root = parse_html(html)
    if root is None:
        return ""
    clean(root)
    body = root.find("body")
    container = body if body is not None else root
    if _table_of_contents(container):
        return ""
    writer = _Writer()
    writer.container(container)
    return join_blocks(writer.blocks)


# --- the package ----------------------------------------------------------------------------


def _children(element: etree._Element, name: str) -> Iterator[etree._Element]:
    """Children named ``name`` in any namespace (EPUB 2 files are often loose about it)."""
    return (child for child in element if _local(child.tag) == name)


def _first(element: etree._Element, *path: str) -> etree._Element | None:
    found: etree._Element | None = element
    for name in path:
        found = next(_children(found, name), None) if found is not None else None
    return found


def _resolve(base: str, href: str) -> str | None:
    """The archive path an ``href`` names from the folder ``base``; None for an address or a
    path that climbs out of the package."""
    if _SCHEME.match(href) or href.startswith("/"):
        return None
    path = posixpath.normpath(posixpath.join(base, unquote(href.split("#", 1)[0])))
    if path in (".", "..") or path.startswith("../"):
        return None
    return path


def _drm(archive: zipfile.ZipFile, names: set[str]) -> bool:
    if any(marker in names for marker in _DRM_MARKERS):
        return True
    if _ENCRYPTION not in names:
        return False
    root = parse_xml(read_entry(archive, _ENCRYPTION, _PACKAGE_MAX_BYTES, _ADVICE), _ADVICE)
    for data in root.iter():
        if _local(data.tag) != "encrypteddata":
            continue
        method = _first(data, "encryptionmethod")
        if method is None or method.get("Algorithm") not in _FONT_OBFUSCATION:
            return True
    return False


def _spine(archive: zipfile.ZipFile, names: set[str], limits: Limits) -> list[str]:
    """The content documents to read, in reading order, each once."""
    if _CONTAINER not in names:
        raise _damaged("The book has no META-INF/container.xml.")
    container = parse_xml(read_entry(archive, _CONTAINER, 1 << 20, _ADVICE), _ADVICE)
    rootfiles = [
        rootfile
        for rootfiles in container.iter()
        if _local(rootfiles.tag) == "rootfiles"
        for rootfile in _children(rootfiles, "rootfile")
    ]
    package = next(
        (
            r.get("full-path")
            for r in rootfiles
            if r.get("media-type") == "application/oebps-package+xml"
        ),
        rootfiles[0].get("full-path") if rootfiles else None,
    )
    package_path = None if package is None else _resolve("", package)
    if package_path is None or package_path not in names:
        raise _damaged("The book's container does not name a package document it holds.")
    opf = parse_xml(read_entry(archive, package_path, _PACKAGE_MAX_BYTES, _ADVICE), _ADVICE)
    folder = posixpath.dirname(package_path)

    manifest: dict[str, tuple[str | None, str, set[str]]] = {}
    manifest_element = _first(opf, "manifest")
    for item in _children(opf if manifest_element is None else manifest_element, "item"):
        item_id, href = item.get("id"), item.get("href")
        if item_id is None or href is None:
            continue
        manifest[item_id] = (
            _resolve(folder, href),
            (item.get("media-type") or "").strip().lower(),
            set((item.get("properties") or "").split()),
        )
    guide = _first(opf, "guide")
    toc = {
        _resolve(folder, reference.get("href") or "")
        for reference in (_children(guide, "reference") if guide is not None else ())
        if (reference.get("type") or "").lower() == "toc"
    }
    spine = _first(opf, "spine")
    itemrefs = list(_children(spine, "itemref")) if spine is not None else []
    if len(itemrefs) > limits.max_archive_entries:
        raise PayloadTooLarge(
            f"The book lists {len(itemrefs)} documents in its reading order, above the maximum "
            f"of {limits.max_archive_entries}."
        )
    paths: list[str] = []
    seen: set[str] = set()
    for itemref in itemrefs:
        if (itemref.get("linear") or "yes").strip().lower() == "no":
            continue
        path, media_type, properties = manifest.get(itemref.get("idref") or "", (None, "", set()))
        if (
            path is None
            or path in seen
            or path not in names
            or media_type not in _CONTENT_TYPES
            or "nav" in properties
            or path in toc
        ):
            continue
        seen.add(path)
        paths.append(path)
    return paths


def _damaged(detail: str) -> DocumentUnreadable:
    return DocumentUnreadable(f"{detail} The file may be damaged; {_ADVICE}.")


def read_epub(data: bytes, limits: Limits) -> str:
    """The text of an EPUB book as Markdown, after the archive checks (F-41).

    A book under DRM, without a readable container or package document, or that the parsers
    cannot read is a 422 ``document_unreadable``; a book whose Markdown already holds more
    than twice the maximum characters stops there (413 ``document_too_long``).
    """
    check_archive(data, limits, EPUB_RULES)
    budget = 2 * limits.max_chars
    try:
        with open_archive(data, limits, _ADVICE) as archive:
            names = set(archive.namelist())
            if _drm(archive, names):
                raise DocumentUnreadable(
                    "The EPUB book is protected by DRM (its content is encrypted): QuizTonic "
                    "cannot read it. Send a copy without DRM, or the text itself as plain text "
                    "or Markdown to POST /v1/quizzes."
                )
            chapters: list[str] = []
            size = 0
            max_bytes = limits.max_archive_mb * 1024 * 1024
            for path in _spine(archive, names, limits):
                markdown = book_markdown(decode_html(read_entry(archive, path, max_bytes, _ADVICE)))
                if not markdown:
                    continue
                chapters.append(markdown)
                size += len(markdown)
                if size > budget:
                    raise DocumentTooLong(
                        f"The book has more than {budget} characters, above the maximum of "
                        f"{limits.max_chars}. Send a part of it: a chapter as plain text or "
                        "Markdown, or a shorter file."
                    )
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            f"The EPUB book could not be read (it may be damaged, or not a real EPUB): {_ADVICE}."
        ) from error
    return "\n\n".join(chapters)
