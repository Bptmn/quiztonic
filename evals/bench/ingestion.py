"""Free tier 1: what today's ingestion extracts from every runnable file of the benchmark.

For each file in a format the ingestion reads (the main file and the runnable variants), the
fingerprint records the character, passage and section counts, the detected language, the
pages read and skipped, and the SHA-256 of the extracted text. The recorded fingerprint lives
with the results (``evals/results/<bench>/ingestion.json``), not in the frozen folder: it
belongs to the code. A difference means the ingestion changed, so two runs on either side
are not measuring the same text; ``--update`` records the new state once it is understood.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from evals.bench.manifest import RESULTS_DIR, RUNNABLE_FORMATS, BenchFile, Benchmark
from quiztonic.config import Settings
from quiztonic.domain.errors import QuizTonicError
from quiztonic.ingestion.sources import PdfSource, Source, TextSource, ingest


def source_of(bench: Benchmark, file: BenchFile) -> Source:
    path = bench.path(file)
    if file.format == "pdf":
        return PdfSource(data=path.read_bytes(), filename=path.name)
    text = path.read_text(encoding="utf-8")
    return TextSource(text=text, format="markdown" if file.format == "markdown" else "plain")


def fingerprint(bench: Benchmark, file: BenchFile, settings: Settings) -> dict[str, Any]:
    try:
        document = ingest(source_of(bench, file), settings.limits)
    except QuizTonicError as exc:
        return {"error": exc.code}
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
    }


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
            differences.append((path, "recorded but not on disk (download it: make bench-fetch)"))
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
