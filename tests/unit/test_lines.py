import textwrap

import pytest

from quiztonic.ingestion.lines import mark_text_line_breaks, starts_list_item
from quiztonic.ingestion.normalize import LINE_BREAK, normalize_text

PROSE = (
    "La génération d'égyptologues qui avait succédé à celle de Champollion commençait alors à "
    "disparaître sous la poussée d'une génération nouvelle. Tous les savants qui l'illustrèrent "
    "avaient travaillé isolément, chacun dans une direction différente, et la génération "
    "suivante s'occupa de régulariser la science. Elle se composait des hommes élevés à "
    "l'école de Rougé, et bientôt du groupe qui se rassembla autour de Gaston Maspero. "
    "J. de Rougé se voua à la publication des oeuvres laissées inachevées par son père."
)


def wrapped(text: str, width: int = 72) -> str:
    return textwrap.fill(text, width=width)


def plain(raw: str) -> str:
    """What plain-text ingestion makes of ``raw``."""
    return normalize_text(mark_text_line_breaks(raw))


@pytest.mark.parametrize(
    "line",
    [
        "- farine",
        "\u2013 sucre",
        "\u2014 Bonjour, dit-il.",
        "* lait",
        "• beurre",
        "▪ sel",
        "o sous-puce",
        "1) œufs",
        "2. levure",
        "12. vanille",
        "a) première",
        "1.2 Détails",
        "  - indentée",
    ],
)
def test_list_markers(line: str) -> None:
    assert starts_list_item(line)


@pytest.mark.parametrize("line", ["1914. La guerre", "-5 °C la nuit", "oui", "Option", "a)b", "x"])
def test_not_list_markers(line: str) -> None:
    assert not starts_list_item(line)


def test_list_items_keep_their_line_in_wrapped_text() -> None:
    raw = f"{wrapped(PROSE)}\nIngrédients :\n- farine\n- sucre\n1. mélanger\n2. cuire"
    assert plain(raw).endswith("Ingrédients :\n- farine\n- sucre\n1. mélanger\n2. cuire")


def test_wrapped_prose_is_joined() -> None:
    # textwrap fills each line greedily: a line ends because the next word does not fit, even
    # after a sentence ("Maspero." followed by "J. de Rougé"), so no break carries structure.
    for width in (60, 72, 78):
        raw = wrapped(PROSE, width)
        assert raw.count("\n") >= 6
        assert LINE_BREAK not in mark_text_line_breaks(raw)
        assert plain(raw) == PROSE


def test_short_line_ending_a_sentence_keeps_its_break() -> None:
    # At 72 columns the paragraph ends with a 41-character line: the next paragraph follows
    # without a blank line, but the short line that ends a sentence still ends it.
    assert len(textwrap.wrap(PROSE, 72)[-1]) == 41
    raw = wrapped(PROSE) + "\n" + wrapped(PROSE) + "\nFin.\n" + wrapped(PROSE)
    assert plain(raw) == f"{PROSE}\n{PROSE}\nFin.\n{PROSE}"


def test_heading_stands_on_its_own_line() -> None:
    raw = f"Introduction\n{wrapped(PROSE)}\nLes successeurs de Champollion\n{wrapped(PROSE)}"
    assert plain(raw) == f"Introduction\n{PROSE}\nLes successeurs de Champollion\n{PROSE}"


def test_short_line_that_goes_on_is_joined() -> None:
    # A short line whose sentence goes on (no final punctuation, lowercase next) is a wrap.
    raw = f"{wrapped(PROSE)}\nIl publia aussi\nun dictionnaire.\n{wrapped(PROSE)}"
    assert "Il publia aussi un dictionnaire.\n" in plain(raw)


def test_list_item_continuation_is_joined() -> None:
    raw = (
        f"{wrapped(PROSE)}\n- la farine de blé, environ deux cent cinquante grammes, que l'on\n"
        "  tamise deux fois\n- le sucre"
    )
    assert plain(raw).endswith(
        "\n- la farine de blé, environ deux cent cinquante grammes, "
        "que l'on tamise deux fois\n- le sucre"
    )


def test_one_paragraph_per_line_keeps_every_newline() -> None:
    # Text copied from a web page or a word processor: each line is a paragraph, often much
    # longer than any wrap width, and a short line between them is a heading.
    lines = [PROSE[:299], "Les successeurs", PROSE[:249], "il faut le noter", PROSE]
    raw = "\n".join(lines)
    assert plain(raw) == "\n".join(lines)


def test_hyphenated_wrap_is_still_joined_in_one_paragraph_per_line_text() -> None:
    raw = f"{PROSE[:300]}\n{PROSE[:250]} un exem-\nple\n{PROSE}"
    assert "un exemple\n" in plain(raw)


def test_blank_lines_and_line_endings() -> None:
    raw = f"Titre\r\n\r\n{wrapped(PROSE)}\r\nÉtapes :\r- un\r\n- deux"
    assert plain(raw) == f"Titre\n\n{PROSE}\nÉtapes :\n- un\n- deux"


def test_text_without_newline_is_unchanged() -> None:
    assert mark_text_line_breaks(PROSE) == PROSE
    assert mark_text_line_breaks("") == ""
