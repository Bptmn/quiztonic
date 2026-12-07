"""Widening a resolved quote to whole sentences (DESIGN C-51)."""

import pytest

from quiztonic.generation.quotes import QuoteExtension, sentence_span


def widen(
    text: str,
    quote: str,
    *,
    mode: QuoteExtension = "sentence",
    lo: int = 0,
    hi: int | None = None,
    max_chars: int = 600,
) -> str:
    start = text.index(quote)
    end = start + len(quote)
    new_start, new_end = sentence_span(
        text,
        start,
        end,
        lo=lo,
        hi=len(text) if hi is None else hi,
        mode=mode,
        max_chars=max_chars,
    )
    return text[new_start:new_end]


def test_a_fragment_becomes_its_whole_sentence() -> None:
    text = (
        "Le roi convoque les états généraux. Une série de mauvaises récoltes, en particulier "
        "celle de 1788, fait monter le prix du pain. Les ouvriers souffrent."
    )
    assert widen(text, "en particulier celle de 1788") == (
        "Une série de mauvaises récoltes, en particulier celle de 1788, fait monter le prix "
        "du pain."
    )


def test_off_leaves_the_quote_unchanged() -> None:
    text = "Première phrase. Une phrase coupée ici et là. Fin."
    assert widen(text, "coupée ici", mode="off") == "coupée ici"


def test_a_quote_over_two_sentences_keeps_both() -> None:
    text = "Le premier est vrai. Le second en suit. Le troisième conclut."
    assert widen(text, "vrai. Le second") == "Le premier est vrai. Le second en suit."


def test_an_abbreviation_or_an_initial_does_not_end_the_sentence() -> None:
    text = (
        "Il fut reçu par M. Maspero et par Mme Curie, cf. p. 12, en 1875. "
        "Then J. Smith met Dr. Watson, e.g. at the club. Fin."
    )
    assert widen(text, "Mme Curie") == (
        "Il fut reçu par M. Maspero et par Mme Curie, cf. p. 12, en 1875."
    )
    assert widen(text, "met Dr") == "Then J. Smith met Dr. Watson, e.g. at the club."


def test_a_decimal_or_a_lower_case_word_does_not_end_the_sentence() -> None:
    text = "La salinité passe de 3.5 à 4.2 g. puis remonte. Ensuite tout change."
    assert widen(text, "4.2") == "La salinité passe de 3.5 à 4.2 g. puis remonte."


def test_closing_quotes_belong_to_the_sentence_they_end() -> None:
    text = "Bailly lit la formule: «Vous prêtez le serment de ne jamais vous séparer.» Tous jurent."
    assert widen(text, "de ne jamais") == (
        "Bailly lit la formule: «Vous prêtez le serment de ne jamais vous séparer.»"
    )


def test_list_items_are_sentences_and_lose_their_marker() -> None:
    text = "Conservez une trace :\n• de l'outil utilisé\n• du résultat proposé\n• des critères"
    assert widen(text, "résultat") == "du résultat proposé"
    numbered = "Étapes :\n1. Lire le texte\n2. Répondre aux questions"
    assert widen(numbered, "Répondre") == "Répondre aux questions"


def test_a_wrapped_line_or_a_page_break_inside_a_sentence_is_not_a_boundary() -> None:
    wrapped = (
        "Thus the changes of Venus could be accounted for by a Combination of the\n"
        '"perfect" movement of P in the circle which it described uniformly\n'
        "round the earth. Next sentence."
    )
    assert widen(wrapped, "Combination of the") == (
        "Thus the changes of Venus could be accounted for by a Combination of the\n"
        '"perfect" movement of P in the circle which it described uniformly\n'
        "round the earth."
    )
    page_break = (
        "La noblesse hésita; mais, poussée par ses instigateurs\n\nordinaires, elle refusa. Fin."
    )
    assert widen(page_break, "elle refusa") == (
        "La noblesse hésita; mais, poussée par ses instigateurs\n\nordinaires, elle refusa."
    )


def test_a_short_line_without_a_mark_is_a_title() -> None:
    text = "Chapitre 5 Les marginalistes\nLe changement d'optique porte sur les individus. Fin."
    assert widen(text, "Le changement") == "Le changement d'optique porte sur les individus."


def test_the_span_never_leaves_its_bounds() -> None:
    text = "Titre. Une phrase du passage qui continue dans la section suivante sans point"
    lo = text.index("Une")
    hi = text.index("dans")
    assert widen(text, "phrase du", lo=lo, hi=hi) == "Une phrase du passage qui continue"


def test_a_sentence_longer_than_the_cap_leaves_the_quote_unchanged() -> None:
    text = "Début. " + "mot " * 200 + "cité ici " + "mot " * 200 + "fin. Suite."
    assert widen(text, "cité ici", max_chars=600) == "cité ici"


def test_sentence_next_adds_the_following_sentence_when_it_fits() -> None:
    text = "Avant. La plante a besoin de sel. Elle meurt sous 38 g par litre. Après."
    assert widen(text, "besoin", mode="sentence_next") == (
        "La plante a besoin de sel. Elle meurt sous 38 g par litre."
    )
    assert widen(text, "besoin", mode="sentence_next", max_chars=40) == (
        "La plante a besoin de sel."
    )


@pytest.mark.parametrize("quote", ["Une phrase entière.", "Une phrase"])
def test_a_quote_at_the_start_of_the_text_starts_there(quote: str) -> None:
    text = "Une phrase entière. Une autre."
    assert widen(text, quote) == "Une phrase entière."


def test_sentence_cut_adds_the_next_sentence_only_after_a_cut_quote() -> None:
    text = "Avant. La plante a besoin de sel. Elle meurt sous 38 g par litre. Après."
    assert widen(text, "a besoin", mode="sentence_cut") == (
        "La plante a besoin de sel. Elle meurt sous 38 g par litre."
    )
    assert widen(text, "La plante a besoin de sel", mode="sentence_cut") == (
        "La plante a besoin de sel."
    )
    assert widen(text, "La plante a besoin de sel.", mode="sentence_cut") == (
        "La plante a besoin de sel."
    )


@pytest.mark.parametrize(
    ("text", "quote", "expected"),
    [
        (
            "| `303` | `See Other` | Les autres sont changées en `GET`. | Pour un POST. |",
            "Les autres sont changées",
            "Les autres sont changées",  # the sentence runs into the next cell: kept as cut
        ),
        (
            "Le module [`mod_alias`](https://example.org) définit une réponse 302 par défaut. Fin.",
            "une réponse 302",
            "une réponse 302 par défaut. Fin.",  # cut quote: next sentence, no link
        ),
        (
            "On calcule B = μ0I/(2πa) (39) On peut noter que le champ tourne autour du fil. Fin.",
            "le champ tourne",
            "le champ tourne autour du fil. Fin.",  # no boundary before the formula: kept
        ),
        (
            "Finalement le champ est orienté selon ez, et ne dépend que de r : :\nB = f(r)",
            "orienté selon ez",
            "Finalement le champ est orienté selon ez",
        ),
    ],
)
def test_sentence_cut_never_widens_over_layout(text: str, quote: str, expected: str) -> None:
    assert widen(text, quote, mode="sentence_cut") == expected


def test_sentence_cut_skips_a_next_sentence_that_is_a_footer() -> None:
    text = (
        "Le champ diminue avec la distance au fil. "
        "MIPC -24 (GI-24, GC-24, GP-24)/ A.U. : 24-25 17 Pr. X\n\nSuite du cours."
    )
    assert widen(text, "diminue avec", mode="sentence_cut") == (
        "Le champ diminue avec la distance au fil."
    )
