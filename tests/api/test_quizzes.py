import json
import re
import uuid
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
import structlog
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from quiztonic.api.app import create_app
from quiztonic.config import Settings
from quiztonic.domain.errors import CreditLimitReached
from quiztonic.ingestion.web import PageFetcher
from quiztonic.observability.logging import configure_logging
from tests.api.conftest import API_KEY, AUTH
from tests.graph.conftest import SECTIONS, markdown_course
from tests.support.fakes import ScriptedVisionModel, transcribe
from tests.support.office import docx_bytes, para, presentation, save, slide_with, text_box
from tests.support.open_formats import epub, frame, h, odp, odt, p, slide
from tests.support.service import build_service

MD = markdown_course(SECTIONS)
PDF = Path(__file__).parents[1] / "fixtures" / "pdf" / "text_3_pages.pdf"


def _markdown_body(count: int = 3, text: str = MD) -> dict[str, Any]:
    return {"source": {"type": "markdown", "text": text}, "options": {"count": count}}


async def test_quiz_from_markdown_returns_quiz_and_report(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post("/v1/quizzes", json=_markdown_body(), headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert body["report"]["delivered"] == 3
    assert r.headers["x-trace-id"] == body["report"]["trace_id"]
    assert body["report"]["request_id"] == r.headers["x-request-id"]
    assert set(body["report"]["cost"]["by_task"]) >= {"generation", "verification", "embeddings"}
    assert body["report"]["cost"]["total_usd"] > 0 and body["report"]["cost"]["complete"]
    assert body["report"]["seed"] >= 0  # drawn when the request gives none


async def test_lone_surrogate_in_json_text_is_not_a_server_error(
    api_client: httpx.AsyncClient,
) -> None:
    # json.dumps escapes the lone surrogate as "\\ud800", which JSON parsers accept.
    raw = json.dumps(_markdown_body(count=1, text=MD + "\n\nUn caract\ud800re cassé.\n"))
    assert "\\ud800" in raw
    r = await api_client.post(
        "/v1/quizzes", content=raw, headers={**AUTH, "Content-Type": "application/json"}
    )
    assert r.status_code == 200, r.text


async def test_lone_surrogate_echoed_in_an_error_detail_is_not_a_server_error(
    api_client: httpx.AsyncClient,
) -> None:
    # The focus_empty detail names the requested sections, as sent: "\ud800" cannot be encoded.
    body = _markdown_body(count=1)
    body["options"]["focus"] = {"sections": ["Chapitre\ud800"]}
    raw = json.dumps(body)  # escapes the lone surrogate as "\\ud800", as in the test above
    assert "\\ud800" in raw
    r = await api_client.post(
        "/v1/quizzes", content=raw, headers={**AUTH, "Content-Type": "application/json"}
    )
    assert r.status_code == 422, r.text
    assert r.json()["code"] == "focus_empty" and "Chapitre\ufffd" in r.json()["detail"]


async def test_quiz_from_plain_text(api_client: httpx.AsyncClient) -> None:
    body = _markdown_body(count=1)
    body["source"]["type"] = "text"
    r = await api_client.post("/v1/quizzes", json=body, headers=AUTH)
    assert r.status_code == 200


async def test_quiz_from_pdf(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", PDF.read_bytes(), "application/pdf")},
        data={"options": json.dumps({"count": 2, "seed": 5})},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["report"]["delivered"] == 2 and body["report"]["seed"] == 5
    assert body["report"]["skipped_pages"] == [] and body["report"]["damaged_pages"] == []
    assert all(c["page"] is not None for q in body["quiz"]["questions"] for c in q["citations"])


async def test_pdf_with_too_little_text_layer_names_pages_in_422(
    api_client: httpx.AsyncClient,
) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", (PDF.parent / "drawn.pdf").read_bytes(), "application/pdf")},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "pdf_no_text_layer"
    assert "Only page 1 of 4" in r.json()["detail"]


async def test_pdf_pages_without_text_are_read_by_ocr(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    texts = {
        2: "Les stomates sont de petites ouvertures sur la face inférieure des feuilles. " * 3,
        3: "Le cycle de Calvin fixe le carbone dans le stroma du chloroplaste. " * 3,
        4: "Schéma : la lumière est captée par la chlorophylle puis convertie en glucose.",
    }
    model = ScriptedVisionModel("vendor/vision", transcribe(texts))
    async with make_client(api_settings, build_service(api_settings, ocr=model)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            files={
                "file": ("cours.pdf", (PDF.parent / "drawn.pdf").read_bytes(), "application/pdf")
            },
            data={"options": json.dumps({"count": 2, "seed": 5})},
            headers=AUTH,
        )
    assert r.status_code == 200, r.text
    report = r.json()["report"]
    assert report["ocr_pages"] == [2, 3, 4] and report["ocr_failed_pages"] == []
    assert report["models"]["ocr"] == "vendor/vision"
    assert report["cost"]["by_task"]["ocr"]["calls"] == 3


async def test_pdf_with_too_many_pages_for_ocr_is_413(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    api_settings.limits.max_ocr_pages = 2
    model = ScriptedVisionModel("vendor/vision", transcribe({}))
    async with make_client(api_settings, build_service(api_settings, ocr=model)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            files={
                "file": ("cours.pdf", (PDF.parent / "drawn.pdf").read_bytes(), "application/pdf")
            },
            headers=AUTH,
        )
    assert r.status_code == 413 and r.json()["code"] == "too_many_pages"
    assert "need OCR" in r.json()["detail"]
    assert model.calls == []


def _photo_jpeg() -> bytes:
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (1200, 900), (250, 250, 245)).save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


async def test_image_is_read_by_ocr_as_its_one_page(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    text = "Les stomates sont de petites ouvertures sur la face inférieure des feuilles. " * 8
    model = ScriptedVisionModel("vendor/vision", transcribe({1: text}))
    async with make_client(api_settings, build_service(api_settings, ocr=model)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            # The declared type and the name do not matter: the content is a JPEG.
            files={"file": ("photo.png", _photo_jpeg(), "application/octet-stream")},
            data={"options": json.dumps({"count": 2, "seed": 5})},
            headers=AUTH,
        )
    assert r.status_code == 200, r.text
    report = r.json()["report"]
    assert model.calls == [1] and report["ocr_pages"] == [1]
    assert report["cost"]["by_task"]["ocr"]["calls"] == 1
    citations = [c for q in r.json()["quiz"]["questions"] for c in q["citations"]]
    assert citations and all(c["page"] == 1 and c["origin"] == "ocr" for c in citations)


async def test_image_without_ocr_or_without_text_is_422_no_text_detected(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    async with make_client(api_settings, build_service(api_settings)) as client:
        no_ocr = await client.post(
            "/v1/quizzes/from-file", files={"file": ("photo.jpg", _photo_jpeg())}, headers=AUTH
        )
    assert no_ocr.status_code == 422 and no_ocr.json()["code"] == "no_text_detected"
    assert "OCR is not enabled" in no_ocr.json()["detail"]
    model = ScriptedVisionModel("vendor/vision", transcribe({}))
    async with make_client(api_settings, build_service(api_settings, ocr=model)) as client:
        empty = await client.post(
            "/v1/quizzes/from-file", files={"file": ("photo.jpg", _photo_jpeg())}, headers=AUTH
        )
    assert empty.status_code == 422 and empty.json()["code"] == "no_text_detected"
    assert empty.json()["detail"].startswith("OCR found no readable text in the image.")


async def test_damaged_image_is_422_document_unreadable(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("photo.jpg", _photo_jpeg()[:400])},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "document_unreadable"


async def test_spreadsheet_renamed_pdf_is_415(api_client: httpx.AsyncClient) -> None:
    from evals.corpus.ooxml import xlsx

    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", xlsx(), "application/pdf")},
        headers=AUTH,
    )
    assert r.status_code == 415 and r.json()["code"] == "unsupported_media_type"
    assert "Excel spreadsheet" in r.json()["detail"]
    assert "POST /v1/quizzes" in r.json()["detail"]  # where plain text and Markdown go


async def test_broken_zip_is_422_document_unreadable(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.docx", b"PK\x03\x04" + b"0" * 64, "application/octet-stream")},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "document_unreadable"


def _course_docx() -> bytes:
    body = "".join(para(title, "Heading1") + para(text) for title, text in SECTIONS)
    return docx_bytes(body)


def _course_pptx() -> bytes:
    prs = presentation()
    for title, text in SECTIONS:
        text_box(slide_with(prs, title), text)
    return save(prs)


async def test_quiz_from_word_file_cites_sections_without_pages(
    api_client: httpx.AsyncClient,
) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.docx", _course_docx(), "application/octet-stream")},
        data={"options": json.dumps({"count": 2, "seed": 5})},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    citations = [c for q in r.json()["quiz"]["questions"] for c in q["citations"]]
    assert citations and all(c["page"] is None for c in citations)


# --- a web page by address (F-6) -------------------------------------------------------------

PAGE_URL = "https://cours.example.org/sciences"
PAGE = (
    "<!DOCTYPE html><html><head><title>Cours</title></head><body>"
    "<nav><a href='/'>Accueil</a> <a href='/cours'>Tous les cours</a></nav><main><article>"
    + "".join(f"<h2>{title}</h2><p>{body}</p>" for title, body in SECTIONS)
    + "</article></main><footer>Mentions légales du site</footer></body></html>"
).encode()


async def _public_dns(host: str, port: int) -> list[str]:
    if host != "cours.example.org":
        raise OSError("no such name")
    return ["93.184.215.14"]


@pytest.fixture
def web_client(api_settings: Settings, make_client: Callable[..., Any]) -> Callable[..., Any]:
    def factory() -> Any:
        fetcher = PageFetcher(api_settings.web, resolver=_public_dns)
        return make_client(api_settings, build_service(api_settings, fetcher=fetcher))

    return factory


async def test_quiz_from_web_page_cites_its_address(web_client: Callable[..., Any]) -> None:
    with respx.mock(using="httpcore") as web:
        web.get(PAGE_URL).respond(200, headers={"Content-Type": "text/html"}, content=PAGE)
        async with web_client() as client:
            r = await client.post(
                "/v1/quizzes",
                json={"source": {"type": "url", "url": PAGE_URL}, "options": {"count": 2}},
                headers=AUTH,
            )
    assert r.status_code == 200, r.text
    body = r.json()
    citations = [c for q in body["quiz"]["questions"] for c in q["citations"]]
    assert citations and all(c["url"] == PAGE_URL and c["page"] is None for c in citations)
    assert "html_converted" not in body["report"]["warnings"]
    quoted = " ".join(c["quote"] for c in citations)
    assert "Accueil" not in quoted and "Mentions légales" not in quoted


@pytest.mark.parametrize(
    ("url", "route", "status", "code"),
    [
        ("http://127.0.0.1/admin", None, 422, "url_not_allowed"),
        ("https://inconnu.example.org/", None, 422, "url_not_allowed"),
        (PAGE_URL, (404, {"Content-Type": "text/html"}, b"absent"), 502, "url_fetch_failed"),
        (PAGE_URL, (200, {"Content-Type": "application/pdf"}, b"%PDF-1.7"), 415, None),
        (PAGE_URL, (200, {"Content-Type": "text/html"}, b"<html><body></body></html>"), 422, None),
    ],
    ids=["loopback", "unknown-name", "http-404", "pdf", "empty-page"],
)
async def test_web_page_problems(
    web_client: Callable[..., Any],
    url: str,
    route: tuple[int, dict[str, str], bytes] | None,
    status: int,
    code: str | None,
) -> None:
    with respx.mock(using="httpcore", assert_all_called=False) as web:
        if route is not None:
            web.get(url).respond(route[0], headers=route[1], content=route[2])
        async with web_client() as client:
            r = await client.post(
                "/v1/quizzes", json={"source": {"type": "url", "url": url}}, headers=AUTH
            )
    assert r.status_code == status, r.text
    problem = r.json()
    assert problem["code"] == (code or problem["code"])
    assert "127.0.0.1" not in problem["detail"] or url.startswith("http://127.0.0.1")
    if status == 415:
        assert "/v1/quizzes/from-file" in problem["detail"]
    if route is not None and route[2].startswith(b"<html>"):
        assert problem["code"] == "document_too_short" and "JavaScript" in problem["detail"]


async def test_web_source_needs_an_address_and_nothing_else(
    api_client: httpx.AsyncClient,
) -> None:
    for source in [
        {"type": "url"},
        {"type": "url", "url": PAGE_URL, "text": "Bonjour"},
        {"type": "url", "url": "https://exemple.org/" + "a" * 2048},
    ]:
        r = await api_client.post("/v1/quizzes", json={"source": source}, headers=AUTH)
        assert r.status_code == 422 and r.json()["code"] == "validation_error", source


async def test_pasted_html_is_converted_with_a_warning(api_client: httpx.AsyncClient) -> None:
    text = PAGE.decode().replace("<!DOCTYPE html>", "")
    r = await api_client.post(
        "/v1/quizzes",
        json={"source": {"type": "text", "text": text}, "options": {"count": 2}},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert "html_converted" in body["report"]["warnings"]
    quoted = " ".join(c["quote"] for q in body["quiz"]["questions"] for c in q["citations"])
    assert "<p>" not in quoted and "Accueil" not in quoted


async def test_quiz_from_powerpoint_file_cites_slide_numbers(
    api_client: httpx.AsyncClient,
) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pptx", _course_pptx(), "application/octet-stream")},
        data={"options": json.dumps({"count": 2, "seed": 5})},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    citations = [c for q in r.json()["quiz"]["questions"] for c in q["citations"]]
    pages = {c["page"] for c in citations}
    assert pages and pages <= set(range(1, len(SECTIONS) + 1))
    assert all(c["origin"] == "text_layer" for c in citations)


def _course_srt() -> bytes:
    cues = [sentence.strip() + "." for _, text in SECTIONS for sentence in text.split(". ")]
    return "".join(
        f"{n}\n00:00:{n:02d},000 --> 00:00:{n:02d},900\n{cue}\n\n"
        for n, cue in enumerate(cues, start=1)
    ).encode()


async def _citations(api_client: httpx.AsyncClient, name: str, data: bytes) -> list[Any]:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": (name, data, "application/octet-stream")},
        data={"options": json.dumps({"count": 2, "seed": 5})},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    return [c for q in r.json()["quiz"]["questions"] for c in q["citations"]]


async def test_quiz_from_subtitles_cites_when_in_the_video(api_client: httpx.AsyncClient) -> None:
    citations = await _citations(api_client, "cours.srt", _course_srt())
    assert citations and all(c["page"] is None and c["chapter"] is None for c in citations)
    assert all(re.fullmatch(r"00:00:\d\d\.000", c["timestamp"]) for c in citations)


async def test_quiz_from_epub_book_cites_its_chapters(api_client: httpx.AsyncClient) -> None:
    book = epub(
        {
            f"ch{i}.xhtml": f"<h1>{title}</h1><p>{text}</p>"
            for i, (title, text) in enumerate(SECTIONS)
        }
    )
    citations = await _citations(api_client, "livre.epub", book)
    titles = {title for title, _ in SECTIONS}
    assert citations and all(c["chapter"] in titles and c["page"] is None for c in citations)
    assert all(c["timestamp"] is None for c in citations)


async def test_quiz_from_open_document_files(api_client: httpx.AsyncClient) -> None:
    text = odt("".join(h(title) + p(body) for title, body in SECTIONS))
    citations = await _citations(api_client, "cours.odt", text)
    assert citations and all(c["page"] is None for c in citations)
    slides = odp(*[slide(frame(p(title), "title"), frame(p(body))) for title, body in SECTIONS])
    citations = await _citations(api_client, "cours.odp", slides)
    assert {c["page"] for c in citations} <= set(range(1, len(SECTIONS) + 1))


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("cours.md", MD.encode()),
        ("cours.txt", b"\xff\xfe" + MD.encode("utf-16-le")),
    ],
    ids=["markdown-utf8", "text-utf16-bom"],
)
async def test_quiz_from_text_file_upload(
    api_client: httpx.AsyncClient, name: str, data: bytes
) -> None:
    # The declared Content-Type is ignored: the format comes from the content and the name.
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": (name, data, "application/octet-stream")},
        data={"options": json.dumps({"count": 2, "seed": 5})},
        headers=AUTH,
    )
    assert r.status_code == 200, r.text
    citations = [c for q in r.json()["quiz"]["questions"] for c in q["citations"]]
    assert citations and all(c["page"] is None for c in citations)


async def test_known_but_unread_format_is_415_listing_accepted_formats(
    api_client: httpx.AsyncClient,
) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("notes.txt", b"{\\rtf1\\ansi Bonjour}", "text/plain")},
        headers=AUTH,
    )
    assert r.status_code == 415 and r.json()["code"] == "unsupported_media_type"
    detail = r.json()["detail"]
    assert "RTF" in detail and "Markdown (.md)" in detail and "plain text (.txt)" in detail


async def test_unparsable_options_json_is_400(api_client: httpx.AsyncClient) -> None:
    leaked = "SECRET-OPTIONS-TEXT"
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", PDF.read_bytes(), "application/pdf")},
        data={"options": "{count: 3 " + leaked},
        headers=AUTH,
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_request"
    assert "options" in r.json()["detail"]
    assert leaked not in r.text


async def test_unparsable_json_body_is_400(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post(
        "/v1/quizzes",
        content=b'{"source": {"type": "text", "text": "SECRET-BODY-TEXT"',
        headers={**AUTH, "Content-Type": "application/json"},
    )
    assert r.status_code == 400 and r.json()["code"] == "invalid_request"
    assert "SECRET-BODY-TEXT" not in r.text


async def test_inconsistent_distribution_is_422(api_client: httpx.AsyncClient) -> None:
    body = _markdown_body(count=10)
    body["options"]["difficulty"] = {"easy": 3, "hard": 3}
    r = await api_client.post("/v1/quizzes", json=body, headers=AUTH)
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", PDF.read_bytes(), "application/pdf")},
        data={"options": json.dumps(body["options"])},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "validation_error"


@pytest.mark.parametrize(
    ("path", "field"),
    [
        ((), "sourse"),  # typo of a top-level field
        (("source",), "format"),
        (("options",), "difficulty_level"),
        (("options", "focus"), "chapters"),
        (("options", "focus", "pages"), "step"),
    ],
)
async def test_unknown_request_fields_are_422(
    api_client: httpx.AsyncClient, path: tuple[str, ...], field: str
) -> None:
    body = _markdown_body(count=2)
    body["options"]["focus"] = {"pages": {"from": 1, "to": 1}}
    target = body
    for key in path:
        target = target[key]
    target[field] = "SECRET-UNKNOWN-VALUE"
    r = await api_client.post("/v1/quizzes", json=body, headers=AUTH)
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
    # The source is a union told apart by its type: the path names the kind it was read as.
    located = ("source", "markdown") if path == ("source",) else path
    assert ".".join(("body", *located, field)) in r.json()["detail"]
    assert "SECRET-UNKNOWN-VALUE" not in r.text


async def test_unknown_options_field_in_upload_is_422(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", PDF.read_bytes(), "application/pdf")},
        data={"options": json.dumps({"count": 2, "colour": "SECRET-UNKNOWN-VALUE"})},
        headers=AUTH,
    )
    assert r.status_code == 422 and r.json()["code"] == "validation_error"
    assert "form.options.colour" in r.json()["detail"]
    assert "SECRET-UNKNOWN-VALUE" not in r.text


async def test_requires_auth(api_client: httpx.AsyncClient) -> None:
    r = await api_client.post("/v1/quizzes", json=_markdown_body())
    assert r.status_code == 401 and r.json()["code"] == "unauthorized"
    r = await api_client.post(
        "/v1/quizzes/from-file",
        files={"file": ("cours.pdf", PDF.read_bytes(), "application/pdf")},
        headers={"Authorization": "Bearer wrong"},
    )
    assert r.status_code == 401


async def test_upload_too_large_is_413_from_content_length(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    settings = api_settings.model_copy(
        update={"limits": api_settings.limits.model_copy(update={"max_file_mb": 1})}
    )
    async with make_client(settings, build_service(settings)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            files={"file": ("big.pdf", b"%PDF-" + b"0" * (2 * 1024 * 1024), "application/pdf")},
            headers=AUTH,
        )
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"
    assert r.headers["content-type"].startswith("application/problem+json")


async def test_upload_slightly_over_limit_is_413_from_bounded_read(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    # Within the envelope allowance of the Content-Length check: the chunked read catches it.
    settings = api_settings.model_copy(
        update={"limits": api_settings.limits.model_copy(update={"max_file_mb": 1})}
    )
    async with make_client(settings, build_service(settings)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            files={"file": ("big.pdf", b"0" * (1024 * 1024 + 10), "application/pdf")},
            headers=AUTH,
        )
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"


async def test_credit_limit_maps_to_503(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    def broke(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Exception:
        return CreditLimitReached("Model test/generator returned HTTP 402.")

    async with make_client(api_settings, build_service(api_settings, gen=broke)) as client:
        r = await client.post("/v1/quizzes", json=_markdown_body(), headers=AUTH)
    assert r.status_code == 503 and r.json()["code"] == "credit_limit_reached"
    # The trace exists (the request reached the service): the integrator can quote it.
    assert uuid.UUID(r.headers["x-trace-id"]).version == 7


async def test_server_error_of_a_quiz_route_carries_the_trace_id(
    api_settings: Settings,
) -> None:
    def bug(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> Exception:
        return NotImplementedError("bug")

    app = create_app(api_settings, service=build_service(api_settings, gen=bug))
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)  # read the 500
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        with structlog.testing.capture_logs() as logs:
            r = await client.post("/v1/quizzes", json=_markdown_body(), headers=AUTH)
    assert r.status_code == 500 and r.json()["code"] == "internal_error"
    assert uuid.UUID(r.headers["x-trace-id"]).version == 7
    assert r.headers["x-request-id"] == r.json()["instance"]
    error = next(e for e in logs if e["event"] == "unhandled_exception")
    assert error["trace_id"] == r.headers["x-trace-id"]
    assert error["request_id"] == r.headers["x-request-id"]


async def test_validation_error_has_no_trace_id(api_client: httpx.AsyncClient) -> None:
    body = _markdown_body(count=50)
    r = await api_client.post("/v1/quizzes", json=body, headers=AUTH)
    assert r.status_code == 422 and "x-trace-id" not in r.headers  # rejected before any trace


async def test_every_log_line_of_a_quiz_request_carries_the_trace_id(
    api_client: httpx.AsyncClient, capsys: Any
) -> None:
    configure_logging()  # bind the log stream to the captured stdout
    r = await api_client.post("/v1/quizzes", json=_markdown_body(count=1), headers=AUTH)
    assert r.status_code == 200
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line[:1] == "{"]
    mine = [line for line in lines if line.get("request_id") == r.headers["x-request-id"]]
    assert {line["event"] for line in mine} >= {"quiz_generated", "request"}
    assert all(line.get("trace_id") == r.headers["x-trace-id"] for line in mine)


async def test_logs_never_contain_document_text_or_api_key(
    api_client: httpx.AsyncClient, capsys: Any
) -> None:
    configure_logging()  # bind the log stream to the captured stdout
    marker = "Zorglub quantique unique 7f3a9c"
    text = (
        MD + f"\n\n## Marqueur\n\n{marker} est une phrase que les logs ne doivent jamais contenir."
    )
    r = await api_client.post("/v1/quizzes", json=_markdown_body(text=text), headers=AUTH)
    assert r.status_code == 200
    logs = capsys.readouterr().out
    assert "quiz_generated" in logs
    event = next(
        json.loads(line)
        for line in logs.splitlines()
        if line.startswith("{") and json.loads(line)["event"] == "quiz_generated"
    )
    assert event["status"] == 200 and event["delivered"] == 3 and event["requested"] == 3
    assert event["trace_id"] == r.headers["x-trace-id"] and event["request_id"]
    assert event["api_key_id"] and event["cost_usd"] > 0
    assert marker not in logs and API_KEY not in logs and "sk-or-test" not in logs


class _Streamed:
    """Chunked request body that records how much of it the server consumed."""

    def __init__(self, chunks: int, chunk: bytes, prefix: bytes = b"", suffix: bytes = b"") -> None:
        self.sent = 0
        self._chunks, self._chunk, self._prefix, self._suffix = chunks, chunk, prefix, suffix

    async def __aiter__(self) -> Any:
        yield self._prefix
        self.sent += len(self._prefix)
        for _ in range(self._chunks):
            yield self._chunk
            self.sent += len(self._chunk)
        yield self._suffix


async def test_chunked_json_over_limit_is_413_without_reading_it_all(
    api_client: httpx.AsyncClient,
) -> None:
    # Default max_chars 250000: limit is 250000 x 6 + 64 KiB, about 1.5 MB. Stream 200 MB.
    body = _Streamed(200, b"x" * 1_000_000, prefix=b'{"source": {"type": "text", "text": "')
    r = await api_client.post(
        "/v1/quizzes", content=body, headers={**AUTH, "Content-Type": "application/json"}
    )
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"
    assert r.json()["instance"].startswith("req_")
    assert body.sent < 10_000_000  # cut off right after the limit, not after 200 MB


async def test_chunked_multipart_over_limit_is_413(
    api_settings: Settings, make_client: Callable[..., Any]
) -> None:
    settings = api_settings.model_copy(
        update={"limits": api_settings.limits.model_copy(update={"max_file_mb": 1})}
    )
    boundary = "qtboundary"
    prefix = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n'
        "Content-Type: application/pdf\r\n\r\n"
    ).encode()
    suffix = f"\r\n--{boundary}--\r\n".encode()
    body = _Streamed(100, b"0" * 1_000_000, prefix=prefix, suffix=suffix)
    async with make_client(settings, build_service(settings)) as client:
        r = await client.post(
            "/v1/quizzes/from-file",
            content=body,
            headers={**AUTH, "Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"
    assert body.sent < 10_000_000
