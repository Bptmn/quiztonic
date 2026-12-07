"""OCR measurement (``evals/ocr.py``): scoring, cases and the product path, offline."""

import base64
import io
import random
import re
from pathlib import Path

import pypdfium2 as pdfium
import pytest
from PIL import Image

from evals.ocr import (
    OcrCase,
    cer,
    comparable,
    edit_distance,
    first_pages,
    group_stats,
    parse_sets,
    report_to_markdown,
    run_ocr_check,
    run_quiz_check,
    vector_text_pdf,
    write_report,
)
from quiztonic.config import Limits, Settings
from quiztonic.ingestion.pdf import extract_pdf_pages
from quiztonic.llm.ocr import PageTranscription
from quiztonic.png import decode_png
from tests.support.fakes import ScriptedVisionModel, transcribe
from tests.support.service import build_service

PDF_DIR = Path(__file__).parents[1] / "fixtures" / "pdf"
DRAWN = (PDF_DIR / "drawn.pdf").read_bytes()
TRUTH = {
    2: "Les stomates sont de petites ouvertures situées sur la face inférieure des feuilles.",
    3: "La phase sombre, ou cycle de Calvin, fixe le carbone dans le stroma.",
    4: "Schéma : la lumière est captée par la chlorophylle.",
}


def naive_distance(a: str, b: str) -> int:
    previous = list(range(len(b) + 1))
    for i, x in enumerate(a, start=1):
        current = [i]
        for j, y in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (x != y)))
        previous = current
    return previous[-1]


def test_edit_distance_matches_the_textbook_definition():
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("", "abc") == 3 and edit_distance("abc", "") == 3
    assert edit_distance("été", "ete") == 2  # code points, not bytes
    rng = random.Random(3)  # noqa: S311 - reproducible test strings
    for _ in range(200):
        a = "".join(rng.choice("abcé ") for _ in range(rng.randint(0, 30)))
        b = "".join(rng.choice("abcé ") for _ in range(rng.randint(0, 30)))
        assert edit_distance(a, b) == naive_distance(a, b)


def test_comparable_text_ignores_layout_not_characters():
    assert comparable("Le  cours\n\nde l\u2019eau | 12 |\tfin ") == "le cours de l'eau 12 fin"
    # Small capitals, French spacing and leaders follow conventions, not reading.
    assert comparable("ANALYSE de « l'air » : oui !") == comparable("Analyse de «l'air»: oui!")
    assert comparable("Préface . . . . . . . 7") == comparable("Préface ..................7")
    assert comparable("Préface ... 7") == comparable("Préface\n\n7")  # Wikisource drops leaders
    assert comparable("Œuvre") != comparable("oeuvre")  # letters still count
    assert comparable("été") != comparable("ete")  # accents too


def test_cer_is_the_distance_over_the_truth_length():
    rate, distance, chars = cer("abcd efgh", "abcd efgx")
    assert (distance, chars) == (1, 9) and rate == pytest.approx(1 / 9)
    assert cer("ligne un\nligne deux", "ligne un ligne deux")[0] == 0.0
    assert cer("", "")[0] == 0.0 and cer("", "inventé")[0] == 1.0


def test_case_sets_are_validated():
    assert parse_sets(["latency", "wikisource"]) == ["wikisource", "latency"]
    assert parse_sets(["latency", "images"]) == ["images", "latency"]
    with pytest.raises(ValueError, match="unknown case set 'scans'"):
        parse_sets(["scans"])


def test_first_pages_keeps_the_head_of_a_pdf():
    two = first_pages((PDF_DIR / "text_3_pages.pdf").read_bytes(), 2)
    assert len(pdfium.PdfDocument(two)) == 2


def test_vector_text_pdf_has_no_text_layer_but_a_truth():
    pytest.importorskip("PIL")  # the format study script draws its scans with Pillow
    text = "Un paragraphe du cours, assez long pour remplir des lignes. " * 20
    data, truth = vector_text_pdf(text + "\n\nSecond paragraphe.", pages=1)
    pages = extract_pdf_pages(data, Limits())
    assert [p.skip_reason for p in pages] == ["vector_text"]
    assert "Second paragraphe." in truth[1]


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def case(truth: dict[int, str] | None = None) -> OcrCase:
    return OcrCase(
        id="drawn",
        set="synthetic",
        language="fr",
        categories=("pdf",),
        data=DRAWN,
        truth=truth if truth is not None else TRUTH,
    )


async def test_ocr_check_scores_the_text_the_product_would_use(settings: Settings):
    def script(page: int) -> PageTranscription | Exception:
        if page == 4:
            return TimeoutError()
        text = TRUTH[page].replace("stroma", "strorna")
        return PageTranscription(has_text=True, rotation=0, text=text)

    model = ScriptedVisionModel("vendor/vision", script)
    page_one = extract_pdf_pages(DRAWN, Limits())[0].text or ""
    report = await run_ocr_check(
        [case({1: page_one, **TRUTH})],
        settings=settings,
        model=model,
        budget_usd=1.0,
        sets=["synthetic"],
    )
    by_page = {p.page: p for p in report.pages}
    assert by_page[1].status == "text_layer" and by_page[1].cer == 0.0
    assert by_page[1].duration_s is None and by_page[1].cost_usd is None  # never sent
    assert by_page[2].status == "read" and by_page[2].cer == 0.0
    assert by_page[3].distance == 2  # "rn" for "m": one substitution, one insertion
    assert by_page[4].status == "failed" and by_page[4].cer == 1.0
    assert by_page[2].cost_usd == pytest.approx(0.0005) and by_page[2].duration_s is not None
    assert report.cases[0].ocr_pages == 3 and report.cases[0].failed == 1
    assert report.spent_usd == pytest.approx(0.001)  # the failed call recorded no cost
    stats = group_stats(report.pages)
    assert stats.within_target == 3 and stats.failed == 1  # page 3: 2 of 68, under 3 %
    assert stats.cost_per_ocr_page == pytest.approx(0.0005)
    markdown = report_to_markdown(report)
    assert "Generated scans" in markdown and "| drawn | 4 | failed |" in markdown


