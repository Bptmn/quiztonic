"""Page-by-page audit of a PDF: text layer, drawing content and text quality.

Research tool for docs/research/FORMATS.md, not product code. It only reads the file locally
with pypdfium2 (already a dependency) and sends nothing anywhere.

    uv run python docs/research/scripts/pdf_page_audit.py FILE.pdf [--json] [--render-dpi 150]

For each page it reports the non-blank characters of the text layer, the page objects by type
(text, invisible text, vector paths, images), the share of the page covered by images, a few
text-quality signals and a proposed route (``text_layer``, ``vision`` or ``skip``).
"""

import argparse
import io
import json
import re
import sys
import time
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw

MIN_PAGE_CHARS = 50  # same threshold as src/quiztonic/ingestion/pdf.py
_VOWELS = set("aeiouyàâäéèêëîïôöùûüÿœæ")
_WORD = re.compile(r"[^\W\d_]+")


@dataclass
class PageAudit:
    number: int
    rotation: int
    chars: int
    text_objects: int
    invisible_text_objects: int
    path_objects: int
    image_objects: int
    form_objects: int
    image_coverage: float
    glyph_like_paths: int = 0
    fonts: list[str] = field(default_factory=list)
    replacement_ratio: float = 0.0
    private_use_ratio: float = 0.0
    letter_ratio: float = 0.0
    plausible_word_ratio: float = 0.0
    control_ratio: float = 0.0
    mixed_token_ratio: float = 0.0
    extract_ms: float = 0.0
    render_ms: float | None = None
    render_px: tuple[int, int] | None = None
    jpeg_kb: float | None = None
    kind: str = ""
    route: str = ""


_MIXED = re.compile(r"\b(?=\w*[^\W\d_])(?=\w*\d)\w+\b")
_TOKEN = re.compile(r"\w+")


def _damage_signals(text: str) -> tuple[float, float]:
    """Share of control characters (glyphs without a Unicode value) and of letter-digit tokens."""
    visible = [c for c in text if not c.isspace()]
    if not visible:
        return 0.0, 0.0
    control = sum(1 for c in visible if unicodedata.category(c) == "Cc") / len(visible)
    tokens = _TOKEN.findall(text)
    mixed = len(_MIXED.findall(text)) / len(tokens) if tokens else 0.0
    return control, mixed


def _text_quality(text: str) -> tuple[float, float, float, float]:
    visible = [c for c in text if not c.isspace()]
    if not visible:
        return 0.0, 0.0, 0.0, 0.0
    n = len(visible)
    replacement = sum(1 for c in visible if c == "�") / n
    private = sum(1 for c in visible if unicodedata.category(c) == "Co") / n
    letters = sum(1 for c in visible if c.isalpha()) / n
    words = _WORD.findall(text)
    plausible = [
        w
        for w in words
        if 2 <= len(w) <= 25
        and any(c in _VOWELS for c in w.lower())
        and (w.islower() or w.isupper() or w.istitle())
    ]
    plausible_ratio = len(plausible) / len(words) if words else 0.0
    return replacement, private, letters, plausible_ratio


def _font_name(obj: pdfium.PdfObject) -> str:
    font = raw.FPDFTextObj_GetFont(obj.raw)
    if not font:
        return "?"
    size = raw.FPDFFont_GetBaseFontName(font, None, 0)
    buffer = (raw.c_char * size)() if size else None
    if buffer is not None:
        raw.FPDFFont_GetBaseFontName(font, buffer, size)
    name = buffer.value.decode("utf-8", "replace") if buffer is not None else "?"
    embedded = raw.FPDFFont_GetIsEmbedded(font)
    return f"{name}{'' if embedded == 1 else ' (non embarquée)'}"


def classify(audit: PageAudit) -> tuple[str, str]:
    """Return ``(kind, route)`` from the page signals (heuristics documented in FORMATS.md §3)."""
    good_text = (
        audit.chars >= MIN_PAGE_CHARS
        and audit.replacement_ratio < 0.02
        and audit.private_use_ratio < 0.02
        and audit.letter_ratio >= 0.5
        and audit.plausible_word_ratio >= 0.6
        and audit.control_ratio < 0.01
        and audit.mixed_token_ratio < 0.03
    )
    # Text drawn as vector outlines: many glyph-sized paths, more than the extracted characters.
    vector_text = audit.glyph_like_paths >= 100 and audit.glyph_like_paths > audit.chars
    if vector_text:
        return "texte_vectorise", "vision"
    if audit.chars >= MIN_PAGE_CHARS and not good_text:
        return "texte_illisible", "vision"
    if audit.invisible_text_objects and audit.image_coverage >= 0.5:
        return "scan_avec_ocr_existant", "text_layer" if good_text else "vision"
    if good_text:
        if audit.image_coverage >= 0.25 or audit.path_objects >= 300:
            return "texte_et_figures", "text_layer (+ figures à décrire en option)"
        return "texte", "text_layer"
    if audit.image_coverage >= 0.5:
        return "scan", "vision"
    if audit.image_coverage >= 0.1 or audit.path_objects >= 30:
        return "figure_ou_peu_de_texte", "vision"
    if audit.chars == 0 and audit.path_objects == 0 and audit.image_objects == 0:
        return "page_vide", "skip"
    # A short page with nothing drawn (a slide title, a section page): its text is complete.
    return "texte_court", "text_layer"


