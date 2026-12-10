"""Public API routes: health, readiness and quiz generation from text, URL or file.

Routes only translate HTTP into a ``Source`` and ``QuizOptions`` and hand them to
``QuizService.generate``; every domain error becomes an RFC 9457 problem (``problems.py``).
Uploads are read in chunks so the size cap applies before the whole file is in memory, and a
client that disconnects stops its quiz (``disconnect.py``).
"""

import sqlite3
import uuid
from typing import Annotated, assert_never

import structlog
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from quiztonic import __version__
from quiztonic.api.auth import ApiKeyId
from quiztonic.api.demo import NotInDemo
from quiztonic.api.deps import CatalogDep, OptionalStoreDep, ServiceDep, SettingsDep
from quiztonic.api.disconnect import until_disconnect
from quiztonic.api.schemas import QuizFromTextRequest, UrlSourceIn, problem_responses
from quiztonic.domain.errors import InvalidRequest, PayloadTooLarge, UpstreamUnavailable
from quiztonic.domain.memory import QuizResponse, SourceKind, title_of
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import QuizResult
from quiztonic.domain.sources import FileSource, Source, TextSource, UrlSource
from quiztonic.storage.quizzes import QuizStore

router = APIRouter()

_CHUNK_BYTES = 1024 * 1024
_COMMON_PROBLEMS = {
    401: "Missing or invalid API key.",
    403: "Refused on the public demo instance (demo_read_only).",
    422: "Invalid request, unusable document or no valid question.",
    503: "Model provider unavailable or credit limit reached.",
}


_TEXT_PROBLEMS = problem_responses(
    {
        400: "The JSON body is not valid JSON.",
        413: "Payload, web page or document length above the limits.",
        415: "The address leads to a file that is not a web page, such as a PDF to send to "
        "POST /v1/quizzes/from-file.",
        **_COMMON_PROBLEMS,
        422: "Invalid request, address refused (not a public web page), unusable document or "
        "no valid question.",
        502: "The web page could not be fetched.",
        504: "The web page did not arrive in time.",
    }
)
_FILE_PROBLEMS = problem_responses(
    {
        400: "The options field is not valid JSON, or the multipart form is malformed.",
        413: "File size, page or slide count, pages to read by OCR, image pixels, archive "
        "(Word, PowerPoint, OpenDocument, EPUB) or document length above the limits.",
        415: "The file format is not accepted; the message names it and lists the accepted "
        "formats (PDF, Word, PowerPoint, OpenDocument text or presentation, EPUB, SRT or "
        "WebVTT subtitles, PNG, JPEG or WebP image, Markdown, plain text).",
        **_COMMON_PROBLEMS,
    }
)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get(
    "/ready",
    responses=problem_responses({503: "Model catalog check failing."}),
)
async def ready(catalog: CatalogDep, settings: SettingsDep) -> dict[str, str]:
    if settings.demo:  # calls no model, so it needs no catalog (C-72)
        return {"status": "ready"}
    if catalog is None:
        raise UpstreamUnavailable("The model catalog has not been checked yet.")
    check = await catalog.current()
    if not check.ok:
        raise UpstreamUnavailable(
            "The OpenRouter model catalog check is failing; the server logs give the reasons."
        )
    return {"status": "ready"}


@router.post("/quizzes", responses=_TEXT_PROBLEMS)
async def create_quiz(
    _demo: NotInDemo,
    body: QuizFromTextRequest,
    request: Request,
    service: ServiceDep,
    store: OptionalStoreDep,
    api_key_id: ApiKeyId,
) -> QuizResponse:
    """Generate a quiz from plain text, Markdown or the address of a public web page; the
    quiz memory keeps it under the returned ``id``."""
    source: Source
    if isinstance(body.source, UrlSourceIn):
        source = UrlSource(url=body.source.url)
    else:
        source = TextSource(
            text=body.source.text,
            format="markdown" if body.source.type == "markdown" else "plain",
        )
    result = await _generate(service, source, body.options, request, api_key_id)
    return await _remember(store, result, source, api_key_id)


