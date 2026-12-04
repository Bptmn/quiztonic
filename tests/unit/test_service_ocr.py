"""F-35 through ``QuizService``: OCR of the pages without text, its report, cost and trace."""

import uuid
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from quiztonic.config import Settings
from quiztonic.domain.errors import CreditLimitReached, PdfNoTextLayer, TooManyPages
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import QuizResult
from quiztonic.ingestion.sources import FileSource
from quiztonic.llm.ocr import PageTranscription
from quiztonic.service import QuizService
from tests.support.fakes import ScriptedVisionModel, transcribe
from tests.support.service import build_service
from tests.support.tracing import capture_runs

PDF_DIR = Path(__file__).parents[1] / "fixtures" / "pdf"
DRAWN = FileSource(data=(PDF_DIR / "drawn.pdf").read_bytes(), filename="drawn.pdf")
MARKER = "Zorglub7f3a"  # a word only the OCR transcripts contain
# drawn.pdf: page 1 has a text layer; pages 2-4 (vector text, scan, figure) only OCR reads.
OCR_TEXTS = {
    2: (
        f"Les stomates {MARKER} sont de petites ouvertures situées sur la face inférieure des "
        "feuilles. Ils laissent entrer le dioxyde de carbone et sortir la vapeur d'eau produite "
        "par la transpiration de la plante."
    ),
    3: (
        "La phase sombre, ou cycle de Calvin, fixe le carbone dans le stroma du chloroplaste. "
        "Elle utilise l'ATP et le NADPH produits pendant la phase claire pour assembler le "
        "glucose, molécule de réserve de la plante."
    ),
    4: "Schéma : la lumière est captée par la chlorophylle, puis convertie en glucose.",
}


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


def vision(texts: dict[int, str] | None = None, **kwargs: Any) -> ScriptedVisionModel:
    return ScriptedVisionModel("vendor/vision", transcribe(texts or OCR_TEXTS), **kwargs)


async def generate(service: QuizService, source: Any = DRAWN, count: int = 2) -> QuizResult:
    return await service.generate(
        source,
        QuizOptions(count=count, seed=5),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
    )


async def test_pages_without_text_are_read_by_ocr(settings: Settings) -> None:
    model = vision()
    result = await generate(build_service(settings, ocr=model))
    report = result.report
    assert sorted(model.calls) == [2, 3, 4]  # page 1 has a good text layer: never sent
    assert report.ocr_pages == [2, 3, 4]
    assert report.ocr_failed_pages == [] and report.skipped_pages == []
    assert "pages_skipped" not in report.warnings and "pages_ocr_failed" not in report.warnings
    assert report.models["ocr"] == "vendor/vision"
    # F-17, F-26: the OCR cost is part of the quiz cost, detailed under its own task.
    ocr = report.cost.by_task["ocr"]
    assert ocr.calls == 3 and ocr.cost_usd == pytest.approx(0.0015)
    assert report.cost.total_usd == pytest.approx(
        sum(t.cost_usd for t in report.cost.by_task.values())
    )


async def test_citations_of_ocr_passages_carry_the_ocr_origin(settings: Settings) -> None:
    result = await generate(build_service(settings, ocr=vision()), count=3)
    citations = [c for q in result.quiz.questions for c in q.citations]
    assert {c.origin for c in citations if c.page in (2, 3, 4)} == {"ocr"}
    assert all(c.origin == "text_layer" for c in citations if c.page == 1)
    assert any(c.origin == "ocr" for c in citations)


async def test_a_failed_page_is_reported_without_failing_the_request(settings: Settings) -> None:
    def script(page: int) -> PageTranscription | Exception:
        if page == 4:
            return TimeoutError()
        return PageTranscription(has_text=True, rotation=0, text=OCR_TEXTS[page] * 2)

    service = build_service(settings, ocr=ScriptedVisionModel("vendor/vision", script))
    report = (await generate(service)).report
    assert report.ocr_pages == [2, 3]
    assert report.ocr_failed_pages == [4]
    assert report.skipped_pages == [4]
    assert "pages_ocr_failed" in report.warnings and "pages_skipped" in report.warnings


async def test_slow_pages_are_cut_by_the_ocr_budget(settings: Settings) -> None:
    settings.ocr.budget_s = 0.3
    texts = {page: text * 2 for page, text in OCR_TEXTS.items()}
    model = vision(texts, delay_s=lambda page: 10.0 if page == 3 else 0.0)
    report = (await generate(build_service(settings, ocr=model))).report
    assert report.ocr_failed_pages == [3]
    assert report.ocr_pages == [2, 4]
    assert model.interrupted == [3]  # cut at the budget, not awaited for 10 s


async def test_too_many_pages_to_read_is_refused_before_any_call(settings: Settings) -> None:
    settings.limits.max_ocr_pages = 2
    model = vision()
    with pytest.raises(TooManyPages):
        await generate(build_service(settings, ocr=model))
    assert model.calls == []


async def test_ocr_disabled_reads_the_text_layer_only(settings: Settings) -> None:
    settings.ocr.enabled = False
    model = vision()
    with pytest.raises(PdfNoTextLayer) as error:
        await generate(build_service(settings, ocr=model))
    assert model.calls == []
    assert "has a usable text layer" in error.value.detail


