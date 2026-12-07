"""Generate synthetic "dirty" PDFs for the format study (docs/research/formats.md).

    uv run python docs/research/scripts/make_dirty_pdfs.py

Every text is an original sentence written for this project (CC0). The fonts are Bitstream
Vera (shipped with reportlab) and the PDF standard fonts. Only reportlab, Pillow and pypdfium2
are used, all already present in the dev environment. The script writes the PDFs and
``ground_truth.json`` (expected text per page) into ``docs/research/fixtures/``.

Each fixture reproduces one failure mode of the current text-layer extraction:

- ``vector_text.pdf``: body text drawn as glyph outlines (like a macOS "print to PDF" of the
  Claude app), only the inline code keeps a text layer; page 2 is normal text.
- ``scanned.pdf``: page images only (slight skew and noise; page 2 sideways).
- ``sandwich_bad_ocr.pdf``: a scan with an invisible OCR layer full of errors.
- ``no_tounicode.pdf``: a real text layer whose fonts lost their ToUnicode map (garbled text).
- ``two_columns.pdf``: two columns drawn line by line across the page.
- ``headers_footers.pdf``: repeated header, footer with page number and a footnote.
- ``figure_with_text.pdf``: a paragraph plus a diagram image whose labels hold facts.
- ``form.pdf``: AcroForm fields whose values are not in the page content.
- ``rotated.pdf``: a page with /Rotate 90.
- ``slides.pdf``: 16:9 slides with short titles (below the 50-character page threshold).
"""

import ctypes
import io
import json
import random
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw
import reportlab
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

OUT = Path(__file__).resolve().parent.parent / "fixtures"
FONTS_DIR = Path(reportlab.__file__).parent / "fonts"
FONT = "Vera"
MONO = "Courier"
LEFT, TOP, LEADING, SIZE = 72, 770, 15, 11

BIOLOGY = [
    "La cellule est l'unité de base du vivant. Chez les eucaryotes, le noyau",
    "renferme l'ADN, organisé en chromosomes. Les mitochondries produisent",
    "l'essentiel de l'énergie de la cellule sous forme d'ATP, grâce à la",
    "respiration cellulaire qui consomme du dioxygène et rejette du dioxyde",
    "de carbone. Le réticulum endoplasmique et l'appareil de Golgi forment",
    "ensemble le système qui fabrique, modifie puis expédie les protéines.",
    "La membrane plasmique, faite d'une double couche de lipides, contrôle",
    "les échanges entre l'intérieur de la cellule et son environnement.",
]
HISTORY = [
    "La machine à vapeur, perfectionnée par James Watt vers 1770, a permis",
    "d'actionner des métiers à tisser loin des cours d'eau. Les usines se",
    "sont alors installées près des mines de charbon et des villes, ce qui",
    "a accéléré l'exode rural. Le chemin de fer, développé au XIXe siècle,",
    "a réduit le coût du transport des marchandises et des voyageurs, et",
    "il a contribué à unifier les marchés nationaux en quelques décennies.",
]
AGENTS = [
    ("Un agent combine un modèle de langage et des outils. Le modèle", None),
    ("décide de l'action suivante, puis l'outil l'exécute, par exemple", None),
    ("un appel à", "search_docs(query)"),
    ("Le résultat revient au modèle, qui choisit de continuer ou de répondre.", None),
    ("La boucle s'arrête quand le modèle produit une réponse finale ou quand", None),
    ("le nombre maximal d'étapes, fixé par", "max_steps"),
    ("est atteint. Chaque étape est tracée pour pouvoir être rejouée.", None),
]
LEFT_COLUMN = [
    "Les volcans se forment là où",
    "le magma remonte vers la surface.",
    "Aux dorsales océaniques, les",
    "plaques s'écartent et la lave",
    "crée une nouvelle croûte.",
]
RIGHT_COLUMN = [
    "Les séismes libèrent l'énergie",
    "accumulée le long des failles.",
    "Leur magnitude se mesure sur",
    "une échelle logarithmique, si",
    "bien qu'un degré vaut dix fois plus.",
]


def _register_fonts() -> None:
    pdfmetrics.registerFont(TTFont(FONT, str(FONTS_DIR / "Vera.ttf")))


