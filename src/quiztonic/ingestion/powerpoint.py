"""PowerPoint presentations read slide by slide with python-pptx (F-39,
docs/ingestion.md#upload-formats).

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
the slide's shape, ``ocr_side_px`` long. A shape's rotation and flips are not drawn: the OCR
model turns a page read sideways (``llm/ocr.py``), not a single picture.

The sizes a file states are untrusted (docs/ingestion.md#upload-formats), so the pictures are
bounded twice before any pixel is decoded:

- each box is cut to the page, and the picture to the part shown in what is left: a box off
  the page is not drawn, and no resize targets more pixels than the page has;
- more such slides than ``limits.max_ocr_pages``, a picture above the pixel cap, or pictures
  that would decode to more than ``MAX_PICTURE_PIXELS`` in all (each placement counted, at
  least ``MIN_PLACEMENT_PIXELS``) is a 413.

The pictures of a slide are then drawn one at a time, in drawing order: decoded (a JPEG at the
smallest scale its boxes need), cut, stretched, pasted, and dropped before the next one, so
that memory holds the page and one picture. A picture shown several times in a row is decoded
once. A picture that is not embedded in the file (a link) or that no allowed decoder reads
(vector, damaged) is left out and logged (``slide_picture_unreadable``).
"""

import io
import math
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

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
from quiztonic.domain.errors import (
    DocumentUnreadable,
    PayloadTooLarge,
    QuizTonicError,
    TooManyPages,
)
from quiztonic.ingestion.image import (
    SLIDE_FORMATS,
    Box,
    Region,
    UnreadablePicture,
    blank_page,
    load_picture,
    open_picture,
    page_png,
    paste_region,
    reduce_jpeg,
)
from quiztonic.ingestion.language import detect_language
from quiztonic.ingestion.normalize import LINE_BREAK, PARAGRAPH_BREAK
from quiztonic.ingestion.package import check_archive, markdown_table
from quiztonic.ingestion.pdf import PdfPage, format_page_numbers

logger = structlog.get_logger("quiztonic.ingestion")

_NOTES_LABEL = {"fr": "Notes : "}
_DEFAULT_NOTES_LABEL = "Notes: "
# Placeholders that repeat on every slide: noise for a quiz, never read.
_REPEATED = frozenset({PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE})
# python-pptx's own default slide size (10 x 7.5 in), for a file that does not state one.
_DEFAULT_SLIDE_EMU = (9_144_000, 6_858_000)
# default choice (N-14): pixels the pictures of a presentation's OCR slides may decode to,
# each placement counted. Decoding and stretching cost about 5 ms per million pixels (measured
# 2026-12-04), so the cap bounds that work to about a second. 30 slides that each show a
# full-slide phone photo decode to about 90 million (a JPEG at reduced scale), 30 full-HD
# screenshots to about 60 million; one picture may have 50 million.
MAX_PICTURE_PIXELS = 250_000_000
# The least a placement counts, for the fixed work of drawing it: a slide of thousands of tiny
# pictures fills the budget too.
MIN_PLACEMENT_PIXELS = 10_000
# EXIF orientations that turn a picture a quarter turn, which swaps its width and height.
_QUARTER_TURNS = frozenset({5, 6, 7, 8})
_EXIF_ORIENTATION = 0x0112
_GEOMETRY_ERRORS = (ValueError, TypeError, OverflowError, ZeroDivisionError)

EmuBox = tuple[float, float, float, float]  # left, top, width, height on the slide, in EMU
Fractions = tuple[float, float, float, float]  # left, top, right, bottom, as parts of 1


