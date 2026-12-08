"""A three-passage document and a precheck runner, shared by the precheck tests."""

from typing import Any

from quiztonic.domain.document import Document, DocumentStats, Page, Passage, Section
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import Failure, precheck
from quiztonic.generation.planner import Slot
from quiztonic.generation.schemas import CandidateQuestion

P1 = "La mitochondrie produit l'essentiel de l'énergie de la cellule sous forme d'ATP."
P2 = "Le noyau contient l'ADN et il dirige la plupart des activités de la cellule."
P3 = "Le ribosome assemble les protéines à partir des acides aminés dans le cytoplasme."
TEXT = f"{P1}\n\n{P2}\n\n{P3}"
ALL = {"p-0001", "p-0002", "p-0003"}


def make_doc() -> Document:
    s2 = len(P1) + 2
    s3 = s2 + len(P2) + 2
    spans = [(0, len(P1)), (s2, s2 + len(P2)), (s3, len(TEXT))]
    return Document(
        text=TEXT,
        source_type="pdf",
        pages=[
            Page(number=1, start=0, end=s3, origin="text_layer"),
            Page(number=2, start=s3, end=len(TEXT), origin="ocr"),
        ],
        sections=[Section(id="s-1", title=None, level=1, start=0, end=len(TEXT))],
        passages=[
            Passage(
                id=f"p-{i:04d}",
                start=a,
                end=b,
                page_start=1,
                page_end=1,
                section_id="s-1",
                origin="ocr" if i == 3 else "text_layer",
            )
            for i, (a, b) in enumerate(spans, start=1)
        ],
        language="fr",
        fingerprint="x",
        stats=DocumentStats(pages=2, chars=len(TEXT), skipped_pages=[]),
    )


SLOT_SINGLE = Slot(id="s-01", zone_id=0, difficulty="easy", type="single")


def run_checks(
    q: CandidateQuestion, doc: Document, *, slot: Slot = SLOT_SINGLE, **kw: Any
) -> list[Citation] | Failure:
    """``precheck`` of ``q`` on ``doc``, every passage allowed and in focus, in French."""
    args: dict[str, Any] = {"allowed_ids": ALL, "focus_ids": ALL, "language": "fr"} | kw
    return precheck(q, slot=slot, document=doc, **args)


SLOT_HARD = Slot(id="s-03", zone_id=0, difficulty="hard", type="single")


def overlapping(doc: Document) -> Document:
    """``doc`` with p-0001 reaching into p-0002, as neighbours of one section do (§4.4)."""
    first, second, third = doc.passages
    widened = first.model_copy(update={"end": second.start + 10})
    return doc.model_copy(update={"passages": [widened, second, third]})
