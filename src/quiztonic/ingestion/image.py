"""Pictures made into the page images OCR reads, with Pillow (DESIGN sections 4.2 and 4.6).

A picture is opened with the listed decoders only (``formats``) and its size read from its
header before any pixel is decoded: above ``MAX_IMAGE_PIXELS`` it is a 413. Pillow's own guard
is set to the same cap and its ``DecompressionBombWarning`` raised as an error, a second line
for a decoder that would size the image later. A decoded picture is turned upright by its EXIF
orientation, laid on white where it is transparent, and made 8-bit grayscale (a 16-bit picture
keeps its top 8 bits, where Pillow's own conversion would clip it to white).

The result is the grayscale PNG of ``quiztonic.png``, like a rendered PDF page: an uploaded
image keeps its size up to ``side_px`` on its longest side (``picture_png``), the pictures of a
slide are laid out on a page of the slide's shape, ``side_px`` long (``compose_png``).
"""

import io
import warnings
from collections.abc import Iterable, Sequence

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from quiztonic.domain.errors import PayloadTooLarge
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


def decode(
    data: bytes,
    *,
    formats: Sequence[str],
    what: str,
    target_px: int | None = None,
) -> Image.Image:
    """``data`` as an upright 8-bit grayscale image (mode ``L``).

    ``what`` names the picture in the 413 message ("The image", "A picture of slide 3").
    ``target_px`` lets a JPEG decode at a reduced scale that still covers that many pixels on
    each side. Raises ``PayloadTooLarge`` above the pixel cap, ``UnreadablePicture`` otherwise.
    """
    try:
        image = Image.open(io.BytesIO(data), formats=list(formats))
        width, height = image.size
        if width * height > MAX_IMAGE_PIXELS:
            raise _too_large(what)
        if target_px is not None and image.format == "JPEG":
            image.draft("L", (target_px, target_px))
        image.load()
        return _gray(ImageOps.exif_transpose(image))
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise _too_large(what) from error
    except _DECODE_ERRORS as error:
        raise UnreadablePicture(str(error)) from error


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
    """A grayscale picture as PNG, scaled down to ``side_px`` on its longest side if larger
    (never up: enlarging adds image tokens, not detail)."""
    longest = max(image.size)
    if longest > side_px:
        scale = side_px / longest
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(size, Image.Resampling.LANCZOS)
    return _png(image)


Box = tuple[int, int, int, int]  # left, top, width, height in pixels of the page


def compose_png(size: tuple[int, int], pictures: Iterable[tuple[Image.Image, Box]]) -> bytes:
    """Lay grayscale pictures on a white page of ``size`` pixels, each stretched to its box, in
    order (a later picture covers an earlier one), and encode the page as PNG."""
    page = Image.new("L", size, 255)
    for picture, (left, top, width, height) in pictures:
        if width > 0 and height > 0:
            page.paste(picture.resize((width, height), Image.Resampling.LANCZOS), (left, top))
    return _png(page)