def _canvas(target: io.BytesIO, pagesize: tuple[float, float] = A4) -> Canvas:
    canvas = Canvas(target, pagesize=pagesize, pageCompression=0)
    canvas.setTitle("QuizTonic research fixture")
    return canvas


def _lines(canvas: Canvas, lines: list[str], top: float = TOP, left: float = LEFT) -> None:
    canvas.setFont(FONT, SIZE)
    y = top
    for line in lines:
        canvas.drawString(left, y, line)
        y -= LEADING


def _plain_pdf(pages: list[list[str]]) -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    for lines in pages:
        _lines(canvas, lines)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


# --- vector text -------------------------------------------------------------------------


def _agents_page(canvas: Canvas) -> None:
    y = TOP
    for text, code in AGENTS:
        canvas.setFont(FONT, SIZE)
        canvas.drawString(LEFT, y, text)
        if code:
            x = LEFT + pdfmetrics.stringWidth(text + " ", FONT, SIZE)
            canvas.setFont(MONO, SIZE)
            canvas.drawString(x, y, code)
        y -= LEADING


def _outline_page(pdf: pdfium.PdfDocument, index: int, keep_font: str) -> None:
    """Replace every glyph of text objects not in ``keep_font`` by a filled path."""
    page = pdf[index]
    textpage = page.get_textpage()
    to_remove: dict[int, object] = {}
    for char in range(textpage.count_chars()):
        code = raw.FPDFText_GetUnicode(textpage.raw, char)
        if chr(code).isspace():
            continue
        text_obj = raw.FPDFText_GetTextObject(textpage.raw, char)
        font = raw.FPDFTextObj_GetFont(text_obj)
        size = ctypes.c_size_t(raw.FPDFFont_GetBaseFontName(font, None, 0))
        name_buffer = ctypes.create_string_buffer(size.value)
        raw.FPDFFont_GetBaseFontName(font, name_buffer, size)
        if keep_font in name_buffer.value.decode():
            continue
        to_remove[ctypes.addressof(text_obj.contents)] = text_obj
        x, y = ctypes.c_double(), ctypes.c_double()
        raw.FPDFText_GetCharOrigin(textpage.raw, char, ctypes.byref(x), ctypes.byref(y))
        font_size = raw.FPDFText_GetFontSize(textpage.raw, char)
        glyph = raw.FPDFFont_GetGlyphPath(font, code, ctypes.c_float(font_size))
        if not glyph:
            continue
        path = None
        pending: list[tuple[float, float]] = []
        for segment_index in range(raw.FPDFGlyphPath_CountGlyphSegments(glyph)):
            segment = raw.FPDFGlyphPath_GetGlyphPathSegment(glyph, segment_index)
            px, py = ctypes.c_float(), ctypes.c_float()
            raw.FPDFPathSegment_GetPoint(segment, ctypes.byref(px), ctypes.byref(py))
            # Glyph path points come in text space (1 unit = the font size).
            point = (x.value + px.value * font_size, y.value + py.value * font_size)
            kind = raw.FPDFPathSegment_GetType(segment)
            if path is None:
                path = raw.FPDFPageObj_CreateNewPath(*point)
            elif kind == raw.FPDF_SEGMENT_MOVETO:
                raw.FPDFPath_MoveTo(path, *point)
            elif kind == raw.FPDF_SEGMENT_LINETO:
                raw.FPDFPath_LineTo(path, *point)
            elif kind == raw.FPDF_SEGMENT_BEZIERTO:
                pending.append(point)
                if len(pending) == 3:
                    raw.FPDFPath_BezierTo(path, *pending[0], *pending[1], *pending[2])
                    pending = []
            if raw.FPDFPathSegment_GetClose(segment):
                raw.FPDFPath_Close(path)
        if path is not None:
            raw.FPDFPageObj_SetFillColor(path, 0, 0, 0, 255)
            raw.FPDFPath_SetDrawMode(path, raw.FPDF_FILLMODE_WINDING, False)
            raw.FPDFPage_InsertObject(page.raw, path)
    textpage.close()
    for text_obj in to_remove.values():
        raw.FPDFPage_RemoveObject(page.raw, text_obj)
        raw.FPDFPageObj_Destroy(text_obj)
    raw.FPDFPage_GenerateContent(page.raw)
    page.close()


