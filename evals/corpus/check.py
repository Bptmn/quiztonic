"""Run the corpus through today's ingestion and compare with the manifest (no model, no cost).

    uv run python -I evals/corpus/check.py [--only ID ...] [--no-audit] [--no-report]

Each document submitted as JSON text or Markdown, or as an upload, is turned into the source
the API would build (``TextSource`` for the JSON route, ``FileSource`` for an upload, whose
format the ingestion reads from its content), then goes through ``ingest()`` with the default
limits. A saved web page (``submit: url`` with a file) is read by ``ingest_page`` as the page
the fetcher would have received from its ``source_url`` (F-6); live addresses are not fetched.
The warnings come from the service's own ``report_warnings``. The outcome (accepted or the
HTTP problem, warnings, skipped and damaged pages, language, page count) is compared with
``expected.today``; an entry marked ``not_checked`` is run and reported without being
compared. When an accepted document has a ground truth (a ``*.truth.txt`` or a source text:
the whole text; a ``*.truth.json``: one text per page), the character error rate of the text
read against it is reported, and checked against ``expected.today.max_cer`` when set. PDFs
that open are also audited page by page with ``docs/research/scripts/pdf_page_audit.py``,
which proposes the pages to OCR (F-35).

The run is local and offline: no network, no LLM, no OpenRouter call. It writes
``results/ingestion_check.md`` (deterministic, committed) and exits with 1 on a mismatch or a
missing file (run ``make reading-fetch`` first).
"""

import argparse
import importlib.util
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from types import ModuleType

if __package__ in (None, ""):  # run by path under ``python -I``: import this repository
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evals.corpus.manifest import CORPUS_DIR, REPO_ROOT, Entry, load_manifest
from evals.ocr import cer
from quiztonic.config import Limits
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import QuizOptions
from quiztonic.ingestion.sources import FileSource, Source, TextSource, ingest, ingest_page
from quiztonic.ingestion.web import WebPage
from quiztonic.service import report_warnings

REPORT_PATH = CORPUS_DIR / "results" / "ingestion_check.md"


@dataclass
class Observed:
    result: str  # accepted, rejected, missing, skipped
    http: int | None = None
    code: str | None = None
    warnings: list[str] = field(default_factory=list)
    skipped_pages: list[int] = field(default_factory=list)
    damaged_pages: list[int] = field(default_factory=list)
    language: str | None = None
    pages: int | None = None
    chars: int | None = None
    # Character error rate of the text read against the entry's ground truth, when it has one.
    cer: float | None = None

    def summary(self) -> str:
        if self.result == "rejected":
            return f"{self.http} {self.code}"
        if self.result != "accepted":
            return self.result
        parts = [f"accepté, {self.language}"]
        if self.pages:
            parts.append(f"{self.pages} p.")
        if self.chars is not None:
            parts.append(f"{self.chars} car.")
        if self.warnings:
            parts.append(", ".join(self.warnings))
        if self.skipped_pages:
            parts.append(f"ignorées {_pages(self.skipped_pages)}")
        if self.damaged_pages:
            parts.append(f"abîmées {_pages(self.damaged_pages)}")
        if self.cer is not None:
            parts.append(f"CER {_percent(self.cer)}")
        return " ; ".join(parts)


@dataclass
class Row:
    entry: Entry
    observed: Observed
    status: str  # ok, MISMATCH, observed, missing, skipped
    differences: list[str]
    audit: str = ""


def _percent(value: float) -> str:
    return f"{value * 100:.1f} %"


def _pages(numbers: list[int]) -> str:
    if len(numbers) > 8:
        return f"{numbers[0]}-{numbers[-1]} ({len(numbers)})"
    return ",".join(str(n) for n in numbers)


def source_for(entry: Entry) -> Source | None:
    """The source the API would build for this entry, or None if it is not submitted today."""
    path = entry.file()
    if entry.submit in ("json_text", "json_markdown"):
        # A JSON body carries a Unicode string: the file is UTF-8 by construction.
        text = path.read_bytes().decode("utf-8")
        return TextSource(
            text=text, format="markdown" if entry.submit == "json_markdown" else "plain"
        )
    if entry.submit == "upload":
        return FileSource(data=path.read_bytes(), filename=path.name)
    return None