async def test_a_credit_limit_during_ocr_fails_the_request(settings: Settings) -> None:
    def script(page: int) -> Exception:
        return CreditLimitReached("Model vendor/vision returned HTTP 402.")

    service = build_service(settings, ocr=ScriptedVisionModel("vendor/vision", script))
    with pytest.raises(CreditLimitReached):
        await generate(service)


async def test_text_documents_never_call_the_vision_model(settings: Settings) -> None:
    from tests.unit.test_service import MD

    model = vision()
    result = await generate(build_service(settings, ocr=model), MD)
    assert model.calls == []
    assert result.report.ocr_pages == [] and "ocr" not in result.report.models


async def test_ocr_logs_counts_never_the_transcripts(settings: Settings) -> None:
    with capture_logs() as logs:
        await generate(build_service(settings, ocr=vision()))
    finished = [entry for entry in logs if entry["event"] == "ocr_finished"]
    assert len(finished) == 1
    assert finished[0]["pages"] == 3 and finished[0]["read"] == 3 and finished[0]["failed"] == 0
    assert finished[0]["cost_usd"] == pytest.approx(0.0015)
    assert MARKER not in str(logs)


async def test_the_ocr_step_is_traced_inside_the_quiz_trace(settings: Settings) -> None:
    with capture_runs() as client:
        await generate(build_service(settings, ocr=vision(), traced=True))
    assert len(client.roots()) == 1  # still one trace per quiz (N-17)
    runs = {str(run["id"]): run for run in client.created}
    ocr = next(run for run in client.created if run["name"] == "ocr")
    parent = runs[str(ocr["parent_run_id"])]
    assert parent["name"] == "ingestion"
    outputs = next(u["outputs"] for u in client.updated if str(u["run_id"]) == str(ocr["id"]))
    assert outputs["read"] == [2, 3, 4] and outputs["failed"] == []
    assert MARKER not in str(outputs)


async def test_text_upload_is_read_as_text_without_ocr(settings: Settings) -> None:
    model = vision()
    course = "# Photosynthèse\n\n" + OCR_TEXTS[3] * 4 + "\n\n## Stomates\n\n" + OCR_TEXTS[2] * 4
    seen = []
    result = await build_service(settings, ocr=model).generate(
        FileSource(data=b"\xef\xbb\xbf" + course.encode(), filename="cours.md"),
        QuizOptions(count=1, seed=5),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
        on_document=lambda document, transcripts: seen.append((document, transcripts)),
    )
    assert model.calls == [] and "ocr" not in result.report.cost.by_task
    [(document, transcripts)] = seen
    assert transcripts is None and document.source_type == "markdown"
    assert [s.title for s in document.sections] == ["Photosynthèse", "Stomates"]


def _deck_with_a_picture_slide() -> FileSource:
    import io

    from pptx.util import Inches

    from tests.support.office import png_bytes, presentation, save, slide_with, text_box

    prs = presentation()
    for text in OCR_TEXTS.values():
        text_box(slide_with(prs, "Photosynthèse"), text * 2)
    picture = slide_with(prs, layout=6)
    picture.shapes.add_picture(io.BytesIO(png_bytes()), Inches(1), Inches(1))
    return FileSource(data=save(prs), filename="cours.pptx")


async def test_picture_slides_are_read_by_ocr_like_pdf_pages(settings: Settings) -> None:
    from quiztonic.png import decode_png

    model = vision({4: OCR_TEXTS[2]})
    seen = []
    result = await build_service(settings, ocr=model).generate(
        _deck_with_a_picture_slide(),
        QuizOptions(count=2, seed=5),
        request_id="req_test",
        trace_id=uuid.uuid7(),
        api_key_id="abcd1234",
        on_document=lambda document, transcripts: seen.append((document, transcripts)),
    )
    assert model.calls == [4]  # the slides with text are never sent
    assert result.report.ocr_pages == [4] and result.report.skipped_pages == []
    [(document, transcripts)] = seen
    assert document.source_type == "pptx" and transcripts is not None and 4 in transcripts.texts
    assert [p.origin for p in document.pages] == ["text_layer"] * 3 + ["ocr"]
    # The page sent is the slide's shape (4:3), 1,754 px long, like a rendered PDF page.
    content = model.messages[0][1].content
    assert isinstance(content, list)
    url = next(
        part["image_url"]["url"]
        for part in content
        if isinstance(part, dict) and part.get("type") == "image_url"
    )
    import base64

    pixels = decode_png(base64.b64decode(url.split(",", 1)[1]))
    assert pixels.shape == (1316, 1754)


async def test_word_uploads_and_slides_without_ocr_never_call_the_vision_model(
    settings: Settings,
) -> None:
    from evals.corpus.ooxml import docx

    model = vision()
    data, _ = docx("titre_styles")
    await generate(build_service(settings, ocr=model), FileSource(data=data), count=1)
    assert model.calls == []
    no_ocr = settings.model_copy(update={"ocr": settings.ocr.model_copy(update={"enabled": False})})
    result = await generate(build_service(no_ocr, ocr=model), _deck_with_a_picture_slide())
    assert model.calls == [] and "ocr" not in result.report.cost.by_task
    assert result.report.skipped_pages == [4] and "pages_skipped" in result.report.warnings
