"""Word documents read as Markdown with python-docx (F-39, docs/ingestion.md#upload-formats).

python-docx opens the package (relationships, parts) once ``check_archive`` has bounded it; the
body is then walked in document order:

- a heading comes from the internal style name (``Title`` is level 1, ``heading N`` level
  N + 1: Word translates the style id, ``Titre1``, never the name) or else from the outline
  level of the paragraph or of its style (``outlineLvl`` N is level N + 2);
- a list item gets ``- `` (bullet) or ``1. `` (any numbered format), indented by its level;
- a table becomes a Markdown table (a one-column table, usually a frame, becomes paragraphs);
- a text box follows the paragraph that anchors it, as its own paragraph;
- footnotes and endnotes are numbered in the order of their first call (``[^1]``) and defined
  at the end.

Left out: headers and footers, comments, deleted revisions, tables of contents (``toc N``
styles), hidden text (``w:vanish``, invisible to the reader and a known injection vector,
F-30), field codes, and the legacy copy of a drawing (``mc:Fallback``). Embedded objects (OLE)
and external relationships are never opened nor followed.
"""

import io
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal

import docx
import docx.document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, QuizTonicError
from quiztonic.ingestion.package import (
    check_archive,
    markdown_table,
    office_xml_part,
    parse_xml,
)

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
_MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

_TEXT = frozenset({f"{_W}t", f"{_M}t"})
_TABS = frozenset({f"{_W}tab", f"{_W}ptab"})
_BREAKS = frozenset({f"{_W}br", f"{_W}cr"})
# Elements whose content is never text of the document.
_SKIPPED = frozenset(
    {
        f"{_W}pPr",
        f"{_W}rPr",
        f"{_W}sdtPr",
        f"{_W}sdtEndPr",
        f"{_W}del",
        f"{_W}moveFrom",
        f"{_W}instrText",
        f"{_W}delText",
        f"{_W}object",
        f"{_W}rt",
        f"{_W}commentReference",
        f"{_W}footnoteRef",
        f"{_W}endnoteRef",
        f"{_MC}Fallback",
    }
)
_NOTE_REFERENCES = {f"{_W}footnoteReference": "footnote", f"{_W}endnoteReference": "endnote"}
_HEADING_STYLE = re.compile(r"heading ([1-9])")
_TOC_STYLE = re.compile(r"toc( \d| heading)")
_MAX_HEADING_LEVEL = 6
_FALSE = frozenset({"0", "false", "off"})

NoteKind = Literal["footnote", "endnote"]
BlockKind = Literal["paragraph", "item", "table", "note"]


@dataclass(frozen=True)
class _Block:
    kind: BlockKind
    text: str


def _val(element: etree._Element | None, name: str = "val") -> str | None:
    return None if element is None else element.get(f"{_W}{name}")


def _on(element: etree._Element | None) -> bool:
    """A toggle property (``<w:vanish/>``, ``<w:vanish w:val="false"/>``) is set."""
    return element is not None and (_val(element) or "true").lower() not in _FALSE


def _int(value: str | None) -> int | None:
    try:
        return None if value is None else int(value)
    except ValueError:
        return None


@dataclass(frozen=True)
class _Style:
    name: str
    based_on: str | None
    outline_level: int | None
    numbering: tuple[str, int] | None  # (numId, ilvl)


def _numbering_of(ppr: etree._Element | None) -> tuple[str, int] | None:
    """The (numId, ilvl) of a ``w:pPr``; numId "0" removes the numbering of the style."""
    num_pr = None if ppr is None else ppr.find(f"{_W}numPr")
    if num_pr is None:
        return None
    num_id = _val(num_pr.find(f"{_W}numId"))
    if num_id is None:
        return None
    return num_id, _int(_val(num_pr.find(f"{_W}ilvl"))) or 0


class _Styles:
    """Paragraph styles by id, their properties resolved through ``basedOn``."""

    def __init__(self, root: etree._Element | None) -> None:
        self._styles: dict[str, _Style] = {}
        self.default: str | None = None
        if root is None:
            return
        for style in root.iterchildren(f"{_W}style"):
            if _val(style, "type") != "paragraph" or (style_id := _val(style, "styleId")) is None:
                continue
            ppr = style.find(f"{_W}pPr")
            self._styles[style_id] = _Style(
                name=(_val(style.find(f"{_W}name")) or "").strip().lower(),
                based_on=_val(style.find(f"{_W}basedOn")),
                outline_level=_int(_val(None if ppr is None else ppr.find(f"{_W}outlineLvl"))),
                numbering=_numbering_of(ppr),
            )
            if (style.get(f"{_W}default") or "").lower() in ("1", "true", "on"):
                self.default = style_id

    def _chain(self, style_id: str | None) -> Iterator[_Style]:
        seen: set[str] = set()
        while style_id is not None and style_id not in seen and style_id in self._styles:
            seen.add(style_id)
            style = self._styles[style_id]
            yield style
            style_id = style.based_on

    def name(self, style_id: str | None) -> str:
        return next((style.name for style in self._chain(style_id)), "")

    def outline_level(self, style_id: str | None) -> int | None:
        return next(
            (s.outline_level for s in self._chain(style_id) if s.outline_level is not None), None
        )

    def numbering(self, style_id: str | None) -> tuple[str, int] | None:
        return next((s.numbering for s in self._chain(style_id) if s.numbering is not None), None)


