"""PowerPoint presentations read slide by slide with python-pptx (F-39, DESIGN section 4.7).

A slide is a page: its title, then its other shapes in the order of the slide (text boxes and
placeholders paragraph by paragraph, tables in Markdown, groups opened; footer, date and slide
number placeholders left out), then its speaker notes after a blank line, behind ``Notes :``
(``Notes:`` when the deck is not in French). Each paragraph is a line (``LINE_BREAK``) and
the notes a paragraph (``PARAGRAPH_BREAK``), which normalization turns into "\\n" and
"\\n\\n"; a line break inside a paragraph is a space.

A slide without text is skipped with its cause: ``image`` when it shows a picture (its text,
if any, is in the picture), ``no_text`` otherwise, blank when it shows nothing at all. More
slides than ``limits.max_pages`` is a 413 before any slide is read.
"""

import io
from collections.abc import Iterable, Iterator

import pptx
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.shapes.base import BaseShape
from pptx.shapes.graphfrm import GraphicFrame
from pptx.shapes.group import GroupShape
from pptx.shapes.picture import Picture
from pptx.slide import Slide
from pptx.text.text import TextFrame

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, QuizTonicError, TooManyPages
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.normalize import LINE_BREAK, PARAGRAPH_BREAK
from quiztonic.ingestion.ooxml import check_archive, markdown_table
from quiztonic.ingestion.pdf import PdfPage

_NOTES_LABEL = {"fr": "Notes : "}
_DEFAULT_NOTES_LABEL = "Notes: "
# Placeholders that repeat on every slide: noise for a quiz, never read.
_REPEATED = frozenset({PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE})


def _shapes(shapes: Iterable[BaseShape]) -> Iterator[BaseShape]:
    """The shapes of a slide in its order, the shapes of a group in place of the group."""
    for shape in shapes:
        if isinstance(shape, GroupShape):
            yield from _shapes(shape.shapes)
        else:
            yield shape


def _lines(frame: TextFrame) -> list[str]:
    lines = []
    for paragraph in frame.paragraphs:
        line = " ".join(paragraph.text.replace("\v", " ").split())
        if line:
            lines.append(line)
    return lines


def _shape_lines(shape: BaseShape) -> list[str]:
    if shape.is_placeholder and shape.placeholder_format.type in _REPEATED:
        return []
    if isinstance(shape, GraphicFrame) and shape.has_table:
        rows = [[cell.text for cell in row.cells] for row in shape.table.rows]
        if any(cell.strip() for row in rows for cell in row):
            return markdown_table(rows)
        return []
    if shape.has_text_frame:
        return _lines(shape.text_frame)  # type: ignore[attr-defined]
    return []


def _slide_content(slide: Slide) -> tuple[list[str], list[str], bool, bool]:
    """The lines of a slide, the lines of its notes, whether it shows a picture, and whether
    it shows anything at all."""
    title = slide.shapes.title
    lines = _shape_lines(title) if title is not None else []
    picture = drawn = False
    for shape in _shapes(slide.shapes):
        drawn = True
        picture = picture or isinstance(shape, Picture)
        if title is not None and shape.shape_id == title.shape_id:
            continue
        lines.extend(_shape_lines(shape))
    notes: list[str] = []
    if slide.has_notes_slide:  # reading ``notes_slide`` would create one
        frame = slide.notes_slide.notes_text_frame
        if frame is not None:
            notes = _lines(frame)
    return lines, notes, picture, drawn


def read_pptx(data: bytes, limits: Limits) -> list[PdfPage]:
    """Each slide of a PowerPoint file as a page, after the archive checks (F-39).

    A file that python-pptx cannot open, or whose XML it cannot read, is damaged (422
    ``document_unreadable``).
    """
    check_archive(data, limits)
    try:
        presentation = pptx.Presentation(io.BytesIO(data))
        slides = list(presentation.slides)
        if len(slides) > limits.max_pages:
            raise TooManyPages(
                f"The presentation has {len(slides)} slides, above the maximum of "
                f"{limits.max_pages}."
            )
        contents = [_slide_content(slide) for slide in slides]
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            "The PowerPoint file could not be read (it may be damaged, or not a real .pptx): "
            "save it again as .pptx or PDF."
        ) from error
    language = detect_language(" ".join(line for lines, *_ in contents for line in lines))
    label = _NOTES_LABEL.get(language, _DEFAULT_NOTES_LABEL)
    pages = []
    for lines, notes, picture, drawn in contents:
        text = LINE_BREAK.join(lines)
        if notes:
            notes_text = label + LINE_BREAK.join(notes)
            text = f"{text}{PARAGRAPH_BREAK}{notes_text}" if text else notes_text
        if text:
            pages.append(PdfPage(text=text))
        elif picture:
            pages.append(PdfPage(text=None, skip_reason="image"))
        else:
            pages.append(PdfPage(text=None, skip_reason="no_text", blank=not drawn))
    return pages