@dataclass(frozen=True)
class _Frame:
    """Maps the coordinates of a shape (in EMU, in its group's child space) to the slide's."""

    dx: float = 0.0
    dy: float = 0.0
    sx: float = 1.0
    sy: float = 1.0

    def box(self, shape: BaseShape) -> EmuBox | None:
        """The shape's left, top, width and height on the slide; None when it has no size, or a
        size that cannot be placed (malformed, or beyond what a float holds)."""
        try:
            left, top, width, height = shape.left, shape.top, shape.width, shape.height
            # The stubs type these as Length, but python-pptx returns None for a shape without one.
            if left is None or top is None or width is None or height is None:  # type: ignore[redundant-expr]
                return None  # type: ignore[unreachable]
            box = (
                self.dx + left * self.sx,
                self.dy + top * self.sy,
                width * self.sx,
                height * self.sy,
            )
        except _GEOMETRY_ERRORS:
            return None
        return box if all(math.isfinite(value) for value in box) else None

    def inside(self, group: GroupShape) -> _Frame:
        """The frame of the shapes of ``group``: its child offset and extent mapped onto it. A
        group whose child space cannot be placed leaves its shapes unplaced (``_UNPLACED``)."""
        xfrm = group.element.grpSpPr.find(qn("a:xfrm"))
        child_off = None if xfrm is None else xfrm.find(qn("a:chOff"))
        child_ext = None if xfrm is None else xfrm.find(qn("a:chExt"))
        if child_off is None or child_ext is None:
            return self
        box = self.box(group)
        if box is None:
            return _UNPLACED
        left, top, width, height = box
        try:
            ext_x, ext_y = int(child_ext.get("cx", 0)), int(child_ext.get("cy", 0))
            sx = width / ext_x if ext_x else self.sx
            sy = height / ext_y if ext_y else self.sy
            off_x, off_y = int(child_off.get("x", 0)), int(child_off.get("y", 0))
            frame = _Frame(dx=left - off_x * sx, dy=top - off_y * sy, sx=sx, sy=sy)
        except _GEOMETRY_ERRORS:
            return _UNPLACED
        values = (frame.dx, frame.dy, frame.sx, frame.sy)
        return frame if all(math.isfinite(value) for value in values) else _UNPLACED


# A frame whose shapes have no place on the slide: every box it gives is None.
_UNPLACED = _Frame(dx=math.nan)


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
        # BaseShape declares no text_frame; has_text_frame guarantees one
        return _lines(shape.text_frame)  # type: ignore[attr-defined]
    return []


@dataclass(frozen=True)
class _SlideContent:
    lines: list[str]
    notes: list[str]
    # The slide's pictures in drawing order, with their box on the slide (EMU).
    pictures: list[tuple[Picture, EmuBox]]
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


# --- the page OCR reads for a slide of pictures ---------------------------------------------


@dataclass(frozen=True)
class _Placement:
    part: str  # the image part shown
    box: Box  # where, on the page: inside it, at least one pixel
    region: Fractions  # the part of the picture drawn in the box


@dataclass(frozen=True)
class _Source:
    blob: bytes
    draft: tuple[int, int] | None  # the size a JPEG must still cover once reduced
    pixels: int  # the pixels it decodes to


@dataclass(frozen=True)
class _SlidePlan:
    number: int
    size: tuple[int, int]  # of the page, in pixels
    placements: list[_Placement]  # in drawing order, each with a readable source
    sources: dict[str, _Source]

    @property
    def pixels(self) -> int:
        """What drawing the slide decodes and stretches: each placement counts its picture."""
        return sum(
            max(self.sources[placement.part].pixels, MIN_PLACEMENT_PIXELS)
            for placement in self.placements
        )


def _crop(picture: Picture) -> Fractions:
    """The part of a picture the slide shows: its crop, a negative one (which pads) ignored."""
    try:
        left, top, right, bottom = (
            min(max(crop or 0.0, 0.0), 1.0)
            for crop in (
                picture.crop_left,
                picture.crop_top,
                picture.crop_right,
                picture.crop_bottom,
            )
        )
    except _GEOMETRY_ERRORS:
        return (0.0, 0.0, 1.0, 1.0)
    if left + right >= 1 or top + bottom >= 1:
        return (0.0, 0.0, 1.0, 1.0)
    return (left, top, 1 - right, 1 - bottom)