def truth_text(entry: Entry) -> str | None:
    """The whole expected text of an entry: its ``*.truth.txt`` or source text, or the pages of
    its ``*.truth.json`` in order; None without a ground truth in one of these forms."""
    if entry.ground_truth is None:
        return None
    path = (CORPUS_DIR / entry.ground_truth).resolve()
    if path.name.endswith(".truth.json"):
        pages = json.loads(path.read_text(encoding="utf-8"))
        return "\n\n".join(pages[number] for number in sorted(pages, key=int))
    if path.suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8")
    return None  # another layout, such as the study fixtures' lines per page


def read(entry: Entry) -> Document | None:
    """The document the API would read for this entry, or None if it is not submitted today."""
    if entry.submit == "url":  # a saved page, read as the fetcher would have received it
        url = entry.source_url or entry.file().as_uri()
        return ingest_page(WebPage(url=url, body=entry.file().read_bytes()), Limits())
    source = source_for(entry)
    return None if source is None else ingest(source, Limits())


def observe(entry: Entry) -> Observed:
    if entry.path is None or entry.submit == "none":
        return Observed("skipped")
    if not entry.file().exists():
        return Observed("missing")
    try:
        document = read(entry)
    except QuizTonicError as exc:
        return Observed("rejected", http=exc.status, code=exc.code)
    if document is None:
        return Observed("skipped")
    warnings = report_warnings(QuizOptions(), document)
    stats = document.stats
    truth = truth_text(entry)
    return Observed(
        "accepted",
        warnings=sorted(warnings),
        skipped_pages=list(stats.skipped_pages),
        damaged_pages=list(stats.damaged_pages),
        language=document.language,
        pages=stats.pages or None,
        chars=stats.chars,
        cer=None if truth is None else cer(truth, document.text)[0],
    )


def compare(entry: Entry, observed: Observed) -> list[str]:
    """Differences between the observed outcome and ``expected.today``."""
    today = entry.expected.today
    if observed.result != today.result:
        return [f"résultat {observed.result}, attendu {today.result}"]
    differences = []
    if today.result == "rejected":
        if (observed.http, observed.code) != (today.http, today.code):
            differences.append(
                f"{observed.http} {observed.code}, attendu {today.http} {today.code}"
            )
        return differences
    if observed.warnings != sorted(today.warnings):
        differences.append(f"avertissements {observed.warnings}, attendu {sorted(today.warnings)}")
    checks: list[tuple[str, object, object]] = [
        ("langue", observed.language, today.language),
        ("pages ignorées", observed.skipped_pages, today.skipped_pages),
        ("pages abîmées", observed.damaged_pages, today.damaged_pages),
        ("pages", observed.pages, today.pages),
    ]
    for label, value, expected in checks:
        if expected is not None and value != expected:
            differences.append(f"{label} {value}, attendu {expected}")
    if today.max_cer is not None and (observed.cer is None or observed.cer > today.max_cer):
        found = "pas de vérité" if observed.cer is None else _percent(observed.cer)
        differences.append(f"CER {found}, attendu au plus {_percent(today.max_cer)}")
    return differences


