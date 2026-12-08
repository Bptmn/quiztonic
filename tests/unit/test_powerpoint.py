"""PowerPoint files read slide by slide, one page per slide (F-39,
docs/ingestion.md#upload-formats)."""

import io

import pytest
from pptx.util import Inches

from evals.corpus.ooxml import pptx as corpus_pptx
from quiztonic.config import Limits
from quiztonic.domain.errors import (
    DocumentTooLong,
    DocumentUnreadable,
    NoTextDetected,
    PayloadTooLarge,
    TooManyPages,
)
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
from tests.support.timing import assert_fast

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


def test_slides_of_ligated_words_are_413_before_their_text_is_normalized() -> None:
    # U+FDFA is 18 characters in NFKC: 300,000 of them, 0.9 MB in a slide, made 5.4 million.
    prs = presentation()
    text_box(slide_with(prs, "Titre"), "\ufdfa" * 300_000)
    with pytest.raises(DocumentTooLong, match="The text of the presentation holds"):
        assert_fast(lambda: read(save(prs)), before="5.4 million characters normalized")


def test_damaged_deck_is_unreadable() -> None:
    data, _ = corpus_pptx("notes_tables")
    with pytest.raises(DocumentUnreadable):
        read(rezip(data, {"ppt/slides/slide2.xml": b"<p:sld"}))


# --- the page OCR reads for a slide of pictures (F-35, F-39) ----------------------------------


def _picture(color_left: int = 0, color_right: int = 0, size: tuple[int, int] = (60, 30)) -> bytes:
    from PIL import Image

    image = Image.new("L", size, color_right)
    image.paste(color_left, (0, 0, size[0] // 2, size[1]))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def _ocr_pages(prs: object, **limits: int) -> list[object]:
    from quiztonic.ingestion.powerpoint import read_pptx

    return read_pptx(save(prs), Limits(**limits), ocr_side_px=1754)  # type: ignore[arg-type]


def _page(image: bytes | None) -> object:
    from quiztonic.png import decode_png

    assert image is not None
    return decode_png(image)


def test_picture_slide_carries_a_page_of_the_slide_shape_with_its_picture_in_place() -> None:
    prs = presentation()  # 10 x 7.5 in: 1,754 x 1,316 px, 175.4 px per inch
    text_box(slide_with(prs, "Introduction"), SENTENCE)
    picture = slide_with(prs, layout=6)
    picture.shapes.add_picture(io.BytesIO(_picture()), Inches(1), Inches(1), Inches(2), Inches(1))
    first, second = _ocr_pages(prs)
    assert first.image is None  # a slide with text keeps its text
    page = _page(second.image)
    assert page.shape == (1316, 1754)
    assert page[180:345, 180:345].max() == 0  # the picture, stretched to 2 x 1 in
    assert page[:170].min() == 255 and page[360:].min() == 255 and page[:, 540:].min() == 255


def test_group_child_space_and_crop_place_the_picture_as_shown() -> None:
    prs = presentation()
    slide = slide_with(prs, layout=6)
    group = slide.shapes.add_group_shape()
    group.shapes.add_picture(io.BytesIO(_picture()), Inches(1), Inches(1), Inches(1), Inches(1))
    group.width = Inches(2)  # the child space now maps 1 in to 2 in across
    cropped = slide_with(prs, layout=6)
    shape = cropped.shapes.add_picture(
        io.BytesIO(_picture(color_left=0, color_right=255)),
        Inches(5),
        Inches(5),
        Inches(2),
        Inches(1),
    )
    shape.crop_left = 0.5  # only the white half is shown
    grouped, crop = (_page(p.image) for p in _ocr_pages(prs))
    assert grouped[180:345, 180:520].max() == 0 and grouped[180:345, 540:].min() == 255
    assert crop.min() == 255


def test_pictures_no_allowed_decoder_reads_leave_the_slide_skipped() -> None:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("L", (40, 40), 0).save(buffer, "TIFF")
    prs = presentation()
    text_box(slide_with(prs, "Introduction"), SENTENCE * 3)
    slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(buffer.getvalue()), Inches(1), Inches(1)
    )
    pages = _ocr_pages(prs, min_chars=10)
    assert pages[1].skip_reason == "image" and pages[1].image is None


def test_more_picture_slides_than_the_ocr_cap_is_413_before_any_picture_is_decoded() -> None:
    import warnings

    from PIL import Image

    from tests.support.pictures import png_header_only

    prs = presentation()
    with warnings.catch_warnings():  # python-pptx reads the picture size with Pillow too
        warnings.simplefilter("ignore", Image.DecompressionBombWarning)
        for _ in range(3):
            slide = slide_with(prs, layout=6)
            slide.shapes.add_picture(io.BytesIO(png_header_only(9000, 9000)), Inches(1), Inches(1))
    with pytest.raises(TooManyPages, match=r"3 slides of the presentation \(1-3\) show only"):
        _ocr_pages(prs, max_ocr_pages=2)
    with pytest.raises(PayloadTooLarge, match="A picture of slide 1 is above the maximum"):
        _ocr_pages(prs)


# --- sizes the file states are bounded before any pixel is decoded (N-14) -------------------

PAGE = (1754, 1316)  # the page of a 10 x 7.5 in slide


def _element(shape: object, *path: str) -> object:
    from pptx.oxml.ns import qn

    node = shape.element  # type: ignore[attr-defined]
    for tag in path:
        node = node.find(qn(tag))
    return node


def _repeat(shape: object, times: int) -> None:
    """``times`` more copies of a picture shape on its slide, all showing the same image part."""
    import copy

    element = shape.element  # type: ignore[attr-defined]
    for i in range(times):
        clone = copy.deepcopy(element)
        clone.find(".//{*}cNvPr").set("id", str(1000 + i))
        element.getparent().append(clone)


@pytest.fixture
def resizes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, int]]:
    """Every size a picture is resized to while the pages are drawn."""
    from PIL import Image

    sizes: list[tuple[int, int]] = []
    resize = Image.Image.resize

    def spy(self: Image.Image, size: tuple[int, int], *args: object, **kwargs: object) -> object:
        sizes.append(tuple(size))  # type: ignore[arg-type]
        return resize(self, size, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Image.Image, "resize", spy)
    return sizes


