"""PowerPoint files read slide by slide, one page per slide (F-39, DESIGN section 4.7)."""

import io

import pytest
from pptx.util import Inches

from evals.corpus.ooxml import pptx as corpus_pptx
from quiztonic.config import Limits
from quiztonic.domain.errors import DocumentUnreadable, NoTextDetected, TooManyPages
from quiztonic.ingestion.sources import FileSource, ingest
from tests.support.office import (
    add_placeholder,
    png_bytes,
    presentation,
    rezip,
    save,
    slide_with,
    text_box,
)

SENTENCE = "Les planètes telluriques sont petites, denses et rocheuses comme la Terre. "


def read(data: bytes, **limits: int) -> object:
    return ingest(FileSource(data=data, filename="cours.pptx"), Limits(**limits))


def test_corpus_deck_reads_exactly_as_its_ground_truth() -> None:
    data, truth = corpus_pptx("notes_tables")
    assert truth is not None
    document = ingest(FileSource(data=data), Limits(min_chars=100))
    assert document.source_type == "pptx" and document.stats.pages == 4
    for page in document.pages:
        expected = truth[str(page.number)].strip()
        assert document.text[page.start : page.end] == expected
        assert page.origin == "text_layer"
    assert document.text == "\n\n".join(truth[str(n)].strip() for n in range(1, 5))


def test_citations_carry_the_slide_number() -> None:
    data, _ = corpus_pptx("notes_tables")
    document = ingest(FileSource(data=data), Limits(min_chars=100))
    offset = document.text.index("Jupiter")
    assert document.page_at(offset) == 3
    assert all(p.page_start is not None for p in document.passages)


def test_title_first_then_shapes_in_order_groups_opened_and_repeated_placeholders_left_out() -> (
    None
):
    prs = presentation()
    slide = slide_with(prs, layout=6)
    text_box(slide, "Before the title in the tree.", top=0.5)
    group = slide.shapes.add_group_shape()
    group.shapes.add_textbox(
        Inches(1), Inches(3), Inches(4), Inches(1)
    ).text_frame.text = "Inside a group."
    add_placeholder(slide, "ftr", "Université de test", 90)
    add_placeholder(slide, "sldNum", "1", 91)
    add_placeholder(slide, "dt", "04/12/2026", 92)
    titled = slide_with(prs, "The title")
    text_box(titled, "Line one", "", "Line\vtwo")
    document = read(save(prs), min_chars=10)
    assert document.text == (
        "Before the title in the tree.\nInside a group.\n\nThe title\nLine one\nLine two"
    )


def test_tables_and_notes_and_the_notes_label_follows_the_language() -> None:
    prs = presentation()
    slide = slide_with(prs, "Aqueducts")
    shape = slide.shapes.add_table(2, 2, Inches(1), Inches(2), Inches(6), Inches(1))
    for (r, c), text in {
        (0, 0): "Name",
        (0, 1): "Length",
        (1, 0): "Appia",
        (1, 1): "16 km",
    }.items():
        shape.table.cell(r, c).text = text
    slide.notes_slide.notes_text_frame.text = "Roman aqueducts carried water by gravity alone."
    document = read(save(prs), min_chars=10)
    assert document.text == (
        "Aqueducts\n| Name | Length |\n|---|---|\n| Appia | 16 km |\n\n"
        "Notes: Roman aqueducts carried water by gravity alone."
    )


def test_slides_without_text_are_skipped_with_their_cause() -> None:
    prs = presentation()
    slide_with(prs, "Introduction").shapes  # noqa: B018
    text_box(prs.slides[0], SENTENCE * 3)
    picture = slide_with(prs, layout=6)
    picture.shapes.add_picture(io.BytesIO(png_bytes()), Inches(1), Inches(1))
    slide_with(prs, layout=6)  # nothing at all
    notes_only = slide_with(prs, layout=6)
    notes_only.notes_slide.notes_text_frame.text = "Only notes here."
    document = read(save(prs), min_chars=10)
    assert document.stats.skipped_pages == [2, 3]
    assert [p.number for p in document.pages] == [1, 4]
    assert document.text.endswith("Notes : Only notes here.")


def test_a_deck_of_pictures_is_422_naming_the_slides() -> None:
    prs = presentation()
    for _ in range(3):
        slide_with(prs, layout=6).shapes.add_picture(io.BytesIO(png_bytes()), Inches(1), Inches(1))
    with pytest.raises(NoTextDetected) as error:
        read(save(prs))
    detail = error.value.detail
    assert detail.startswith("None of the 3 slides of the presentation has readable text.")
    assert "Slides 1-3 show only pictures" in detail and "exported as PDF" in detail


def test_too_many_slides_is_413_before_reading_them() -> None:
    prs = presentation()
    for _ in range(4):
        text_box(slide_with(prs, layout=6), SENTENCE)
    with pytest.raises(TooManyPages, match="4 slides, above the maximum of 3"):
        read(save(prs), max_pages=3)


def test_damaged_deck_is_unreadable() -> None:
    data, _ = corpus_pptx("notes_tables")
    with pytest.raises(DocumentUnreadable):
        read(rezip(data, {"ppt/slides/slide2.xml": b"<p:sld"}))
