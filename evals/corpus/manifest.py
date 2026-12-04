"""Model of ``evals/datasets/corpus/manifest.yaml`` and the helpers every corpus script shares.

The manifest follows the suites of ``evals/datasets/*/manifest.yaml`` (id, path, format,
language, license, source_url, options) and extends them: origin (committed, downloaded,
generated or only listed), download URL and SHA-256, categories, pages, attribution, how the
document is submitted, the expected result today and in the target version, and the ground
truth of OCR pages.
"""

import hashlib
from pathlib import Path
from typing import Any, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from quiztonic.domain.options import QuizOptions

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = REPO_ROOT / "evals" / "datasets" / "corpus"
MANIFEST_PATH = CORPUS_DIR / "manifest.yaml"
DOWNLOADS_DIR = CORPUS_DIR / "downloads"
GENERATED_DIR = CORPUS_DIR / "generated"

Format = Literal[
    "text",
    "markdown",
    "pdf",
    "docx",
    "pptx",
    "xlsx",
    "docm",
    "pptm",
    "doc",
    "png",
    "jpeg",
    "webp",
    "heic",
    "gif",
    "tiff",
    "bmp",
    "html",
    "url",
    "srt",
    "vtt",
    "epub",
    "odt",
    "odp",
    "rtf",
    "svg",
    "zip",
    "binary",
]
Origin = Literal["committed", "download", "generated", "listed"]
# How the document reaches QuizTonic: JSON body of POST /v1/quizzes (plain text or Markdown),
# file upload to POST /v1/quizzes/from-file, URL (F-6), or not submitted at all.
Submit = Literal["json_text", "json_markdown", "upload", "url", "none"]
Language = Literal["fr", "en", "de", "es", "la", "mixed", "none"]
Phase = Literal["P0", "P1", "P2", "out_of_scope"]


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Download(_Model):
    url: str
    sha256: str | None = None
    bytes: int | None = None


class Today(_Model):
    """Result of today's ``ingest()``: what ``make reading-check`` compares."""

    result: Literal["accepted", "rejected", "not_checked"]
    http: int | None = None
    code: str | None = None
    warnings: list[str] = Field(default_factory=list)
    skipped_pages: list[int] | None = None
    damaged_pages: list[int] | None = None
    language: Literal["fr", "en", "other"] | None = None
    pages: int | None = None
    # Highest character error rate of the text read against the ground truth (0.0: the same
    # text, layout and case aside); unset, the rate is only reported.
    max_cer: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _rejection_has_code(self) -> Self:
        if self.result == "rejected" and (self.http is None or self.code is None):
            raise ValueError("a rejection needs its http status and problem code")
        return self


class Target(_Model):
    """Expected behaviour of the final version (not checked by code yet)."""

    phase: Phase
    result: Literal["accepted", "rejected", "undecided"]
    http: int | None = None
    code: str | None = None
    ocr_pages: list[int] | None = None
    warnings: list[str] = Field(default_factory=list)
    notes: str | None = None


class Expected(_Model):
    today: Today
    target: Target


class Entry(_Model):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]*$")
    path: str | None
    format: Format
    language: Language
    license: str
    attribution: str
    source_url: str | None
    origin: Origin
    submit: Submit
    categories: list[str] = Field(min_length=1)
    pages: int | None = None
    download: Download | None = None
    generator: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    options: QuizOptions | None = None
    ground_truth: str | None = None
    expected: Expected
    notes: str | None = None

    @model_validator(mode="after")
    def _origin_fields(self) -> Self:
        if (self.origin == "download") != (self.download is not None):
            raise ValueError("a 'download' block is required for, and only for, downloads")
        if (self.origin == "generated") != (self.generator is not None):
            raise ValueError("a 'generator' is required for, and only for, generated files")
        if self.origin != "listed" and self.path is None:
            raise ValueError("only a listed entry (URL) may have no path")
        return self

    def file(self) -> Path:
        if self.path is None:
            raise ValueError(f"{self.id} has no file")
        return (CORPUS_DIR / self.path).resolve()


def load_manifest(path: Path = MANIFEST_PATH) -> list[Entry]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = [Entry.model_validate(item) for item in raw]
    ids = [entry.id for entry in entries]
    duplicates = sorted({entry_id for entry_id in ids if ids.count(entry_id) > 1})
    if duplicates:
        raise ValueError(f"duplicate ids in the manifest: {', '.join(duplicates)}")
    return entries


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
