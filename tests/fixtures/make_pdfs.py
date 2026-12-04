"""Generate the PDF fixtures used by the ingestion tests.

Run with ``uv run python tests/fixtures/make_pdfs.py``; the generated files are committed.
All texts are short original sentences written for this project.
"""

import io
from pathlib import Path

import pypdfium2 as pdfium
import reportlab
from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

OUT = Path(__file__).parent / "pdf"
FONT = "Vera"
FONT_SIZE = 11
LEFT = 72
TOP = 760
LEADING = 16

# Each line is drawn as is, so a trailing "-" is a word cut at the end of a line.
# U+FB01 is the "fi" ligature.
PAGES: list[list[str]] = [
    [
        "La photosynthèse est le processus par lequel les plantes transforment la lumière",
        "en énergie chimique. La chlorophylle, un pigment vert, capte les photons et",
        "déclenche une suite de réactions qui produisent du glucose et du dioxygène.",
        "Chaque feuille contient des millions de chloroplastes, véritables petites usines.",
    ],
    [
        "Pour enregistrer ses notes, l'élève crée un ﬁchier numérique et le range dans",
        "un dossier nommé d'après la matière. Ce ﬁchier peut être relu avant l'examen",
        "aﬁn de vériﬁer que chaque déﬁnition est exacte et bien comprise par tous.",
        "Un bon résumé reste court et reprend uniquement les idées principales du cours.",
    ],
    [
        "Au cours de la phase claire, l'énergie lumineuse est convertie en molécules",
        "riches en énergie. Cette transformation, appelée photosyn-",
        "thèse, se déroule dans les thylakoïdes, de petites poches aplaties situées",
        "à l'intérieur des chloroplastes, avant que le glucose soit assemblé ailleurs.",
    ],
]


# A course outline: a heading, a wrapped paragraph, then a list whose items, sub-items and short
# lines must keep their line breaks. Each entry is (indent, hanging indent, text, space before).
STRUCTURED: list[tuple[int, int, str, int]] = [
    (
        0,
        0,
        "Ce cours présente les grandes étapes de la biologie cellulaire, depuis la découverte "
        "de la cellule au microscope jusqu'aux méthodes actuelles de séquençage. Chaque "
        "chapitre se termine par un court résumé.",
        0,
    ),
    (0, 0, "Chapitre 1 La cellule", 10),
    (0, 0, "1) La membrane et ses fonctions", 0),
    (
        0,
        14,
        "2) Le noyau, qui contient l'information génétique de la cellule et la transmet à "
        "chaque division, entouré d'une double enveloppe percée de pores",
        0,
    ),
    (14, 0, "- Les mitochondries produisent l'énergie de la cellule", 0),
    (28, 0, "o La respiration cellulaire", 0),
    (28, 0, "o La fermentation", 0),
    (0, 0, "La division cellulaire", 0),
    (0, 0, "Elle permet la croissance des tissus.", 0),
]
STRUCTURED_WIDTH = 450


def _wrap(text: str, width: float) -> list[str]:
    """Greedy filling, as a word processor does: a line ends when the next word does not fit."""
    lines: list[str] = []
    for word in text.split():
        candidate = f"{lines[-1]} {word}" if lines else word
        if lines and pdfmetrics.stringWidth(candidate, FONT, FONT_SIZE) <= width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return lines


def _write_structured(canvas: Canvas) -> None:
    canvas.setFont(FONT, 16)
    canvas.drawString(LEFT, TOP, "Plan du cours")
    canvas.setFont(FONT, FONT_SIZE)
    y = TOP - 28
    for indent, hanging, text, space_before in STRUCTURED:
        y -= space_before
        for number, line in enumerate(_wrap(text, STRUCTURED_WIDTH - indent - hanging)):
            canvas.drawString(LEFT + indent + (hanging if number else 0), y, line)
            y -= LEADING
    canvas.showPage()


def _canvas(target: str | io.BytesIO, **kwargs: str) -> Canvas:
    canvas = Canvas(target, pageCompression=0, **kwargs)
    canvas.setTitle("QuizTonic test fixture")
    canvas.setFont(FONT, FONT_SIZE)
    return canvas


def _write_lines(canvas: Canvas, lines: list[str]) -> None:
    canvas.setFont(FONT, FONT_SIZE)
    y = TOP
    for line in lines:
        canvas.drawString(LEFT, y, line)
        y -= LEADING
    canvas.showPage()


