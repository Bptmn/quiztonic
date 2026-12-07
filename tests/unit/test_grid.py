"""Grid precheck of hard questions (setting ``hard_grid``, DESIGN C-new)."""

from typing import Any

from quiztonic.domain.document import Document
from quiztonic.domain.quiz import Citation
from quiztonic.generation.checks import Failure
from quiztonic.generation.grid import hard_grid
from quiztonic.generation.schemas import (
    CandidateCitation,
    CandidateQuestion,
    GridFact,
    HardCandidateQuestion,
    PlannedDistractor,
)
from tests.unit.test_checks import SLOT_HARD, _make_doc, _overlapping, run

KEY = "L'ATP produite sert à assembler les protéines"
CROSSED_A = "L'ATP produite sert à copier l'ADN"  # agrees with fact A, wrong by fact B
CROSSED_B = "Les acides aminés servent à assembler les protéines"  # agrees with B, wrong by A
BOTH = "Les acides aminés servent à copier l'ADN"


def _cite(passage_id: str, quote: str, supports: int) -> CandidateCitation:
    return CandidateCitation(passage_id=passage_id, quote=quote, supports_options=[supports])


def _entry(option: str, by_a: bool, by_b: bool) -> PlannedDistractor:
    return PlannedDistractor(option=option, ruled_out_by_fact_a=by_a, ruled_out_by_fact_b=by_b)


def _grid(**overrides: Any) -> HardCandidateQuestion:
    fields: dict[str, Any] = {
        "fact_a": GridFact(passage_id="p-0001", fact="La mitochondrie produit l'ATP."),
        "fact_b": GridFact(passage_id="p-0003", fact="Le ribosome assemble les protéines."),
        "bridge": "L'énergie de la mitochondrie alimente le ribosome.",
        "distractor_plan": [
            _entry(CROSSED_A, False, True),
            _entry(CROSSED_B, True, False),
            _entry(BOTH, True, True),
        ],
        "type": "single",
        "stem": "À quoi sert l'énergie produite dans la cellule ?",
        "options": [KEY, CROSSED_A, CROSSED_B, BOTH],
        "correct_indices": [0],
        "explanation": "La mitochondrie produit l'ATP ; le ribosome assemble les protéines.",
        "citations": [
            _cite("p-0001", "La mitochondrie produit", 0),
            _cite("p-0003", "Le ribosome assemble", 0),
        ],
    }
    return HardCandidateQuestion(**{**fields, **overrides})


def _check(candidate: CandidateQuestion, doc: Document | None = None) -> Failure | None:
    document = doc or _make_doc()
    citations = run(candidate, document, slot=SLOT_HARD)
    assert isinstance(citations, list), citations  # every case passes the ordinary prechecks
    assert all(isinstance(c, Citation) for c in citations)
    return hard_grid(candidate, document, citations)


def _plan(*flags: tuple[bool, bool]) -> list[PlannedDistractor]:
    return [
        _entry(text, a, b) for text, (a, b) in zip((CROSSED_A, CROSSED_B, BOTH), flags, strict=True)
    ]


def test_a_crossed_grid_passes() -> None:
    assert _check(_grid()) is None


def test_a_chain_grid_where_no_fact_alone_rules_a_distractor_out_passes() -> None:
    plan = _plan((False, False), (False, False), (True, True))
    assert _check(_grid(distractor_plan=plan)) is None


def test_a_candidate_without_its_grid_is_refused() -> None:
    fields = set(CandidateQuestion.model_fields)
    plain = CandidateQuestion.model_validate(_grid().model_dump(include=fields))
    failure = _check(plain)
    assert failure is not None and failure.code == "hard_grid"
    assert "starts with its grid" in failure.detail


def test_fact_a_alone_ruling_out_every_distractor_is_refused() -> None:
    failure = _check(_grid(distractor_plan=_plan((True, True), (True, False), (True, True))))
    assert failure is not None and failure.code == "hard_grid"
    assert "fact A alone rules out every distractor" in failure.detail


def test_fact_b_alone_ruling_out_every_distractor_is_refused() -> None:
    failure = _check(_grid(distractor_plan=_plan((False, True), (True, True), (True, True))))
    assert failure is not None and "fact B alone rules out every distractor" in failure.detail


def test_facts_from_overlapping_neighbours_are_refused() -> None:
    fact_b = GridFact(passage_id="p-0002", fact="Le noyau contient l'ADN.")
    citations = [
        _cite("p-0001", "La mitochondrie produit", 0),
        _cite("p-0003", "Le ribosome assemble", 0),
        _cite("p-0002", "Le noyau contient", 0),
    ]
    candidate = _grid(fact_b=fact_b, citations=citations)
    assert _check(candidate) is None  # p-0001 and p-0002 are distinct in the plain document
    failure = _check(candidate, _overlapping(_make_doc()))
    assert failure is not None and "overlapping neighbours" in failure.detail


def test_a_fact_whose_passage_is_not_cited_for_the_key_is_refused() -> None:
    citations = [
        _cite("p-0001", "La mitochondrie produit", 0),
        _cite("p-0002", "Le noyau contient", 0),
        _cite("p-0003", "Le ribosome assemble", 2),
    ]
    failure = _check(_grid(citations=citations))
    assert failure is not None and "p-0003 is not" in failure.detail


def test_an_unknown_grid_passage_is_refused() -> None:
    failure = _check(_grid(fact_b=GridFact(passage_id="p-0099", fact="?")))
    assert failure is not None and "does not exist (p-0099)" in failure.detail


def test_a_plan_that_does_not_match_the_distractors_is_refused() -> None:
    plan = _plan((False, True), (True, False), (True, True))
    plan[2] = plan[2].model_copy(update={"option": "Une autre réponse"})
    failure = _check(_grid(distractor_plan=plan))
    assert failure is not None and "exact text as in the options" in failure.detail
    # Case and spacing do not matter; a missing entry does.
    loose = _plan((False, True), (True, False), (True, True))
    loose[0] = loose[0].model_copy(update={"option": "  " + CROSSED_A.upper()})
    assert _check(_grid(distractor_plan=loose)) is None
    failure = _check(_grid(distractor_plan=_plan((False, True), (True, False), (True, True))[:2]))
    assert failure is not None and failure.code == "hard_grid"


def test_the_grid_comes_first_in_the_schema() -> None:
    properties = list(HardCandidateQuestion.model_json_schema()["properties"])
    assert properties[:4] == ["fact_a", "fact_b", "bridge", "distractor_plan"]
    assert properties[4:] == list(CandidateQuestion.model_fields)
