"""Generate the PDF fixtures used by the ingestion tests.

Run with ``uv run python tests/fixtures/make_pdfs.py``; the generated files are committed.
All texts are short original sentences written for this project.
"""

import io
from pathlib import Path

import reportlab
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


if __name__ == "__main__":
    main()
