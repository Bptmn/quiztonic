"""Main text of a web page or of pasted HTML, as Markdown (F-6, docs/ingestion.md#upload-formats and
#web-pages)."""

import random
import socket
from collections.abc import Callable
from pathlib import Path

import lxml.html
import pytest
from lxml import etree

from evals.ocr import cer
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentTooShort, PayloadTooLarge
from quiztonic.ingestion.epub import book_markdown
from quiztonic.ingestion.html import (
    _CODEC_OF_LABEL,
    _CODEC_OF_PYTHON_CODEC,
    PAGE_MAX_DEPTHS,
    PAGE_MAX_ELEMENTS,
    PAGE_MAX_NODES,
    MarkupCount,
    _codec,
    _python_codec,
    clean,
    count_attributes,
    count_markup,
    count_visible,
    decode_html,
    guess_codec,
    html_to_markdown,
    looks_like_html,
    parse_html,
    tag_share,
)
from quiztonic.ingestion.sources import FileSource, TextSource, ingest, ingest_page
from quiztonic.ingestion.web import WebPage
from tests.support.timing import assert_fast, assert_grows_linearly, best_time

CORPUS = Path(__file__).parents[2] / "evals" / "datasets" / "corpus" / "files"
PHOTOSYNTHESE = CORPUS / "html" / "original-fr-page-photosynthese.html"
WIKIPEDIA = CORPUS / "html" / "wikipedia-fr-cycle-de-l-eau.html"
CREATIVE_COMMONS = CORPUS / "html" / "creativecommons-en-open-culture-five-years.html"
PASTED = CORPUS / "text" / "original-fr-html-colle.txt"


def page(path: Path) -> str:
    return html_to_markdown(decode_html(path.read_bytes()))


