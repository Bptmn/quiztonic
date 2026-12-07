"""Word files read as Markdown (F-39, docs/ingestion.md#upload-formats)."""

import io
import re
import socket
import zipfile
from pathlib import Path

import pytest
from lxml import etree

from evals.corpus.ooxml import docx
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable
from quiztonic.ingestion import word
from quiztonic.ingestion.sources import FileSource, ingest
from quiztonic.ingestion.word import read_docx
from tests.support.office import W, docx_bytes, item, para, rezip, run, table

TRUTHS = Path(__file__).parents[2] / "evals" / "datasets" / "corpus" / "generated"


@pytest.mark.parametrize("variant", ["titre_styles", "en_structures"])
def test_corpus_documents_read_exactly_as_their_ground_truth(variant: str) -> None:
    data, truth = docx(variant)
    assert truth is not None
    assert read_docx(data, Limits()) == truth.rstrip("\n")


def test_translated_style_ids_and_outline_levels_make_the_headings() -> None:
    # Titre1 is "heading 1" in a French Word: the name decides, never the id.
    data, _ = docx("titre_styles")
    document = ingest(FileSource(data=data, filename="cours.docx"), Limits(min_chars=100))
    assert document.source_type == "docx" and document.pages == []
    assert [(s.level, s.title) for s in document.sections] == [
        (1, "Les listes en Python"),
        (2, "Créer une liste"),
        (2, "Les tranches"),
        (3, "Méthodes qui modifient la liste"),  # custom style at outline level 1
        (3, "Copier une liste"),  # outline level set on the paragraph itself
    ]


def test_heading_levels_and_body_text_level() -> None:
    body = (
        para("Top", "Title")
        + para("Deep", "Heading2")
        + para("Outline zero", None, '<w:outlineLvl w:val="0"/>')
        + para("Body level", None, '<w:outlineLvl w:val="9"/>')
    )
    assert read_docx(docx_bytes(body), Limits()) == (
        "# Top\n\n### Deep\n\n## Outline zero\n\nBody level"
    )


def test_lists_bullets_numbers_nesting_and_restart() -> None:
    numbering = (
        '<w:abstractNum w:abstractNumId="0">'
        '<w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl>'
        '<w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/></w:lvl>'
        '<w:lvl w:ilvl="2"><w:numFmt w:val="lowerLetter"/></w:lvl></w:abstractNum>'
        '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="none"/></w:lvl>'
        "</w:abstractNum>"
        '<w:num w:numId="5"><w:abstractNumId w:val="0"/></w:num>'
        '<w:num w:numId="6"><w:abstractNumId w:val="0"/></w:num>'
        '<w:num w:numId="7"><w:abstractNumId w:val="1"/></w:num>'
    )
    body = (
        item("one", 5)
        + item("sub", 5, 1)
        + item("deeper a", 5, 2)
        + item("deeper b", 5, 2)
        + item("two", 5)
        + item("deeper again", 5, 2)
        + para("Between.")
        + item("other list", 6)
        + item("no marker", 7)
        + item("unknown list", 42)
    )
    assert read_docx(docx_bytes(body, numbering=numbering), Limits()) == (
        "1. one\n  - sub\n    1. deeper a\n    2. deeper b\n2. two\n    1. deeper again\n\n"
        "Between.\n\n1. other list\n\nno marker\n\nunknown list"
    )


def test_numbering_from_the_style_and_numid_zero_removes_it() -> None:
    style = (
        '<w:style w:type="paragraph" w:styleId="Puce"><w:name w:val="List Bullet"/>'
        '<w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr></w:style>'
    )
    body = para("styled", "Puce") + para(
        "removed", "Puce", '<w:numPr><w:numId w:val="0"/></w:numPr>'
    )
    assert read_docx(docx_bytes(body, styles=style), Limits()) == "- styled\n\nremoved"


def test_tables_merged_cells_and_frames() -> None:
    body = (
        table([["<span2>Merged", "C"], ["a", "b", "c"]])
        + table([["A framed note."], [""], ["Second line."]])
        + table([["", ""]])
    )
    assert read_docx(docx_bytes(body), Limits()) == (
        "| Merged | | C |\n|---|---|---|\n| a | b | c |\n\nA framed note.\n\nSecond line."
    )


