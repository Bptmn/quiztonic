"""Page images for OCR: a PDF page rendered in grayscale and encoded as PNG (DESIGN section 4.2).

The page is sized on its longest side in pixels, whatever its paper size, so an A3 page or a
poster costs no more image tokens than an A4 page. The PNG encoder is a few lines of numpy and
zlib, so the image needs no imaging library: the vision model reads grayscale as well as
colour, and PNG keeps text edges sharp. ``rotate_png`` turns such an image (and only such an
image: 8-bit grayscale, "Up" filter, as ``encode_png`` writes it) by quarter turns.
"""

import struct
import zlib

import numpy as np
import numpy.typing as npt
import pypdfium2 as pdfium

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


def render_page_png(page: pdfium.PdfPage, side_px: int) -> bytes:
    """Render ``page`` as displayed (its ``/Rotate`` applied), in grayscale, with its longest
    side ``side_px`` pixels long."""
    longest_pt = max(page.get_size())
    # PDFium rounds the bitmap size up: one pixel of margin keeps it within ``side_px``.
    scale = (side_px - 1) / max(longest_pt, 1.0)
    bitmap = page.render(scale=scale, grayscale=True)
    try:
        pixels = bitmap.to_numpy()
        if pixels.ndim == 3:  # some PDFium builds return a single-channel 3-D array
            pixels = pixels[:, :, 0]
        return encode_png(np.ascontiguousarray(pixels, dtype=np.uint8))
    finally:
        bitmap.close()


def decode_png(data: bytes) -> npt.NDArray[np.uint8]:
    """Decode a PNG written by ``encode_png`` (8-bit grayscale, one IDAT, "Up" filter)."""
    if not data.startswith(_PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    position, header, compressed = len(_PNG_SIGNATURE), b"", b""
    while position < len(data):
        (length,) = struct.unpack(">I", data[position : position + 4])
        tag = data[position + 4 : position + 8]
        body = data[position + 8 : position + 8 + length]
        if tag == b"IHDR":
            header = body
        elif tag == b"IDAT":
            compressed += body
        position += 12 + length
    if header[8:] != bytes([8, 0, 0, 0, 0]):
        raise ValueError("decode_png reads only the 8-bit grayscale PNG that encode_png writes")
    width, height = struct.unpack(">II", header[:8])
    rows = np.frombuffer(zlib.decompress(compressed), dtype=np.uint8).reshape(height, width + 1)
    if not (rows[:, 0] == _FILTER_UP).all():
        raise ValueError("decode_png reads only rows with the 'Up' filter")
    # Undo "Up": each row is the running sum of the rows above it, modulo 256.
    return np.cumsum(rows[:, 1:], axis=0, dtype=np.uint8)


def rotate_png(data: bytes, clockwise_degrees: int) -> bytes:
    """Turn a page image by ``clockwise_degrees`` (0, 90, 180 or 270) and encode it again."""
    if clockwise_degrees % 90:
        raise ValueError("a page turns by quarter turns only")
    turns = (clockwise_degrees // 90) % 4
    if turns == 0:
        return data
    # numpy turns counterclockwise for a positive k.
    return encode_png(np.ascontiguousarray(np.rot90(decode_png(data), k=-turns)))