def _place(
    picture: Picture, box: EmuBox, scale: float, page: tuple[int, int]
) -> tuple[Box, Fractions] | None:
    """Where a picture lands on the page, cut to the page, and the part of the picture shown
    there; None when nothing of it is on the page (off it, or under a pixel)."""
    try:
        left, top, width, height = (value * scale for value in box)
    except OverflowError:
        return None
    if not all(math.isfinite(v) for v in (left, top, width, height)) or width <= 0 or height <= 0:
        return None
    x0, y0 = max(left, 0.0), max(top, 0.0)
    x1, y1 = min(left + width, float(page[0])), min(top + height, float(page[1]))
    px0, py0, px1, py1 = round(x0), round(y0), round(x1), round(y1)
    if px1 <= px0 or py1 <= py0:
        return None
    crop_left, crop_top, crop_right, crop_bottom = _crop(picture)
    shown_x, shown_y = crop_right - crop_left, crop_bottom - crop_top
    region = (
        crop_left + (x0 - left) / width * shown_x,
        crop_top + (y0 - top) / height * shown_y,
        crop_left + (x1 - left) / width * shown_x,
        crop_top + (y1 - top) / height * shown_y,
    )
    return (px0, py0, px1 - px0, py1 - py0), region


def _embedded(picture: Picture) -> tuple[str, bytes] | None:
    """The name and bytes of the image part a picture shows; None for a picture that only
    links to an image outside the file, or whose relationship leads nowhere."""
    try:
        element: Any = picture.element
        rid = element.blip_rId
        if rid is None:
            return None
        part = picture.part.related_part(rid)
        return str(part.partname), part.blob
    except KeyError, ValueError, AttributeError:
        return None


def _draft_size(image: Image.Image, placements: list[_Placement]) -> tuple[int, int] | None:
    """The size a JPEG must still cover once reduced, so that each region it shows keeps at
    least the pixels of its box; None for another format, which decodes whole."""
    if image.format != "JPEG":
        return None
    try:
        turned = image.getexif().get(_EXIF_ORIENTATION) in _QUARTER_TURNS
    except Exception:  # untrusted metadata, read only to pick a reduced scale
        turned = False
    width, height = image.size
    shown_w, shown_h = (height, width) if turned else (width, height)
    need_w = need_h = 1
    for placement in placements:
        left, top, right, bottom = placement.region
        _, _, box_w, box_h = placement.box
        need_w = max(need_w, min(shown_w, math.ceil(box_w / max(right - left, 1e-9))))
        need_h = max(need_h, min(shown_h, math.ceil(box_h / max(bottom - top, 1e-9))))
    return (need_h, need_w) if turned else (need_w, need_h)


def _plan_slide(
    number: int, pictures: list[tuple[Picture, EmuBox]], slide_emu: tuple[int, int], side_px: int
) -> _SlidePlan:
    """What drawing a slide of pictures takes, read from the file and the pictures' headers,
    before any pixel is decoded. A picture above the pixel cap is a 413."""
    scale = side_px / max(slide_emu)
    size = (max(1, round(slide_emu[0] * scale)), max(1, round(slide_emu[1] * scale)))
    placements: list[_Placement] = []
    blobs: dict[str, bytes] = {}
    for picture, box in pictures:
        placed = _place(picture, box, scale, size)
        if placed is None:
            continue
        source = _embedded(picture)
        if source is None:
            logger.info("slide_picture_unreadable", slide=number, error_type="NotEmbedded")
            continue
        part, blob = source
        blobs[part] = blob
        placements.append(_Placement(part, *placed))
    by_part: dict[str, list[_Placement]] = defaultdict(list)
    for placement in placements:
        by_part[placement.part].append(placement)
    sources = {}
    for part, shown in by_part.items():
        try:
            image = open_picture(blobs[part], formats=SLIDE_FORMATS, what=_what(number))
            draft = _draft_size(image, shown)
            if draft is not None:
                reduce_jpeg(image, draft)
        except UnreadablePicture as error:
            logger.info("slide_picture_unreadable", slide=number, error_type=type(error).__name__)
            continue
        sources[part] = _Source(blobs[part], draft, image.width * image.height)
    readable = [placement for placement in placements if placement.part in sources]
    return _SlidePlan(number, size, readable, sources)


def _what(number: int) -> str:
    return f"A picture of slide {number}"


def _pixels(region: Fractions, size: tuple[int, int]) -> Region:
    """A region of a picture in its pixels, at least one pixel wide and high."""
    width, height = size
    left = min(math.floor(region[0] * width), width - 1)
    top = min(math.floor(region[1] * height), height - 1)
    right = min(max(math.ceil(region[2] * width), left + 1), width)
    bottom = min(max(math.ceil(region[3] * height), top + 1), height)
    return (max(left, 0), max(top, 0), right, bottom)


