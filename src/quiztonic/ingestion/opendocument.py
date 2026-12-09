"""OpenDocument text and presentations read with lxml (F-41, docs/ingestion.md#upload-formats).

An ODT or ODP file is a ZIP package whose ``content.xml`` holds the body and whose
``styles.xml`` holds the named styles. Once ``check_archive`` has bounded the archive
(``OPEN_DOCUMENT_RULES``), the reader refuses a password-protected file (an
``encryption-data`` entry in ``META-INF/manifest.xml``: its parts are encrypted), then parses
``content.xml`` and ``styles.xml`` without entities nor network. Macros are refused before, by
the detector (``package.package_format``).

A text document becomes Markdown, as a Word file does (``word.py``):

- a heading (``text:h``) of outline level N is level N + 1, and a paragraph in the ``Title``
  style level 1;
- a list item gets ``- `` (bullet) or ``1. `` (numbered), indented by its level, from the list
  style of its level; an item's later paragraphs follow it without a marker;
- a table becomes a Markdown table (a one-column table, usually a frame, becomes paragraphs);
- a text box or a shape's text follows the paragraph that anchors it;
- footnotes and endnotes are numbered in the order of their first call (``[^1]``) and defined
  at the end.

Left out: headers and footers (in ``styles.xml``), comments, tracked deletions, tables of
contents and other generated indexes, hidden text and sections (``text:display="none"``, a
condition, or a hidden-paragraph field: invisible to the reader and a known injection vector,
F-30), alternative text of pictures, the numbers a list or a heading displays, and embedded
objects, never opened.

A presentation is read slide by slide, as a PowerPoint file is (``powerpoint.py``): each slide
a page with its title, its other shapes' text in order (tables in Markdown; footer, date and
slide number frames left out) and its notes; more slides than ``limits.max_pages`` is a 413
before any slide is read. A slide without text that shows a picture is skipped with the cause
``image``: OCR does not read the pictures of an ODP (export it as PDF to have them read).

Every number the file gives is untrusted. A repeated row or cell (``number-columns-repeated``,
``number-rows-repeated``) is written at most ``_MAX_REPEAT`` times, empty cells at the end of a
row are dropped, list levels and start values are capped, and everything written is counted
(text, list markers and indentation, table separators and padding), so that a small file cannot
expand into a huge one (413 ``document_too_long`` past twice ``limits.max_chars``). Style
inheritance is resolved once per style, whatever the length of its chain. ``content.xml`` and
``styles.xml`` may hold ``package.MARKUP_MAX_BYTES`` each and ``package.MARKUP_MAX_NODES``
together, counted before they are parsed (413 ``payload_too_large``).
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from lxml import etree

from quiztonic.config import Limits
from quiztonic.domain.errors import (
    DocumentTooLong,
    DocumentUnreadable,
    QuizTonicError,
    TooManyPages,
)
from quiztonic.ingestion.package import (
    MARKUP_MAX_BYTES,
    OPEN_DOCUMENT_RULES,
    check_archive,
    count_xml_nodes,
    markdown_table,
    open_archive,
    parse_xml,
    read_entry,
)
from quiztonic.ingestion.pdf import PdfPage
from quiztonic.ingestion.powerpoint import notes_label, slide_text

_ADVICE = OPEN_DOCUMENT_RULES.advice
_OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
_STYLE = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"
_TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
_TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
_DRAW = "{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}"
_PRESENTATION = "{urn:oasis:names:tc:opendocument:xmlns:presentation:1.0}"
_MANIFEST = "{urn:oasis:names:tc:opendocument:xmlns:manifest:1.0}"

_MAX_HEADING_LEVEL = 6
# Caps on attribute-declared repeats (``number-*-repeated``, ``text:c``): a hostile file cannot
# expand one element into millions (N-14).
_MAX_REPEAT = 64
_MAX_SPACES = 64
# Lists deeper than this are indented as this level; a start value above the cap is ignored.
_MAX_LIST_INDENT = 10
_MAX_START_VALUE = 1_000_000
# What a cell costs in a Markdown table besides its text: its " | " separator.
_CELL_COST = 3

# Inline elements whose content is never text of the document.
_SKIPPED_INLINE = frozenset(
    {
        f"{_OFFICE}annotation",
        f"{_OFFICE}annotation-end",
        f"{_TEXT}note-citation",
        f"{_TEXT}number",
        f"{_TEXT}hidden-text",
        f"{_TEXT}hidden-paragraph",
        f"{_TEXT}ruby-text",
        f"{_TEXT}tracked-changes",
        f"{_TEXT}soft-page-break",
        f"{_TEXT}page-number",
        f"{_TEXT}page-count",
        "{http://www.w3.org/2000/svg}title",
        "{urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0}title",
        "{urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0}desc",
        "{http://www.w3.org/2000/svg}desc",
    }
)
# Body elements whose content is never read: generated indexes, declarations, forms.
_SKIPPED_BLOCKS = frozenset(
    {
        f"{_TEXT}table-of-content",
        f"{_TEXT}illustration-index",
        f"{_TEXT}table-index",
        f"{_TEXT}object-index",
        f"{_TEXT}user-index",
        f"{_TEXT}alphabetical-index",
        f"{_TEXT}bibliography",
        f"{_TEXT}tracked-changes",
        f"{_TEXT}sequence-decls",
        f"{_TEXT}variable-decls",
        f"{_TEXT}user-field-decls",
        f"{_TEXT}dde-connection-decls",
        f"{_OFFICE}forms",
        f"{_TEXT}soft-page-break",
    }
)
# Drawing shapes that hold text paragraphs directly.
_SHAPES = frozenset(
    f"{_DRAW}{name}"
    for name in (
        "custom-shape",
        "rect",
        "ellipse",
        "circle",
        "polygon",
        "regular-polygon",
        "polyline",
        "path",
        "line",
        "connector",
        "caption",
        "measure",
    )
)
# Presentation frames repeated on every slide: noise for a quiz, never read.
_REPEATED_CLASSES = frozenset({"footer", "date-time", "page-number", "header"})
_HIDDEN_DISPLAYS = frozenset({"none", "condition"})


@dataclass(frozen=True)
class _Block:
    kind: str  # paragraph, item, table, note
    text: str


@dataclass
class _Style:
    parent: str | None = None
    hidden: bool = False
    outline_level: int | None = None


@dataclass(frozen=True)
class _Resolved:
    """What a style gives once its parents are folded in."""

    hidden: bool = False
    outline_level: int | None = None
    title: bool = False  # the style is, or inherits from, ``Title``


_PLAIN = _Resolved()


class _Styles:
    """Paragraph and text styles by name (named styles, then automatic ones), and the kind of
    marker of each level of each list style."""

    def __init__(self, roots: list[etree._Element]) -> None:
        self._styles: dict[tuple[str, str], _Style] = {}
        self._resolved: dict[tuple[str, str], _Resolved] = {}
        self._lists: dict[str, dict[int, str]] = {}
        for root in roots:
            for style in root.iter(f"{_STYLE}style"):
                family, name = style.get(f"{_STYLE}family"), style.get(f"{_STYLE}name")
                if family is None or name is None:
                    continue
                text = style.find(f"{_STYLE}text-properties")
                display = None if text is None else text.get(f"{_TEXT}display")
                self._styles[(family, name)] = _Style(
                    parent=style.get(f"{_STYLE}parent-style-name"),
                    hidden=display in _HIDDEN_DISPLAYS,
                    outline_level=_int(style.get(f"{_STYLE}default-outline-level")),
                )
            for list_style in root.iter(f"{_TEXT}list-style"):
                name = list_style.get(f"{_STYLE}name")
                if name is None:
                    continue
                levels: dict[int, str] = {}
                for level in list_style:
                    number = _int(level.get(f"{_TEXT}level")) or 1
                    if level.tag == f"{_TEXT}list-level-style-bullet":
                        levels[number] = "bullet"
                    elif level.tag == f"{_TEXT}list-level-style-number":
                        numbered = bool(level.get(f"{_STYLE}num-format"))
                        levels[number] = "number" if numbered else "none"
                    else:  # a picture bullet
                        levels[number] = "bullet"
                self._lists[name] = levels

    def _resolve(self, family: str, name: str | None) -> _Resolved:
        """The style folded with its parents, each style of the chain resolved once and kept:
        a chain of thousands of styles costs its length once, not at every use."""
        if name is None:
            return _PLAIN
        chain: list[str] = []
        seen: set[str] = set()
        current: str | None = name
        while (
            current is not None
            and current not in seen
            and (family, current) not in self._resolved
            and (family, current) in self._styles
        ):
            seen.add(current)
            chain.append(current)
            current = self._styles[(family, current)].parent
        base = _PLAIN
        if current is not None and current in seen:
            # A cycle (a damaged or hostile file): each of its styles gets what any of them
            # gives, so that text hidden through the cycle stays hidden.
            start = chain.index(current)
            cycle = [self._styles[(family, n)] for n in chain[start:]]
            hidden = any(style.hidden for style in cycle)
            level = next((style.outline_level for style in cycle if style.outline_level), None)
            title = "Title" in chain[start:]
            for style_name, style in zip(chain[start:], cycle, strict=True):
                self._resolved[(family, style_name)] = _Resolved(
                    hidden, style.outline_level or level, title
                )
            chain = chain[:start]
        if current is not None:
            base = self._resolved.get((family, current), _PLAIN)
        for style_name in reversed(chain):
            style = self._styles[(family, style_name)]
            base = _Resolved(
                hidden=style.hidden or base.hidden,
                outline_level=style.outline_level or base.outline_level,
                title=style_name == "Title" or base.title,
            )
            self._resolved[(family, style_name)] = base
        return self._resolved.get((family, name), _PLAIN)

    def hidden(self, family: str, name: str | None) -> bool:
        return self._resolve(family, name).hidden

    def outline_level(self, name: str | None) -> int | None:
        """The outline level a paragraph style gives (a heading style), or None."""
        return self._resolve("paragraph", name).outline_level

    def is_title(self, name: str | None) -> bool:
        """The paragraph style ``name`` is, or inherits from, the style ``Title``."""
        return self._resolve("paragraph", name).title

    def marker_kind(self, list_style: str | None, level: int) -> str:
        """``bullet``, ``number`` or ``none`` for a level (1-based) of a list style."""
        levels = self._lists.get(list_style or "", {})
        return levels.get(level, "bullet")


def _int(value: str | None) -> int | None:
    try:
        return None if value is None else int(value)
    except ValueError:
        return None


def _repeat(element: etree._Element, attribute: str) -> int:
    count = _int(element.get(f"{_TABLE}{attribute}")) or 1
    return min(max(count, 1), _MAX_REPEAT)


def _indent(level: int) -> str:
    return "  " * min(level, _MAX_LIST_INDENT)


def _start_value(item: etree._Element) -> int | None:
    value = _int(item.get(f"{_TEXT}start-value"))
    return value if value is not None and 0 <= value <= _MAX_START_VALUE else None


@dataclass
class _Notes:
    """Footnotes and endnotes, numbered in the order of their call."""

    bodies: list[etree._Element] = field(default_factory=list)

    def call(self, note: etree._Element) -> str:
        body = note.find(f"{_TEXT}note-body")
        if body is None:
            return ""
        self.bodies.append(body)
        return f"[^{len(self.bodies)}]"


class _Reader:
    """The text of an OpenDocument body: inline text, then blocks (text documents) or lines
    (slides)."""

    def __init__(self, styles: _Styles, max_chars: int) -> None:
        self.styles = styles
        self.notes = _Notes()
        self._budget = max_chars
        # The count each top-level list style reached, for a list that continues it.
        self._counts: dict[str | None, int] = {}

    def _spend(self, count: int) -> None:
        self._budget -= count
        if self._budget < 0:
            raise DocumentTooLong(
                "The document expands to more than twice the maximum number of characters."
            )

    # --- inline content -------------------------------------------------------------------

    def _inline(self, element: etree._Element, out: list[str], boxes: list[etree._Element]) -> None:
        if element.text:
            out.append(element.text)
        for child in element:
            tag = child.tag
            if isinstance(tag, str) and tag not in _SKIPPED_INLINE:
                self._inline_child(child, tag, out, boxes)
            if child.tail:  # the text after an element belongs to its parent: always kept
                out.append(child.tail)

    def _inline_child(
        self, child: etree._Element, tag: str, out: list[str], boxes: list[etree._Element]
    ) -> None:
        if tag == f"{_TEXT}s":
            out.append(" " * min(_int(child.get(f"{_TEXT}c")) or 1, _MAX_SPACES))
        elif tag == f"{_TEXT}tab":
            out.append("\t")
        elif tag == f"{_TEXT}line-break":
            out.append("\n")
        elif tag == f"{_TEXT}span":
            if not self.styles.hidden("text", child.get(f"{_TEXT}style-name")):
                self._inline(child, out, boxes)
        elif tag == f"{_TEXT}note":
            out.append(self.notes.call(child))
        elif tag == f"{_DRAW}frame" or tag in _SHAPES or tag == f"{_DRAW}g":
            boxes.append(child)
        elif not tag.startswith(_DRAW):
            self._inline(child, out, boxes)

    def paragraph_text(self, paragraph: etree._Element) -> tuple[str, list[etree._Element]]:
        """A paragraph's text, and the frames and shapes anchored in it; empty when the
        paragraph is hidden."""
        style = paragraph.get(f"{_TEXT}style-name")
        if self.styles.hidden("paragraph", style) or _hidden_by_field(paragraph):
            return "", []
        out: list[str] = []
        boxes: list[etree._Element] = []
        self._inline(paragraph, out, boxes)
        text = "".join(out).strip()
        self._spend(len(text))
        return text, boxes

    # --- frames and shapes ----------------------------------------------------------------

    def frame_contents(self, shape: etree._Element) -> list[etree._Element]:
        """The containers of paragraphs a frame, a shape or a group holds, in order."""
        found: list[etree._Element] = []
        self._frame_contents(shape, found)
        return found

    def _frame_contents(self, shape: etree._Element, found: list[etree._Element]) -> None:
        tag = shape.tag
        if tag == f"{_DRAW}g":
            for child in shape:
                if child.tag == f"{_DRAW}frame" or child.tag in _SHAPES or child.tag == f"{_DRAW}g":
                    self._frame_contents(child, found)
        elif tag == f"{_DRAW}frame":
            for child in shape:
                if child.tag == f"{_DRAW}text-box" or child.tag == f"{_TABLE}table":
                    found.append(child)
        elif tag in _SHAPES:
            found.append(shape)

    # --- text documents -------------------------------------------------------------------

    def blocks(self, container: Iterable[etree._Element]) -> list[_Block]:
        """The blocks of a container, in order. Every reader below appends to one list: a
        generator per nesting level would resume each level for each block (a section nested
        250 deep cost 0.4 s more for 200,000 paragraphs)."""
        out: list[_Block] = []
        self._blocks(container, out)
        return out

    def _blocks(self, container: Iterable[etree._Element], out: list[_Block]) -> None:
        for child in container:
            tag = child.tag
            if not isinstance(tag, str) or tag in _SKIPPED_BLOCKS:
                continue
            if tag == f"{_TEXT}p":
                self._paragraph(child, out)
            elif tag == f"{_TEXT}h":
                self._heading(child, out)
            elif tag == f"{_TEXT}list":
                self._list(child, 0, None, out)
            elif tag == f"{_TEXT}numbered-paragraph":
                level = max((_int(child.get(f"{_TEXT}level")) or 1) - 1, 0)
                for paragraph in child:
                    if paragraph.tag in (f"{_TEXT}p", f"{_TEXT}h"):
                        text, boxes = self.paragraph_text(paragraph)
                        if text:
                            out.append(self._item_line(_indent(level) + "- ", text))
                        self._boxes(boxes, out)
            elif tag == f"{_TABLE}table":
                self._table(child, out)
            elif tag == f"{_TEXT}section":
                if child.get(f"{_TEXT}display") not in _HIDDEN_DISPLAYS:
                    self._blocks(child, out)
            elif tag == f"{_DRAW}frame" or tag in _SHAPES or tag == f"{_DRAW}g":
                self._boxes([child], out)

    def _boxes(self, boxes: list[etree._Element], out: list[_Block]) -> None:
        for box in boxes:
            for content in self.frame_contents(box):
                if content.tag == f"{_TABLE}table":
                    self._table(content, out)
                else:
                    self._blocks(content, out)

    def _paragraph(self, paragraph: etree._Element, out: list[_Block]) -> None:
        text, boxes = self.paragraph_text(paragraph)
        style = paragraph.get(f"{_TEXT}style-name")
        if text:
            if self.styles.is_title(style):
                out.append(_Block("paragraph", "# " + _one_line(text)))
            elif (level := self.styles.outline_level(style)) is not None:
                out.append(_Block("paragraph", _heading_line(level, text)))
            else:
                out.append(_Block("paragraph", text))
        self._boxes(boxes, out)

    def _heading(self, heading: etree._Element, out: list[_Block]) -> None:
        text, boxes = self.paragraph_text(heading)
        if text:
            level = _int(heading.get(f"{_TEXT}outline-level")) or 1
            out.append(_Block("paragraph", _heading_line(level, text)))
        self._boxes(boxes, out)

    def _list(
        self, element: etree._Element, level: int, inherited: str | None, out: list[_Block]
    ) -> None:
        style = element.get(f"{_TEXT}style-name") or inherited
        continues = (element.get(f"{_TEXT}continue-numbering") or "").lower() == "true" or (
            element.get(f"{_TEXT}continue-list") is not None
        )
        number = self._counts.get(style, 0) if level == 0 and continues else 0
        for item in element:
            if item.tag not in (f"{_TEXT}list-item", f"{_TEXT}list-header"):
                continue
            marker = ""
            if item.tag == f"{_TEXT}list-item":
                number = _start_value(item) or number + 1
                kind = self.styles.marker_kind(style, level + 1)
                marker = {"bullet": "- ", "number": f"{number}. "}.get(kind, "")
            self._item(item, level, style, marker, out)
        if level == 0:
            self._counts[style] = number

    def _item_line(self, prefix: str, text: str) -> _Block:
        """A list item's line; its marker and indentation count as written text."""
        self._spend(len(prefix))
        return _Block("item", prefix + _one_line(text))

    def _item(
        self, item: etree._Element, level: int, style: str | None, marker: str, out: list[_Block]
    ) -> None:
        """A list item: its first paragraph after the marker, later ones aligned without it;
        a heading, a nested list or a table as their own blocks."""
        first = True
        for child in item:
            tag = child.tag
            if tag == f"{_TEXT}p":
                text, boxes = self.paragraph_text(child)
                if text:
                    prefix = marker if first else " " * len(marker)
                    out.append(self._item_line(_indent(level) + prefix, text))
                    first = False
                self._boxes(boxes, out)
            elif tag == f"{_TEXT}h":
                self._heading(child, out)
            elif tag == f"{_TEXT}list":
                self._list(child, level + 1, style, out)
            elif isinstance(tag, str):
                self._blocks([child], out)

    def cell_text(self, cell: etree._Element) -> str:
        parts = [" ".join(block.text.split()) for block in self.blocks(cell)]
        return " ".join(part for part in parts if part)

    def table_rows(self, table: etree._Element) -> list[list[str]]:
        """The rows with text, each cell as many times as it is repeated (capped). Every cell
        written counts with its separator; empty cells are only written when a cell with text
        follows them in the row, so that the empty end of a wide row costs nothing."""
        rows: list[list[str]] = []
        for row in _rows(table):
            cells: list[str] = []
            empty = 0  # empty cells waiting for a cell with text
            for cell in row:
                if cell.tag not in (f"{_TABLE}table-cell", f"{_TABLE}covered-table-cell"):
                    continue
                text = self.cell_text(cell) if cell.tag == f"{_TABLE}table-cell" else ""
                count = _repeat(cell, "number-columns-repeated")
                if not text:
                    empty += count
                    continue
                if empty:
                    self._spend(_CELL_COST * empty)
                    cells.extend([""] * empty)
                    empty = 0
                self._spend(len(text) * (count - 1) + _CELL_COST * count)
                cells.extend([text] * count)
            if cells:
                count = _repeat(row, "number-rows-repeated")
                self._spend(sum(len(cell) + _CELL_COST for cell in cells) * (count - 1))
                rows.extend([cells] * count)
        return rows

    def table_lines(self, rows: list[list[str]]) -> list[str]:
        """A table's Markdown lines; the empty cells that pad its rows count as written."""
        width = max(len(row) for row in rows)
        self._spend(_CELL_COST * sum(width - len(row) for row in rows))
        return markdown_table(rows)

    def _table(self, table: etree._Element, out: list[_Block]) -> None:
        rows = self.table_rows(table)
        if not rows:
            return
        if max(len(row) for row in rows) == 1:  # a frame around text, not a table
            out.extend(_Block("paragraph", row[0]) for row in rows)
            return
        out.append(_Block("table", "\n".join(self.table_lines(rows))))

    def note_definitions(self) -> Iterator[_Block]:
        """``[^n]: text`` for each note called, in call order."""
        done = 0
        while done < len(self.notes.bodies):
            body = self.notes.bodies[done]
            done += 1
            parts = [" ".join(block.text.split()) for block in self.blocks(body)]
            yield _Block("note", f"[^{done}]: " + " ".join(part for part in parts if part))

    # --- slides ---------------------------------------------------------------------------

    def lines(self, container: etree._Element) -> list[str]:
        """Each paragraph of a text box or shape as a line, lists included; tables in
        Markdown."""
        found: list[str] = []
        for child in container:
            tag = child.tag
            if tag in (f"{_TEXT}p", f"{_TEXT}h"):
                text, _ = self.paragraph_text(child)
                if line := _one_line(text):
                    found.append(line)
            elif tag in (f"{_TEXT}list", f"{_TEXT}list-item", f"{_TEXT}list-header"):
                found.extend(self.lines(child))
            elif tag == f"{_TEXT}section":
                if child.get(f"{_TEXT}display") not in _HIDDEN_DISPLAYS:
                    found.extend(self.lines(child))
            elif tag == f"{_TABLE}table":
                rows = self.table_rows(child)
                if rows:
                    found.extend(self.table_lines(rows))
        return found


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _heading_line(outline_level: int, text: str) -> str:
    """Outline level N (1-based) is a level N + 1 heading, as in a Word file: the ``Title``
    style is level 1."""
    return "#" * min(max(outline_level, 1) + 1, _MAX_HEADING_LEVEL) + " " + _one_line(text)


