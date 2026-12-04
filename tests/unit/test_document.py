import pytest

from quiztonic.domain.document import Document, DocumentStats, Page, Passage, Section
from quiztonic.domain.errors import FocusEmpty, QuizTonicError, UpstreamUnavailable
from quiztonic.domain.report import BlindCheckReport, CostBreakdown, GenerationReport, TaskUsage


def _document() -> Document:
    text = "A" * 10 + "B" * 10 + "C" * 5
    return Document(
        text=text,
        source_type="pdf",
        pages=[
            Page(number=1, start=0, end=10, origin="text_layer"),
            Page(number=2, start=10, end=20, origin="ocr"),
        ],
        sections=[Section(id="s-001", title=None, level=1, start=0, end=25)],
        passages=[
            Passage(
                id="p-0001",
                start=5,
                end=15,
                page_start=1,
                page_end=2,
                section_id="s-001",
                origin="text_layer",
            )
        ],
        language="en",
        fingerprint="abc",
        stats=DocumentStats(pages=2, chars=25, skipped_pages=[]),
    )


def test_page_at_maps_offsets_to_pages() -> None:
    doc = _document()
    assert doc.page_at(0) == 1
    assert doc.page_at(9) == 1
    assert doc.page_at(10) == 2
    assert doc.page_at(15) == 2
    assert doc.page_at(22) is None


def test_passage_lookup_and_text() -> None:
    doc = _document()
    assert doc.passage("p-0001").section_id == "s-001"
    assert doc.passage_text("p-0001") == "AAAAABBBBB"
    with pytest.raises(KeyError):
        doc.passage("p-9999")


def test_errors_expose_code_status_and_detail() -> None:
    err = FocusEmpty("no match")
    assert isinstance(err, QuizTonicError)
    assert (err.code, err.status) == ("focus_empty", 422)
    assert (err.detail, str(err)) == ("no match", "no match")
    assert (UpstreamUnavailable.code, UpstreamUnavailable.status) == ("upstream_unavailable", 503)


def test_generation_report_serializes_design_shape() -> None:
    report = GenerationReport(
        requested=1,
        delivered=1,
        by_type={"single": 1},
        by_difficulty={"easy": 1},
        attempts=1,
        regenerations=0,
        replacements=0,
        first_pass_rejections=0,
        rejections={},
        blind_check=BlindCheckReport(checked=0, rejected=0, failed=0),
        coverage=1.0,
        cost=CostBreakdown(
            total_usd=0.01,
            complete=True,
            by_task={
                "generation": TaskUsage(cost_usd=0.01, input_tokens=1, output_tokens=1, calls=1)
            },
        ),
        latency_ms=10,
        models={"generation": "m"},
        seed=1,
        partial_reason=None,
        warnings=[],
        skipped_pages=[],
        damaged_pages=[],
        ocr_pages=[],
        ocr_failed_pages=[],
        request_id="req_1",
        trace_id="t",
    )
    assert list(report.model_dump())[7] == "first_pass_rejections"