async def test_an_image_case_is_its_one_page_at_the_page_side(settings: Settings):
    # F-36: an image upload is read as it is sent, scaled to the page side like a PDF page.
    buffer = io.BytesIO()
    Image.new("RGB", (900, 1200), "white").save(buffer, "JPEG")
    photo = OcrCase(
        id="photo",
        set="images",
        language="fr",
        categories=("image", "ocr_truth"),
        data=buffer.getvalue(),
        truth={1: TRUTH[2]},
        file_format="image",
    )
    model = ScriptedVisionModel("vendor/vision", transcribe({1: TRUTH[2]}))
    report = await run_ocr_check(
        [photo], settings=settings, model=model, budget_usd=1.0, sets=["images"]
    )
    [page] = report.pages
    assert page.status == "read" and page.cer == 0.0 and report.cases[0].ocr_pages == 1
    [image] = [
        part["image_url"]["url"]
        for message in model.messages[0]
        if isinstance(message.content, list)
        for part in message.content
        if isinstance(part, dict) and part.get("type") == "image_url"
    ]
    png = base64.b64decode(image.split(",", 1)[1])
    assert decode_png(png).shape == (1754, 1316)
    assert "Images of Wikisource pages, running text" in report_to_markdown(report)


async def test_ocr_check_stops_at_the_budget(settings: Settings):
    model = ScriptedVisionModel("vendor/vision", transcribe(TRUTH))
    report = await run_ocr_check(
        [case(), case(), case()],
        settings=settings,
        model=model,
        budget_usd=0.002,
        sets=["synthetic"],
    )
    assert len(report.cases) == 2 and report.stopped_by_budget  # 0.0015 $ a case


async def test_ocr_check_records_a_refused_case_and_goes_on(settings: Settings):
    settings.limits.max_ocr_pages = 2
    model = ScriptedVisionModel("vendor/vision", transcribe(TRUTH))
    report = await run_ocr_check(
        [case()], settings=settings, model=model, budget_usd=1.0, sets=["synthetic"]
    )
    assert report.cases[0].error == "too_many_pages" and report.pages == []
    assert model.calls == []


async def test_quiz_check_reports_the_share_of_ocr(settings: Settings):
    long_truth = {page: text * 4 for page, text in TRUTH.items()}
    model = ScriptedVisionModel("vendor/vision", transcribe(long_truth))
    service = build_service(settings, ocr=model)
    report = await run_quiz_check(
        [case()], settings=settings, service=service, count=2, budget_usd=1.0
    )
    result = report.cases[0]
    assert result.delivered == 2 and result.ocr_pages == [2, 3, 4]
    assert result.cost_by_task["ocr"] == pytest.approx(0.0015)
    assert result.cost_usd >= result.cost_by_task["ocr"]
    assert result.error is None and report.spent_usd == pytest.approx(result.cost_usd)


def _plain(output: str) -> str:
    """CLI output without ANSI styles, rich box borders or whitespace.

    Typer forces a styled terminal on CI (``GITHUB_ACTIONS``) and wraps its error box at the
    terminal width, which can cut a long path anywhere: compare on what is left.
    """
    return re.sub(r"[\s│╭╮╰╯─]", "", re.sub(r"\x1b\[[0-9;]*m", "", output))


def test_ocr_check_command_refuses_bad_input_before_any_call(tmp_path: Path):
    from typer.testing import CliRunner

    from quiztonic.cli import app

    result = CliRunner().invoke(app, ["ocr-check", "--budget-usd", "0"])
    assert result.exit_code == 2 and "mustbegreaterthan0" in _plain(result.output)
    result = CliRunner().invoke(
        app, ["ocr-check", "--budget-usd", "0.1", "--corpus-dir", str(tmp_path)]
    )
    assert result.exit_code == 2 and "manifest.yaml" in _plain(result.output)


def test_plain_output_survives_a_box_that_cuts_a_path():
    boxed = (
        "\x1b[31m│\x1b[0m '/home/runner/test_ocr0/manif \x1b[31m│\x1b[0m\n"
        "\x1b[31m│\x1b[0m est.yaml'                            \x1b[31m│\x1b[0m\n"
    )
    assert "/home/runner/test_ocr0/manifest.yaml" in _plain(boxed)


async def test_a_repeated_measurement_never_overwrites_the_last(settings: Settings, tmp_path: Path):
    model = ScriptedVisionModel("vendor/vision", transcribe(TRUTH))
    report = await run_ocr_check(
        [case()], settings=settings, model=model, budget_usd=1.0, sets=["synthetic"]
    )
    first, second = write_report(report, tmp_path), write_report(report, tmp_path)
    assert first != second and second.stem == f"{first.stem}-2"
    assert second.with_suffix(".json").is_file()