@cache
def _audit_module() -> ModuleType:
    path = REPO_ROOT / "docs" / "research" / "scripts" / "pdf_page_audit.py"
    spec = importlib.util.spec_from_file_location("pdf_page_audit", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def audit(entry: Entry) -> str:
    """Kinds of pages and the pages the audit would send to OCR (route ``vision``)."""
    if entry.format != "pdf" or entry.path is None or not entry.file().exists():
        return ""
    try:
        pages = _audit_module().audit_pdf(entry.file(), None)
    except Exception as exc:  # pdfium refuses encrypted or broken files: report, do not fail
        return f"illisible ({type(exc).__name__})"
    kinds = Counter(page.kind for page in pages)
    vision = [page.number for page in pages if page.route == "vision"]
    described = ", ".join(f"{kind} {count}" for kind, count in sorted(kinds.items()))
    return described + (f" ; OCR {_pages(vision)}" if vision else "")


def check(entries: list[Entry], with_audit: bool) -> list[Row]:
    rows = []
    for entry in entries:
        observed = observe(entry)
        differences: list[str] = []
        if observed.result in ("missing", "skipped"):
            status = observed.result
        elif entry.expected.today.result == "not_checked":
            status = "observed"
        else:
            differences = compare(entry, observed)
            status = "MISMATCH" if differences else "ok"
        rows.append(Row(entry, observed, status, differences, audit(entry) if with_audit else ""))
    return rows


def _expected_today(entry: Entry) -> str:
    today = entry.expected.today
    if today.result == "rejected":
        return f"{today.http} {today.code}"
    if today.result == "accepted":
        extra = [w for w in today.warnings] + (
            [f"ignorées {_pages(today.skipped_pages)}"] if today.skipped_pages else []
        )
        return "accepté" + (f" ({', '.join(extra)})" if extra else "")
    return "non vérifié"


def _max_cer(entry: Entry) -> str:
    limit = entry.expected.today.max_cer
    return "—" if limit is None else _percent(limit)


def _target(entry: Entry) -> str:
    target = entry.expected.target
    if target.result == "rejected":
        detail = f"{target.http} {target.code}" if target.http else "refus"
        return f"{target.phase} {detail}"
    if target.result == "accepted":
        ocr = f", OCR {_pages(target.ocr_pages)}" if target.ocr_pages else ""
        return f"{target.phase} accepté{ocr}"
    return f"{target.phase} à trancher"


def report(rows: list[Row]) -> str:
    counts = Counter(row.status for row in rows)
    by_format: dict[str, Counter[str]] = {}
    for row in rows:
        outcome = (
            row.observed.result
            if row.observed.result != "rejected"
            else f"{row.observed.http} {row.observed.code}"
        )
        by_format.setdefault(row.entry.format, Counter())[outcome] += 1
    lines = [
        "# Contrôle d'ingestion du corpus",
        "",
        "Produit par `make reading-check` (banc lecture, `evals/corpus/check.py`) : chaque "
        "document passe par l'ingestion actuelle (`ingest()`, plafonds par défaut), sans modèle "
        "ni réseau, et le résultat est comparé à `expected.today` du manifeste. Colonne "
        "« audit » : `docs/research/scripts/pdf_page_audit.py`, types de pages et pages qu'il "
        "enverrait "
        "à l'OCR.",
        "",
        "## Bilan",
        "",
        "| Statut | Documents |",
        "|---|---|",
        *[f"| {status} | {counts[status]} |" for status in sorted(counts)],
        "",
        "| Format | Résultats observés aujourd'hui |",
        "|---|---|",
        *[
            f"| {fmt} | {', '.join(f'{outcome} : {n}' for outcome, n in sorted(c.items()))} |"
            for fmt, c in sorted(by_format.items())
        ],
        "",
        "## Texte lu contre la vérité terrain",
        "",
        "Taux d'erreur de caractères (CER) du texte lu, mise en page et casse mises à part "
        "(`evals/ocr.py`, `comparable`), pour chaque document accepté qui a une vérité terrain "
        "(texte entier ou une page par page).",
        "",
        "| Document | Format | CER | Plafond |",
        "|---|---|---|---|",
        *[
            f"| `{row.entry.id}` | {row.entry.format} | {_percent(row.observed.cer)} | "
            f"{_max_cer(row.entry)} |"
            for row in rows
            if row.observed.cer is not None
        ],
        "",
        "## Détail",
        "",
        "| Document | Format | Attendu aujourd'hui | Observé | Statut | Cible | Audit PDF |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        status = (
            row.status if not row.differences else f"{row.status} : {'; '.join(row.differences)}"
        )
        lines.append(
            f"| `{row.entry.id}` | {row.entry.format} | {_expected_today(row.entry)} | "
            f"{row.observed.summary()} | {status} | {_target(row.entry)} | {row.audit} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", nargs="*", default=None, help="entry ids to check")
    parser.add_argument("--no-audit", action="store_true", help="skip the page audit of PDFs")
    parser.add_argument("--no-report", action="store_true", help="do not write the report")
    args = parser.parse_args()
    entries = [e for e in load_manifest() if not args.only or e.id in args.only]
    rows = check(entries, with_audit=not args.no_audit)
    for row in rows:
        if row.status not in ("ok", "skipped"):
            detail = "; ".join(row.differences) or row.observed.summary()
            print(f"{row.status:<9} {row.entry.id}: {detail}")
    counts = Counter(row.status for row in rows)
    compared = sum(row.observed.cer is not None for row in rows)
    print(", ".join(f"{status} {n}" for status, n in sorted(counts.items())))
    print(f"texts compared with their ground truth: {compared}")
    if not args.no_report and not args.only:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report(rows), encoding="utf-8")
        print(f"report: {REPORT_PATH.relative_to(REPO_ROOT)}")
    return 1 if counts["MISMATCH"] or counts["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