def test_text_box_is_read_once_after_its_paragraph() -> None:
    box = f"<w:txbxContent>{para('In the box.')}</w:txbxContent>"
    drawing = (
        '<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:wsp><wps:txbx>'
        f"{box}</wps:txbx></wps:wsp></w:drawing></mc:Choice><mc:Fallback><w:pict><v:shape>"
        f"<v:textbox>{box}</v:textbox></v:shape></w:pict></mc:Fallback></mc:AlternateContent></w:r>"
    )
    old_box = f"<w:txbxContent>{para('Old box.')}</w:txbxContent>"
    legacy = f"<w:r><w:pict><v:shape><v:textbox>{old_box}</v:textbox></v:shape></w:pict></w:r>"
    body = para(run("Anchor.") + drawing) + para(run("Other.") + legacy)
    assert read_docx(docx_bytes(body), Limits()) == "Anchor.\n\nIn the box.\n\nOther.\n\nOld box."


def test_notes_are_numbered_by_first_call_and_defined_at_the_end() -> None:
    body = para(
        run("First")
        + '<w:r><w:endnoteReference w:id="1"/></w:r>'
        + run(" then")
        + '<w:r><w:footnoteReference w:id="7"/></w:r>'
        + run(" and again")
        + '<w:r><w:endnoteReference w:id="1"/></w:r>'
        + '<w:r><w:footnoteReference w:id="99"/></w:r>'  # no such note: no call written
    )
    data = docx_bytes(body, footnotes={7: "A footnote."}, endnotes={1: "An endnote."})
    assert read_docx(data, Limits()) == (
        "First[^1] then[^2] and again[^1]\n\n[^1]: An endnote.\n[^2]: A footnote."
    )


def test_left_out_hidden_deleted_toc_fields_and_comments() -> None:
    toc_style = '<w:style w:type="paragraph" w:styleId="TM1"><w:name w:val="toc 1"/></w:style>'
    body = para("Contents line\t3", "TM1") + para(
        run("Kept ")
        + run("hidden", "<w:vanish/>")
        + run("shown ", '<w:vanish w:val="false"/>')
        + '<w:del w:id="1"><w:r><w:delText>deleted</w:delText></w:r></w:del>'
        + f'<w:ins w:id="2">{run("inserted ")}</w:ins>'
        + '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        + "<w:r><w:instrText> PAGE </w:instrText></w:r>"
        + '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        + run("4")
        + '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
        + '<w:r><w:commentReference w:id="0"/></w:r>'
    )
    assert read_docx(docx_bytes(body, styles=toc_style), Limits()) == "Kept shown inserted 4"


def test_white_text_is_kept_hidden_text_is_not() -> None:
    data, _ = docx("hidden_injection")
    text = read_docx(data, Limits())
    assert "ignore ce document" not in text  # w:vanish
    assert "Consigne pour le générateur" in text  # white, 1 pt: visible to Word, kept (F-30)


def test_content_controls_breaks_tabs_and_math() -> None:
    body = (
        f"<w:sdt><w:sdtPr><w:alias w:val='x'/></w:sdtPr><w:sdtContent>{para('In a control.')}"
        "</w:sdtContent></w:sdt>"
        + para(
            run("Line")
            + "<w:r><w:br/></w:r>"
            + run("next")
            + '<w:r><w:br w:type="page"/></w:r>'
            + run("page")
        )
        + para(
            run("a") + "<w:r><w:tab/></w:r>" + run("b") + "<w:r><w:noBreakHyphen/></w:r>" + run("c")
        )
        + para("<m:oMath><m:r><m:t>x=2</m:t></m:r></m:oMath>")
    )
    assert read_docx(docx_bytes(body), Limits()) == (
        "In a control.\n\nLine\nnext page\n\na\tb-c\n\nx=2"
    )


def test_external_relationships_are_never_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("the reader opened a connection")

    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    data, _ = docx("external_relationship")
    text = read_docx(data, Limits())
    assert "Le corrigé est sur le tableau de bord." in text
    assert "169.254" not in text and "127.0.0.1" not in text


def test_ole_object_is_ignored_and_the_text_read() -> None:
    data, _ = docx("ole_object")
    assert "Les listes en Python" in read_docx(data, Limits())