def _hidden_by_field(paragraph: etree._Element) -> bool:
    """A hidden-paragraph field set to hide its paragraph."""
    return any(
        (field_.get(f"{_TEXT}is-hidden") or "true").lower() != "false"
        for field_ in paragraph.iter(f"{_TEXT}hidden-paragraph")
    )


_ROW_GROUPS = (f"{_TABLE}table-header-rows", f"{_TABLE}table-rows", f"{_TABLE}table-row-group")


def _rows(table: etree._Element) -> list[etree._Element]:
    """The rows of a table, groups of rows (nested at any depth) opened, in order."""
    found: list[etree._Element] = []
    stack = [iter(table)]
    while stack:
        child = next(stack[-1], None)
        if child is None:
            stack.pop()
        elif child.tag == f"{_TABLE}table-row":
            found.append(child)
        elif child.tag in _ROW_GROUPS:
            stack.append(iter(child))
    return found


def _join(blocks: list[_Block]) -> str:
    """Blocks separated by a blank line; list items, and note definitions, by a line break."""
    parts: list[str] = []
    previous: _Block | None = None
    for block in blocks:
        if previous is not None:
            together = previous.kind == block.kind and block.kind in ("item", "note")
            parts.append("\n" if together else "\n\n")
        parts.append(block.text)
        previous = block
    return "".join(parts)