def vector_text() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _agents_page(canvas)
    canvas.showPage()
    _lines(canvas, BIOLOGY)
    canvas.showPage()
    canvas.save()
    pdf = pdfium.PdfDocument(buffer.getvalue())
    _outline_page(pdf, 0, keep_font=MONO)
    out = io.BytesIO()
    pdf.save(out)
    pdf.close()
    return out.getvalue()


# --- scans -------------------------------------------------------------------------------


def _render(pdf_bytes: bytes, index: int, dpi: int = 150) -> Image.Image:
    pdf = pdfium.PdfDocument(pdf_bytes)
    image = pdf[index].render(scale=dpi / 72).to_pil().convert("L")
    pdf.close()
    return image


def _scanify(image: Image.Image, angle: float, seed: int) -> Image.Image:
    rng = random.Random(seed)  # noqa: S311 - reproducible noise, not security
    skewed = image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=255)
    noise = Image.effect_noise(skewed.size, 18).point(lambda v: 255 if v > 40 else 200)
    blurred = skewed.filter(ImageFilter.GaussianBlur(0.6))
    toned = Image.blend(blurred, noise, 0.12)
    # A few specks, as on a photocopy.
    draw = ImageDraw.Draw(toned)
    for _ in range(60):
        x, y = rng.randrange(toned.width), rng.randrange(toned.height)
        draw.ellipse((x, y, x + 2, y + 2), fill=90)
    return toned


def _image_page(canvas: Canvas, image: Image.Image, quality: int = 60) -> None:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    width, height = canvas._pagesize
    canvas.drawImage(ImageReader(buffer), 0, 0, width=width, height=height)


def scanned(clean: bytes) -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _image_page(canvas, _scanify(_render(clean, 0), angle=1.2, seed=1))
    canvas.showPage()
    sideways = _scanify(_render(clean, 1), angle=0.0, seed=2).rotate(90, expand=True)
    canvas.setPageSize((A4[1], A4[0]))
    _image_page(canvas, sideways)
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _corrupt(line: str, rng: random.Random) -> str:
    swaps = {"e": "c", "l": "1", "o": "0", "a": "à", "m": "rn", "é": "ë", "i": "í"}
    return "".join(swaps[c] if c in swaps and rng.random() < 0.35 else c for c in line).replace(
        " ", "  " if rng.random() < 0.5 else " "
    )


def sandwich_bad_ocr(clean: bytes) -> bytes:
    rng = random.Random(3)  # noqa: S311 - reproducible noise, not security
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _image_page(canvas, _scanify(_render(clean, 0), angle=0.4, seed=4))
    text = canvas.beginText(LEFT, TOP)
    text.setTextRenderMode(3)  # invisible, like the OCR layer of a scanner
    text.setFont(FONT, SIZE)
    text.setLeading(LEADING)
    for line in BIOLOGY:
        text.textLine(_corrupt(line, rng))
    canvas.drawText(text)
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


# --- broken text layers ------------------------------------------------------------------


def no_tounicode(clean: bytes) -> bytes:
    # Same length, so the xref offsets stay valid: the reader just ignores the unknown key.
    return clean.replace(b"/ToUnicode", b"/ToUnicodX")


def two_columns() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    canvas.setFont(FONT, SIZE)
    y = TOP
    for left, right in zip(LEFT_COLUMN, RIGHT_COLUMN, strict=True):
        canvas.drawString(LEFT, y, left)
        canvas.drawString(320, y, right)
        y -= LEADING
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def headers_footers() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    chunks = [BIOLOGY[:4], BIOLOGY[4:], HISTORY[:3], HISTORY[3:]]
    for number, lines in enumerate(chunks, start=1):
        canvas.setFont(FONT, 9)
        canvas.drawString(LEFT, 810, "Lycée Pasteur - Sciences et histoire - Seconde B")
        _lines(canvas, lines, top=760)
        if number == 2:
            canvas.setFont(FONT, 8)
            footnote = "1. Le Golgi doit son nom au médecin italien Camillo Golgi."
            canvas.drawString(LEFT, 90, footnote)
        canvas.setFont(FONT, 9)
        canvas.drawString(270, 40, f"Page {number} sur {len(chunks)}")
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def _diagram() -> Image.Image:
    font = ImageFont.truetype(str(FONTS_DIR / "Vera.ttf"), 26)
    image = Image.new("L", (1000, 420), 255)
    draw = ImageDraw.Draw(image)
    boxes = [(40, "Glucose"), (370, "Pyruvate"), (700, "Acétyl-CoA")]
    for x, label in boxes:
        draw.rectangle((x, 160, x + 260, 260), outline=0, width=4)
        draw.text((x + 20, 195), label, font=font, fill=0)
    for x, label in ((300, "glycolyse"), (630, "mitochondrie")):
        draw.line((x, 210, x + 70, 210), fill=0, width=4)
        draw.polygon([(x + 70, 200), (x + 70, 220), (x + 82, 210)], fill=0)
        draw.text((x - 20, 120), label, font=font, fill=0)
    draw.text((40, 320), "Bilan de la glycolyse : 2 ATP et 2 NADH par glucose", font=font, fill=0)
    return image


