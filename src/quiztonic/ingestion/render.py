"""Page images for OCR: a PDF page rendered in grayscale and encoded as PNG (DESIGN section 4.2).

The PNG encoder is a few lines of numpy and zlib, so the image needs no imaging library: the
vision model reads grayscale as well as colour, and PNG keeps text edges sharp.
"""

import struct
import zlib

import numpy as np
import numpy.typing as npt
import pypdfium2 as pdfium

# The longest side of a rendered page, in pixels: an A4 page at 150 dpi is 1754 pixels high,
# while a poster would make an image too large to send. Larger pages are rendered smaller.
MAX_SIDE_PX = 2500
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_FILTER_UP = 2  # each byte minus the one above it: compresses text and scans well


def _chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def encode_png(gray: npt.NDArray[np.uint8]) -> bytes:
    """Encode an 8-bit grayscale image (rows of pixels) as a PNG file."""
    if gray.ndim != 2 or gray.dtype != np.uint8:
        raise ValueError("encode_png expects a 2-D array of uint8")
    height, width = gray.shape
    rows = np.empty((height, width + 1), dtype=np.uint8)
    rows[:, 0] = _FILTER_UP
    rows[0, 1:] = gray[0]
    rows[1:, 1:] = gray[1:] - gray[:-1]  # uint8 arithmetic wraps modulo 256, as PNG requires
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)  # 8-bit gray, no interlace
    return (
        _PNG_SIGNATURE
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(rows.tobytes(), 6))
        + _chunk(b"IEND", b"")
    )


def render_page_png(page: pdfium.PdfPage, dpi: int, *, max_side_px: int = MAX_SIDE_PX) -> bytes:
    """Render ``page`` as displayed (its ``/Rotate`` applied) in grayscale at ``dpi``."""
    longest_pt = max(page.get_size())
    # PDFium rounds the bitmap size up: one pixel of margin keeps it within ``max_side_px``.
    scale = min(dpi / 72, (max_side_px - 1) / max(longest_pt, 1.0))
    bitmap = page.render(scale=scale, grayscale=True)
    try:
        pixels = bitmap.to_numpy()
        if pixels.ndim == 3:  # some PDFium builds return a single-channel 3-D array
            pixels = pixels[:, :, 0]
        return encode_png(np.ascontiguousarray(pixels, dtype=np.uint8))
    finally:
        bitmap.close()
