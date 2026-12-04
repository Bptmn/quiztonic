import pytest

from evals.anchoring import content_words, option_anchoring, question_anchoring


def test_content_words_fold_accents_drop_stopwords_and_cut_to_five_letters() -> None:
    assert content_words("Les Révolutions de l'Égypte") == {"revol", "egypt"}
    assert content_words("the oldest of the clocks") == {"oldes", "clock"}
    assert content_words("Il y a un an") == set()  # short words and stopwords only


def test_content_words_keep_numbers_whole_and_join_digit_groups() -> None:
    narrow = chr(0x202F)  # narrow no-break space, as French typesetting writes 1 200
    assert content_words(f"En 1774, 1 200 et 1{narrow}200 hommes") == {"1774", "1200", "homme"}
    assert content_words("12,5 %") == {"12", "5"}


def test_option_anchoring_is_the_best_share_held_by_one_quote() -> None:
    quotes = ["Louis XVI règne depuis 1774.", "Les états généraux s'ouvrent en 1789."]
    assert option_anchoring("1774", quotes) == 1.0
    assert option_anchoring("Louis XVI en 1789", quotes) == pytest.approx(2 / 3)
    assert option_anchoring("Napoléon", quotes) == 0.0
    assert option_anchoring("Napoléon", []) == 0.0
    assert option_anchoring("Oui", ["Non"]) == 0.0
    assert option_anchoring("de la", ["rien"]) == 1.0  # no content word to look for


def test_question_anchoring_reads_the_supporting_quotes_and_takes_the_weakest_key() -> None:
    options = ["Montesquieu", "Rousseau", "Voltaire", "Turgot"]
    citations = [("Rousseau écrit Du contrat social.", [1]), ("Montesquieu publie en 1748.", [0])]
    assert question_anchoring(options, [0], citations) == 1.0
    assert question_anchoring(options, [0], [("Rousseau écrit.", [1])]) == 0.0
    assert question_anchoring(options, [0], [("Montesquieu publie.", [])]) == 1.0  # fallback
    assert question_anchoring(options, [0, 2], citations) == 0.0  # Voltaire is not cited