def _write_shapes(canvas: Canvas) -> None:
    canvas.rect(100, 500, 200, 100, fill=1)
    canvas.showPage()


def _write_glyph_shapes(canvas: Canvas) -> None:
    """Letter-sized filled shapes, as when a print-to-PDF export draws text as outlines."""
    for row in range(10):
        for column in range(14):
            x, y = LEFT + column * 30, TOP - row * LEADING
            canvas.rect(x, y, 6, 9, stroke=0, fill=1)
    canvas.showPage()


def _write_scan(canvas: Canvas) -> None:
    """A page covered by an image, as a scanned page without OCR."""
    image = Image.new("L", (300, 400), 255)
    draw = ImageDraw.Draw(image)
    for y in range(20, 380, 12):
        draw.line((20, y, 280, y), fill=0, width=2)
    width, height = A4  # reportlab's default page size
    canvas.drawImage(ImageReader(image), 0, 0, width, height)
    canvas.showPage()


def _write_figure(canvas: Canvas) -> None:
    """A diagram made of large shapes, with a caption shorter than the page threshold."""
    for i in range(40):
        canvas.line(LEFT, 300 + i * 8, LEFT + 400, 320 + i * 8)
    canvas.setFont(FONT, FONT_SIZE)
    canvas.drawString(LEFT, 280, "Figure 1 : le cycle de Calvin.")
    canvas.showPage()


def _rotate_first_page(data: bytes) -> bytes:
    pdf = pdfium.PdfDocument(data)
    try:
        page = pdf[0]
        page.set_rotation(90)
        page.close()
        out = io.BytesIO()
        pdf.save(out)
    finally:
        pdf.close()
    return out.getvalue()


def _text_3_pages() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    for lines in PAGES:
        _write_lines(canvas, lines)
    canvas.save()
    return buffer.getvalue()


def main() -> None:
    fonts_dir = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont(FONT, str(fonts_dir / "Vera.ttf")))
    OUT.mkdir(parents=True, exist_ok=True)

    text_pdf = _text_3_pages()
    (OUT / "text_3_pages.pdf").write_bytes(text_pdf)
    (OUT / "corrupt.pdf").write_bytes(text_pdf[:300])

    canvas = _canvas(str(OUT / "mixed.pdf"))
    _write_lines(canvas, PAGES[0])
    _write_shapes(canvas)
    _write_lines(canvas, PAGES[1])
    canvas.save()

    canvas = _canvas(str(OUT / "no_text.pdf"))
    _write_shapes(canvas)
    _write_shapes(canvas)
    canvas.save()

    canvas = _canvas(str(OUT / "encrypted.pdf"), encrypt="secret")
    _write_lines(canvas, PAGES[0])
    canvas.save()

    # Short pages with nothing drawn (slide or section titles) are kept.
    canvas = _canvas(str(OUT / "short_pages.pdf"))
    _write_lines(canvas, ["Chapitre 1 : la photosynthèse"])
    _write_lines(canvas, PAGES[0])
    _write_lines(canvas, ["Chapitre 2 : les notes de cours"])
    _write_lines(canvas, PAGES[1])
    canvas.save()

    # Page 1 is displayed rotated (/Rotate 90) with an upright content stream, as a scanner or
    # viewer that rotates a page writes it.
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _write_lines(canvas, PAGES[0])
    _write_lines(canvas, PAGES[1])
    canvas.save()
    (OUT / "rotated.pdf").write_bytes(_rotate_first_page(buffer.getvalue()))

    # Too little text: one text page, then pages whose content is outside the text layer.
    canvas = _canvas(str(OUT / "drawn.pdf"))
    _write_lines(canvas, PAGES[0])
    _write_glyph_shapes(canvas)
    _write_scan(canvas)
    _write_figure(canvas)
    canvas.save()

    # Line breaks that carry structure (list items, short lines) among wrapped lines.
    canvas = _canvas(str(OUT / "structured.pdf"))
    _write_structured(canvas)
    canvas.save()

    # Fonts without their ToUnicode map: accented letters come out as control characters.
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _write_lines(canvas, PAGES[0])
    _write_lines(canvas, PAGES[2])
    canvas.save()
    # Same length, so the xref offsets stay valid: the reader ignores the unknown key.
    no_tounicode = buffer.getvalue().replace(b"/ToUnicode", b"/ToUnicodX")
    (OUT / "no_tounicode.pdf").write_bytes(no_tounicode)


if __name__ == "__main__":
    main()