@router.post("/quizzes/from-file", responses=_FILE_PROBLEMS)
async def create_quiz_from_file(
    _demo: NotInDemo,
    request: Request,
    service: ServiceDep,
    settings: SettingsDep,
    store: OptionalStoreDep,
    api_key_id: ApiKeyId,
    file: Annotated[
        UploadFile,
        File(
            description="The document: a PDF, a Word (.docx) or PowerPoint (.pptx) file, an "
            "OpenDocument text or presentation (.odt, .odp), an EPUB book, a subtitle file "
            "(.srt, .vtt), an image of text (PNG, JPEG or WebP, read by OCR), or a Markdown "
            "(.md) or plain-text (.txt) file; text files in UTF-8 or in UTF-16 with a byte "
            "order mark. The format is read from the content."
        ),
    ],
    options: Annotated[str, Form(description="Quiz options, as a JSON object.")] = "{}",
) -> QuizResponse:
    """Generate a quiz from an uploaded file: PDF, Word, PowerPoint, OpenDocument, EPUB,
    subtitles, image, Markdown or plain text; the quiz memory keeps it under the returned
    ``id``."""
    parsed = _parse_options(options)
    data = await read_limited(file, settings.limits.max_file_mb)
    source = FileSource(data=data, filename=file.filename)
    result = await _generate(service, source, parsed, request, api_key_id)
    return await _remember(store, result, source, api_key_id)


async def _remember(
    store: QuizStore | None, result: QuizResult, source: Source, api_key_id: str
) -> QuizResponse:
    """Store the delivered quiz in the quiz memory, when it is on. A quiz that cannot be stored
    (disk full, file locked) is still delivered, with a null ``id``: it is paid for."""
    quiz_id: str | None = None
    if store is not None:
        kind: SourceKind
        match source:
            case FileSource():
                kind, label = "file", source.filename or ""
            case UrlSource():
                kind, label = "url", source.url
            case TextSource():
                kind, label = ("markdown" if source.format == "markdown" else "text"), source.text
            case _:
                assert_never(source)
        title = title_of(label)
        try:
            quiz_id = await store.save(result, owner=api_key_id, title=title, source_kind=kind)
        except (OSError, sqlite3.Error) as exc:
            structlog.get_logger("quiztonic.api").warning(
                "quiz_not_stored", error=type(exc).__name__
            )
    return QuizResponse(quiz=result.quiz, report=result.report, id=quiz_id)


async def _generate(
    service: ServiceDep,
    source: Source,
    options: QuizOptions,
    request: Request,
    api_key_id: str,
) -> QuizResult:
    trace_id = uuid.uuid7()
    # RequestContextMiddleware puts it in the X-Trace-ID header of the response, errors
    # included, and every later log line of the request carries it (docs/operations.md#6-logs).
    request.state.trace_id = str(trace_id)
    structlog.contextvars.bind_contextvars(trace_id=str(trace_id))
    # The body is read by now: a client that leaves stops the generation (C-62).
    return await until_disconnect(
        request.receive,
        service.generate(
            source,
            options,
            request_id=str(request.state.request_id),
            trace_id=trace_id,
            api_key_id=api_key_id,
        ),
    )


def _parse_options(raw: str) -> QuizOptions:
    try:
        return QuizOptions.model_validate_json(raw)
    except ValidationError as exc:
        # Only location, message and type: never the submitted text.
        details = exc.errors(include_input=False, include_url=False, include_context=False)
        if any(error["type"] == "json_invalid" for error in details):
            raise InvalidRequest("The 'options' form field is not valid JSON.") from None
        errors = [
            {"loc": ("form", "options", *error["loc"]), "msg": error["msg"], "type": error["type"]}
            for error in details
        ]
        raise RequestValidationError(errors) from None


async def read_limited(file: UploadFile, max_file_mb: int) -> bytes:
    """Read the upload in chunks, stopping as soon as the limit is exceeded."""
    limit = max_file_mb * 1024 * 1024
    chunks: list[bytes] = []
    size = 0
    while chunk := await file.read(_CHUNK_BYTES):
        size += len(chunk)
        if size > limit:
            raise PayloadTooLarge(f"The file is above the maximum of {max_file_mb} MB.")
        chunks.append(chunk)
    return b"".join(chunks)