# --- the package ----------------------------------------------------------------------------


def _parts(data: bytes, limits: Limits) -> tuple[etree._Element, _Styles]:
    """``content.xml``'s root and the styles, after the archive checks and the encryption
    check."""
    check_archive(data, limits, OPEN_DOCUMENT_RULES)
    max_bytes = min(limits.max_archive_mb * 1024 * 1024, MARKUP_MAX_BYTES)
    with open_archive(data, limits, _ADVICE) as archive:
        names = set(archive.namelist())
        if "META-INF/manifest.xml" in names:
            manifest = parse_xml(
                read_entry(archive, "META-INF/manifest.xml", 1 << 20, _ADVICE), _ADVICE
            )
            if next(manifest.iter(f"{_MANIFEST}encryption-data"), None) is not None:
                raise DocumentUnreadable(
                    "The file is protected by a password (its content is encrypted): QuizTonic "
                    "cannot read it. Save it again without a password, or export it as PDF."
                )
        if "content.xml" not in names:
            raise DocumentUnreadable(
                f"The file has no content.xml. The file may be damaged; {_ADVICE}."
            )
        blob = read_entry(archive, "content.xml", max_bytes, _ADVICE)
        counted = count_xml_nodes(blob)
        content = parse_xml(blob, _ADVICE)
        roots = [content]
        if "styles.xml" in names:
            styles = read_entry(archive, "styles.xml", max_bytes, _ADVICE)
            count_xml_nodes(styles, counted)
            roots.insert(0, parse_xml(styles, _ADVICE))
    return content, _Styles(roots)


