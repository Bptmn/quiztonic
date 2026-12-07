"""Which of PDFium's line breaks carry structure (docs/ingestion.md#normalization), on drawn-line
geometry."""

from quiztonic.ingestion.layout import Line, mark_line_breaks
from quiztonic.ingestion.normalize import LINE_BREAK, PARAGRAPH_BREAK

WRAP = "\r\n"
LEFT, RIGHT, SIZE, PITCH = 72.0, 522.0, 12.0, 14.0
CHAR = 6.0  # average glyph width at SIZE


def line(
    text: str, row: int, *, left: float = LEFT, right: float | None = None, **kw: float
) -> Line:
    """A drawn line on row ``row`` of a column; full width unless ``right`` is given."""
    baseline = kw.pop("baseline", 700.0 - row * PITCH)
    words = text.split()
    return Line(
        text="".join(words),
        left=left,
        right=RIGHT if right is None else right,
        baseline=baseline,
        end_baseline=kw.pop("end_baseline", baseline),
        size=kw.pop("size", SIZE),
        first_word=CHAR * len(words[0]),
    )


def breaks(lines: list[Line], texts: list[str]) -> list[str]:
    """The separator chosen for each line break of the page."""
    marked = mark_line_breaks(WRAP.join(texts), lines)
    found = []
    for text in texts[1:]:
        at = marked.index(text)
        found.append(marked[at - 2 : at] if marked[at - 2 : at] == WRAP else marked[at - 1])
        marked = marked[at:]
    return found


def check(rows: list[tuple[str, dict[str, float]]], expected: list[str]) -> None:
    texts = [text for text, _ in rows]
    lines = [line(text, row, **kw) for row, (text, kw) in enumerate(rows)]
    assert breaks(lines, texts) == expected


def test_wrapped_prose_is_joined():
    check(
        [
            ("La photosynthèse transforme la lumière en énergie chimique dans", {}),
            ("les chloroplastes, où la chlorophylle capte les photons et lance", {}),
            ("une suite de réactions.", {"right": 210}),
        ],
        [WRAP, WRAP],
    )


def test_line_that_leaves_room_for_the_next_word_is_kept_before_a_capital():
    # The right margin is the widest line of the block, here the third one.
    check(
        [
            ("Plan du cours", {"right": 150}),
            ("Chapitre 1 L'émergence du discours scientifique", {"right": 400}),
            ("La civilisation ionienne VIIIème au VIème siècle Thalès de Milet et", {}),
            ("Anaximène, Hérodote Vème siècle", {"right": 260}),
            ("Athènes Socrate (469-399) et Platon (427-348) la dialectique", {"right": 420}),
        ],
        [LINE_BREAK, LINE_BREAK, WRAP, LINE_BREAK],
    )


def test_balanced_ragged_line_that_goes_on_with_its_sentence_is_joined():
    # Layout tools balance ragged lines: "des" would fit, yet the sentence goes on.
    check(
        [("La rapidité est au cœur de la dynamique", {"right": 470}), ("des start-up.", {})],
        [WRAP],
    )


def test_very_short_line_is_kept_even_before_a_lowercase_word():
    check([("Guide", {"right": 120}), ("de cybersécurité à l'usage", {"right": 300})], [LINE_BREAK])


def test_list_markers_start_a_new_line_even_after_a_full_line():
    check(
        [
            ("4) La généralisation des droits individuels : la disparition de", {}),
            ("l'esclavage et le statut des femmes et des enfants dans la société", {}),
            ("- Les physiocrates dont Quesnay (1694-1774) et leurs successeurs", {}),
            ("o La guerre des farines (1774) et la libéralisation des grains", {}),
            ("• La caisse d'escompte (1776) et les turgotines pour les routes", {}),
            ("12) Les crises, les banques et la réforme de 1844 en Angleterre", {}),
            ("2.3 Les classiques britanniques Smith, Malthus, Ricardo et Mill (1806-", {}),
            ("1873), Cobden et l'école de Manchester.", {"right": 300}),
        ],
        [WRAP, LINE_BREAK, LINE_BREAK, LINE_BREAK, LINE_BREAK, LINE_BREAK, WRAP],
    )


def test_vertical_gap_ends_a_paragraph():
    check(
        [
            ("Le cours alterne deux logiques pour situer les auteurs dans le", {}),
            ("temps et suivre leurs débats.", {"right": 260}),
            ("Travail personnel : lire un manuel d'histoire de la pensée.", {"baseline": 650}),
        ],
        [WRAP, PARAGRAPH_BREAK],
    )


def test_change_of_font_size_ends_a_paragraph():
    check(
        [
            ("Histoire de la pensée économique", {"size": 20.0, "baseline": 720}),
            ("Cours commun de licence, semestre impair, vingt-sept heures au", {}),
            ("total.", {"right": 100}),
        ],
        [PARAGRAPH_BREAK, WRAP],
    )


def test_fragment_on_the_same_row_is_joined():
    # A superscript or a fraction part that PDFium puts on a line of its own.
    check(
        [
            ("La force vaut F = m", {"right": 200}),
            ("2", {"left": 205, "right": 210, "baseline": 704, "size": 8.0}),
            ("fois l'accélération.", {"left": 215, "right": 330, "baseline": 700}),
        ],
        [WRAP, WRAP],
    )


def test_next_column_continues_a_full_line_and_follows_an_ended_one():
    check(
        [
            ("Le modèle est d'abord initialisé avec les", {"right": 290}),
            ("paramètres appris en", {"right": 289}),
            ("pré-entraînement, puis ajusté sur chaque tâche.", {"left": 306, "baseline": 760}),
        ],
        [WRAP, WRAP],
    )
    check(
        [
            ("Le modèle est d'abord initialisé avec les", {"right": 290}),
            ("paramètres appris.", {"right": 180}),
            ("Section suivante en haut de la colonne", {"left": 306, "baseline": 760}),
        ],
        [WRAP, PARAGRAPH_BREAK],
    )


def test_margin_comes_from_the_lines_of_the_same_column():
    # A wide title must not make the full lines of a narrow column look short.
    check(
        [
            ("Un guide d'usage pour toutes les administrations", {"right": 800, "size": 16.0}),
            ("Les agents publics peuvent utiliser", {"right": 290, "baseline": 650}),
            ("l'intelligence artificielle dans un", {"right": 288, "baseline": 636}),
            ("cadre défini.", {"right": 150, "baseline": 622}),
        ],
        [PARAGRAPH_BREAK, WRAP, WRAP],
    )


def test_without_geometry_the_rules_run_on_character_counts():
    texts = [
        "La photosynthèse transforme la lumière en énergie chimique dans",
        "les chloroplastes, où la chlorophylle capte les photons.",
        "Plan",
        "- la phase claire",
    ]
    marked = mark_line_breaks(WRAP.join(texts), None)
    assert marked == (f"{texts[0]}{WRAP}{texts[1]}{LINE_BREAK}{texts[2]}{LINE_BREAK}{texts[3]}")


def test_geometry_that_does_not_match_the_text_is_ignored():
    texts = ["Une ligne de texte assez longue pour servir de marge à la page", "Plan", "Suite"]
    lines = [line("Autre chose", 0), line("Plan", 1)]
    assert mark_line_breaks(WRAP.join(texts), lines) == mark_line_breaks(WRAP.join(texts), None)


def test_text_without_line_breaks_is_unchanged():
    assert mark_line_breaks("Une seule ligne", [line("Une seule ligne", 0)]) == "Une seule ligne"
    assert mark_line_breaks("", []) == ""
