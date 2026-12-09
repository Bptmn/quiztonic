"""EPUB books read as Markdown, their chapters as sections (F-41, docs/ingestion.md#upload-formats).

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
  sections of the document; each titled section is a chapter that citations name (sources.py).

Everything written counts against twice ``limits.max_chars`` as it is written (list markers,
indentation and the cells that pad a table included), list starts and indentation are capped,
and the walks over a document are linear in its size (libxml2 also stops nesting at 255
levels): a small book cannot expand into a huge text. The documents of the reading order may
hold ``package.MARKUP_MAX_BYTES`` of markup and ``_BOOK_MAX_NODES`` tags and attributes in all,
counted before each document is parsed (413 ``payload_too_large``).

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
from itertools import islice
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
from quiztonic.ingestion.html import (
    clean,
    count_attributes,
    count_visible,
    decode_html,
    guess_codec,
    parse_html,
)
from quiztonic.ingestion.package import (
    EPUB_RULES,
    MARKUP_MAX_BYTES,
    check_archive,
    check_nodes,
    count_xml_nodes,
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
# The tags and attributes of the container, the package document or the encryption list: a book
# of 2,000 entries lists each in about five; the corpus' largest package counts 628. A package
# of 300,000 empty items, which 8 MiB can hold, took 2 s to list.
_PACKAGE_MAX_NODES = 50_000
_CONTENT_TYPES = frozenset({"application/xhtml+xml", "text/html", "text/x-oeb1-document"})
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
# The encoding an XHTML chapter declares in its XML declaration (EPUB 2 allows other encodings
# than UTF-8), read before any guess. Bounded, so a hostile declaration costs nothing.
_XML_ENCODING = re.compile(
    rb"[ \t\r\n]{0,64}<\?xml[^>]{0,200}?encoding[ \t\r\n]{0,8}=[ \t\r\n]{0,8}"
    rb"""["']([A-Za-z0-9._:-]{1,40})"""
)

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
# Cap on a cell's ``colspan``: a hostile file cannot expand one cell into millions (N-14).
_MAX_SPAN = 64
_MAX_LIST_INDENT = 10
_MAX_START = 1_000_000
_CELL_COST = 3  # a table cell's " | " separator
# default choice (F-41): the tags and attributes of a whole book, half the cap of an
# OpenDocument file (``package.MARKUP_MAX_NODES``): a book is walked three times (cleaning, the
# table of contents check, the writer), and a book of empty elements at this cap is read in
# about 0.7 s. The corpus' largest book counts 16,000; a real book would pass twice
# ``limits.max_chars`` of text long before it reached this cap.
_BOOK_MAX_NODES = 200_000
# default choice (F-41): a document holding at least this many links to other documents of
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
    """Blocks of a document's body, in order (``book_markdown``), within a budget of
    characters (None: unbounded)."""

    def __init__(self, budget: int | None = None) -> None:
        self.blocks: list[_Block] = []
        self._budget = budget

    def _spend(self, count: int) -> None:
        if self._budget is None:
            return
        self._budget -= count
        if self._budget < 0:
            raise DocumentTooLong(
                "The book expands to more than twice the maximum number of characters. Send a "
                "part of it: a chapter as plain text or Markdown, or a shorter file."
            )

    def _add(self, kind: str, text: str) -> None:
        self._spend(len(text) + 2)
        self.blocks.append(_Block(kind, text))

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
            self._add("paragraph", text)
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
                    self._add("paragraph", text)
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
            self._add("paragraph", "#" * level + " " + text)

    def list(self, element: lxml.html.HtmlElement, level: int) -> None:
        ordered = _local(element.tag) == "ol"
        try:
            number = int(element.get("start") or 1)
        except ValueError:  # not a number, or one of thousands of digits
            number = 1
        if not -_MAX_START <= number <= _MAX_START:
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
                self._add("item", "  " * min(level, _MAX_LIST_INDENT) + marker + text)
                marker = " " * len(marker)  # a later paragraph of the item: no new marker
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
                text = _one_line(self.inline_text(cell))
                try:
                    span = int(cell.get("colspan") or 1)
                except ValueError:
                    span = 1
                span = min(max(span, 1), _MAX_SPAN)
                self._spend(len(text) + _CELL_COST * span)
                cells.append(text)
                cells.extend([""] * (span - 1))
            if any(cells):
                rows.append(cells)
        if not rows:
            return
        width = max(len(row) for row in rows)
        if width == 1:  # a frame around text, not a table
            for row in rows:
                self._add("paragraph", row[0])
            return
        self._spend(_CELL_COST * sum(width - len(row) for row in rows))  # the padding cells
        self._add("table", "\n".join(markdown_table(rows)))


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


def _visible(text: str | None) -> int:
    return count_visible(text) if text else 0


def _count_nodes(html: str, counted: int) -> int:
    """``counted`` plus the nodes of a document, before it is parsed into a tree: its "<"
    (each element, end tag or text needs one) and the attributes of its tags, as libxml2's
    tokenizer reads them (``html.count_attributes``); above ``_BOOK_MAX_NODES``, 413."""
    counted = check_nodes(counted + html.count("<"), _BOOK_MAX_NODES)
    return check_nodes(counted + count_attributes(html), _BOOK_MAX_NODES)


