"""Free tier 1: what today's ingestion extracts from every runnable file of the benchmark.

For each file in a format the ingestion reads (the main file and the runnable variants), the
fingerprint records the character, passage and section counts, the detected language, the
pages read and skipped, and the SHA-256 of the extracted text. The recorded fingerprint lives
with the results (``evals/results/<bench>/ingestion.json``), not in the frozen folder: it
belongs to the code. A difference means the ingestion changed, so two runs on either side
are not measuring the same text; ``--update`` records the new state once it is understood.

Each run also pins the text it read (:class:`IngestionPin`): ``compare`` refuses two runs whose
texts differ, so runs on either side of an ingestion change cannot be compared by mistake.

OCR (F-35) runs in the service, not here: the fingerprint of a PDF names the pages the service
would send to OCR (``ocr_pages``), and a run's pin marks those pages with the OCR model, since
that model writes their text.
"""

import hashlib
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from evals.bench.manifest import (
    RESULTS_DIR,
    RUNNABLE_FORMATS,
    BenchDocument,
    BenchFile,
    Benchmark,
)
from quiztonic.config import Settings
from quiztonic.domain.errors import QuizTonicError
from quiztonic.ingestion.pdf import extract_pdf_pages, select_ocr_pages
from quiztonic.ingestion.sources import FileSource, Source, TextSource, ingest


def source_of(bench: Benchmark, file: BenchFile) -> Source:
    path = bench.path(file)
    if file.format == "pdf":
        return FileSource(data=path.read_bytes(), filename=path.name)
    text = path.read_text(encoding="utf-8")
    return TextSource(text=text, format="markdown" if file.format == "markdown" else "plain")


def ocr_route(source: Source, settings: Settings) -> list[int] | str:
    """The pages the service sends to OCR (empty for text), or the error code that stops it."""
    if not isinstance(source, FileSource):
        return []
    try:
        pages = extract_pdf_pages(source.data, settings.limits)
        return select_ocr_pages(pages, settings.limits.max_ocr_pages)
    except QuizTonicError as exc:
        return exc.code


def fingerprint(bench: Benchmark, file: BenchFile, settings: Settings) -> dict[str, Any]:
    """What the ingestion extracts without OCR, plus the pages OCR would read (when any)."""
    source = source_of(bench, file)
    route = ocr_route(source, settings)
    ocr = {"ocr_pages": route} if route else {}
    try:
        document = ingest(source, settings.limits)
    except QuizTonicError as exc:
        return {"error": exc.code, **ocr}
    stats = document.stats
    return {
        "language": document.language,
        "chars": len(document.text),
        "passages": len(document.passages),
        "sections": len(document.sections),
        "pages": stats.pages,
        "skipped_pages": list(stats.skipped_pages),
        "damaged_pages": list(stats.damaged_pages),
        "text_sha256": hashlib.sha256(document.text.encode("utf-8")).hexdigest(),
        **ocr,
    }


class IngestionPin(BaseModel):
    """The text a run read: per document, the SHA-256 of what the ingestion extracted.

    Only the text counts, not the passages or sections cut from it: segmentation settings are
    configuration a comparison may study, while the extracted text is the benchmark's input.
    ``texts`` maps each document id to the ``text_sha256`` of its main file (the one a run
    reads, also in ``ingestion.json``), or to ``error:<code>`` when the ingestion refuses it.
    When OCR is on and reads pages of the file, ``+ocr:<model>:<pages>`` follows: the OCR model
    writes the text of those pages, so runs with another OCR model, or without OCR, differ.
    """

    sha256: str
    texts: dict[str, str]


def texts_digest(texts: dict[str, str]) -> str:
    """One SHA-256 over the per-document text fingerprints, whatever their order."""
    payload = "".join(f"{doc_id}\t{value}\n" for doc_id, value in sorted(texts.items()))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run_pin(
    bench: Benchmark, documents: Iterable[BenchDocument], settings: Settings
) -> IngestionPin:
    """What today's ingestion extracts from the main file of each document a run reads."""
    texts = {}
    for document in documents:
        result = fingerprint(bench, document.main, settings)
        value = result.get("text_sha256") or f"error:{result['error']}"
        route = result.get("ocr_pages")
        if settings.ocr.enabled and isinstance(route, list) and route:
            value += f"+ocr:{settings.models.ocr}:{','.join(map(str, route))}"
        texts[document.id] = value
    return IngestionPin(sha256=texts_digest(texts), texts=texts)


def current(bench: Benchmark, settings: Settings) -> dict[str, dict[str, Any]]:
    """Fingerprints of every runnable file present on disk, keyed by file path."""
    result = {}
    for document in bench.manifest.documents:
        for file in document.files:
            if file.format in RUNNABLE_FORMATS and bench.path(file).exists():
                result[file.path] = {"document": document.id, **fingerprint(bench, file, settings)}
    return result


def recorded_path(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> Path:
    return results_dir / bench.name / "ingestion.json"


def compare(
    recorded: dict[str, dict[str, Any]], now: dict[str, dict[str, Any]]
) -> list[tuple[str, str]]:
    """``(path, difference)`` for every file whose fingerprint changed, appeared or vanished."""
    differences = []
    for path in sorted(set(recorded) | set(now)):
        before, after = recorded.get(path), now.get(path)
        if before is None:
            differences.append((path, "new file, not recorded"))
        elif after is None:
            differences.append((path, "recorded but not on disk (download it: make quality-fetch)"))
        elif before != after:
            keys = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
            changes = ", ".join(f"{k}: {before.get(k)} → {after.get(k)}" for k in keys)
            differences.append((path, changes))
    return differences


def write(path: Path, fingerprints: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(fingerprints, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
    )