def audit_pdf(path: Path, render_dpi: float | None) -> list[PageAudit]:
    pdf = pdfium.PdfDocument(path)
    audits: list[PageAudit] = []
    try:
        for index in range(len(pdf)):
            page = pdf[index]
            started = time.perf_counter()
            textpage = page.get_textpage()
            text = textpage.get_text_bounded()
            textpage.close()
            extract_ms = (time.perf_counter() - started) * 1000
            width, height = page.get_size()
            page_area = max(width * height, 1.0)
            counts = {"text": 0, "invisible": 0, "path": 0, "image": 0, "form": 0}
            image_area = 0.0
            glyph_like = 0
            fonts: set[str] = set()
            for obj in page.get_objects(max_depth=15):
                kind = obj.type
                if kind == raw.FPDF_PAGEOBJ_TEXT:
                    counts["text"] += 1
                    mode = raw.FPDFTextObj_GetTextRenderMode(obj.raw)
                    if mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
                        counts["invisible"] += 1
                    if len(fonts) < 8:
                        fonts.add(_font_name(obj))
                elif kind == raw.FPDF_PAGEOBJ_PATH:
                    counts["path"] += 1
                    left, bottom, right, top = obj.get_bounds()
                    # A glyph drawn as a path is small: at most ~24 pt high and wide.
                    if 0 < top - bottom <= 24 and 0 < right - left <= 24:
                        glyph_like += 1
                elif kind == raw.FPDF_PAGEOBJ_IMAGE:
                    counts["image"] += 1
                    left, bottom, right, top = obj.get_bounds()
                    image_area += max(right - left, 0) * max(top - bottom, 0)
                elif kind == raw.FPDF_PAGEOBJ_FORM:
                    counts["form"] += 1
            replacement, private, letters, plausible = _text_quality(text)
            control, mixed = _damage_signals(text)
            audit = PageAudit(
                number=index + 1,
                rotation=page.get_rotation(),
                chars=sum(1 for c in text if not c.isspace()),
                text_objects=counts["text"],
                invisible_text_objects=counts["invisible"],
                path_objects=counts["path"],
                image_objects=counts["image"],
                form_objects=counts["form"],
                image_coverage=round(min(image_area / page_area, 1.0), 3),
                glyph_like_paths=glyph_like,
                fonts=sorted(fonts),
                replacement_ratio=round(replacement, 3),
                private_use_ratio=round(private, 3),
                letter_ratio=round(letters, 3),
                plausible_word_ratio=round(plausible, 3),
                control_ratio=round(control, 3),
                mixed_token_ratio=round(mixed, 3),
                extract_ms=round(extract_ms, 1),
            )
            if render_dpi:
                started = time.perf_counter()
                bitmap = page.render(scale=render_dpi / 72)
                image = bitmap.to_pil()
                audit.render_ms = round((time.perf_counter() - started) * 1000, 1)
                audit.render_px = image.size
                buffer = io.BytesIO()
                image.convert("RGB").save(buffer, format="JPEG", quality=85)
                audit.jpeg_kb = round(len(buffer.getvalue()) / 1024, 1)
            audit.kind, audit.route = classify(audit)
            audits.append(audit)
            page.close()
    finally:
        pdf.close()
    return audits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--render-dpi", type=float, default=None, help="also time a render")
    args = parser.parse_args()
    audits = audit_pdf(args.pdf, args.render_dpi)
    if args.json:
        print(json.dumps([asdict(a) for a in audits], ensure_ascii=False, indent=2))
        return 0
    header = (
        "page rot chars txt inv paths glyph imgs img% repl pua ctrl mixte lettres mots_ok"
        " type -> route"
    )
    print(header)
    for a in audits:
        print(
            f"{a.number:>4} {a.rotation:>3} {a.chars:>5} {a.text_objects:>3} "
            f"{a.invisible_text_objects:>3} {a.path_objects:>5} {a.glyph_like_paths:>5} "
            f"{a.image_objects:>4} {a.image_coverage * 100:>4.0f} "
            f"{a.replacement_ratio:>4.2f} {a.private_use_ratio:>4.2f} "
            f"{a.control_ratio:>4.2f} {a.mixed_token_ratio:>5.2f} "
            f"{a.letter_ratio:>7.2f} {a.plausible_word_ratio:>7.2f} {a.kind} -> {a.route}"
        )
        if a.fonts:
            print(f"     polices : {', '.join(a.fonts)}")
        if a.render_ms is not None:
            print(f"     rendu {a.render_px} en {a.render_ms} ms, JPEG {a.jpeg_kb} Ko")
    return 0


if __name__ == "__main__":
    sys.exit(main())
