"""Rebuild the two PDF documents of the former ``mini`` suite from their source texts.

Usage (from the repository root): ``uv run python evals/datasets/mini/make_pdfs.py OUT_DIR``.
The ``mini`` eval suite is retired (DESIGN C-37): its documents live on, byte for byte, in the
quality bench ``evals/datasets/bench-v1/documents/mini-*``, whose manifest names this script as
the maker of the PDFs. The script reads the source texts there and writes the PDFs to
``OUT_DIR``, never into the frozen folder. The output is deterministic (``invariant=1`` fixes
dates and the document id), so it matches the frozen PDFs. Lines starting with ``# `` become
headings; the first line of a source is the title and the second the licence note.
"""

import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

SOURCES = Path(__file__).resolve().parents[1] / "bench-v1" / "documents"
DOCUMENTS = {
    "mini-fr-photosynthese/photosynthese.txt": "photosynthese.pdf",
    "mini-en-vaccines/vaccins.txt": "vaccins.pdf",
}


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build(source: Path, target: Path) -> None:
    styles = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10.5, leading=14.5)
    story: list[Paragraph | Spacer] = []
    title, note, *rest = source.read_text(encoding="utf-8").strip().split("\n")
    story.append(Paragraph(_escape(title), styles["Title"]))
    story.append(Paragraph(_escape(note), styles["Italic"]))
    for block in "\n".join(rest).split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("# "):
            story.append(Spacer(1, 6))
            story.append(Paragraph(_escape(block[2:]), styles["Heading2"]))
        else:
            story.append(Paragraph(_escape(block), body))
    doc = SimpleDocTemplate(
        str(target),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.2 * cm,
        bottomMargin=2.2 * cm,
        title=title,
        author="QuizTonic",
        invariant=1,
    )
    doc.build(story)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(f"usage: {sys.argv[0]} OUT_DIR")
    out = Path(sys.argv[1]).resolve()
    if out == SOURCES.parent or SOURCES.parent in out.parents:
        sys.exit("refused: bench-v1 is frozen, write the PDFs elsewhere")
    out.mkdir(parents=True, exist_ok=True)
    for source_name, target_name in DOCUMENTS.items():
        build(SOURCES / source_name, out / target_name)
        print(f"wrote {out / target_name}")


if __name__ == "__main__":
    main()
