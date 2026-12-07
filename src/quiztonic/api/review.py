"""The demo's review mode: ``POST /demo/reviews`` saves the owner's judgment of a quiz.

Only there when ``QUIZTONIC_DEMO__REVIEW_DIR`` is set (``start_demo.sh`` sets it), and out of
the OpenAPI contract like the demo page itself (DESIGN C-new).

The page re-sends the source with the review instead of the server keeping each upload in
memory until a review arrives. The server then holds nothing between requests, no upload of an
API client is ever kept, a server restart (``--reload`` restarts on every change in ``src/``)
loses nothing, and the source saved is the one the page holds for that quiz. The page keeps
the ``File`` it uploaded, or the pasted text, next to the draft review.

Each review is one folder under the review directory: ``review.json`` (a ``ReviewRecord``) and
the source copy under ``source/``. Logs name the review id and counts only: never the file
name, the document, the quiz or the reviewer's comments.
"""

import hashlib
import json
import re
import shutil
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import structlog
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from quiztonic import __version__
from quiztonic.api.auth import require_api_key
from quiztonic.api.deps import SettingsDep
from quiztonic.api.limits import REVIEW_PATH
from quiztonic.api.routes import read_limited
from quiztonic.config import Settings
from quiztonic.domain.errors import InvalidRequest
from quiztonic.domain.review import (
    ReviewRecord,
    ReviewSubmission,
    ServerInfo,
    StoredSource,
)

# The JSON part: a 20-question response with its citations weighs about 100 KB.
MAX_RECORD_MB = 8
RECORD_FILE = "review.json"
SOURCE_FOLDER = "source"
# Settings that shape a quiz; none of them holds a secret.
_RECORDED_SETTINGS = {"models", "reasoning", "generation", "ocr", "limits", "web"}
_UNSAFE_NAME_CHARS = re.compile(r"[^\w.-]+")
_MAX_NAME_CHARS = 100

logger = structlog.get_logger("quiztonic.api.review")
router = APIRouter(include_in_schema=False)


@router.post(REVIEW_PATH, status_code=201)
async def save_review(
    settings: SettingsDep,
    api_key_id: Annotated[str, Depends(require_api_key)],
    record: Annotated[UploadFile, File(description="The ReviewSubmission, as JSON.")],
    source: Annotated[UploadFile | None, File(description="The file or the text.")] = None,
) -> dict[str, str]:
    review_dir = settings.demo.review_dir
    if review_dir is None:  # the route is only mounted with a review directory
        raise InvalidRequest("Review mode is off.")
    submission = _parse_submission(await read_limited(record, MAX_RECORD_MB))
    data: bytes | None = None
    if submission.source_kind != "url":
        if source is None:
            raise InvalidRequest("The 'source' part is required for a file or a text.")
        data = await read_limited(source, settings.limits.max_file_mb)
    filename = source.filename if source is not None else None
    server = await run_in_threadpool(server_info, settings)
    saved = await run_in_threadpool(
        store_review, review_dir, submission, data, filename, server, datetime.now(UTC)
    )
    reviewed = [q for q in submission.review.questions if not q.skipped]
    logger.info(
        "review_saved",
        review_id=saved.review_id,
        source_kind=submission.source_kind,
        size_bytes=saved.source.size_bytes,
        questions=len(submission.review.questions),
        reviewed=len(reviewed),
        trace_id=submission.result.report.trace_id,
        api_key_id=api_key_id,
    )
    return {"review_id": saved.review_id}


def _parse_submission(raw: bytes) -> ReviewSubmission:
    try:
        return ReviewSubmission.model_validate_json(raw)
    except ValidationError as exc:
        # Only location, message and type: never the submitted text.
        details = exc.errors(include_input=False, include_url=False, include_context=False)
        if any(error["type"] == "json_invalid" for error in details):
            raise InvalidRequest("The 'record' part is not valid JSON.") from None
        errors = [
            {"loc": ("record", *error["loc"]), "msg": error["msg"], "type": error["type"]}
            for error in details
        ]
        raise RequestValidationError(errors) from None


def store_review(
    review_dir: Path,
    submission: ReviewSubmission,
    data: bytes | None,
    filename: str | None,
    server: ServerInfo,
    saved_at: datetime,
) -> ReviewRecord:
    """Write one review folder, complete or not at all (written aside, then renamed)."""
    review_id = f"{saved_at:%Y-%m-%dT%H-%M-%S}_{uuid.uuid4().hex[:8]}"
    review_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    staging = review_dir / f".{review_id}.partial"
    staging.mkdir(mode=0o700)
    try:
        record = _write_record(staging, review_id, submission, data, filename, server, saved_at)
        staging.rename(review_dir / review_id)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return record


def _write_record(
    staging: Path,
    review_id: str,
    submission: ReviewSubmission,
    data: bytes | None,
    filename: str | None,
    server: ServerInfo,
    saved_at: datetime,
) -> ReviewRecord:
    stored_as: str | None = None
    if data is not None:
        name = _source_name(submission, filename)
        (staging / SOURCE_FOLDER).mkdir()
        (staging / SOURCE_FOLDER / name).write_bytes(data)
        stored_as = f"{SOURCE_FOLDER}/{name}"
    record = ReviewRecord(
        review_id=review_id,
        saved_at=saved_at,
        source=StoredSource(
            kind=submission.source_kind,
            filename=filename if submission.source_kind == "file" else None,
            stored_as=stored_as,
            sha256=hashlib.sha256(data).hexdigest() if data is not None else None,
            size_bytes=len(data) if data is not None else None,
            url=submission.url,
        ),
        options=submission.options,
        result=submission.result,
        review=submission.review,
        server=server,
    )
    (staging / RECORD_FILE).write_text(
        json.dumps(record.model_dump(mode="json", by_alias=True), ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return record


def _source_name(submission: ReviewSubmission, filename: str | None) -> str:
    if submission.source_kind == "markdown":
        return "text.md"
    base = Path(filename or "").name
    safe = _UNSAFE_NAME_CHARS.sub("_", base).strip("._")
    if len(safe) > _MAX_NAME_CHARS:
        stem, dot, suffix = safe.rpartition(".")
        safe = (
            (stem[: _MAX_NAME_CHARS - len(suffix) - 1] + dot + suffix)
            if dot
            else safe[:_MAX_NAME_CHARS]
        )
    return safe or "document"


def server_info(settings: Settings) -> ServerInfo:
    """The version, the commit when the server runs from a git checkout, and the settings."""
    commit, dirty = _git_commit()
    return ServerInfo(
        version=__version__,
        commit=commit,
        commit_dirty=dirty,
        settings=settings.model_dump(mode="json", include=_RECORDED_SETTINGS),
    )


def _git_commit() -> tuple[str | None, bool | None]:
    here = Path(__file__).resolve().parent
    try:
        commit = _git(here, "rev-parse", "HEAD")
        dirty = bool(_git(here, "status", "--porcelain", "--untracked-files=no"))
    except OSError, subprocess.SubprocessError:
        return None, None  # no git, or not a checkout: the Docker image
    return commit, dirty


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(  # noqa: S603 - fixed argv, no shell
        ["git", "-C", str(cwd), *args],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
        timeout=5,
    ).stdout.strip()
