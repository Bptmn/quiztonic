"""Small Word and PowerPoint files for the tests, written from XML or with python-pptx.

The corpus generator (``evals/corpus/ooxml.py``) gives a complete package; these helpers swap
its body for the few paragraphs a test needs, or add a part, and zip it again.
"""

import io
import zipfile
from xml.sax.saxutils import escape

import pptx
from pptx.oxml import parse_xml
from pptx.util import Inches

from evals.corpus.ooxml import docx_parts, write_zip
from quiztonic.png import encode_png

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NAMESPACES = (
    f'xmlns:w="{W}" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
    'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
    'xmlns:v="urn:schemas-microsoft-com:vml"'
)
_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_CT = "application/vnd.openxmlformats-officedocument.wordprocessingml"


def run(text: str, props: str = "") -> str:
    rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(content: str, style: str | None = None, ppr: str = "") -> str:
    """A paragraph of ``content`` (runs, or plain text made into one run)."""
    if not content.startswith("<"):
        content = run(content)
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
    return f"<w:p>{f'<w:pPr>{props}</w:pPr>' if props else ''}{content}</w:p>"


def item(text: str, num_id: int, ilvl: int = 0) -> str:
    numbering = f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{num_id}"/></w:numPr>'
    return para(text, "ListParagraph", numbering)


def table(rows: list[list[str]]) -> str:
    def cell(text: str) -> str:
        span = 1
        if text.startswith("<span"):  # "<span2>text": a cell over two grid columns
            span, text = int(text[5]), text[7:]
        props = f'<w:tcPr><w:gridSpan w:val="{span}"/></w:tcPr>' if span > 1 else ""
        return f"<w:tc>{props}{para(text)}</w:tc>"

    body = "".join("<w:tr>" + "".join(cell(c) for c in row) + "</w:tr>" for row in rows)
    return f"<w:tbl><w:tblPr/>{body}</w:tbl>"


def _add_part(
    parts: dict[str, bytes], name: str, content_type: str, rel_type: str, xml: str
) -> None:
    parts[f"word/{name}"] = (_DECL + xml).encode()
    rels = parts["word/_rels/document.xml.rels"].decode()
    rel = f'<Relationship Id="rIdTest{len(parts)}" Type="{_REL}/{rel_type}" Target="{name}"/>'
    parts["word/_rels/document.xml.rels"] = rels.replace(
        "</Relationships>", rel + "</Relationships>"
    ).encode()
    types = parts["[Content_Types].xml"].decode()
    override = f'<Override PartName="/word/{name}" ContentType="{content_type}"/>'
    parts["[Content_Types].xml"] = types.replace("</Types>", override + "</Types>").encode()


def notes_xml(kind: str, notes: dict[int, str]) -> str:
    body = "".join(
        f'<w:{kind} w:id="{i}"><w:p><w:r><w:{kind}Ref/></w:r>{run(" " + text)}</w:p></w:{kind}>'
        for i, text in notes.items()
    )
    separator = (
        f'<w:{kind} w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:{kind}>'
    )
    return f"<w:{kind}s {NAMESPACES}>{separator}{body}</w:{kind}s>"


def docx_bytes(
    body: str,
    *,
    styles: str = "",
    numbering: str | None = None,
    footnotes: dict[int, str] | None = None,
    endnotes: dict[int, str] | None = None,
) -> bytes:
    """A DOCX whose body is ``body``, with the English styles of the corpus generator (Title,
    Heading1, Heading2, ListParagraph, a custom ``Encadre`` at outline level 1) and its
    numbering (numId 1 bullets, numId 2 decimal) unless ``numbering`` replaces it."""
    parts, _ = docx_parts("en_structures")
    parts["word/document.xml"] = (
        _DECL + f"<w:document {NAMESPACES}><w:body>{body}<w:sectPr/></w:body></w:document>"
    ).encode()
    if styles:
        old = parts["word/styles.xml"].decode()
        parts["word/styles.xml"] = old.replace("</w:styles>", styles + "</w:styles>").encode()
    if numbering is not None:
        parts["word/numbering.xml"] = (
            _DECL + f'<w:numbering xmlns:w="{W}">{numbering}</w:numbering>'
        ).encode()
    if footnotes:
        _add_part(
            parts,
            "footnotes.xml",
            f"{_CT}.footnotes+xml",
            "footnotes",
            notes_xml("footnote", footnotes),
        )
    if endnotes:
        _add_part(
            parts, "endnotes.xml", f"{_CT}.endnotes+xml", "endnotes", notes_xml("endnote", endnotes)
        )
    return write_zip(parts)


def rezip(data: bytes, changes: dict[str, bytes | None]) -> bytes:
    """``data`` with entries replaced, added, or removed (``None``)."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        parts = {name: archive.read(name) for name in archive.namelist()}
    for name, content in changes.items():
        if content is None:
            parts.pop(name, None)
        else:
            parts[name] = content
    return write_zip(parts)


def png_bytes() -> bytes:
    import numpy as np

    return encode_png(np.full((20, 30), 200, dtype=np.uint8))


_FOOTER = (
    '<p:sp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
    '<p:nvSpPr><p:cNvPr id="{id}" name="Footer"/><p:cNvSpPr/>'
    '<p:nvPr><p:ph type="{kind}"/></p:nvPr></p:nvSpPr><p:spPr/>'
    "<p:txBody><a:bodyPr/><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>"
)


def add_placeholder(slide: pptx.slide.Slide, kind: str, text: str, shape_id: int) -> None:
    """A footer (``ftr``), date (``dt``) or slide number (``sldNum``) placeholder with text."""
    xml = _FOOTER.format(id=shape_id, kind=kind, text=escape(text))
    slide.shapes._spTree.append(parse_xml(xml))


def presentation() -> pptx.presentation.Presentation:
    return pptx.Presentation()


def slide_with(
    prs: pptx.presentation.Presentation, title: str | None = None, layout: int = 5
) -> pptx.slide.Slide:
    """A slide on layout 5 (title only) or 6 (blank), its title set when given."""
    slide: pptx.slide.Slide = prs.slides.add_slide(prs.slide_layouts[layout])
    if title is not None:
        shape = slide.shapes.title
        assert shape is not None, f"layout {layout} has no title placeholder"
        shape.text = title
    return slide


def text_box(slide: pptx.slide.Slide, *lines: str, top: float = 2.0) -> None:
    frame = slide.shapes.add_textbox(Inches(1), Inches(top), Inches(6), Inches(1)).text_frame
    frame.text = lines[0]
    for line in lines[1:]:
        frame.add_paragraph().text = line


def save(prs: pptx.presentation.Presentation) -> bytes:
    buffer = io.BytesIO()
    prs.save(buffer)
    return buffer.getvalue()
