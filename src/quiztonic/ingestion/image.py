"""Pictures made into the page images OCR reads, with Pillow (DESIGN sections 4.2 and 4.6).

A picture is opened with the listed decoders only (``formats``) and its size read from its
header before any pixel is decoded: above ``MAX_IMAGE_PIXELS`` it is a 413. Pillow's own guard
is set to the same cap and its ``DecompressionBombWarning`` raised as an error, a second line
for a decoder that would size the image later. A decoded picture is turned upright by its EXIF
orientation, laid on white where it is transparent, and made 8-bit grayscale (a 16-bit picture
keeps its top 8 bits, where Pillow's own conversion would clip it to white).

The result is the grayscale PNG of ``quiztonic.png``, ``side_px`` on its longest side like a
rendered PDF page: an uploaded image is scaled to that size, up or down (``picture_png``), the
pictures of a slide are laid out one at a time on a page of the slide's shape (``blank_page``,
``paste_region``, ``page_png``), each stretched to a box that lies inside the page, so that no
resize ever targets more pixels than the page has.

An uploaded image (F-36) is one page without a text layer (``read_image``): OCR reads it, with
the PDF pages' chain. It is decoded even without OCR, so that a damaged image is a 422
``document_unreadable`` whether OCR runs or not.
"""

import io
import warnings
from collections.abc import Sequence

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, PayloadTooLarge
from quiztonic.ingestion.pdf import PdfPage
from quiztonic.png import encode_png

MAX_IMAGE_PIXELS = 50_000_000  # choix par défaut (N-14): a 50-megapixel photo is 8,660 px wide

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
warnings.simplefilter("error", Image.DecompressionBombWarning)

# The decoders a picture may use: those of the formats accepted, nothing else (Pillow's TIFF,
# FlashPix or WMF decoders have had memory-safety bugs; none is needed here).
UPLOAD_FORMATS = ("PNG", "JPEG", "WEBP")
SLIDE_FORMATS = ("PNG", "JPEG", "WEBP", "GIF", "BMP")

_SIXTEEN_BIT = frozenset({"I;16", "I;16B", "I;16L", "I;16N", "I"})
# Exceptions a malformed or unsupported picture raises while it is opened or decoded.
_DECODE_ERRORS = (UnidentifiedImageError, OSError, ValueError, EOFError, SyntaxError, IndexError)


class UnreadablePicture(Exception):
    """A picture no allowed decoder can read: unknown or vector format, or damaged."""


def _too_large(what: str) -> PayloadTooLarge:
    return PayloadTooLarge(
        f"{what} is above the maximum of {MAX_IMAGE_PIXELS // 1_000_000} million pixels."
    )


def open_picture(data: bytes, *, formats: Sequence[str], what: str) -> Image.Image:
    """``data`` opened with the listed decoders, its size read from its header, no pixel decoded.

    ``what`` names the picture in the 413 message ("The image", "A picture of slide 3"). Raises
    ``PayloadTooLarge`` above the pixel cap, ``UnreadablePicture`` when no listed decoder reads it.
    """
    try:
        image = Image.open(io.BytesIO(data), formats=list(formats))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise _too_large(what) from error
    except _DECODE_ERRORS as error:
        raise UnreadablePicture(str(error)) from error
    width, height = image.size
    if width * height > MAX_IMAGE_PIXELS:
        raise _too_large(what)
    return image


def reduce_jpeg(image: Image.Image, size: tuple[int, int]) -> None:
    """Let an opened JPEG decode at the smallest scale (1/2, 1/4 or 1/8) that still covers
    ``size``; ``image.size`` is then the size it decodes to. Other formats decode whole."""
    if image.format != "JPEG":
        return
    try:
        image.draft("L", size)
    except _DECODE_ERRORS as error:
        raise UnreadablePicture(str(error)) from error


def load_picture(image: Image.Image, *, what: str) -> Image.Image:
    """The pixels of an opened picture, as an upright 8-bit grayscale image (mode ``L``)."""
    try:
        image.load()
        return _gray(ImageOps.exif_transpose(image))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise _too_large(what) from error
    except _DECODE_ERRORS as error:
        raise UnreadablePicture(str(error)) from error


