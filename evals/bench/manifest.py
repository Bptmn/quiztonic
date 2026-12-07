"""The manifest of a frozen benchmark version: documents, splits, files, tiers and gates.

A benchmark version is a folder ``evals/datasets/bench-v<MAJOR>/`` whose ``manifest.yaml``
pins every file by SHA-256. Committed files sit under ``documents/`` and ``components/``;
downloaded files (``url`` set) go to ``downloads/``, which git ignores. ``SHA256SUMS`` lists
the committed files, and ``tests/unit/test_bench_freeze.py`` pins its digest per version, so a
silent change to the data fails the tests (C-25).
"""

import hashlib
import re
from datetime import date
from functools import cached_property
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from quiztonic.domain.options import QuizOptions

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASETS_DIR = REPO_ROOT / "evals" / "datasets"
RESULTS_DIR = REPO_ROOT / "evals" / "results"
CURRENT = "bench-v1"
MANIFEST_NAME = "manifest.yaml"
SUMS_NAME = "SHA256SUMS"
DOWNLOADS = "downloads"

Split = Literal["dev", "test"]
FileFormat = Literal["text", "markdown", "pdf", "docx", "pptx", "html", "odt", "odp", "epub"]
# Formats the ingestion reads today; the other variants wait for their phase
# (docs/product.md#9-constraints).
RUNNABLE_FORMATS: frozenset[str] = frozenset({"text", "markdown", "pdf"})
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class BenchFile(_Model):
    """One file of a document, pinned by its SHA-256 and size.

    ``kind``: ``source`` is the reference text or file the benchmark runs; ``native`` is the
    author's own export in another format; ``generated`` is produced from the source by
    ``evals/bench/variants.py`` (``generator`` names how) and committed, so that a change in a
    rendering library cannot alter it silently.
    """

    path: str
    format: FileFormat
    kind: Literal["source", "native", "generated"] = "source"
    phase: Literal["P0", "P1", "P2"] = "P0"
    sha256: str
    bytes: int = Field(gt=0)
    url: str | None = None
    generator: str | None = None
    truth: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _check(self) -> BenchFile:
        if not _SHA256.match(self.sha256):
            raise ValueError(f"{self.path}: sha256 must be 64 lowercase hex characters")
        downloaded = self.url is not None
        if downloaded != self.path.startswith(f"{DOWNLOADS}/"):
            raise ValueError(f"{self.path}: downloaded files and only they live in downloads/")
        if (self.kind == "generated") != (self.generator is not None):
            raise ValueError(f"{self.path}: a generated file names its generator, others do not")
        if downloaded and not self.url.startswith("https://"):  # type: ignore[union-attr]
            raise ValueError(f"{self.path}: download over https only")
        return self

    @property
    def committed(self) -> bool:
        return self.url is None


class BenchDocument(_Model):
    """A document of the benchmark, with its split, provenance and question options."""

    id: str
    split: Split
    title: str
    language: Literal["fr", "en"]
    domain: str
    genre: Literal[
        "course",
        "lecture_notes",
        "slides",
        "thesis",
        "article",
        "report",
        "guide",
        "official",
        "web_page",
        "essay",
        "history_book",
        "popular_science",
    ]
    level: str
    license: str
    attribution: str
    source_url: str | None
    published: str
    # C0 never published (written for QuizTonic); C1 published after the training cutoff of every
    # pipeline model; C2 public but little exposed; C3 widely copied (Wikipedia, Gutenberg...).
    contamination: Literal["C0", "C1", "C2", "C3"]
    invented_facts: bool = False
    tuning_exposed: bool
    origin: str
    main: BenchFile
    variants: list[BenchFile] = []
    options: QuizOptions
    notes: str | None = None

    @model_validator(mode="after")
    def _check(self) -> BenchDocument:
        if self.main.kind != "source" or self.main.format not in RUNNABLE_FORMATS:
            raise ValueError(f"{self.id}: the main file is a runnable source")
        if self.tuning_exposed and self.split == "test":
            raise ValueError(f"{self.id}: a document seen while tuning cannot be in test")
        if not re.match(r"^\d{4}(-\d{2}(-\d{2})?)?$", self.published):
            raise ValueError(f"{self.id}: published is YYYY, YYYY-MM or YYYY-MM-DD")
        return self

    @property
    def files(self) -> list[BenchFile]:
        return [self.main, *self.variants]


