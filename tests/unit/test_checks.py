from collections.abc import Callable

import pytest

from quiztonic.domain.document import Document, DocumentStats, Page, Passage, Section
from quiztonic.generation.checks import Failure, precheck
from quiztonic.generation.planner import Slot
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion

P1 = "La mitochondrie produit l'essentiel de l'énergie de la cellule sous forme d'ATP."
P2 = "Le noyau contient l'ADN et il dirige la plupart des activités de la cellule."
P3 = "Le ribosome assemble les protéines à partir des acides aminés dans le cytoplasme."
TEXT = f"{P1}\n\n{P2}\n\n{P3}"
ALL = {"p-0001", "p-0002", "p-0003"}


def _make_doc() -> Document:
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


@pytest.fixture
def doc() -> Document:
    return _make_doc()


SLOT_SINGLE = Slot(id="s-01", zone_id=0, difficulty="easy", type="single")
SLOT_MULTI = Slot(id="s-02", zone_id=0, difficulty="easy", type="multiple")


def valid_single() -> CandidateQuestion:
    return CandidateQuestion(
        type="single",
        stem="Quel organite produit l'énergie de la cellule ?",
        options=["La mitochondrie", "Le noyau", "Le ribosome", "La membrane"],
        correct_indices=[0],
        explanation="Voir le texte.",
        citations=[
            CandidateCitation(
                passage_id="p-0001",
                quote="produit  l'essentiel de l'énergie\nde la cellule",
                supports_options=[0],
            )
        ],
    )


def valid_multi() -> CandidateQuestion:
    return valid_single().model_copy(
        update={
            "type": "multiple",
            "correct_indices": [0, 2],
            "citations": [
                CandidateCitation(
                    passage_id="p-0001", quote="La mitochondrie produit", supports_options=[0]
                ),
                CandidateCitation(
                    passage_id="p-0003", quote="Le ribosome assemble", supports_options=[2]
                ),
            ],
        }
    )


def run(q: CandidateQuestion, doc: Document, *, slot: Slot = SLOT_SINGLE, **kw):  # type: ignore[no-untyped-def]
    args = {"allowed_ids": ALL, "focus_ids": ALL, "language": "fr"} | kw
    return precheck(q, slot=slot, document=doc, **args)


def test_precheck_accepts_and_resolves_citation(doc: Document) -> None:
    cits = run(valid_single(), doc)
    assert isinstance(cits, list)
    c = cits[0]
    assert c.page == 1
    assert doc.text[c.char_start : c.char_end] == c.quote
    assert c.quote == "produit l'essentiel de l'énergie de la cellule"
    assert c.origin == "text_layer"
    assert c.supports_options == [0]


def test_resolved_citation_uses_passage_offset_page_and_origin(doc: Document) -> None:
    q = valid_single().model_copy(
        update={
            "citations": [
                CandidateCitation(
                    passage_id="p-0003", quote="Le ribosome assemble", supports_options=[0]
                )
            ]
        }
    )
    cits = run(q, doc)
    assert isinstance(cits, list)
    assert cits[0].char_start == TEXT.index("Le ribosome")
    assert cits[0].page == 2
    assert cits[0].origin == "ocr"


def _with_quote(q: CandidateQuestion, quote: str) -> CandidateQuestion:
    c = q.citations[0].model_copy(update={"quote": quote})
    return q.model_copy(update={"citations": [c]})


def _with_passage(q: CandidateQuestion, pid: str) -> CandidateQuestion:
    c = q.citations[0].model_copy(update={"passage_id": pid})
    return q.model_copy(update={"citations": [c]})


def _with_supports(q: CandidateQuestion, supports: list[int]) -> CandidateQuestion:
    c = q.citations[0].model_copy(update={"supports_options": supports})
    return q.model_copy(update={"citations": [c]})


def _in_english(q: CandidateQuestion) -> CandidateQuestion:
    return q.model_copy(
        update={
            "stem": "Which organelle produces most of the energy that the cell needs?",
            "options": ["The mitochondrion", "The nucleus", "The ribosome", "The membrane"],
        }
    )


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda q: q.model_copy(update={"options": ["A", "A", "B", "C"]}), "options_invalid"),
        (lambda q: q.model_copy(update={"options": ["A", " a ", "B", "C"]}), "options_invalid"),
        (lambda q: q.model_copy(update={"options": ["A", "B", "C"]}), "options_invalid"),
        (lambda q: q.model_copy(update={"options": ["A", "B", "C", "  "]}), "options_invalid"),
        (lambda q: q.model_copy(update={"correct_indices": [0, 1]}), "key_invalid"),
        (lambda q: q.model_copy(update={"correct_indices": [4]}), "key_invalid"),
        (lambda q: q.model_copy(update={"correct_indices": []}), "key_invalid"),
        (lambda q: q.model_copy(update={"type": "multiple"}), "key_invalid"),
        (lambda q: _with_supports(q, [0, 7]), "key_invalid"),
        (lambda q: _with_quote(q, "phrase absente du document"), "citation_not_found"),
        (lambda q: _with_quote(q, "   "), "citation_not_found"),
        (lambda q: _with_quote(q, "Le ribosome assemble"), "citation_not_found"),
        (lambda q: _with_passage(q, "p-9999"), "citation_not_found"),
        (lambda q: _with_supports(q, []), "answer_unsupported"),
        (lambda q: q.model_copy(update={"citations": []}), "answer_unsupported"),
        (lambda q: _with_supports(q, [1]), "answer_unsupported"),
        (_in_english, "wrong_language"),
    ],
)
def test_precheck_failures(
    doc: Document,
    mutate: Callable[[CandidateQuestion], CandidateQuestion],
    code: str,
) -> None:
    result = run(mutate(valid_single()), doc)
    assert isinstance(result, Failure)
    assert result.code == code
    assert result.detail


def test_failure_detail_names_the_offender(doc: Document) -> None:
    result = run(_with_passage(valid_single(), "p-9999"), doc)
    assert isinstance(result, Failure)
    assert "p-9999" in result.detail


def test_first_failure_wins(doc: Document) -> None:
    q = valid_single().model_copy(update={"options": ["A", "A", "B", "C"], "correct_indices": [9]})
    result = run(q, doc)
    assert isinstance(result, Failure)
    assert result.code == "options_invalid"


def test_multiple_requires_two_correct_and_one_wrong(doc: Document) -> None:
    for bad in ([0, 1, 2, 3], [0]):
        result = run(
            valid_multi().model_copy(update={"correct_indices": bad}), doc, slot=SLOT_MULTI
        )
        assert isinstance(result, Failure)
        assert result.code == "key_invalid"
    assert isinstance(run(valid_multi(), doc, slot=SLOT_MULTI), list)


def test_precheck_out_of_focus(doc: Document) -> None:
    result = run(valid_single(), doc, focus_ids={"p-0002"})
    assert isinstance(result, Failure)
    assert result.code == "citation_out_of_focus"


def test_passage_not_allowed_is_not_found(doc: Document) -> None:
    result = run(valid_single(), doc, allowed_ids={"p-0002"})
    assert isinstance(result, Failure)
    assert result.code == "citation_not_found"


def test_language_check_skipped_when_none(doc: Document) -> None:
    assert isinstance(run(_in_english(valid_single()), doc, language=None), list)