def _body(content: etree._Element, kind: str) -> etree._Element:
    body = content.find(f"{_OFFICE}body/{_OFFICE}{kind}")
    if body is None:
        raise DocumentUnreadable(
            f"The file holds no {kind} body. The file may be damaged; {_ADVICE}."
        )
    return body


def _unreadable(what: str) -> DocumentUnreadable:
    return DocumentUnreadable(
        f"The {what} could not be read (it may be damaged, or not a real OpenDocument file): "
        f"{_ADVICE}."
    )


def read_odt(data: bytes, limits: Limits) -> str:
    """The text of an OpenDocument text as Markdown, after the archive checks (F-41).

    A password-protected file, or one whose XML cannot be read, is a 422
    ``document_unreadable``.
    """
    try:
        content, styles = _parts(data, limits)
        reader = _Reader(styles, 2 * limits.max_chars)
        blocks = list(reader.blocks(_body(content, "text")))
        blocks.extend(reader.note_definitions())
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise _unreadable("OpenDocument text") from error
    return _join(blocks)


@dataclass(frozen=True)
class _SlideContent:
    lines: list[str]
    notes: list[str]
    pictures: bool  # the slide shows a picture
    drawn: bool  # the slide shows anything at all


def _slide(reader: _Reader, page: etree._Element) -> _SlideContent:
    shapes = [
        child
        for child in page
        if child.tag == f"{_DRAW}frame" or child.tag in _SHAPES or child.tag == f"{_DRAW}g"
    ]
    titles = [s for s in shapes if s.get(f"{_PRESENTATION}class") == "title"][:1]
    lines: list[str] = []
    pictures = False
    for shape in titles + [s for s in shapes if s not in titles]:
        if shape.get(f"{_PRESENTATION}class") in _REPEATED_CLASSES:
            continue
        pictures = pictures or next(shape.iter(f"{_DRAW}image"), None) is not None
        for container in reader.frame_contents(shape):
            if container.tag == f"{_TABLE}table":
                rows = reader.table_rows(container)
                if rows:
                    lines.extend(reader.table_lines(rows))
            else:
                lines.extend(reader.lines(container))
    notes: list[str] = []
    for frame in page.iterfind(f"{_PRESENTATION}notes/{_DRAW}frame"):
        if frame.get(f"{_PRESENTATION}class") == "notes":
            for container in reader.frame_contents(frame):
                notes.extend(reader.lines(container))
    return _SlideContent(lines, notes, pictures, drawn=bool(shapes))


