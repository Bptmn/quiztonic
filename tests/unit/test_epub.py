"""EPUB books read as Markdown, chapters as sections (F-41, docs/ingestion.md#upload-formats)."""

import pytest

from evals.corpus.ooxml import write_zip
from quiztonic.config import Limits
from quiztonic.domain.errors import (
    DocumentTooLong,
    DocumentUnreadable,
    PayloadTooLarge,
)
from quiztonic.ingestion import epub as epub_module
from quiztonic.ingestion.epub import book_markdown, read_epub
from quiztonic.ingestion.sources import FileSource, ingest
from tests.support.open_formats import epub, xhtml
from tests.support.timing import assert_fast

TEXT = "La cellule est l'unité de base du vivant et elle se divise par mitose. "
NAV = (
    '<nav epub:type="toc"><ol><li><a href="ch1.xhtml">Chapitre 1</a></li>'
    '<li><a href="ch2.xhtml">Chapitre 2</a></li></ol></nav>'
)


def read(data: bytes, **limits: int) -> str:
    return read_epub(data, Limits(**limits))


def test_spine_order_each_document_once_navigation_and_auxiliary_documents_left_out() -> None:
    data = epub(
        {
            "nav.xhtml": NAV,
            "ch2.xhtml": f"<h1>Deux</h1><p>{TEXT}</p>",
            "ch1.xhtml": f"<h1>Un</h1><p>{TEXT}</p>",
            "notes.xhtml": "<p>Notes auxiliaires, hors de la lecture.</p>",
            "toc.xhtml": "<p>Ancienne table des matières.</p>",
        },
        spine=["nav.xhtml", "ch1.xhtml", "ch2.xhtml", "ch1.xhtml", "notes.xhtml", "toc.xhtml"],
        spine_attributes={"notes.xhtml": ' linear="no"'},
        manifest=(
            '<item id="cover" href="cover.jpg" media-type="image/jpeg"/>'
            '<item id="css" href="style.css" media-type="text/css"/>'
        ),
        guide='<guide><reference type="toc" href="toc.xhtml" title="TOC"/></guide>',
    )
    # The nav document is marked in the manifest by its properties.
    data = data.replace(
        b'id="d0" href="nav.xhtml" media-type="application/xhtml+xml"',
        b'id="d0" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"',
    )
    assert read(data) == f"# Un\n\n{TEXT.strip()}\n\n# Deux\n\n{TEXT.strip()}"


def test_chapters_become_sections_and_citations_name_their_chapter() -> None:
    data = epub(
        {
            "ch1.xhtml": f"<section><h1>La cellule</h1><p>{TEXT * 4}</p></section>",
            "ch2.xhtml": f"<h1>Le noyau</h1><h2>L'ADN</h2><p>{TEXT * 4}</p>",
        }
    )
    document = ingest(FileSource(data=data, filename="livre.epub"), Limits(min_chars=100))
    assert document.source_type == "epub" and document.pages == []
    assert [s.title for s in document.sections] == ["La cellule", "Le noyau", "L'ADN"]
    assert [c.title for c in document.chapters] == ["La cellule", "Le noyau", "L'ADN"]
    assert document.chapter_at(document.text.index("mitose")) == "La cellule"
    assert document.chapter_at(len(document.text) - 2) == "L'ADN"
    assert document.timestamp_at(0) is None


def test_book_markdown_keeps_headings_lists_tables_and_drops_pictures_and_scripts() -> None:
    html = xhtml(
        "<h2>Titre <small>et sous-titre</small></h2>"
        "<p>Un <em>paragraphe</em><br/>sur deux lignes.</p>"
        '<img src="figure.png" alt="Texte alternatif"/>'
        "<script>alert('jamais')</script>"
        '<span epub:type="pagebreak" title="12">12</span>'
        '<ol start="3"><li>Trois</li><li>Quatre<ul><li>Sous-point</li></ul></li></ol>'
        "<ol><li><h3>Titre dans une liste</h3></li></ol>"
        "<table><tr><th>Organite</th><th>Rôle</th></tr>"
        '<tr><td colspan="2">Ligne fusionnée</td></tr>'
        "<tr><td>Noyau</td><td>ADN</td></tr></table>"
        "<table><tr><td>Encadré d'une seule colonne.</td></tr></table>"
        "<p><ruby>漢<rt>kan</rt></ruby>字</p>"
        "<pre>  code\n  indenté</pre>"
    )
    assert book_markdown(html) == (
        "## Titre et sous-titre\n\n"
        "Un paragraphe\nsur deux lignes.\n\n"
        "3. Trois\n4. Quatre\n  - Sous-point\n\n"
        "### Titre dans une liste\n\n"
        "| Organite | Rôle |\n|---|---|\n| Ligne fusionnée | |\n| Noyau | ADN |\n\n"
        "Encadré d'une seule colonne.\n\n"
        "漢字\n\n"
        "  code\n  indenté"
    )


