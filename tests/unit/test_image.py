"""Pictures made into OCR page images with Pillow (docs/ingestion.md#pdf and #caps, N-14)."""

import io
import struct
import zlib

import numpy as np
import pytest
from PIL import Image

from quiztonic.domain.errors import PayloadTooLarge
from quiztonic.ingestion.image import (
    MAX_IMAGE_PIXELS,
    SLIDE_FORMATS,
    UPLOAD_FORMATS,
    UnreadablePicture,
    blank_page,
    decode,
    open_picture,
    page_png,
    paste_region,
    picture_png,
    reduce_jpeg,
)
from quiztonic.png import decode_png


def encoded(image: Image.Image, fmt: str, **params: object) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, fmt, **params)
    return buffer.getvalue()


def png_header_only(width: int, height: int) -> bytes:
    """A PNG whose header states ``width`` x ``height`` and whose pixels are never there."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IEND", b"")


def test_exif_orientation_turns_the_picture_upright() -> None:
    # Stored 40 wide and 20 high, dark on the left; EXIF 6 says "turn 90 degrees clockwise".
    stored = Image.new("RGB", (40, 20), "white")
    stored.paste((0, 0, 0), (0, 0, 10, 20))
    exif = Image.Exif()
    exif[0x0112] = 6
    image = decode(encoded(stored, "JPEG", exif=exif, quality=95), formats=UPLOAD_FORMATS, what="x")
    assert image.mode == "L" and image.size == (20, 40)
    pixels = np.asarray(image)
    assert pixels[:8].mean() < 60 and pixels[-8:].mean() > 200  # the dark side is now on top


def test_transparency_is_laid_on_white_and_16_bit_keeps_its_contrast() -> None:
    clear = Image.new("RGBA", (10, 10), (0, 0, 0, 0))  # black, fully transparent
    assert np.asarray(decode(encoded(clear, "PNG"), formats=UPLOAD_FORMATS, what="x")).min() == 255
    ramp = Image.fromarray((np.arange(256, dtype=np.uint16) * 257).reshape(16, 16))
    assert ramp.mode.startswith("I;16")
    gray = np.asarray(decode(encoded(ramp, "PNG"), formats=UPLOAD_FORMATS, what="x"))
    assert gray.min() == 0 and gray.max() == 255 and len(np.unique(gray)) == 256


def test_pictures_above_the_pixel_cap_are_413_before_decoding() -> None:
    side = int(MAX_IMAGE_PIXELS**0.5) + 1
    with pytest.raises(PayloadTooLarge, match="The image is above the maximum of 50 million"):
        decode(png_header_only(side, side), formats=UPLOAD_FORMATS, what="The image")
    # Far above the cap, Pillow's own guard fires first: raised as an error, still a 413.
    with pytest.raises(PayloadTooLarge):
        decode(png_header_only(20_000, 20_000), formats=UPLOAD_FORMATS, what="The image")


def test_only_the_listed_decoders_open_a_picture() -> None:
    tiff = encoded(Image.new("L", (8, 8), 128), "TIFF")
    with pytest.raises(UnreadablePicture):
        decode(tiff, formats=SLIDE_FORMATS, what="x")
    gif = encoded(Image.new("L", (8, 8), 128), "GIF")
    assert decode(gif, formats=SLIDE_FORMATS, what="x").size == (8, 8)
    with pytest.raises(UnreadablePicture):
        decode(gif, formats=UPLOAD_FORMATS, what="x")
    with pytest.raises(UnreadablePicture):
        decode(encoded(Image.new("L", (64, 64), 0), "PNG")[:60], formats=UPLOAD_FORMATS, what="x")


def test_pictures_are_scaled_to_the_page_side_like_a_rendered_pdf_page() -> None:
    big = decode(encoded(Image.new("L", (3000, 1500), 90), "PNG"), formats=UPLOAD_FORMATS, what="x")
    assert decode_png(picture_png(big, 1754)).shape == (877, 1754)
    small = decode(encoded(Image.new("L", (200, 300), 90), "PNG"), formats=UPLOAD_FORMATS, what="x")
    assert decode_png(picture_png(small, 1754)).shape == (1754, 1169)


def test_composed_page_lays_each_picture_region_in_its_box_on_white() -> None:
    half = Image.new("L", (10, 5), 255)
    half.paste(0, (0, 0, 5, 5))  # black on the left, white on the right
    page = blank_page((100, 50))
    paste_region(page, half, (0, 0, 5, 5), (10, 20, 30, 10))  # the black half, stretched
    paste_region(page, half, (0, 0, 10, 5), (90, 45, 10, 5))  # the whole picture, in a corner
    pixels = decode_png(page_png(page))
    assert pixels.shape == (50, 100)
    assert pixels[20:30, 10:40].max() == 0
    assert pixels[:20].min() == 255 and pixels[30:45].min() == 255
    assert pixels[45:, 90:95].max() == 0 and pixels[45:, 96:].min() == 255


@pytest.mark.parametrize(
    "box",
    [(90, 45, 30, 30), (-1, 0, 10, 10), (0, 0, 0, 10), (0, 0, 10**8, 10**8), (0, 49, 10, 2)],
)
def test_a_box_outside_the_page_is_never_resized_to(box: tuple[int, int, int, int]) -> None:
    page = blank_page((100, 50))
    with pytest.raises(ValueError, match="not inside the page"):
        paste_region(page, Image.new("L", (5, 5), 0), (0, 0, 5, 5), box)


def test_a_jpeg_is_reduced_to_the_smallest_scale_that_covers_the_size_asked() -> None:
    photo = encoded(Image.new("RGB", (4000, 3000), (90, 90, 90)), "JPEG")
    image = open_picture(photo, formats=UPLOAD_FORMATS, what="x")
    reduce_jpeg(image, (1754, 1316))
    assert image.size == (2000, 1500)  # 1/2: 1/4 would be 1000 x 750, too small
    flat = open_picture(
        encoded(Image.new("L", (4000, 3000)), "PNG"), formats=SLIDE_FORMATS, what="x"
    )
    reduce_jpeg(flat, (100, 100))
    assert flat.size == (4000, 3000)  # a PNG decodes whole


# --- an uploaded image of text (F-36) ---------------------------------------------------------


def test_an_image_is_one_page_without_text_and_carries_its_ocr_page() -> None:
    from quiztonic.config import Limits
    from quiztonic.ingestion.image import read_image

    photo = encoded(Image.new("RGB", (4000, 3000), (240, 240, 240)), "JPEG", quality=80)
    [page] = read_image(photo, Limits())
    assert page.text is None and page.skip_reason == "image" and page.image is None
    [page] = read_image(photo, Limits(), ocr_side_px=1754)
    assert decode_png(page.image or b"").shape == (1316, 1754)  # the page side


def test_image_upload_limits_and_damage() -> None:
    from quiztonic.config import Limits
    from quiztonic.domain.errors import DocumentUnreadable
    from quiztonic.ingestion.image import read_image

    png = encoded(Image.new("L", (64, 64), 0), "PNG")
    with pytest.raises(PayloadTooLarge, match="above the maximum of 1048576 bytes"):
        read_image(png + bytes(1024 * 1024), Limits(max_file_mb=1))
    with pytest.raises(PayloadTooLarge, match="The image is above the maximum of 50 million"):
        read_image(png_header_only(8000, 7000), Limits(), ocr_side_px=1754)
    with pytest.raises(DocumentUnreadable, match="could not be decoded"):
        read_image(png[:50], Limits(), ocr_side_px=1754)


def test_without_ocr_an_image_is_422_no_text_detected() -> None:
    from quiztonic.config import Limits
    from quiztonic.domain.errors import NoTextDetected
    from quiztonic.ingestion.sources import FileSource, ingest

    with pytest.raises(NoTextDetected, match="only OCR reads it, and OCR is not enabled"):
        ingest(FileSource(data=encoded(Image.new("L", (64, 64), 255), "WEBP")), Limits())