class _Numbering:
    """List formats by (numId, ilvl), and the running count of each numbered list."""

    def __init__(self, root: etree._Element | None) -> None:
        self._formats: dict[tuple[str, int], str] = {}
        self._counts: dict[str, dict[int, int]] = {}
        if root is None:
            return
        abstract: dict[str, dict[int, str]] = {}
        for definition in root.iterchildren(f"{_W}abstractNum"):
            levels = abstract.setdefault(_val(definition, "abstractNumId") or "", {})
            for level in definition.iterchildren(f"{_W}lvl"):
                ilvl = _int(_val(level, "ilvl")) or 0
                levels[ilvl] = _val(level.find(f"{_W}numFmt")) or "decimal"
        for num in root.iterchildren(f"{_W}num"):
            num_id = _val(num, "numId")
            levels = abstract.get(_val(num.find(f"{_W}abstractNumId")) or "", {})
            for ilvl, fmt in levels.items():
                self._formats[(num_id or "", ilvl)] = fmt

    def marker(self, num_id: str, ilvl: int) -> str | None:
        """``"- "`` for a bullet, ``"3. "`` for the third item of a numbered list, or None."""
        fmt = self._formats.get((num_id, ilvl))
        if fmt is None or fmt == "none":
            return None
        if fmt == "bullet":
            return "- "
        counts = self._counts.setdefault(num_id, {})
        counts[ilvl] = counts.get(ilvl, 0) + 1
        for deeper in [level for level in counts if level > ilvl]:
            del counts[deeper]
        return f"{counts[ilvl]}. "


class _Notes:
    """Footnotes and endnotes, numbered in the order of their first call in the body."""

    def __init__(self, roots: dict[NoteKind, etree._Element | None]) -> None:
        self._notes: dict[tuple[NoteKind, str], etree._Element] = {}
        for kind, root in roots.items():
            if root is None:
                continue
            for note in root.iterchildren(f"{_W}{kind}"):
                note_type = _val(note, "type")
                if note_type in (None, "normal") and (note_id := _val(note, "id")) is not None:
                    self._notes[(kind, note_id)] = note
        self.called: dict[tuple[NoteKind, str], int] = {}

    def call(self, kind: NoteKind, note_id: str | None) -> str:
        key = (kind, note_id or "")
        if key not in self._notes:
            return ""
        number = self.called.setdefault(key, len(self.called) + 1)
        return f"[^{number}]"

    def element(self, key: tuple[NoteKind, str]) -> etree._Element:
        return self._notes[key]