class RegressionRule(_Model):
    """A paired comparison rule: flagged when the 95% interval of the per-document mean change
    excludes zero and the change goes past ``threshold`` (absolute) or ``relative`` (share)."""

    direction: Literal["higher", "lower"]
    threshold: float | None = None
    relative: float | None = None
    blocking: bool = True

    @model_validator(mode="after")
    def _check(self) -> RegressionRule:
        if (self.threshold is None) == (self.relative is None):
            raise ValueError("give exactly one of threshold and relative")
        return self


class Gates(_Model):
    citations_valid_min: float = 1.0
    delivery_rate_min: float = 0.95
    max_document_errors: int = 0
    regressions: dict[str, RegressionRule]


class Component(_Model):
    status: Literal["ready", "pending", "phase"]
    description: str
    path: str | None = None


class BenchManifest(_Model):
    kind: Literal["quiztonic-bench"]
    name: str
    version: str
    frozen: date
    description: str
    contamination_reference: str
    default_seed: int
    tiers: dict[str, list[str]]
    test_reads_per_version: int = Field(ge=1)
    gates: Gates
    components: dict[str, Component]
    documents: list[BenchDocument]

    @model_validator(mode="after")
    def _check(self) -> BenchManifest:
        if not _SEMVER.match(self.version):
            raise ValueError("version is MAJOR.MINOR.PATCH")
        ids = [d.id for d in self.documents]
        if len(ids) != len(set(ids)):
            raise ValueError("document ids are unique")
        paths = [f.path for d in self.documents for f in d.files]
        if len(paths) != len(set(paths)):
            raise ValueError("file paths are unique")
        for tier, members in self.tiers.items():
            unknown = set(members) - set(ids)
            if unknown:
                raise ValueError(f"tier {tier} names unknown documents {sorted(unknown)}")
        for name in ("dev", "test", "full"):
            if name in self.tiers:
                raise ValueError(f"tier {name} is implicit (the splits)")
        return self

    def documents_for(self, tier: str) -> list[BenchDocument]:
        """Documents of a tier: a named tier, ``dev``, ``test`` or ``full`` (both splits)."""
        if tier == "full":
            return list(self.documents)
        if tier in ("dev", "test"):
            return [d for d in self.documents if d.split == tier]
        if tier not in self.tiers:
            raise KeyError(f"unknown tier {tier}")
        by_id = {d.id: d for d in self.documents}
        return [by_id[i] for i in self.tiers[tier]]

    def document(self, document_id: str) -> BenchDocument:
        return next(d for d in self.documents if d.id == document_id)


class Benchmark:
    """A benchmark folder and its parsed manifest."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.name = folder.name

    @classmethod
    def load(cls, name: str = CURRENT, datasets_dir: Path = DATASETS_DIR) -> Benchmark:
        return cls(datasets_dir / name)

    @property
    def manifest_path(self) -> Path:
        return self.folder / MANIFEST_NAME

    @cached_property
    def manifest(self) -> BenchManifest:
        raw = yaml.safe_load(self.manifest_path.read_text(encoding="utf-8"))
        return BenchManifest.model_validate(raw)

    @property
    def manifest_digest(self) -> str:
        """SHA-256 of ``manifest.yaml``, which pins every file: the identity of the data."""
        return hashlib.sha256(self.manifest_path.read_bytes()).hexdigest()

    def path(self, file: BenchFile) -> Path:
        return self.folder / file.path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()
