from collections.abc import Callable

import pytest

from quiztonic.domain.document import (
    Chapter,
    CueSpan,
    Document,
    DocumentStats,
    Page,
    Passage,
    Section,
)
from quiztonic.generation.checks import (
    Failure,
    answer_passage_count,
    copied_run,
    inverted_stem,
    key_length_cue,
    key_passage_ids,
    precheck,
)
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


def test_citations_say_when_in_a_video_and_in_which_chapter_of_a_book(doc: Document) -> None:
    # F-41: the cue holding the quote's first character gives the time, the nearest heading
    # above it the chapter; both stay None for a source without them.
    s2 = TEXT.index(P2)
    timed = doc.model_copy(
        update={
            "cues": [
                CueSpan(start=0, end=10, time_ms=1_500),
                CueSpan(start=10, end=s2, time_ms=62_000),
            ],
            "chapters": [Chapter(title="Les organites", start=0, end=s2)],
        }
    )
    cits = run(valid_single(), timed)
    assert isinstance(cits, list)
    assert (cits[0].timestamp, cits[0].chapter) == ("00:01:02.000", "Les organites")
    plain = run(valid_single(), doc)
    assert isinstance(plain, list)
    assert (plain[0].timestamp, plain[0].chapter) == (None, None)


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
    ids=[
        "duplicate-option",
        "duplicate-option-up-to-case-and-spaces",
        "three-options",
        "blank-option",
        "two-keys-on-a-single-answer",
        "key-out-of-range",
        "no-key",
        "multiple-answers-with-one-key",
        "support-out-of-range",
        "quote-not-in-the-document",
        "blank-quote",
        "quote-from-another-passage",
        "unknown-passage",
        "citation-supports-nothing",
        "no-citation",
        "citation-supports-a-distractor",
        "english-question-for-a-french-quiz",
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


# --- inverted stems --------------------------------------------------------------------------

INVERTED_STEMS = [
    # French: negated selector, false statement, least likely, exception.
    "Laquelle de ces affirmations sur la photosynthèse n'est pas exacte ?",
    "Lequel des éléments suivants ne fait pas partie du cycle de l'eau ?",
    "Parmi ces propositions, laquelle n'est pas mentionnée comme une cause de la Révolution ?",
    "Quelle proposition ne correspond pas au rôle des mitochondries ?",
    "Lesquelles de ces planètes ne sont pas rocheuses ?",
    "Quel organe n\N{RIGHT SINGLE QUOTATION MARK}intervient jamais dans la digestion ?",
    "Laquelle de ces molécules la plante ne produit-elle pas ?",
    "Parmi les éléments suivants, lequel un notaire n'est-il pas qualifié pour constater ?",
    "Quelle information à propos de la collision n'est pas encore certaine ?",
    "Qu'est-ce qui n'est pas inclus dans la loi signée par le gouverneur ?",
    "Quelle affirmation est fausse concernant les volcans ?",
    "Quelle est l'affirmation inexacte au sujet de l'imprimerie ?",
    "Selon les observations décrites, quelle hypothèse est la moins probable ?",
    "Quel scénario est le moins plausible pour expliquer la formation des nuages ?",
    "Quelle caractéristique les clients seraient-ils les moins enclins à privilégier ?",
    "Où un observatoire a-t-il le moins de chances de se trouver ?",
    "Toutes ces propositions décrivent la digestion, sauf une. Laquelle ?",
    "Les châteaux forts possédaient tous ces éléments, à l'exception de :",
    # English.
    "Which of the following is NOT a function of the mitochondria?",
    "Which planets aren't rocky?",
    "What isn\N{RIGHT SINGLE QUOTATION MARK}t a part of the bill signed by the governor?",
    "Which scientist never accepted the heliocentric model?",
    "Which of the following cannot be inferred from the experiment?",
    "What does not happen during condensation?",
    "What did Gutenberg not invent?",
    "What will the U.N.'s global warming fund not be used for?",
    "Who did not continue running after the results of the caucus?",
    "Which statement about volcanoes is false?",
    "Which is the incorrect statement about Gutenberg's press?",
    "Which of these outcomes is least likely, given the described experiment?",
    "All of the following were causes of the French Revolution EXCEPT:",
]

LEGITIMATE_STEMS = [
    # A negation inside a cause, condition or consequence question.
    "Pourquoi le plastique ne laisse-t-il pas passer le courant électrique ?",
    "Que se passe-t-il lorsqu'une plante ne reçoit plus de lumière ?",
    "Quelle est la raison pour laquelle la lave ne refroidit pas immédiatement ?",
    "Pour quelle raison l'ADN ne quitte-t-il jamais le noyau ?",
    "Dans quel cas une éruption n'est-elle pas explosive ?",
    "Quel phénomène explique que les isolants ne conduisent pas le courant ?",
    "Quelle conséquence a le fait que la Terre ne soit pas plate ?",
    "Quelle propriété permet au plastique de ne pas conduire le courant ?",
    "Quel rôle jouent les douves, qui ne gèlent pas en hiver ?",
    "Pourquoi le cycle de Calvin, qui n'a pas besoin de lumière, s'arrête-t-il la nuit ?",
    "Un webmestre n'a pas accès au serveur. Quelle solution convient, et pourquoi les autres "
    "ne conviennent-elles pas ?",
    "Why can't mRNA change a person's DNA?",
    "What happens when a cell does not receive enough oxygen?",
    "What is the main reason the lava does not cool immediately?",
    "Under what conditions does a volcano not erupt explosively?",
    "Which factor explains why insulators do not conduct current?",
    "Why do killed-pathogen vaccines, which cannot multiply in the body, need several doses?",
    "Which statement best describes what this plate boundary allows and does not allow?",
    "In which case does the plant not perform photosynthesis?",
    # "ne... que" means "only"; a factual superlative is not a judgement.
    "Quelle proposition n'est vraie que pour les cellules végétales ?",
    "Quelle planète est la moins dense du système solaire ?",
    "Quel pays compte le moins d'habitants ?",
    "Which planet is the least dense in the solar system?",
    "Which airline alliance covers the least amount of ocean crossings?",
    # "qui" after a comma is a relative pronoun, even at the end of the stem.
    "Si la photosynthèse cessait, quelle conséquence toucherait les animaux, qui ne fabriquent "
    "pas leur matière organique ?",
    # "Except" or "sauf" that is not "all but one".
    "À l'exception de l'Antarctique, quel continent compte le plus de volcans actifs ?",
    "Except for Antarctica, which continent has the most active volcanoes?",
    "Un intrus modifie les journaux d'événements : quelle mesure le détecte le plus tôt ?",
    # Ordinary stems.
    "Quelle affirmation est exacte ?",
    "Parmi ces propositions, laquelle reste vraie ?",
    "Which misconception about the climate does the course correct?",
]


@pytest.mark.parametrize("stem", INVERTED_STEMS)
def test_inverted_stems_are_rejected(doc: Document, stem: str) -> None:
    assert inverted_stem(stem) is not None
    result = run(valid_single().model_copy(update={"stem": stem}), doc, language=None)
    assert isinstance(result, Failure)
    assert result.code == "negated_stem"
    assert "ask for what is true" in result.detail


@pytest.mark.parametrize("stem", LEGITIMATE_STEMS)
def test_legitimate_negations_and_superlatives_pass(stem: str) -> None:
    assert inverted_stem(stem) is None


def test_inverted_stem_names_its_reason() -> None:
    assert inverted_stem("Lequel n'est pas un gaz ?") == "negation"
    assert inverted_stem("Which answer is false?") == "false"
    assert inverted_stem("Quelle issue est la moins probable ?") == "least"
    assert inverted_stem("All of these are mammals except which one?") == "exception"


def test_stem_check_runs_before_the_citations(doc: Document) -> None:
    q = _with_passage(valid_single(), "p-9999").model_copy(
        update={"stem": "Laquelle de ces structures ne produit pas d'énergie ?"}
    )
    result = run(q, doc)
    assert isinstance(result, Failure) and result.code == "negated_stem"


# --- key length cue (DESIGN C-43) ------------------------------------------------------------


def _with_options(options: list[str], key: int = 0) -> CandidateQuestion:
    return valid_single().model_copy(update={"options": options, "correct_indices": [key]})


@pytest.mark.parametrize(
    ("options", "flagged"),
    [
        # 10 characters and 10 % longer than every distractor: flagged.
        (["a" * 50, "b" * 40, "c" * 38, "d" * 30], True),
        (["a" * 22, "b" * 12, "c" * 12, "d" * 12], True),
        # 9 characters longer only, or 10 characters but under 10 % on long options.
        (["a" * 49, "b" * 40, "c" * 38, "d" * 30], False),
        (["a" * 210, "b" * 200, "c" * 190, "d" * 180], False),
        # A distractor as long as the key, or longer: no cue on the key.
        (["a" * 50, "b" * 50, "c" * 20, "d" * 20], False),
        (["a" * 20, "b" * 60, "c" * 20, "d" * 20], False),
    ],
)
def test_key_length_cue(options: list[str], flagged: bool) -> None:
    failure = key_length_cue(_with_options(options))
    assert (failure is not None) is flagged
    if failure is not None:
        assert failure.code == "length_cue" and str(len(options[0])) in failure.detail


def test_key_length_cue_counts_visible_characters_and_the_key_only() -> None:
    padded = ["a" * 15 + " " * 10, "b" * 12, "c" * 12, "d" * 12]  # 15 characters once collapsed
    assert key_length_cue(_with_options(padded)) is None
    assert key_length_cue(_with_options(["a" * 22, "b" * 12, "c" * 12, "d" * 12], 1)) is None


def test_key_length_cue_ignores_multiple_questions() -> None:
    question = valid_multi().model_copy(
        update={"options": ["a" * 60, "b" * 10, "c" * 60, "d" * 10]}
    )
    assert key_length_cue(question) is None


def test_precheck_runs_the_key_length_check_only_when_asked(doc: Document) -> None:
    long_key = valid_single().model_copy(
        update={
            "options": [
                "La mitochondrie, qui produit l'essentiel de l'ATP",
                "Le noyau",
                "Le ribosome",
                "La membrane",
            ]
        }
    )
    assert not isinstance(run(long_key, doc), Failure)
    failure = run(long_key, doc, key_length_check=True)
    assert isinstance(failure, Failure) and failure.code == "length_cue"
    assert not isinstance(run(valid_single(), doc, key_length_check=True), Failure)


def test_precheck_widens_quotes_to_their_sentence_only_when_asked(doc: Document) -> None:
    plain = run(valid_single(), doc)
    assert isinstance(plain, list)
    assert plain[0].quote == "produit l'essentiel de l'énergie de la cellule"
    widened = run(valid_single(), doc, quote_extension="sentence")
    assert isinstance(widened, list)
    (citation,) = widened
    assert citation.quote == P1
    assert (citation.char_start, citation.char_end) == (0, len(P1))
    assert doc.text[citation.char_start : citation.char_end] == citation.quote


def test_precheck_merges_quotes_that_widen_to_the_same_sentence(doc: Document) -> None:
    q = valid_multi().model_copy(
        update={
            "citations": [
                CandidateCitation(
                    passage_id="p-0001", quote="La mitochondrie produit", supports_options=[0]
                ),
                CandidateCitation(
                    passage_id="p-0001", quote="sous forme d'ATP", supports_options=[2]
                ),
            ]
        }
    )
    plain = run(q, doc, slot=SLOT_MULTI)
    assert isinstance(plain, list) and len(plain) == 2
    widened = run(q, doc, slot=SLOT_MULTI, quote_extension="sentence")
    assert isinstance(widened, list)
    (citation,) = widened
    assert citation.quote == P1
    assert citation.supports_options == [0, 2]


def test_precheck_never_widens_past_the_section(doc: Document) -> None:
    sections = [
        Section(id="s-1", title=None, level=1, start=0, end=len(P1) + 2),
        Section(id="s-2", title=None, level=1, start=len(P1) + 2, end=len(TEXT)),
    ]
    passages = [
        p.model_copy(update={"section_id": "s-1" if p.id == "p-0001" else "s-2"})
        for p in doc.passages
    ]
    split = doc.model_copy(update={"sections": sections, "passages": passages})
    q = valid_single().model_copy(
        update={
            "citations": [
                CandidateCitation(
                    passage_id="p-0002", quote="Le noyau contient", supports_options=[0]
                )
            ]
        }
    )
    widened = run(q, split, quote_extension="sentence_next")
    assert isinstance(widened, list)
    assert widened[0].quote == P2


# --- difficulty features (DESIGN C-48) -------------------------------------------------------

SLOT_HARD = Slot(id="s-03", zone_id=0, difficulty="hard", type="single")


def _hard(citations: list[tuple[str, str, list[int]]]) -> CandidateQuestion:
    return valid_single().model_copy(
        update={
            "citations": [
                CandidateCitation(passage_id=pid, quote=quote, supports_options=supports)
                for pid, quote, supports in citations
            ]
        }
    )


def _overlapping(doc: Document) -> Document:
    """``doc`` with p-0001 reaching into p-0002, as neighbours of one section do (§4.4)."""
    first, second, third = doc.passages
    widened = first.model_copy(update={"end": second.start + 10})
    return doc.model_copy(update={"passages": [widened, second, third]})


def test_hard_question_citing_two_distinct_passages_passes(doc: Document) -> None:
    candidate = _hard(
        [("p-0001", "La mitochondrie produit", [0]), ("p-0003", "Le ribosome assemble", [0])]
    )
    assert not isinstance(run(candidate, doc, slot=SLOT_HARD), Failure)


def test_hard_question_citing_one_passage_is_refused_with_a_retry_message(doc: Document) -> None:
    candidate = _hard(
        [("p-0001", "La mitochondrie produit", [0]), ("p-0001", "l'essentiel de l'énergie", [0])]
    )
    failure = run(candidate, doc, slot=SLOT_HARD)
    assert isinstance(failure, Failure) and failure.code == "hard_one_passage"
    assert "(p-0001)" in failure.detail
    assert "a related passage, or a main passage that is not its neighbour" in failure.detail
    # The same question is fine at another level: the check is the hard level's only.
    medium = Slot(id="s-04", zone_id=0, difficulty="medium", type="single")
    assert not isinstance(run(candidate, doc, slot=medium), Failure)


def test_overlapping_neighbours_count_as_one_passage(doc: Document) -> None:
    candidate = _hard(
        [("p-0001", "La mitochondrie produit", [0]), ("p-0002", "Le noyau contient", [0])]
    )
    assert not isinstance(run(candidate, doc, slot=SLOT_HARD), Failure)
    failure = run(candidate, _overlapping(doc), slot=SLOT_HARD)
    assert isinstance(failure, Failure) and failure.code == "hard_one_passage"


def test_a_quote_that_supports_only_a_distractor_does_not_count(doc: Document) -> None:
    candidate = _hard(
        [("p-0001", "La mitochondrie produit", [0]), ("p-0003", "Le ribosome assemble", [2])]
    )
    failure = run(candidate, doc, slot=SLOT_HARD)
    assert isinstance(failure, Failure) and failure.code == "hard_one_passage"


def test_answer_passage_count_counts_distinct_passages_behind_the_key(doc: Document) -> None:
    pairs = [("p-0001", [0]), ("p-0002", [0]), ("p-0003", [1])]
    assert answer_passage_count(doc, pairs, [0]) == 2
    assert answer_passage_count(_overlapping(doc), pairs, [0]) == 1
    assert answer_passage_count(doc, pairs, [0, 1]) == 3
    assert key_passage_ids(pairs, [1]) == ["p-0003"]


@pytest.mark.parametrize(
    ("text", "source", "run_length"),
    [
        # "-t-il" breaks the run: "le noyau dirige", then "la cellule".
        ("Pourquoi le noyau dirige-t-il la cellule ?", "Le noyau dirige la cellule.", 3),
        (
            "Quel organite assure la synthèse des protéines ?",
            "Le ribosome assemble les protéines.",
            1,
        ),
        ("La mitochondrie produit l'essentiel de l'énergie", P1, 8),  # "l'" is a word
        # Names and numbers are exempt: they neither count nor break the run.
        ("En 1789, Louis XVI convoque les états", "En 1789 Louis XVI convoque les états.", 4),
        ("Aucun mot commun ici", "Le ribosome assemble les protéines.", 0),
    ],
)
def test_copied_run_counts_consecutive_copied_words(
    text: str, source: str, run_length: int
) -> None:
    assert copied_run(text, [source]) == run_length


def test_copied_run_takes_the_best_source_and_folds_case_and_accents() -> None:
    assert copied_run("le NOYAU contient l'adn", ["sans rapport", "Le noyau contient l'ADN"]) == 4
    assert copied_run("energie de la cellule", ["l'énergie de la cellule"]) == 4