class _Reader:
    def __init__(self, styles: _Styles, numbering: _Numbering, notes: _Notes) -> None:
        self.styles = styles
        self.numbering = numbering
        self.notes = notes

    # --- inline content -------------------------------------------------------------------

    def _inline(self, element: etree._Element, out: list[str], boxes: list[etree._Element]) -> None:
        for child in element:
            tag = child.tag
            if not isinstance(tag, str) or tag in _SKIPPED:
                continue
            if tag in _TEXT:
                out.append(child.text or "")
            elif tag in _TABS:
                out.append("\t")
            elif tag in _BREAKS:
                out.append(" " if child.get(f"{_W}type") in ("page", "column") else "\n")
            elif tag == f"{_W}noBreakHyphen":
                out.append("-")
            elif tag in _NOTE_REFERENCES:
                kind: NoteKind = "footnote" if tag == f"{_W}footnoteReference" else "endnote"
                out.append(self.notes.call(kind, _val(child, "id")))
            elif tag == f"{_W}txbxContent":
                boxes.append(child)
            elif tag == f"{_W}r" and self._hidden(child):
                continue
            elif tag == f"{_MC}AlternateContent":
                choice = child.find(f"{_MC}Choice")
                if choice is not None:
                    self._inline(choice, out, boxes)
            else:
                self._inline(child, out, boxes)

    @staticmethod
    def _hidden(run: etree._Element) -> bool:
        rpr = run.find(f"{_W}rPr")
        return rpr is not None and (
            _on(rpr.find(f"{_W}vanish")) or _on(rpr.find(f"{_W}specVanish"))
        )

    def _text(self, element: etree._Element) -> tuple[str, list[etree._Element]]:
        out: list[str] = []
        boxes: list[etree._Element] = []
        self._inline(element, out, boxes)
        return "".join(out).strip(), boxes

    # --- blocks ---------------------------------------------------------------------------

    def blocks(self, container: etree._Element) -> Iterator[_Block]:
        for child in container:
            tag = child.tag
            if tag == f"{_W}p":
                yield from self._paragraph(child)
            elif tag == f"{_W}tbl":
                yield from self._table(child)
            elif tag == f"{_W}sdt":
                content = child.find(f"{_W}sdtContent")
                if content is not None:
                    yield from self.blocks(content)
            elif tag == f"{_W}customXml":
                yield from self.blocks(child)
            elif tag == f"{_MC}AlternateContent":
                choice = child.find(f"{_MC}Choice")
                if choice is not None:
                    yield from self.blocks(choice)

    def _paragraph(self, paragraph: etree._Element) -> Iterator[_Block]:
        ppr = paragraph.find(f"{_W}pPr")
        style_id = _val(None if ppr is None else ppr.find(f"{_W}pStyle")) or self.styles.default
        name = self.styles.name(style_id)
        text, boxes = self._text(paragraph)
        if text and not _TOC_STYLE.match(name):
            yield self._format(text, ppr, style_id, name)
        for box in boxes:
            yield from self.blocks(box)

    def _format(
        self, text: str, ppr: etree._Element | None, style_id: str | None, name: str
    ) -> _Block:
        level = self._heading_level(ppr, style_id, name)
        if level is not None:
            return _Block("paragraph", "#" * level + " " + " ".join(text.split()))
        numbering = _numbering_of(ppr) or self.styles.numbering(style_id)
        if numbering is not None and numbering[0] != "0":
            num_id, ilvl = numbering
            marker = self.numbering.marker(num_id, ilvl)
            if marker is not None:
                return _Block("item", "  " * ilvl + marker + text)
        return _Block("paragraph", text)

    def _heading_level(
        self, ppr: etree._Element | None, style_id: str | None, name: str
    ) -> int | None:
        if name == "title":
            return 1
        if match := _HEADING_STYLE.fullmatch(name):
            return min(int(match.group(1)) + 1, _MAX_HEADING_LEVEL)
        direct = _int(_val(None if ppr is None else ppr.find(f"{_W}outlineLvl")))
        outline = direct if direct is not None else self.styles.outline_level(style_id)
        if outline is not None and 0 <= outline <= 8:  # 9 is body text
            return min(outline + 2, _MAX_HEADING_LEVEL)
        return None

    def _cell_text(self, cell: etree._Element) -> str:
        """A cell as one line: its paragraphs, nested tables and text boxes, space-separated."""
        parts: list[str] = []
        for block in self.blocks(cell):
            parts.append(" ".join(block.text.split()))
        return " ".join(part for part in parts if part)

    def _table(self, table: etree._Element) -> Iterator[_Block]:
        rows: list[list[str]] = []
        for row in table.iterchildren(f"{_W}tr"):
            cells: list[str] = []
            for cell in row.iterchildren(f"{_W}tc"):
                tcpr = cell.find(f"{_W}tcPr")
                span = _int(_val(None if tcpr is None else tcpr.find(f"{_W}gridSpan"))) or 1
                cells.append(self._cell_text(cell))
                cells.extend([""] * (min(span, 64) - 1))
            if any(cells):
                rows.append(cells)
        if not rows:
            return
        if max(len(row) for row in rows) == 1:  # a frame around text, not a table
            for row in rows:
                yield _Block("paragraph", row[0])
            return
        yield _Block("table", "\n".join(markdown_table(rows)))

    def note_definitions(self) -> Iterator[_Block]:
        """``[^n]: text`` for each note called, in call order (a note may call another)."""
        done = 0
        while done < len(self.notes.called):
            key, number = list(self.notes.called.items())[done]
            done += 1
            parts = [" ".join(block.text.split()) for block in self.blocks(self.notes.element(key))]
            text = " ".join(part for part in parts if part)
            yield _Block("note", f"[^{number}]: {text}")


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


def _part_root(document: docx.document.Document, reltype: str) -> etree._Element | None:
    """The XML root of the part related to the main document by ``reltype``, if any.

    python-docx parses the parts of the types it knows (styles, numbering); this parses the
    others (footnotes, endnotes), but only a part ``check_archive`` counted and checked as XML
    (``office_xml_part``). Another one, a ``.bin`` part declared as bytes, is left out as if
    absent: nothing bounded its nodes.
    """
    for rel in document.part.rels.values():
        if rel.reltype != reltype or rel.is_external:
            continue
        part = rel.target_part
        element = getattr(part, "element", None)
        if element is not None:
            return element
        if not office_xml_part(str(part.partname).removeprefix("/"), part.content_type):
            return None
        return parse_xml(part.blob)
    return None


def read_docx(data: bytes, limits: Limits) -> str:
    """The text of a Word file as Markdown, after the archive checks (F-39).

    A file that python-docx cannot open, or whose XML it cannot read, is damaged (422
    ``document_unreadable``).
    """
    check_archive(data, limits)
    try:
        document = docx.Document(io.BytesIO(data))
        notes = _Notes(
            {
                "footnote": _part_root(document, RT.FOOTNOTES),
                "endnote": _part_root(document, RT.ENDNOTES),
            }
        )
        reader = _Reader(
            _Styles(_part_root(document, RT.STYLES)),
            _Numbering(_part_root(document, RT.NUMBERING)),
            notes,
        )
        blocks = list(reader.blocks(document.element.body))
        blocks.extend(reader.note_definitions())
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            "The Word file could not be read (it may be damaged, or not a real .docx): save "
            "it again as .docx or PDF."
        ) from error
    return _join(blocks)
