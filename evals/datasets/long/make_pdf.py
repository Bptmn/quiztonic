"""Build the PDF document of the ``long`` suite from ``pdf_sources/thiers_revolution.txt``.

Usage (from the repository root): ``uv run python evals/datasets/long/make_pdf.py``.
Same layout as ``evals/datasets/mini/make_pdfs.py``: deterministic output (``invariant=1``),
lines starting with ``# `` become headings, the first line of the source is the title and the
second the licence note.
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

HERE = Path(__file__).parent
DOCUMENTS = {"thiers_revolution.txt": "thiers_revolution.pdf"}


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
        author="Adolphe Thiers",
        invariant=1,
    )
    doc.build(story)


def main() -> None:
    for source_name, target_name in DOCUMENTS.items():
        build(HERE / "pdf_sources" / source_name, HERE / target_name)
        print(f"wrote {target_name}")


if __name__ == "__main__":
    main()