def read_odp(data: bytes, limits: Limits, *, ocr_side_px: int | None = None) -> list[PdfPage]:
    """Each slide of an OpenDocument presentation as a page, after the archive checks (F-41).

    ``ocr_side_px`` is accepted for the paged formats' common call and unused: a slide of
    pictures is skipped (cause ``image``). A password-protected file, or one whose XML cannot
    be read, is a 422 ``document_unreadable``; more slides than ``limits.max_pages`` a 413.
    """
    del ocr_side_px
    try:
        content, styles = _parts(data, limits)
        slides = list(_body(content, "presentation").iterchildren(f"{_DRAW}page"))
        if len(slides) > limits.max_pages:
            raise TooManyPages(
                f"The presentation has {len(slides)} slides, above the maximum of "
                f"{limits.max_pages}."
            )
        reader = _Reader(styles, 2 * limits.max_chars)
        contents = [_slide(reader, slide) for slide in slides]
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise _unreadable("OpenDocument presentation") from error
    label = notes_label(line for c in contents for line in c.lines)
    pages = []
    for content in contents:
        if text := slide_text(content.lines, content.notes, label):
            pages.append(PdfPage(text=text))
        elif content.pictures:
            pages.append(PdfPage(text=None, skip_reason="image"))
        else:
            pages.append(PdfPage(text=None, skip_reason="no_text", blank=not content.drawn))
    return pages