@pytest.fixture
def decodes(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Every picture decoded while the pages are drawn."""
    from quiztonic.ingestion import powerpoint

    calls: list[object] = []
    load = powerpoint.load_picture

    def spy(image: object, *, what: str) -> object:
        calls.append(image)
        return load(image, what=what)  # type: ignore[arg-type]

    monkeypatch.setattr(powerpoint, "load_picture", spy)
    return calls


def test_one_large_picture_shown_many_times_is_413_before_any_decoding(
    decodes: list[object],
) -> None:
    prs = presentation()
    big = _picture(size=(7000, 7000))  # 49 million pixels in a few dozen kilobytes
    shape = slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(big), Inches(1), Inches(1), Inches(1), Inches(1)
    )
    _repeat(shape, 9)
    with pytest.raises(PayloadTooLarge, match=r"slides to read by OCR \(1\) add up to 490 million"):
        _ocr_pages(prs)
    assert decodes == []


def test_a_picture_shown_several_times_in_a_row_is_decoded_once(decodes: list[object]) -> None:
    prs = presentation()
    shape = slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture()), Inches(1), Inches(1), Inches(1), Inches(1)
    )
    _repeat(shape, 3)
    (page,) = _ocr_pages(prs)
    assert page.image is not None and len(decodes) == 1


def test_many_tiny_pictures_fill_the_budget_too(monkeypatch: pytest.MonkeyPatch) -> None:
    from quiztonic.ingestion import powerpoint

    monkeypatch.setattr(powerpoint, "MAX_PICTURE_PIXELS", 100_000)
    prs = presentation()
    shape = slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture(size=(2, 2))), Inches(1), Inches(1), Inches(1), Inches(1)
    )
    _repeat(shape, 9)  # 10 placements of 4 pixels count 10 x 10,000
    _ocr_pages(prs)
    _repeat(shape, 1)
    with pytest.raises(PayloadTooLarge, match="above the maximum of 0 million"):
        _ocr_pages(prs)


def test_a_huge_box_is_cut_to_the_page(resizes: list[tuple[int, int]]) -> None:
    prs = presentation()
    shape = slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture()), Inches(0), Inches(0), Inches(1), Inches(1)
    )
    ext = _element(shape, "p:spPr", "a:xfrm", "a:ext")
    ext.set("cx", str(10**12))  # type: ignore[attr-defined]
    ext.set("cy", str(10**12))  # type: ignore[attr-defined]
    (page,) = _ocr_pages(prs)
    assert resizes and all(w <= PAGE[0] and h <= PAGE[1] for w, h in resizes)
    assert _page(page.image).max() == 0  # the black left part of the picture covers the page


def test_a_group_child_space_of_one_unit_is_cut_to_the_page(
    resizes: list[tuple[int, int]],
) -> None:
    prs = presentation()
    group = slide_with(prs, layout=6).shapes.add_group_shape()
    group.shapes.add_picture(io.BytesIO(_picture()), Inches(1), Inches(1), Inches(1), Inches(1))
    child_ext = _element(group, "p:grpSpPr", "a:xfrm", "a:chExt")
    child_ext.set("cx", "1")  # type: ignore[attr-defined]
    child_ext.set("cy", "1")  # type: ignore[attr-defined]
    _ocr_pages(prs)
    assert all(w <= PAGE[0] and h <= PAGE[1] for w, h in resizes)


def test_a_picture_off_the_page_is_never_decoded(decodes: list[object]) -> None:
    prs = presentation()
    text_box(slide_with(prs, "Introduction"), SENTENCE * 3)
    slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture()), Inches(20), Inches(1), Inches(1), Inches(1)
    )
    pages = _ocr_pages(prs)
    assert pages[1].skip_reason == "image" and pages[1].image is None
    assert decodes == []


def test_a_linked_picture_is_left_out_and_the_others_are_read() -> None:
    prs = presentation()
    text_box(slide_with(prs, "Introduction"), SENTENCE * 3)
    linked = slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture()), Inches(1), Inches(1), Inches(1), Inches(1)
    )
    blip = _element(linked, "p:blipFill", "a:blip")
    embed = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed"
    link = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}link"
    del blip.attrib[embed]  # type: ignore[attr-defined]
    blip.set(link, "rId99")  # type: ignore[attr-defined]
    slide_with(prs, layout=6).shapes.add_picture(
        io.BytesIO(_picture()), Inches(1), Inches(1), Inches(1), Inches(1)
    )
    pages = _ocr_pages(prs, min_chars=10)
    assert pages[1].skip_reason == "image" and pages[1].image is None
    assert pages[2].image is not None