def _book_link(element: lxml.html.HtmlElement) -> bool:
    """A link to another document of the book (not an anchor of the page, not an address)."""
    href = (element.get("href") or "").strip() if _local(element.tag) == "a" else ""
    return bool(href) and not href.startswith("#") and not _SCHEME.match(href)


def _table_of_contents(body: lxml.html.HtmlElement) -> bool:
    """A page that is a list of links to the book's other documents: a table of contents left
    in the reading order without the ``nav`` mark (it would repeat the headings). One walk over
    the page, each text counted once, inside a link or not; none if the page has too few links
    to the book (found by libxml2, without the walk)."""
    book_links = (link for link in body.iter("a") if _book_link(link))
    if next(islice(book_links, _TOC_MIN_LINKS - 1, None), None) is None:
        return False
    links = linked = total = 0
    stack: list[tuple[lxml.html.HtmlElement, bool]] = [(body, False)]
    while stack:
        element, inside = stack.pop()
        if isinstance(element.tag, str) and _book_link(element):
            links += not inside  # a link inside a link is the same link
            inside = True
        count = _visible(element.text)
        total += count
        linked += count if inside else 0
        for child in element:
            stack.append((child, inside))
            tail = _visible(child.tail)  # the text after a child is its parent's
            total += tail
            linked += tail if inside else 0
    return links >= _TOC_MIN_LINKS and linked >= _TOC_LINKED_SHARE * total


def book_markdown(html: str, max_chars: int | None = None) -> str:
    """The Markdown of one content document of a book: headings, paragraphs, lists (``- ``,
    ``1. ``), tables; pictures, the navigation and ruby annotations left out. A table of
    contents (``_table_of_contents``) gives nothing. With ``max_chars``, a 413
    ``document_too_long`` as soon as more is written."""
    return _counted_markdown(html, max_chars, 0)[0]


def _counted_markdown(html: str, max_chars: int | None, counted: int) -> tuple[str, int]:
    """``book_markdown``, and ``counted`` plus the document's nodes, counted before it is parsed
    (``_count_nodes``: 413 past the maximum for the book)."""
    counted = _count_nodes(html, counted)
    root = parse_html(html, counted=True)
    if root is None:
        return "", counted
    clean(root)
    body = root.find("body")
    container = body if body is not None else root
    if _table_of_contents(container):
        return "", counted
    writer = _Writer(max_chars)
    writer.container(container)
    return join_blocks(writer.blocks), counted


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


def _package_part(archive: zipfile.ZipFile, name: str, max_bytes: int) -> etree._Element:
    """A part of the package (container, package document, encryption list), its nodes
    counted before it is parsed (413 above ``_PACKAGE_MAX_NODES``)."""
    blob = read_entry(archive, name, max_bytes, _ADVICE)
    count_xml_nodes(blob, maximum=_PACKAGE_MAX_NODES)
    return parse_xml(blob, _ADVICE)


def _drm(archive: zipfile.ZipFile, names: set[str]) -> bool:
    if any(marker in names for marker in _DRM_MARKERS):
        return True
    if _ENCRYPTION not in names:
        return False
    root = _package_part(archive, _ENCRYPTION, _PACKAGE_MAX_BYTES)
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
    container = _package_part(archive, _CONTAINER, 1 << 20)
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
    opf = _package_part(archive, package_path, _PACKAGE_MAX_BYTES)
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


def _declared_encoding(blob: bytes) -> str | None:
    """The encoding label of a chapter's XML declaration; None for none, or for UTF-16, which a
    declaration readable as ASCII contradicts (a UTF-16 chapter starts with its byte order
    mark, read first)."""
    found = _XML_ENCODING.match(blob)
    if found is None:
        return None
    label = found.group(1).decode("ascii")
    return None if label.lower().replace("_", "-").startswith("utf-16") else label


class _BookCodec:
    """charset-normalizer once per book, for the first chapter that declares no encoding and
    is not UTF-8: a book's chapters share one encoding, and a guess per chapter costs about a
    second more on a book of 2 000 chapters (F-41)."""

    def __init__(self) -> None:
        self.codec: str | None = None

    def __call__(self, body: bytes) -> str:
        if self.codec is None:
            self.codec = guess_codec(body)
        return self.codec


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
            size = markup = elements = 0
            book_codec = _BookCodec()
            for path in _spine(archive, names, limits):
                blob = read_entry(archive, path, MARKUP_MAX_BYTES, _ADVICE)
                markup += len(blob)
                if markup > MARKUP_MAX_BYTES:
                    raise PayloadTooLarge(
                        f"The book's documents hold more than {MARKUP_MAX_BYTES} bytes of "
                        "markup, the maximum. Send a part of it: a chapter as plain text or "
                        "Markdown, or a shorter file."
                    )
                html = decode_html(blob, _declared_encoding(blob), guess=book_codec)
                markdown, elements = _counted_markdown(html, budget - size, elements)
                if not markdown:
                    continue
                chapters.append(markdown)
                size += len(markdown) + 2
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            f"The EPUB book could not be read (it may be damaged, or not a real EPUB): {_ADVICE}."
        ) from error
    return "\n\n".join(chapters)