def test_a_table_of_contents_without_the_nav_mark_is_left_out() -> None:
    links = "".join(f'<p><a href="ch{i}.xhtml">Chapitre {i}</a></p>' for i in range(1, 7))
    assert book_markdown(xhtml(f"<h1>Sommaire</h1>{links}")) == ""
    # A chapter with a few links in its text is a chapter.
    few = f'<p>{TEXT}<a href="ch2.xhtml">voir plus loin</a>.</p>'
    assert "mitose" in book_markdown(xhtml(few))
    # Links to anchors of the same page, or to web addresses, do not make a contents page.
    anchors = "".join(f'<p><a href="#n{i}">Note {i}</a></p>' for i in range(6))
    assert book_markdown(xhtml(anchors)).startswith("Note 0")


def test_references_outside_the_package_are_never_read() -> None:
    data = epub(
        {"ch1.xhtml": f"<p>{TEXT}</p>"},
        manifest=(
            '<item id="x1" href="../../secret.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="x2" href="http://127.0.0.1:9/p.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="x3" href="/etc/passwd" media-type="application/xhtml+xml"/>'
            '<item id="x4" href="file:///etc/passwd" media-type="application/xhtml+xml"/>'
        ),
        spine=["x1", "x2", "x3", "x4", "ch1.xhtml"],
    )
    assert read(data) == TEXT.strip()


def test_package_at_the_root_and_escaped_hrefs_are_resolved() -> None:
    # The manifest writes "Text/chap%201.xhtml" for the entry "Text/chap 1.xhtml".
    data = epub({"Text/chap 1.xhtml": f"<p>{TEXT}</p>"}, package_path="content.opf")
    assert read(data) == TEXT.strip()


def test_a_reading_order_longer_than_the_entry_cap_is_413() -> None:
    data = epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, spine=["ch1.xhtml"] * 11)
    with pytest.raises(PayloadTooLarge, match="reading order"):
        read(data, max_archive_entries=10)
    assert read(data) == TEXT.strip()  # repeated in the order: read once


def test_a_book_longer_than_twice_the_maximum_stops_before_the_end() -> None:
    data = epub({f"ch{i}.xhtml": f"<p>{TEXT * 10}</p>" for i in range(20)})
    with pytest.raises(DocumentTooLong, match="Send a part of it"):
        read(data, max_chars=2_000, min_chars=10)


@pytest.mark.parametrize(
    "extra",
    [
        {"META-INF/rights.xml": b"<rights/>"},
        {
            "META-INF/encryption.xml": (
                b'<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
                b'xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData>'
                b'<enc:EncryptionMethod Algorithm="http://www.w3.org/2001/04/xmlenc#aes128-cbc"/>'
                b"</enc:EncryptedData></encryption>"
            )
        },
    ],
    ids=["rights", "aes"],
)
def test_books_under_drm_are_refused_with_a_clear_message(extra: dict[str, bytes]) -> None:
    with pytest.raises(DocumentUnreadable, match="protected by DRM"):
        read(epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, extra=extra))


def test_obfuscated_fonts_are_not_drm() -> None:
    encryption = (
        b'<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" '
        b'xmlns:enc="http://www.w3.org/2001/04/xmlenc#"><enc:EncryptedData>'
        b'<enc:EncryptionMethod Algorithm="http://www.idpf.org/2008/embedding"/>'
        b"</enc:EncryptedData></encryption>"
    )
    data = epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, extra={"META-INF/encryption.xml": encryption})
    assert read(data) == TEXT.strip()