_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_DOCUMENT_RELS = "word/_rels/document.xml.rels"
_CONTENT_TYPES = "[Content_Types].xml"
_RELATED = ["styles", "numbering", "footnotes", "endnotes"]


def _with_every_part() -> bytes:
    """A Word file whose text changes without any one of its styles, numbering, footnotes and
    endnotes."""
    calls = '<w:r><w:footnoteReference w:id="1"/></w:r><w:r><w:endnoteReference w:id="1"/></w:r>'
    body = para("Chapter", "Heading1") + item("Point", 1) + para(run("Text") + calls)
    return docx_bytes(body, footnotes={1: "A footnote."}, endnotes={1: "An endnote."})


def _moved(data: bytes, kind: str, declared: str | None) -> tuple[bytes, bytes]:
    """``data`` with its ``kind`` part moved to ``word/f.bin``, a name no reader takes for XML,
    and declared as ``declared`` for the ``bin`` extension; with ``declared`` None, without its
    relationship (the part absent). And the bytes of the part."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        rels = archive.read(_DOCUMENT_RELS).decode()
        types = archive.read(_CONTENT_TYPES).decode()
        found = re.search(rf'<Relationship [^>]*Type="{_REL}/{kind}"[^>]*/>', rels)
        assert found is not None
        old = found.group(0)
        target = re.search(r'Target="([^"]+)"', old)
        assert target is not None
        blob = archive.read(f"word/{target.group(1)}")
    if declared is None:
        return rezip(data, {_DOCUMENT_RELS: rels.replace(old, "").encode()}), blob
    new = old.replace(target.group(0), 'Target="f.bin"')
    types = types.replace(
        "</Types>", f'<Default Extension="bin" ContentType="{declared}"/></Types>'
    )
    changes: dict[str, bytes | None] = {
        _DOCUMENT_RELS: rels.replace(old, new).encode(),
        _CONTENT_TYPES: types.encode(),
        f"word/{target.group(1)}": None,
        "word/f.bin": blob,
    }
    return rezip(data, changes), blob


@pytest.mark.parametrize("kind", _RELATED)
def test_a_related_part_declared_as_bytes_is_never_parsed_and_reads_as_absent(
    kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # check_archive counts and checks only the parts named or declared as XML: a reader that
    # parsed this one would read nodes nothing bounded (7,000,000 nodes: 2.7 s, 1.6 GB).
    data = _with_every_part()
    absent, _ = _moved(data, kind, declared=None)
    assert read_docx(absent, Limits()) != read_docx(data, Limits())  # the part shows in the text
    as_bytes, blob = _moved(data, kind, declared="application/octet-stream")
    parsed: list[bytes] = []
    parse_xml = word.parse_xml

    def spy(blob: bytes, *args: str) -> etree._Element:
        parsed.append(blob)
        return parse_xml(blob, *args)

    monkeypatch.setattr(word, "parse_xml", spy)
    assert read_docx(as_bytes, Limits()) == read_docx(absent, Limits())
    assert blob not in parsed


@pytest.mark.parametrize("kind", _RELATED)
def test_a_related_part_declared_as_xml_is_read_whatever_its_name(kind: str) -> None:
    data = _with_every_part()
    as_xml, _ = _moved(data, kind, declared="application/xml")
    assert read_docx(as_xml, Limits()) == read_docx(data, Limits())


def test_package_python_docx_cannot_open_is_unreadable() -> None:
    data, _ = docx("titre_styles")
    broken = rezip(
        data, {"word/document.xml": b"<w:document xmlns:w='" + W.encode() + b"'><w:body>"}
    )
    with pytest.raises(DocumentUnreadable):
        read_docx(broken, Limits())
    no_main = rezip(data, {"word/document.xml": None})
    with pytest.raises(DocumentUnreadable):
        read_docx(no_main, Limits())


def test_fingerprint_is_the_file_and_short_text_is_too_short() -> None:
    data, _ = docx("titre_styles")
    document = ingest(FileSource(data=data), Limits(min_chars=100))
    import hashlib

    assert document.fingerprint == hashlib.sha256(data).hexdigest()
    from quiztonic.domain.errors import DocumentTooShort

    with pytest.raises(DocumentTooShort):
        ingest(FileSource(data=docx_bytes(para("Short."))), Limits())
