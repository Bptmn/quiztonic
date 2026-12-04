"""Main text of a web page or of pasted HTML, as Markdown (F-6, DESIGN sections 4.7 and 4.8)."""

import socket
from pathlib import Path

import pytest

from evals.ocr import cer
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentTooShort
from quiztonic.ingestion.html import decode_html, html_to_markdown, looks_like_html, tag_share
from quiztonic.ingestion.sources import TextSource, ingest, ingest_page
from quiztonic.ingestion.web import WebPage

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


@pytest.mark.parametrize("codec", ["zlib", "base64", "hex", "rot13", "bz2", "uu"])
def test_a_codec_that_is_not_a_text_encoding_is_ignored(codec: str) -> None:
    body = "<html><body><article><p>Été</p></article></body></html>".encode()
    assert "<p>Été</p>" in decode_html(body, codec)  # the header charset
    meta = f'<meta charset="{codec}">'.encode() + body
    assert "<p>Été</p>" in decode_html(meta)  # the <meta> charset
    article = "<p>" + "La photosynthèse fabrique du glucose à partir de lumière. " * 12 + "</p>"
    page = WebPage(url="https://exemple.org/", body=article.encode(), charset=codec)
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
