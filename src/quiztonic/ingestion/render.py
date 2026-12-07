"""Page images for OCR: a PDF page rendered in grayscale and encoded as PNG (docs/ingestion.md#pdf).

The page is sized on its longest side in pixels, whatever its paper size, so an A3 page or a
poster costs no more image tokens than an A4 page.
"""

import numpy as np
import pypdfium2 as pdfium

from quiztonic.png import encode_png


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