def decode(
    data: bytes,
    *,
    formats: Sequence[str],
    what: str,
    target_px: int | None = None,
) -> Image.Image:
    """``data`` as an upright 8-bit grayscale image (mode ``L``).

    ``target_px`` lets a JPEG decode at a reduced scale that still covers that many pixels on
    each side. Raises ``PayloadTooLarge`` above the pixel cap, ``UnreadablePicture`` otherwise.
    """
    image = open_picture(data, formats=formats, what=what)
    if target_px is not None:
        reduce_jpeg(image, (target_px, target_px))
    return load_picture(image, what=what)


def _gray(image: Image.Image) -> Image.Image:
    if image.mode in _SIXTEEN_BIT:
        pixels = np.clip(np.asarray(image, dtype=np.int64), 0, 65535)
        if pixels.max(initial=0) > 255:
            pixels >>= 8
        return Image.fromarray(pixels.astype(np.uint8), "L")
    if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
        rgba = image.convert("RGBA")
        page = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        page.alpha_composite(rgba)
        return page.convert("L")
    return image.convert("L")


def _png(image: Image.Image) -> bytes:
    return encode_png(np.ascontiguousarray(np.asarray(image, dtype=np.uint8)))


def picture_png(image: Image.Image, side_px: int) -> bytes:
    """A grayscale picture as PNG, scaled up or down to ``side_px`` on its longest side.

    The OCR chain was measured at that size (DESIGN C-36), and the default model bills an image
    the same whatever its size. Kept at its own size, a dense typed page of 1,663 pixels lost a
    third of its text, every time, where the same page at 1,754 pixels was read whole (C-41).
    """
    longest = max(image.size)
    if longest != side_px:
        scale = side_px / longest
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(size, Image.Resampling.LANCZOS)
    return _png(image)


Box = tuple[int, int, int, int]  # left, top, width, height in pixels of the page
Region = tuple[int, int, int, int]  # left, top, right, bottom in pixels of a picture


def blank_page(size: tuple[int, int]) -> Image.Image:
    """A white grayscale page of ``size`` pixels, for the pictures of a slide."""
    return Image.new("L", size, 255)


def paste_region(page: Image.Image, picture: Image.Image, region: Region, box: Box) -> None:
    """Draw ``region`` of a grayscale picture on ``page``, stretched to ``box``, over what is
    already there. The box must lie inside the page: the resize never targets more pixels than
    the page has, whatever sizes the file states."""
    left, top, width, height = box
    if not (
        left >= 0
        and top >= 0
        and 0 < width <= page.width - left
        and 0 < height <= page.height - top
    ):
        raise ValueError(f"box {box} is not inside the page {page.size}")
    piece = picture.crop(region).resize((width, height), Image.Resampling.LANCZOS)
    page.paste(piece, (left, top))


def page_png(page: Image.Image) -> bytes:
    """A composed page as PNG."""
    return _png(page)


def read_image(data: bytes, limits: Limits, *, ocr_side_px: int | None = None) -> list[PdfPage]:
    """An image of text as its one page, without text; with ``ocr_side_px``, the page carries
    the PNG OCR reads (F-36).

    Above the file size cap, or above the pixel cap, a 413; a file no allowed decoder reads in
    full (damaged, truncated), a 422 ``document_unreadable``.
    """
    max_bytes = limits.max_file_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise PayloadTooLarge(
            f"The image is {len(data)} bytes, above the maximum of {max_bytes} bytes "
            f"({limits.max_file_mb} MB)."
        )
    try:
        image = decode(data, formats=UPLOAD_FORMATS, what="The image", target_px=ocr_side_px)
    except UnreadablePicture as error:
        raise DocumentUnreadable(
            "The image could not be decoded (it may be damaged or cut short): save it again as "
            "PNG or JPEG."
        ) from error
    png = picture_png(image, ocr_side_px) if ocr_side_px is not None else None
    return [PdfPage(text=None, skip_reason="image", image=png)]