@pytest.mark.parametrize(
    ("parts", "message"),
    [
        ({"mimetype": b"application/epub+zip"}, "no META-INF/container.xml"),
        (
            {
                "mimetype": b"application/epub+zip",
                "META-INF/container.xml": (
                    b'<container><rootfiles><rootfile full-path="../outside.opf"/>'
                    b"</rootfiles></container>"
                ),
            },
            "does not name a package document",
        ),
        (
            {
                "mimetype": b"application/epub+zip",
                "META-INF/container.xml": b"<container><rootfiles>",
            },
            "malformed",
        ),
    ],
    ids=["no-container", "package-outside", "malformed-container"],
)
def test_books_without_a_readable_package_are_damaged(
    parts: dict[str, bytes], message: str
) -> None:
    with pytest.raises(DocumentUnreadable, match=message):
        read(write_zip(parts))


def test_entity_declarations_are_refused_before_any_parser() -> None:
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE html [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        '<html xmlns="http://www.w3.org/1999/xhtml"><body><p>&b;</p></body></html>'
    )
    with pytest.raises(DocumentUnreadable, match="refused for safety"):
        read(epub({"ch1.xhtml": bomb}))
    xxe = '<?xml version="1.0"?><!DOCTYPE p [<!ENTITY x SYSTEM "file:///etc/passwd">]><p>&x;</p>'
    with pytest.raises(DocumentUnreadable, match="declares an XML entity"):
        read(epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, extra={"OEBPS/x.xml": xxe.encode()}))


def test_archive_bombs_and_unsafe_names_are_refused_before_any_parser() -> None:
    book = {"ch1.xhtml": f"<p>{TEXT}</p>"}
    with pytest.raises(PayloadTooLarge, match="deflates more than"):
        read(epub(book, extra={"OEBPS/zeros.bin": bytes(4 * 1024 * 1024)}))
    with pytest.raises(PayloadTooLarge, match="decompresses to more than"):
        read(
            epub(book, extra={"OEBPS/a.bin": bytes(800_000), "OEBPS/b.bin": bytes(800_000)}),
            max_archive_mb=1,
        )
    unsafe = write_zip({"mimetype": b"application/epub+zip"}, ("OEBPS/../../evil.xhtml",))
    with pytest.raises(DocumentUnreadable, match="climbs out of the archive"):
        read(unsafe)
    nested = epub(book, extra={"OEBPS/inner.zip": write_zip({"a.txt": b"x"})})
    with pytest.raises(DocumentUnreadable, match="another archive"):
        read(nested)


def test_deeply_nested_markup_neither_crashes_nor_recurses_without_bound() -> None:
    # libxml2's HTML parser stops nesting at 255 levels: what lies deeper is lost, never
    # recursed into, and the rest of the book is read.
    deep = "<div>" * 5_000 + "trop profond" + "</div>" * 5_000
    lists = "<ul><li>" * 2_000 + "fond" + "</li></ul>" * 2_000
    data = epub({"ch1.xhtml": deep, "ch2.xhtml": lists, "ch3.xhtml": f"<p>{TEXT}</p>"})
    assert read(data).endswith(TEXT.strip())


def test_a_document_that_is_not_xhtml_is_still_read_by_the_html_parser() -> None:
    raw = f"<html><body><h1>Sans déclaration</h1><p>{TEXT}<p>Paragraphe non fermé</body></html>"
    data = epub({"ch1.xhtml": "<?xml version='1.0'?>" + raw})
    assert read(data) == f"# Sans déclaration\n\n{TEXT.strip()}\n\nParagraphe non fermé"


# --- numbers and sizes the book gives (security review of 2026-12-04) ------------------------


def test_list_starts_indentation_and_table_padding_are_bounded() -> None:
    huge = "9" * 4_299
    assert book_markdown(xhtml(f'<ol start="{huge}"><li>Un</li><li>Deux</li></ol>')) == (
        "1. Un\n2. Deux"
    )
    deep = "<ul><li>" * 30 + "fond" + "</li></ul>" * 30
    assert book_markdown(xhtml(deep)) == " " * 20 + "- fond"  # indented as level 10
    rows = "<tr>" + "<td>x</td>" * 2_000 + "</tr>" + "<tr><td>y</td></tr>" * 2_000
    with pytest.raises(DocumentTooLong):
        book_markdown(xhtml(f"<table>{rows}</table>"), max_chars=100_000)


def test_a_contents_page_of_nested_links_is_counted_in_one_walk() -> None:
    nested = "<a href='ch2.xhtml'>" + "<span>" * 200 + "Chapitre" + "</span>" * 200 + "</a>"
    assert book_markdown(xhtml("<p>" + "</p><p>".join([nested] * 6) + "</p>")) == ""


