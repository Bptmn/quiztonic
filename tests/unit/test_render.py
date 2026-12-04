import struct
import zlib
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
import pytest

from quiztonic import png
from quiztonic.ingestion.render import render_page_png
from quiztonic.png import encode_png, rotate_png

FIXTURES = Path(__file__).parent.parent / "fixtures" / "pdf"


def decode_png(data: bytes) -> np.ndarray:
    """Decode the 8-bit grayscale PNG that ``encode_png`` writes (filter Up on every row)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    chunks: dict[bytes, bytes] = {}
    position = 8
    while position < len(data):
        (length,) = struct.unpack(">I", data[position : position + 4])
        tag = data[position + 4 : position + 8]
        body = data[position + 8 : position + 8 + length]
        (crc,) = struct.unpack(">I", data[position + 8 + length : position + 12 + length])
        assert crc == zlib.crc32(tag + body) & 0xFFFFFFFF
        chunks[tag] = chunks.get(tag, b"") + body
        position += 12 + length
    width, height, depth, color, _, _, _ = struct.unpack(">IIBBBBB", chunks[b"IHDR"])
    assert (depth, color) == (8, 0)  # 8-bit grayscale
    rows = np.frombuffer(zlib.decompress(chunks[b"IDAT"]), dtype=np.uint8).reshape(height, -1)
    assert (rows[:, 0] == 2).all() and rows.shape[1] == width + 1
    return np.cumsum(rows[:, 1:], axis=0, dtype=np.uint8)  # undo "minus the row above"


def test_encode_png_round_trips_a_grayscale_image():
    rng = np.random.default_rng(7)
    image = rng.integers(0, 256, size=(37, 53), dtype=np.uint8)
    assert np.array_equal(decode_png(encode_png(image)), image)


def test_encode_png_rejects_anything_but_2d_bytes():
    with pytest.raises(ValueError, match="2-D array of uint8"):
        encode_png(np.zeros((4, 4, 3), dtype=np.uint8))
    with pytest.raises(ValueError, match="2-D array of uint8"):
        encode_png(np.zeros((4, 4), dtype=np.float32))


def _page(name: str, index: int) -> tuple[pdfium.PdfDocument, pdfium.PdfPage]:
    pdf = pdfium.PdfDocument(FIXTURES / name)
    return pdf, pdf[index]


def test_page_is_rendered_with_the_requested_longest_side():
    pdf, page = _page("drawn.pdf", 2)  # an A4 page covered by an image
    try:
        pixels = decode_png(render_page_png(page, 1754))  # A4 at 150 dpi
    finally:
        page.close()
        pdf.close()
    assert pixels.shape[0] in (1753, 1754) and pixels.shape[1] in (1239, 1240, 1241)
    assert pixels.min() < 128  # something dark is drawn


def test_any_paper_size_gets_the_same_longest_side():
    pdf, page = _page("drawn.pdf", 2)
    try:
        page.set_mediabox(0, 0, 1191, 1684)  # A2: four times the area of A4
        pixels = decode_png(render_page_png(page, 1000))
    finally:
        page.close()
        pdf.close()
    assert 998 <= max(pixels.shape) <= 1000


def test_page_is_rendered_as_displayed_with_its_rotation():
    pdf, page = _page("rotated.pdf", 0)  # /Rotate 90: an A4 page shown in landscape
    try:
        pixels = decode_png(render_page_png(page, 842))
    finally:
        page.close()
        pdf.close()
    height, width = pixels.shape
    assert width > height


def test_rotate_png_turns_the_page_clockwise():
    image = np.arange(6, dtype=np.uint8).reshape(2, 3)  # [[0 1 2] [3 4 5]]
    turned = decode_png(rotate_png(encode_png(image), 90))
    assert turned.tolist() == [[3, 0], [4, 1], [5, 2]]  # the left column is now the top row
    assert decode_png(rotate_png(encode_png(image), 180)).tolist() == [[5, 4, 3], [2, 1, 0]]
    assert decode_png(rotate_png(encode_png(image), 270)).tolist() == [[2, 5], [1, 4], [0, 3]]
    assert rotate_png(encode_png(image), 0) == encode_png(image)
    with pytest.raises(ValueError, match="quarter turns"):
        rotate_png(encode_png(image), 45)


def test_decode_png_reads_back_what_encode_png_writes():
    rng = np.random.default_rng(3)
    image = rng.integers(0, 256, size=(19, 23), dtype=np.uint8)
    assert np.array_equal(png.decode_png(encode_png(image)), image)
    with pytest.raises(ValueError, match="not a PNG"):
        png.decode_png(b"GIF89a")
