from quiztonic.domain.document import Page, Section
from quiztonic.ingestion.segment import (
    CHUNK_SIZE,
    build_passages,
    single_section,
    split_markdown_sections,
)


def test_markdown_sections_offsets():
    text = "# A\ntexte\n## B\nplus"
    sections = split_markdown_sections(text)
    assert [(s.id, s.title, s.level) for s in sections] == [
        ("s-001", "A", 1),
        ("s-002", "B", 2),
    ]
    assert text[sections[0].start : sections[0].end].startswith("# A")
    assert text[sections[1].start : sections[1].end].startswith("## B")
    assert sections[0].end == sections[1].start
    assert sections[1].end == len(text)


def test_markdown_heading_in_code_block_is_not_a_section():
    text = "# A\n```\n# fake\n```\ntexte\n~~~\n## fake2\n~~~\n"
    sections = split_markdown_sections(text)
    assert len(sections) == 1


def test_markdown_preamble_becomes_untitled_section():
    text = "intro\n\n# A\ntexte"
    sections = split_markdown_sections(text)
    assert [s.title for s in sections] == [None, "A"]
    assert text[sections[0].start : sections[0].end] == "intro\n\n"


def test_markdown_without_headings_is_single_section():
    text = "juste du texte"
    sections = split_markdown_sections(text)
    assert len(sections) == 1
    assert (sections[0].start, sections[0].end) == (0, len(text))


def test_markdown_heading_requires_space_and_strips_closing_hashes():
    text = "#hashtag\n## Titre ##\nx"
    sections = split_markdown_sections(text)
    assert [s.title for s in sections] == [None, "Titre"]


def test_single_section_covers_text():
    sections = single_section("abc")
    assert sections == [Section(id="s-001", title=None, level=0, start=0, end=3)]


def _section_text(i: int) -> str:
    sentence = f"Phrase numero {i} du chapitre avec du contenu utile. "
    return f"# Section {i}\n" + sentence * 60


def test_passages_cover_text_and_respect_sections():
    text = "\n".join(_section_text(i) for i in range(3))
    sections = split_markdown_sections(text)
    ps = build_passages(text, sections, pages=[])
    assert len(sections) == 3
    assert all(len(text[p.start : p.end]) <= CHUNK_SIZE for p in ps)
    assert {p.section_id for p in ps} == {s.id for s in sections}
    assert all(
        sec.start <= p.start < p.end <= sec.end
        for p in ps
        for sec in sections
        if sec.id == p.section_id
    )
    assert ps[0].id == "p-0001"
    assert [p.id for p in ps] == [f"p-{i:04d}" for i in range(1, len(ps) + 1)]
    assert all(p.page_start is None and p.page_end is None for p in ps)
    assert all(p.origin == "text_layer" for p in ps)


def test_passages_offsets_are_exact_and_cover_everything():
    text = "\n".join(_section_text(i) for i in range(3))
    sections = split_markdown_sections(text)
    ps = build_passages(text, sections, pages=[])
    covered = set()
    for p in ps:
        covered.update(range(p.start, p.end))
    uncovered = [i for i in range(len(text)) if i not in covered and not text[i].isspace()]
    assert uncovered == []


def test_passages_get_pages_and_origin():
    text = "a" * 1000 + "\n\n" + "b" * 1000
    pages = [
        Page(number=1, start=0, end=1000, origin="text_layer"),
        Page(number=2, start=1002, end=2002, origin="ocr"),
    ]
    ps = build_passages(text, single_section(text), pages=pages)
    assert ps[0].page_start == 1 and ps[0].origin == "text_layer"
    last = ps[-1]
    assert last.page_end == 2 and last.origin == "ocr"
    # The two pages are separate paragraphs: no passage straddles them.
    assert all(p.page_start == p.page_end for p in ps)