def test_books_above_the_markup_caps_are_413() -> None:
    empty = "<i></i>" * 100_000
    data = epub({f"ch{i}.xhtml": empty for i in range(3)} | {"z.xhtml": f"<p>{TEXT}</p>"})
    with pytest.raises(PayloadTooLarge, match="200000 XML or HTML tags and attributes"):
        read(data)
    filler = "<p>" + "x" * 1_000_000 + "</p>"  # 1 MB a document, under the ratio's 1 MiB
    big = epub({f"ch{i}.xhtml": filler for i in range(17)})
    with pytest.raises(PayloadTooLarge, match="bytes of markup"):
        read(big, max_chars=10_000_000)


def test_a_package_document_of_too_many_tags_is_413_before_its_parser() -> None:
    # 300,000 empty items, which 8 MiB can hold, took 2 s to list.
    items = "".join(
        f'<item id="x{i}" href="f{i}.png" media-type="image/png"/>' for i in range(15_000)
    )
    with pytest.raises(PayloadTooLarge, match="50000 XML or HTML tags and attributes"):
        read(epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, manifest=items))


LATIN = "<p>La leçon du maître était déjà commencée à l'école, près du théâtre.</p>"


def _windows_1252(body: str, declaration: str) -> bytes:
    return (
        f"{declaration}<html xmlns='http://www.w3.org/1999/xhtml'><head><title>T</title></head>"
        f"<body>{body}</body></html>"
    ).encode("cp1252")


def test_a_chapter_whose_encoding_label_holds_a_nul_is_read_as_utf8() -> None:
    chapter = xhtml(f"<p>{TEXT}</p>").replace('encoding="UTF-8"', 'encoding="utf\x008"')
    assert TEXT.strip() in read(epub({"ch1.xhtml": chapter}))


def test_a_chapter_in_another_encoding_is_read_as_its_xml_declaration_says() -> None:
    declared = _windows_1252(LATIN * 3, "<?xml version='1.0' encoding='windows-1252'?>")
    data = epub({"ch1.xhtml": "x"}, extra={"OEBPS/ch1.xhtml": declared})
    assert "La leçon du maître était déjà commencée" in read(data)


def test_the_encoding_of_undeclared_chapters_is_guessed_once_a_book(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A guess costs about 1 ms for 10 KB: once a chapter, a book of 2,000 took 2 s more.
    guesses: list[int] = []

    def guess(body: bytes) -> str:
        guesses.append(len(body))
        return "cp1252"

    monkeypatch.setattr(epub_module, "guess_codec", guess)
    chapters = {f"ch{i}.xhtml": "x" for i in range(5)}
    undeclared = {f"OEBPS/ch{i}.xhtml": _windows_1252(LATIN * 3, "") for i in range(5)}
    text = read(epub(chapters, extra=undeclared))
    assert text.count("La leçon du maître") == 15
    assert len(guesses) == 1


def test_a_chapter_declaring_a_codec_no_page_uses_is_read_as_utf8_at_once() -> None:
    # Python's punycode decoder rebuilds its text at each character: a chapter of a few MB
    # declaring it would have taken hours.
    words = " ".join(f"mot{i}" for i in range(200_000))  # 1.6 MB that deflate under 100 times
    body = f"<p>{words}</p><p>{TEXT}</p>"
    for label in ("punycode", "utf-7", "unicode_escape"):
        chapter = xhtml(body).replace('encoding="UTF-8"', f'encoding="{label}"', 1)
        assert label in chapter
        data = epub({"ch1.xhtml": chapter})
        # punycode before: about a minute (80 kB took 0.15 s, and the time grows as its square)
        text = assert_fast(lambda: read(data, max_chars=10_000_000), before="about 1 min")  # noqa: B023
        assert TEXT.strip() in text


def test_a_package_document_in_utf7_is_refused_before_its_parser() -> None:
    opf = b'<?xml version="1.0" encoding="UTF-7"?>+ADw-package/+AD4-'
    data = epub({"ch1.xhtml": f"<p>{TEXT}</p>"}, extra={"OEBPS/content.opf": opf})
    with pytest.raises(DocumentUnreadable, match="another encoding than UTF-8 or UTF-16"):
        read(data)