def headings(markdown: str) -> list[str]:
    return [line for line in markdown.splitlines() if line.startswith("#")]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Extraction never fetches anything: not trafilatura, not lxml (images, frames, styles)."""

    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("network access during HTML extraction")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


def test_course_page_keeps_the_article_and_drops_everything_around_it() -> None:
    markdown = page(PHOTOSYNTHESE)
    assert headings(markdown) == [
        "# La photosynthèse",
        "## L'équation bilan",
        "## Deux grandes étapes",
        "## Les facteurs qui la limitent",
        "## À retenir",
    ]
    assert "| Intensité lumineuse |" in markdown  # the table
    assert "1. **La phase photochimique**" in markdown  # the numbered list
    for left_out in [
        "Menu principal",  # navigation
        "Tout accepter",  # cookie banner
        "Accueil",  # breadcrumb
        "À lire aussi",  # sidebar
        "Instruction pour l'assistant",  # hidden block: a prompt injection (F-30)
        "addEventListener",  # script
    ]:
        assert left_out not in markdown


def test_wikipedia_article_without_edit_links_notes_or_references() -> None:
    markdown = page(WIKIPEDIA)
    assert len(headings(markdown)) >= 20 and headings(markdown)[0] == "# Cycle de l'eau"
    assert "modifier" not in markdown and "[1]" not in markdown
    assert "Notes et références" not in markdown  # emptied by the dropped list, then removed
    assert "Volume (10^6 km3)" in markdown  # an exponent, not 106
    # The same revision as plain text, without tables: 7 % of characters apart in 2026-12.
    comparable = (CORPUS / "text" / "wikipedia-fr-cycle-de-l-eau.md").read_text(encoding="utf-8")
    assert cer(comparable, markdown)[0] < 0.10


def test_blog_post_keeps_its_section_headings_and_its_encoding() -> None:
    markdown = page(CREATIVE_COMMONS)
    assert len(headings(markdown)) == 9  # the default mode alone keeps one
    assert "Ã" not in markdown and "â€" not in markdown  # UTF-8 read as UTF-8, not latin-1
    for left_out in ["Strategic Plan", "Privacy Policies", "Mastodon", "PO Box"]:
        assert left_out not in markdown


@pytest.mark.parametrize(
    "hidden",
    [
        "<p hidden>SECRET</p>",
        '<p aria-hidden="true">SECRET</p>',
        '<p style="color:red; display: none">SECRET</p>',
        '<div style="visibility:hidden"><p>SECRET</p></div>',
        "<template><p>SECRET</p></template>",
        "<noscript><p>SECRET</p></noscript>",
        "<p>Le texte<!-- SECRET --> visible.</p>",
    ],
)
def test_what_a_reader_never_sees_is_dropped(hidden: str) -> None:
    body = "<p>" + "La photosynthèse fabrique du glucose à partir de lumière. " * 6 + "</p>"
    markdown = html_to_markdown(
        f"<html><body><article>{body}{hidden}{body}</article></body></html>"
    )
    assert "photosynthèse" in markdown and "SECRET" not in markdown


def test_pasted_fragment_is_read_whole_as_one_article() -> None:
    markdown = html_to_markdown(PASTED.read_text(encoding="utf-8"))
    assert headings(markdown) == [
        "## La Révolution industrielle",
        "### Les innovations techniques",
        "### Les conséquences sociales",
    ]
    assert "- La **machine à vapeur**" in markdown and "XIXe siècle" in markdown
    assert "<p>" not in markdown and "&nbsp;" not in markdown


def test_pasted_html_becomes_a_converted_document() -> None:
    document = ingest(TextSource(text=PASTED.read_text(encoding="utf-8"), format="plain"), Limits())
    assert document.source_type == "html" and document.url is None
    assert [s.title for s in document.sections] == [
        "La Révolution industrielle",
        "Les innovations techniques",
        "Les conséquences sociales",
    ]


def test_html_detection_spares_markdown_and_prose_that_mention_tags() -> None:
    assert looks_like_html("<!DOCTYPE html><html><body><p>Bonjour</p></body></html>")
    assert looks_like_html("\n  <html lang='fr'><body>Bonjour</body></html>")
    assert looks_like_html(PASTED.read_text(encoding="utf-8"))
    prose = "Le cycle de l'eau décrit les échanges entre réservoirs. " * 40
    assert not looks_like_html(prose + "On passe à la ligne avec <br> en HTML.")
    fenced = "# Les balises\n\n```html\n" + "<p><b>Gras</b></p>\n" * 30 + "```\n\n" + prose
    assert not looks_like_html(fenced)
    assert tag_share(fenced)[0] == 0  # tags in code blocks are code


def test_web_page_document_carries_its_address_and_sections() -> None:
    url = "https://exemple.org/cours/photosynthese"
    document = ingest_page(WebPage(url=url, body=PHOTOSYNTHESE.read_bytes()), Limits())
    assert document.source_type == "html" and document.url == url
    assert document.sections[0].title == "La photosynthèse" and document.pages == []


def test_page_without_main_text_says_what_to_do() -> None:
    shell = b"<html><body><div id='app'></div><script>render()</script></body></html>"
    with pytest.raises(DocumentTooShort, match="builds its content with JavaScript"):
        ingest_page(WebPage(url="https://app.exemple.org/", body=shell), Limits())


@pytest.mark.parametrize(
    ("body", "charset", "expected"),
    [
        ("﻿Été".encode() + b"<p>", None, "Été<p>"),  # byte order mark first
        ("<p>Été</p>".encode("cp1252"), "iso-8859-1", "<p>Été</p>"),  # latin-1 read as cp1252
        ("<p>\u2018Été\u2019</p>".encode("cp1252"), "latin-1", "<p>\u2018Été\u2019</p>"),
        (b'<meta charset="windows-1252"><p>\xc9t\xe9</p>', None, "<p>Été</p>"),
        ('<meta charset="utf-16"><p>Été</p>'.encode(), None, "<p>Été</p>"),  # HTML standard
        ("<p>Été</p>".encode(), None, "<p>Été</p>"),  # valid UTF-8
        ("<p>Été</p>".encode(), "no-such-charset", "<p>Été</p>"),
    ],
)
def test_page_encoding(body: bytes, charset: str | None, expected: str) -> None:
    assert decode_html(body, charset).endswith(expected)


@pytest.mark.parametrize(
    "codec",
    ["zlib", "base64", "hex", "rot13", "bz2", "uu", "punycode", "utf-7", "unicode_escape", "idna"],
)
def test_a_codec_that_is_not_a_text_encoding_is_ignored(codec: str) -> None:
    body = "<html><body><article><p>Été</p></article></body></html>".encode()
    assert "<p>Été</p>" in decode_html(body, codec)  # the header charset
    meta = f'<meta charset="{codec}">'.encode() + body
    assert "<p>Été</p>" in decode_html(meta)  # the <meta> charset
    article = "<p>" + "La photosynthèse fabrique du glucose à partir de lumière. " * 12 + "</p>"
    page = WebPage(url="https://exemple.org/", body=article.encode(), charset=codec)
    assert "photosynthèse" in ingest_page(page, Limits()).text


TURKISH = "Ğİ Şğış çalışma"  # noqa: RUF001 - the Turkish dotless i is the point
THAI = "ภาษาไทยเป็นภาษาราชการของประเทศไทย"


@pytest.mark.parametrize(
    ("text", "codec", "labels"),
    [
        (TURKISH, "iso-8859-9", ["iso-8859-9", "latin5", "ISO_8859-9:1989", "iso8859_9"]),
        (THAI, "tis-620", ["tis-620", "iso-8859-11", "windows-874", "tis_620"]),
        ("Привет, мир", "mac-cyrillic", ["x-mac-cyrillic", "x-mac-ukrainian"]),
        ("שלום עולם", "iso-8859-8", ["iso-8859-8-i", "logical"]),
        ("한국어 문서", "euc-kr", ["euc-kr", "ks_c_5601-1987", "windows-949"]),
        ("中文文档", "gb2312", ["gb2312", "gbk", "x-gbk", "chinese"]),
        ("日本語の文書", "shift_jis", ["shift_jis", "sjis", "windows-31j"]),
        ("Été", "utf-8", ["utf-8-sig", "unicode-1-1-utf-8", "utf_8"]),
    ],
    ids=["turkish", "thai", "mac-cyrillic", "hebrew-logical", "korean", "chinese", "japanese",
         "utf-8"],
)  # fmt: skip
def test_every_label_of_the_whatwg_table_reads_its_text(
    text: str, codec: str, labels: list[str]
) -> None:
    # The round-3 list of codecs left out iso-8859-9 and iso-8859-11: Turkish read as
    # "ÐÝ Þðýþ çalýþma", Thai as Latin letters.
    body = text.encode(codec) * 3
    for label in labels:
        assert decode_html(body, label) == text * 3, label  # the Content-Type charset
        meta = f'<meta charset="{label}">'.encode()
        assert decode_html(meta + body) == meta.decode() + text * 3, label


@pytest.mark.parametrize(("text", "codec"), [(TURKISH, "iso-8859-9"), (THAI, "tis-620")])
def test_turkish_and_thai_pages_without_a_charset_are_guessed_right(text: str, codec: str) -> None:
    body = text.encode(codec) * 3
    assert decode_html(body) == text * 3
    assert body.decode(guess_codec(body)) == text * 3


def test_each_python_codec_reads_as_its_labels_in_the_whatwg_table() -> None:
    # A label outside the table goes through its Python codec: no two labels of the table that
    # name the same Python codec may decode differently.
    for label, codec in _CODEC_OF_LABEL.items():
        python = _python_codec(label)
        assert python is None or _CODEC_OF_PYTHON_CODEC[python] == codec, label
    assert len(_CODEC_OF_LABEL) == 221  # the 228 labels of encodings.json, but 7 left out
    for label in ("replacement", "iso-2022-kr", "hz-gb-2312", "iso-2022-cn", "x-user-defined"):
        assert _codec(label) is None  # encodings that can hide markup, or have no Python codec


@pytest.mark.parametrize("charset", ["utf\x008", "utf-8\x00", "\x00", "iso-8859-1\x00x"])
def test_a_charset_holding_a_nul_byte_is_unknown_never_a_500(charset: str) -> None:
    # codecs.lookup raises ValueError on a NUL, which round 3 did not catch.
    assert _codec(charset) is None
    assert decode_html("<p>Été</p>".encode(), charset) == "<p>Été</p>"
    article = "<p>" + "La photosynthèse fabrique du glucose à partir de lumière. " * 12 + "</p>"
    page = WebPage(url="https://exemple.org/", body=article.encode(), charset=charset)
    assert "photosynthèse" in ingest_page(page, Limits()).text


def test_html_the_extractor_cannot_read_is_422_never_500(monkeypatch: pytest.MonkeyPatch) -> None:
    from quiztonic.domain.errors import DocumentUnreadable
    from quiztonic.ingestion import sources

    def broken(html: str) -> str:
        raise RuntimeError("extractor failure")

    monkeypatch.setattr(sources, "html_to_markdown", broken)
    page = WebPage(url="https://exemple.org/", body=PHOTOSYNTHESE.read_bytes())
    with pytest.raises(DocumentUnreadable, match="The web page could not be read as HTML"):
        ingest_page(page, Limits())
    with pytest.raises(DocumentUnreadable, match="The text could not be read as HTML"):
        ingest(TextSource(text=PASTED.read_text(encoding="utf-8"), format="plain"), Limits())


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        (
            "<p>avant <span hidden>caché</span>après<span style='display:none'>x</span> fin</p>",
            "<p>avant après fin</p>",
        ),
        (
            "<p>10<sup>3</sup> mètres, H<sub>2</sub>O, x<sup>n</sup>, "
            "note<sup><a href='#n1'>[1]</a></sup>.</p>",
            "<p>10^3 mètres, H2O, xn, note.</p>",
        ),
        (
            "<p>a   b\n\n  c<b> gras </b>  d</p><p>  e\tf  </p>",
            "<p>a b c<b> gras </b> d</p><p> e f </p>",
        ),
        ("<pre>a   b\n  c<sup>2</sup></pre>", "<pre>a   b\n  c2</pre>"),
    ],
    ids=["hidden", "superscripts", "spaces", "pre"],
)
def test_clean_drops_hidden_text_joins_superscripts_and_collapses_spaces(
    html: str, expected: str
) -> None:
    root = clean(parse_html(html))
    body = root.find("body")
    assert body is not None
    assert "".join(lxml.html.tostring(child, encoding="unicode") for child in body) == expected


def _book_chapter(html: str) -> None:
    book_markdown(html)


def _cleaned(html: str) -> None:
    clean(parse_html(html))


# Hidden elements whose tail joins the text before them, superscripts to unwrap and runs of
# white space: each cost a copy of the whole text gathered so far in lxml's drop_tree and
# drop_tag, so that 20,000 of them took 8 s and a 5 MB page about four minutes.
_HOSTILE = "<span hidden>x</span>y <sup>2</sup>\n  <i>z</i>"


def _hostile_page(size: int) -> str:
    return "<html><body><p>" + _HOSTILE * (size // len(_HOSTILE)) + "</p></body></html>"


@pytest.mark.parametrize(
    ("size", "read", "before"),
    [
        # an EPUB chapter at the book's 200,000 tags
        (28_000 * len(_HOSTILE), _book_chapter, "about 16 s"),
        (5_000_000, _cleaned, "about 4 minutes"),  # a web page at the 5 MB a fetch reads
        (250_000, _cleaned, "0.6 s"),  # a pasted text of 250,000 characters
    ],
    ids=["epub-chapter", "url-body", "pasted-text"],
)
def test_hostile_markup_at_the_caps_is_cleaned_fast(
    size: int, read: Callable[[str], None], before: str
) -> None:
    html = _hostile_page(size)
    assert_fast(lambda: read(html), before=before)  # 0.03 to 0.8 s on a laptop of 2026


def test_cleaning_hostile_markup_grows_linearly_with_its_size() -> None:
    def prepare(size: int) -> Callable[[], object]:
        root = parse_html(_hostile_page(size))
        return lambda: clean(root)

    assert_grows_linearly(prepare, 500_000)  # x4 here; x16 for the former clean


def test_tags_with_many_attributes_are_413_before_the_parser() -> None:
    # libxml2 checks each attribute against the tag's others: 200,000 on one tag took 35 s.
    one_tag = "<p " + " ".join(f"a{i}=1" for i in range(200_000)) + ">texte</p>"
    many_tags = "".join(f"<b {' '.join(f'a{i}' for i in range(40))}>x</b>" for _ in range(3_000))
    for html in (one_tag, many_tags):
        with pytest.raises(PayloadTooLarge, match="too many attributes"):
            assert_fast(lambda: parse_html(html), before="35 s for the tag of 200,000")  # noqa: B023
    with pytest.raises(PayloadTooLarge):  # a 413, not the 422 of an unreadable page
        ingest(TextSource(text=f"<html><body>{one_tag}</body></html>", format="plain"), Limits())


def test_pages_with_some_large_tags_and_attribute_text_in_scripts_are_read() -> None:
    svg = "<svg " + " ".join(f'data-k{i}="v"' for i in range(500)) + "></svg>"
    script = "<script>" + "".join(f"<b a{i}=1>" for i in range(100_000)) + "</script>"
    assert count_attributes(f"<html><body>{svg * 10}{script}<p>texte</p></body></html>") == 5_000
    style = "<style>" + "<p " + " a=1" * 100_000 + ">" + "</style>"
    assert count_attributes(style + "<p a=1 b>texte</p>") == 2
    assert count_attributes("") == 0


_MANY = " ".join(f"a{i}" for i in range(200_000))


@pytest.mark.parametrize(
    "html",
    [
        f"<!--<script>--><b {_MANY}>x</b>",
        f'<!-- <a x=" --><b {_MANY}> <i x="">',
        f'</x a="<script>"><b {_MANY}>x</b>',
        f'<textarea><a x="</textarea><b {_MANY}>"',
        f'<title><a x="</title><b {_MANY}>"',
        f'<script><!--<script></script><a x="</script><b {_MANY}>"',
        f"<?x <script> ?><b {_MANY}>",
        f'<!DOCTYPE x "<script>"><b {_MANY}>',
        f"<svg><![CDATA[<script>]]></svg><b {_MANY}>",
    ],
    ids=[
        "comment",
        "quote-in-comment",
        "end-tag",
        "textarea",
        "title",
        "script-escape",
        "processing-instruction",
        "doctype",
        "cdata",
    ],
)
def test_no_construct_hides_a_tag_of_many_attributes_from_the_count(html: str) -> None:
    # A scanner of its own read these as raw text or quotes and missed the tag libxml2 builds:
    # 35 s of parsing. The count is libxml2's own tokenizer, without the tree.
    with pytest.raises(PayloadTooLarge, match="too many attributes"):
        assert_fast(lambda: parse_html(html), before="35 s")


_PIECES = [
    "<!--",
    "-->",
    "--!>",
    "<!-->",
    "<script>",
    "</script>",
    "<style>",
    "</style>",
    "<textarea>",
    "</textarea>",
    "<title>",
    "</title>",
    "<noscript>",
    "</noscript>",
    "<xmp>",
    "<plaintext>",
    "<svg>",
    "<![CDATA[",
    "]]>",
    "<?",
    "<!DOCTYPE x ",
    "</x ",
    '"',
    "'",
    ">",
    "<",
    "=",
    " ",
    "<p>",
    "texte",
]


def test_the_count_is_the_attributes_of_the_tree_libxml2_builds() -> None:
    rng = random.Random(41)  # noqa: S311 - deterministic test RNG
    for _ in range(300):
        pieces = [rng.choice(_PIECES) for _ in range(rng.randint(1, 12))]
        big = "<b " + " ".join(f"k{i}=v" for i in range(rng.randint(1, 60))) + ">"
        pieces.insert(rng.randint(0, len(pieces)), big)
        html = "".join(pieces)
        try:
            tree = lxml.html.document_fromstring(html)
        except etree.ParserError:  # all of it swallowed: a comment never closed, for one
            built = 0
        else:
            built = sum(len(element.attrib) for element in tree.iter())
        assert count_attributes(html) == built, html


# Pages that trafilatura reads in minutes, or in gigabytes: a flood of short paragraphs (100,000,
# 2 MB, took 14 s, growing faster than linearly) and tags of 31 attributes, under the pair
# budget (5 MB took 2 GB).
_PARAGRAPHS = "<p>a</p>" * 650_000  # 5.2 MB, what a fetch reads
_ATTRIBUTES = ("<i " + " ".join(f"a{i}" for i in range(31)) + ">x</i>") * 40_000  # 5 MB


def _page_paths(html: str) -> list[Callable[[], object]]:
    """The ways a page reaches the extractor: an address, pasted text, a text file."""
    return [
        lambda: ingest_page(WebPage(url="https://exemple.org/", body=html.encode()), Limits()),
        lambda: ingest(TextSource(text=html, format="plain"), Limits()),
        lambda: ingest(FileSource(data=html.encode(), filename="page.txt"), Limits()),
    ]


@pytest.mark.parametrize(
    ("html", "match", "before"),
    [
        (_PARAGRAPHS, "more than 50000 HTML elements,", "minutes"),
        (_ATTRIBUTES, "more than 200000 HTML elements and attributes", "5.5 s and 2 GB"),
    ],
    ids=["paragraphs", "attributes"],
)
def test_pages_too_large_for_the_extractor_are_413_on_every_path(
    html: str, match: str, before: str
) -> None:
    for read in _page_paths(html):
        with pytest.raises(PayloadTooLarge, match=match):
            assert_fast(read, before=before)


def _blocks(depth: int, leaves: int, leaf: str = "<p>a</p>") -> str:
    """``leaves`` inside ``depth`` nested blocks."""
    return f"{'<div>' * depth}{leaf * leaves}{'</div>' * depth}"


@pytest.mark.parametrize(
    ("html", "before"),
    [
        (_blocks(250, 40_000), "13 s"),
        (_blocks(100, 40_000, '<a href="x">a</a> '), "18 s"),
    ],
    ids=["paragraphs", "links"],
)
def test_deeply_nested_pages_are_413_on_every_path(html: str, before: str) -> None:
    # Under the element cap, but trafilatura weighs each block by its descendants: its time
    # follows the depths of the elements added up (10 and 4 million here).
    for read in _page_paths(html):
        with pytest.raises(PayloadTooLarge, match="nests its HTML elements too deeply"):
            assert_fast(read, before=before)


def test_a_pasted_flood_of_20_mb_is_refused_as_soon_as_the_count_passes_the_cap() -> None:
    # The count stops at the first element past the cap: counting 2,500,000 took 0.7 s.
    html = "<html><body>" + "<p>a</p>" * 2_500_000 + "</body></html>"
    with pytest.raises(PayloadTooLarge, match="HTML elements"):
        assert_fast(lambda: html_to_markdown(html), before="minutes", ceiling_s=1.0)


def test_the_page_caps_hold_at_their_exact_values() -> None:
    def page(elements: int, attributes: int = 0) -> str:
        """``<html>`` and ``<body>``, then tags, the first ``attributes`` of them with one."""
        plain = elements - 2 - attributes
        return f"<html><body>{'<b a>x</b>' * attributes}{'<b>x</b>' * plain}</body></html>"

    def depths(elements: int) -> int:
        """``<html>`` at depth 1, ``<body>`` at 2, the tags at 3."""
        return 1 + 2 + 3 * (elements - 2)

    at_the_cap = page(PAGE_MAX_ELEMENTS)
    assert count_markup(at_the_cap) == MarkupCount(PAGE_MAX_ELEMENTS, 0, depths(PAGE_MAX_ELEMENTS))
    count_markup(
        at_the_cap,
        max_elements=PAGE_MAX_ELEMENTS,
        max_nodes=PAGE_MAX_NODES,
        max_depths=PAGE_MAX_DEPTHS,
    )
    with pytest.raises(PayloadTooLarge, match="HTML elements,"):
        count_markup(page(PAGE_MAX_ELEMENTS + 1), max_elements=PAGE_MAX_ELEMENTS)
    nodes = page(40_000, attributes=30_000)
    assert count_markup(nodes) == MarkupCount(40_000, 30_000, depths(40_000))
    count_markup(nodes, max_nodes=70_000)
    with pytest.raises(PayloadTooLarge, match="elements and attributes"):
        count_markup(nodes, max_nodes=69_999)
    deep = f"<html><body>{_blocks(100, 1_000)}</body></html>"  # blocks at 3 to 102, then 103
    nested = 1 + 2 + sum(range(3, 103)) + 103 * 1_000
    assert count_markup(deep) == MarkupCount(1_102, 0, nested)
    count_markup(deep, max_depths=nested)
    with pytest.raises(PayloadTooLarge, match="too deeply"):
        count_markup(deep, max_depths=nested - 1)


def test_real_pages_stay_far_below_the_page_caps() -> None:
    # The largest real pages measured hold 28,000 elements and 102,000 elements and attributes,
    # and their depths add up to 460,000.
    for path in (WIKIPEDIA, CREATIVE_COMMONS, PHOTOSYNTHESE):
        count = count_markup(decode_html(path.read_bytes()))
        assert count.elements < PAGE_MAX_ELEMENTS / 10
        assert count.elements + count.attributes < PAGE_MAX_NODES / 10
        assert count.depths < PAGE_MAX_DEPTHS / 10
        assert page(path)


@pytest.mark.parametrize(
    "template",
    [
        "<!--<script>-->{}",
        '<!-- <a x=" -->{} <i x="">',
        '</x a="<script>">{}',
        '<textarea><a x="</textarea>{}"',
        '<title><a x="</title>{}"',
        '<script><!--<script></script><a x="</script>{}"',
        "<?x <script> ?>{}",
        '<!DOCTYPE x "<script>">{}',
        "<svg><![CDATA[<script>]]></svg>{}",
        "</html>{}",
        "<frameset></frameset>{}",
    ],
    ids=[
        "comment",
        "quote-in-comment",
        "end-tag",
        "textarea",
        "title",
        "script-escape",
        "processing-instruction",
        "doctype",
        "cdata",
        "after-the-end",
        "frameset",
    ],
)
def test_no_construct_hides_elements_from_the_page_count(template: str) -> None:
    # The elements are counted by libxml2's tokenizer, which builds the tree from the same
    # events: what it builds, it counts.
    html = template.format("<b>x</b>" * (PAGE_MAX_ELEMENTS + 10))
    with pytest.raises(PayloadTooLarge, match="HTML elements"):
        assert_fast(lambda: html_to_markdown(html), before="seconds to minutes")


_ELEMENT_PIECES = [
    *_PIECES,
    "</p>",
    "<li>",
    "<table>",
    "<tr>",
    "<td x=1>",
    "</td>",
    "<html a=1>",
    "<body>",
    "<head>",
    "</body>",
    "</html>",
    "<br>",
    "</br>",
    "<b>",
    "</b>",
    "<frameset>",
    "<frame>",
    "<select>",
    "<option>",
    "<math>",
    "<template>",
    "<a>",
    "<form>",
    "<image>",
    "<nobr>",
    "<dd>",
    "<h1>",
    "</h1>",
    "<col>",
    "<caption>",
    "<base>",
    "<meta>",
]


def _built(html: str) -> MarkupCount:
    """The elements, attributes and depths of the tree libxml2 builds, the root's siblings
    included (what comes after ``</html>``, which ``iter`` from the root never reaches), at
    depth 1 like the root."""
    try:
        root = lxml.html.document_fromstring(html)
    except etree.ParserError:  # all of it swallowed: a comment never closed, for one
        return MarkupCount(0, 0, 0)
    tops = [*reversed(list(root.itersiblings(preceding=True))), root, *root.itersiblings()]
    elements = [e for top in tops for e in top.iter() if isinstance(e.tag, str)]
    depths = sum(sum(1 for _ in e.iterancestors()) + 1 for e in elements)
    return MarkupCount(len(elements), sum(len(e.attrib) for e in elements), depths)


def test_the_count_is_the_elements_of_the_tree_libxml2_builds() -> None:
    rng = random.Random(43)  # noqa: S311 - deterministic test RNG
    for _ in range(1_000):
        html = "".join(rng.choice(_ELEMENT_PIECES) for _ in range(rng.randint(1, 20)))
        assert count_markup(html) == _built(html), html


def _nested_superscripts(depth: int) -> lxml.html.HtmlElement:
    html = "<p>1" + "<sup>" * depth + "<i></i>x" * 50_000 + "</sup>" * depth + "</p>"
    root = parse_html(html)
    assert root is not None
    return root


def test_text_inside_many_nested_superscripts_costs_the_same_whatever_the_depth() -> None:
    # Each text was added to every superscript open around it, number or not: 250 nested
    # superscripts made each of 40,000 leaves cost 250 steps (0.75 s for 0.28 MB, about 13 s
    # for 5 MB). The cost grew with the depth; it no longer does.
    def prepare(depth: int) -> Callable[[], object]:
        root = _nested_superscripts(depth)
        return lambda: clean(root)

    shallow, deep = best_time(lambda: prepare(30)), best_time(lambda: prepare(240))
    assert deep / max(shallow, 1e-6) < 2.5, (shallow, deep)  # about 1 here, 4 to 6 before
    root = clean(_nested_superscripts(250))
    assert root.find(".//sup") is None


def test_count_visible_counts_what_is_not_white_space() -> None:
    assert count_visible(" a\tb\n c\u00a0d ") == 4
    assert count_visible("") == 0