def _decoded(plan: _SlidePlan, part: str) -> tuple[str, Image.Image] | None:
    """An image part of the slide, decoded at the scale its boxes need; None when it fails."""
    source = plan.sources[part]
    try:
        image = open_picture(source.blob, formats=SLIDE_FORMATS, what=_what(plan.number))
        if source.draft is not None:
            reduce_jpeg(image, source.draft)
        return part, load_picture(image, what=_what(plan.number))
    except UnreadablePicture as error:
        logger.info("slide_picture_unreadable", slide=plan.number, error_type=type(error).__name__)
        return None


def _draw_slide(plan: _SlidePlan) -> bytes | None:
    """The page OCR reads for a slide of pictures, drawn one picture at a time; None when no
    picture could be drawn."""
    if not plan.placements:
        return None
    page = blank_page(plan.size)
    unreadable: set[str] = set()
    current: tuple[str, Image.Image] | None = None
    drawn = False
    for placement in plan.placements:
        if placement.part in unreadable:
            continue
        if current is None or current[0] != placement.part:
            current = None  # drop the previous picture before decoding the next one
            current = _decoded(plan, placement.part)
            if current is None:
                unreadable.add(placement.part)
                continue
        region = _pixels(placement.region, current[1].size)
        paste_region(page, current[1], region, placement.box)
        drawn = True
    return page_png(page) if drawn else None


def _too_many_picture_slides(numbers: list[int], max_pages: int) -> TooManyPages:
    return TooManyPages(
        f"{len(numbers)} slides of the presentation ({format_page_numbers(numbers)}) show only "
        f"pictures and need OCR, above the maximum of {max_pages} pages or slides read by OCR "
        "per request. Send fewer slides at a time, or the text itself as plain text or Markdown "
        "to POST /v1/quizzes."
    )


def _too_many_picture_pixels(numbers: list[int], pixels: int) -> PayloadTooLarge:
    return PayloadTooLarge(
        f"The pictures of the slides to read by OCR ({format_page_numbers(numbers)}) add up to "
        f"{pixels // 1_000_000} million pixels, above the maximum of "
        f"{MAX_PICTURE_PIXELS // 1_000_000} million per presentation. Send fewer slides at a "
        "time, or the presentation exported as PDF."
    )


def notes_label(lines: Iterable[str]) -> str:
    """``Notes : `` when the slides' text is French, else ``Notes: ``."""
    return _NOTES_LABEL.get(detect_language(" ".join(lines)), _DEFAULT_NOTES_LABEL)


def slide_text(lines: list[str], notes: list[str], label: str) -> str:
    """A slide's page: its lines, one per ``LINE_BREAK``, then its notes after a
    ``PARAGRAPH_BREAK``, behind ``label`` (also used for OpenDocument slides)."""
    text = LINE_BREAK.join(lines)
    if notes:
        notes_text = label + LINE_BREAK.join(notes)
        text = f"{text}{PARAGRAPH_BREAK}{notes_text}" if text else notes_text
    return text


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
            plans = [
                _plan_slide(n, contents[n - 1].pictures, slide_emu, ocr_side_px) for n in to_read
            ]
            pixels = sum(plan.pixels for plan in plans)
            if pixels > MAX_PICTURE_PIXELS:
                numbers = [plan.number for plan in plans if plan.placements]
                raise _too_many_picture_pixels(numbers, pixels)
            for plan in plans:
                png = _draw_slide(plan)
                if png is not None:
                    images[plan.number] = png
    except QuizTonicError:
        raise
    except Exception as error:  # an untrusted file: any parser failure is a damaged file
        raise DocumentUnreadable(
            "The PowerPoint file could not be read (it may be damaged, or not a real .pptx): "
            "save it again as .pptx or PDF."
        ) from error
    label = notes_label(line for c in contents for line in c.lines)
    pages = []
    for number, content in enumerate(contents, start=1):
        text = slide_text(content.lines, content.notes, label)
        if text:
            pages.append(PdfPage(text=text))
        elif content.pictures:
            pages.append(PdfPage(text=None, skip_reason="image", image=images.get(number)))
        else:
            pages.append(PdfPage(text=None, skip_reason="no_text", blank=not content.drawn))
    return pages