def figure_with_text() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _lines(canvas, BIOLOGY[:3])
    png = io.BytesIO()
    _diagram().save(png, format="PNG")
    png.seek(0)
    canvas.drawImage(ImageReader(png), LEFT, 380, width=450, height=189)
    canvas.setFont(FONT, 9)
    canvas.drawString(LEFT, 365, "Figure 1. Les premières étapes de la dégradation du glucose.")
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def form() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer)
    _lines(canvas, ["Fiche de révision (champs à remplir)"])
    fields = [
        ("organite", "Organite qui produit l'ATP :", "la mitochondrie"),
        ("molecule", "Molécule qui porte l'information génétique :", "l'ADN"),
    ]
    y = 700
    for name, label, value in fields:
        canvas.setFont(FONT, SIZE)
        canvas.drawString(LEFT, y, label)
        canvas.acroForm.textfield(
            name=name, value=value, x=LEFT + 270, y=y - 5, width=180, height=20, fontSize=10
        )
        y -= 40
    canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def rotated(clean: bytes) -> bytes:
    pdf = pdfium.PdfDocument(clean)
    page = pdf[0]
    page.set_rotation(90)
    page.close()
    out = io.BytesIO()
    pdf.save(out)
    pdf.close()
    return out.getvalue()


SLIDES = [
    ["Révolution industrielle"],
    ["Trois moteurs", "- la vapeur", "- le charbon", "- le rail"],
    ["Conséquences sociales : exode rural, essor des villes ouvrières, travail des enfants."],
]


def slides() -> bytes:
    buffer = io.BytesIO()
    canvas = _canvas(buffer, pagesize=(960, 540))
    for lines in SLIDES:
        canvas.setFont(FONT, 32)
        canvas.drawString(60, 440, lines[0])
        canvas.setFont(FONT, 22)
        for offset, line in enumerate(lines[1:], start=1):
            canvas.drawString(80, 440 - 50 * offset, line)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


def main() -> None:
    _register_fonts()
    OUT.mkdir(parents=True, exist_ok=True)
    clean = _plain_pdf([BIOLOGY, HISTORY])
    fixtures = {
        "vector_text.pdf": vector_text(),
        "scanned.pdf": scanned(clean),
        "sandwich_bad_ocr.pdf": sandwich_bad_ocr(clean),
        "no_tounicode.pdf": no_tounicode(clean),
        "two_columns.pdf": two_columns(),
        "headers_footers.pdf": headers_footers(),
        "figure_with_text.pdf": figure_with_text(),
        "form.pdf": form(),
        "rotated.pdf": rotated(clean),
        "slides.pdf": slides(),
    }
    for name, data in fixtures.items():
        (OUT / name).write_bytes(data)
    agents = [f"{text} {code}" if code else text for text, code in AGENTS]
    truth = {
        "vector_text.pdf": [agents, BIOLOGY],
        "scanned.pdf": [BIOLOGY, HISTORY],
        "sandwich_bad_ocr.pdf": [BIOLOGY],
        "no_tounicode.pdf": [BIOLOGY, HISTORY],
        "two_columns.pdf": [LEFT_COLUMN + RIGHT_COLUMN],
        "figure_with_text.pdf": [
            [
                *BIOLOGY[:3],
                "Glucose -> (glycolyse) -> Pyruvate -> (mitochondrie) -> Acétyl-CoA",
                "Bilan de la glycolyse : 2 ATP et 2 NADH par glucose",
                "Figure 1. Les premières étapes de la dégradation du glucose.",
            ]
        ],
        "slides.pdf": SLIDES,
    }
    (OUT / "ground_truth.json").write_text(
        json.dumps(truth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
