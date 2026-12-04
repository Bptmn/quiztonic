from quiztonic.ingestion.normalize import LINE_BREAK as LB
from quiztonic.ingestion.normalize import PARAGRAPH_BREAK as PB
from quiztonic.ingestion.normalize import find_quote, normalize_text


def test_normalize_ligatures_quotes_and_hyphenation():
    raw = "Le \ufb01chier l\u2019indique : exem-\nple\ncontinu.\n\n\n\nFin"
    assert normalize_text(raw) == "Le fichier l'indique : exemple continu.\n\nFin"


def test_normalize_double_quotes_nbsp_and_controls():
    raw = "Il dit \u201coui\u201d\u00a0!\x00\x07 \u2018ok\u2019"
    assert normalize_text(raw) == "Il dit \"oui\" ! 'ok'"


def test_normalize_keeps_french_guillemets():
    assert normalize_text("« bonjour »") == "« bonjour »"


def test_normalize_does_not_join_capitals_or_real_hyphens():
    assert normalize_text("Jean-\nPaul") == "Jean- Paul"
    assert normalize_text("peut-être - ensuite") == "peut-être - ensuite"
    assert normalize_text("chou- \nfleur") == "chou- fleur"


def test_normalize_collapses_spaces_and_crlf():
    assert normalize_text("a   b\t c\r\nd\r\n\r\ne") == "a b c d\n\ne"
    assert normalize_text("a \n \nb") == "a\n\nb"


def test_normalize_can_keep_line_breaks():
    assert normalize_text("# A\ntexte\n## B", keep_line_breaks=True) == "# A\ntexte\n## B"


def test_find_quote_tolerates_whitespace_and_typography():
    hay = normalize_text("La phase claire produit de l'ATP\net du NADPH.")
    assert find_quote(hay, "produit de l\u2019ATP et du  NADPH") == (
        hay.index("produit"),
        hay.index("NADPH.") + len("NADPH"),
    )
    assert find_quote(hay, "produit du glucose") is None


def test_find_quote_empty_and_first_occurrence():
    assert find_quote("abc", "") is None
    assert find_quote("abc", "  \n ") is None
    assert find_quote("a b a b", "a b") == (0, 3)


def test_normalize_replaces_lone_surrogates():
    # A JSON body may carry "\ud800": a lone surrogate cannot be encoded in UTF-8.
    text = normalize_text("Le ch\ud800ne et la lune\udfff.")
    assert text == "Le ch�ne et la lune�."
    text.encode("utf-8")


def test_line_and_paragraph_separators_survive_line_joining():
    # PDF extraction marks the breaks that carry structure (layout.py).
    raw = f"Plan{PB}1) La cellule{LB}- le noyau qui\ncontient l'ADN{LB}- la membrane"
    expected = "Plan\n\n1) La cellule\n- le noyau qui contient l'ADN\n- la membrane"
    assert normalize_text(raw) == expected


def test_separators_are_folded_with_the_surrounding_whitespace():
    assert normalize_text(f"a {LB} b\n{PB}\n\nc") == "a\nb\n\nc"
    assert normalize_text(f"a{LB}b", keep_line_breaks=True) == "a\nb"
    assert normalize_text(f"x{LB}{PB}y") == "x\n\ny"


def test_dehyphenation_does_not_cross_a_kept_line_break():
    assert normalize_text("exem-\nple") == "exemple"
    assert normalize_text(f"Mill (1806-{LB}1873)") == "Mill (1806-\n1873)"


def test_spaces_next_to_newlines_are_removed_in_linear_time() -> None:
    # The former "[ ]*\n[ ]*" retried from each space of a run that no newline ends: a few
    # hundred thousand spaces took minutes (security review of 2026-12-04).
    assert normalize_text("a" + " " * 400_000 + "b") == "a b"
    assert normalize_text("a \n  \n b\n  c  ", keep_line_breaks=True) == "a\n\nb\nc "
    assert normalize_text("  \nx\n  ", keep_line_breaks=True) == "\nx\n"
