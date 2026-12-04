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

With ``ocr_side_px``, a slide without text that shows pictures also carries the page OCR reads
(F-35): its pictures laid out where the slide shows them, cropped as shown, on a white page of
the slide's shape, ``ocr_side_px`` long (``image.compose_png``); a picture no allowed decoder
reads (vector, damaged) is left out. More such slides than ``limits.max_ocr_pages`` is a 413
before any picture is decoded. A shape's rotation and flips are not drawn: the OCR model turns
a page read sideways (``llm/ocr.py``), not a single picture.
"""

import io
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import pptx
import structlog
from PIL import Image
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.shapes.base import BaseShape
from pptx.shapes.graphfrm import GraphicFrame
from pptx.shapes.group import GroupShape
from pptx.shapes.picture import Picture
from pptx.slide import Slide
from pptx.text.text import TextFrame

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, QuizTonicError, TooManyPages
from quiztonic.ingestion.image import SLIDE_FORMATS, Box, UnreadablePicture, compose_png, decode
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.normalize import LINE_BREAK, PARAGRAPH_BREAK
from quiztonic.ingestion.ooxml import check_archive, markdown_table
from quiztonic.ingestion.pdf import PdfPage, format_page_numbers

logger = structlog.get_logger("quiztonic.ingestion")

_NOTES_LABEL = {"fr": "Notes : "}
_DEFAULT_NOTES_LABEL = "Notes: "
# Placeholders that repeat on every slide: noise for a quiz, never read.
_REPEATED = frozenset({PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE})
# python-pptx's own default slide size (10 x 7.5 in), for a file that does not state one.
_DEFAULT_SLIDE_EMU = (9_144_000, 6_858_000)


@dataclass(frozen=True)
class _Frame:
    """Maps the coordinates of a shape (in EMU, in its group's child space) to the slide's."""

    dx: float = 0.0
    dy: float = 0.0
    sx: float = 1.0
    sy: float = 1.0

    def box(self, shape: BaseShape) -> tuple[float, float, float, float] | None:
        """The shape's left, top, width and height on the slide; None when it has no size."""
        left, top, width, height = shape.left, shape.top, shape.width, shape.height
        if left is None or top is None or width is None or height is None:
            return None
        return (
            self.dx + left * self.sx,
            self.dy + top * self.sy,
            width * self.sx,
            height * self.sy,
        )

    def inside(self, group: GroupShape) -> _Frame:
        """The frame of the shapes of ``group``: its child offset and extent mapped onto it."""
        xfrm = group.element.grpSpPr.find(qn("a:xfrm"))
        child_off = None if xfrm is None else xfrm.find(qn("a:chOff"))
        child_ext = None if xfrm is None else xfrm.find(qn("a:chExt"))
        box = self.box(group)
        if child_off is None or child_ext is None or box is None:
            return self
        left, top, width, height = box
        ext_x, ext_y = int(child_ext.get("cx", 0)), int(child_ext.get("cy", 0))
        sx = width / ext_x if ext_x else self.sx
        sy = height / ext_y if ext_y else self.sy
        off_x, off_y = int(child_off.get("x", 0)), int(child_off.get("y", 0))
        return _Frame(dx=left - off_x * sx, dy=top - off_y * sy, sx=sx, sy=sy)


def _shapes(
    shapes: Iterable[BaseShape], frame: _Frame = _Frame()
) -> Iterator[tuple[BaseShape, _Frame]]:
    """The shapes of a slide in its order, the shapes of a group in place of the group, each
    with the frame that places it on the slide."""
    for shape in shapes:
        if isinstance(shape, GroupShape):
            yield from _shapes(shape.shapes, frame.inside(shape))
        else:
            yield shape, frame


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


@dataclass(frozen=True)
class _SlideContent:
    lines: list[str]
    notes: list[str]
    # The slide's pictures in drawing order, with their box on the slide (EMU).
    pictures: list[tuple[Picture, tuple[float, float, float, float]]]
    drawn: bool  # the slide shows anything at all


def _slide_content(slide: Slide) -> _SlideContent:
    title = slide.shapes.title
    lines = _shape_lines(title) if title is not None else []
    pictures = []
    drawn = False
    for shape, frame in _shapes(slide.shapes):
        drawn = True
        if isinstance(shape, Picture) and (box := frame.box(shape)) is not None:
            pictures.append((shape, box))
        if title is not None and shape.shape_id == title.shape_id:
            continue
        lines.extend(_shape_lines(shape))
    notes: list[str] = []
    if slide.has_notes_slide:  # reading ``notes_slide`` would create one
        notes_frame = slide.notes_slide.notes_text_frame
        if notes_frame is not None:
            notes = _lines(notes_frame)
    return _SlideContent(lines, notes, pictures, drawn)


def _slide_png(
    number: int,
    pictures: list[tuple[Picture, tuple[float, float, float, float]]],
    slide_emu: tuple[int, int],
    side_px: int,
) -> bytes | None:
    """The page OCR reads for a slide of pictures; None when no picture can be decoded."""
    scale = side_px / max(slide_emu)
    size = (max(1, round(slide_emu[0] * scale)), max(1, round(slide_emu[1] * scale)))
    laid_out = []
    for picture, (left, top, width, height) in pictures:
        box: Box = (
            round(left * scale),
            round(top * scale),
            round(width * scale),
            round(height * scale),
        )
        try:
            image = decode(
                picture.image.blob,
                formats=SLIDE_FORMATS,
                what=f"A picture of slide {number}",
                target_px=max(box[2], box[3], 1),
            )
        except UnreadablePicture as error:
            logger.info("slide_picture_unreadable", slide=number, error_type=type(error).__name__)
            continue
        laid_out.append((_cropped(image, picture), box))
    return compose_png(size, laid_out) if laid_out else None


def _cropped(image: Image.Image, picture: Picture) -> Image.Image:
    """``image`` cropped as the slide shows it (a negative crop, which pads, is ignored)."""
    left, top, right, bottom = (
        min(max(crop or 0.0, 0.0), 1.0)
        for crop in (picture.crop_left, picture.crop_top, picture.crop_right, picture.crop_bottom)
    )
    if not (left or top or right or bottom) or left + right >= 1 or top + bottom >= 1:
        return image
    width, height = image.size
    return image.crop(
        (
            round(left * width),
            round(top * height),
            round(width * (1 - right)),
            round(height * (1 - bottom)),
        )
    )


def _too_many_picture_slides(numbers: list[int], max_pages: int) -> TooManyPages:
    return TooManyPages(
        f"{len(numbers)} slides of the presentation ({format_page_numbers(numbers)}) show only "
        f"pictures and need OCR, above the maximum of {max_pages} pages or slides read by OCR "
        "per request. Send fewer slides at a time, or the text itself as plain text or Markdown "
        "to POST /v1/quizzes."
    )


def read_pptx(data: bytes, limits: Limits, *, ocr_side_px: int | None = None) -> list[PdfPage]:
    """Each slide of a PowerPoint file as a page, after the archive checks (F-39); with
    ``ocr_side_px``, the slides of pictures also carry the page OCR reads.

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
        images: dict[int, bytes] = {}
        if ocr_side_px is not None:
            to_read = [
                n
                for n, content in enumerate(contents, start=1)
                if content.pictures and not (content.lines or content.notes)
            ]
            if len(to_read) > limits.max_ocr_pages:
                raise _too_many_picture_slides(to_read, limits.max_ocr_pages)
            width, height = presentation.slide_width, presentation.slide_height
            slide_emu = (width, height) if width and height else _DEFAULT_SLIDE_EMU
            for number in to_read:
                png = _slide_png(number, contents[number - 1].pictures, slide_emu, ocr_side_px)
                if png is not None:
                    images[number] = png
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            "The PowerPoint file could not be read (it may be damaged, or not a real .pptx): "
            "save it again as .pptx or PDF."
        ) from error
    language = detect_language(" ".join(line for c in contents for line in c.lines))
    label = _NOTES_LABEL.get(language, _DEFAULT_NOTES_LABEL)
    pages = []
    for number, content in enumerate(contents, start=1):
        text = LINE_BREAK.join(content.lines)
        if content.notes:
            notes_text = label + LINE_BREAK.join(content.notes)
            text = f"{text}{PARAGRAPH_BREAK}{notes_text}" if text else notes_text
        if text:
            pages.append(PdfPage(text=text))
        elif content.pictures:
            pages.append(PdfPage(text=None, skip_reason="image", image=images.get(number)))
        else:
            pages.append(PdfPage(text=None, skip_reason="no_text", blank=not content.drawn))
    return pages
