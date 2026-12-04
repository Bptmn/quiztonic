"""OCR measurement (F-35, N-2): error rate, cost and latency of the vision model on corpus pages.

    uv run --env-file .env quiztonic ocr-check --budget-usd 0.10 [--model ID] [--set NAME ...]

Each case is a PDF or an image that goes through the product path: ``read_pages`` chooses and
renders the pages to read (``extract_pdf_pages``, or ``read_image`` for an image, one page),
``transcribe_pages`` reads them in parallel under the OCR budget, and ``normalize_ocr_text``
normalizes each transcript as ``build_paged_document`` does. A page the
product does not send to OCR is scored on its text layer, so the error rate is the one of the
text the quiz would be built from.

Sets of cases (the files are those of ``make reading-fetch``, git-ignored, hence ``--corpus-dir``):

* ``wikisource``: the 19 proofread Wikisource pages (``ocr_truth/``), each JPEG scan wrapped
  as is in a one-page PDF at 150 dpi, like ``pdf_from_images`` of the corpus generator;
* ``synthetic``: the generated scans (copier, skewed, low resolution, sideways, phone photo),
  the PDF with a poor invisible OCR layer, the mixed text and scan PDF, and a three-page PDF
  whose text is drawn as glyph outlines (``vector_text_pdf``), each with its truth;
* ``images``: the image uploads of the corpus as they are sent (F-36): the 19 Wikisource scans
  as JPEG files, not wrapped in a PDF (decoded and scaled by Pillow, not rendered by PDFium);
  their WebP and grayscale PNG conversions; the photo saved sideways with its EXIF
  orientation; the two synthetic screenshots; the blank page; the three Wikimedia Commons
  pictures (blackboards, a web page), whose text has no truth and is only timed;
* ``latency``: the first 30 pages of ``gen-fr-pdf-31-scanned-pages``, the OCR cap, timed only.

The character error rate (CER) is the edit distance between the transcript and the truth over
the length of the truth, both normalized the same way (``comparable``): the product
normalization (NFKC, quotes), table bars and leaders removed, no space before ``!``,
``?``, ``;``, ``:`` or ``»`` nor after ``«``, every run of whitespace made one space, and case
folded (Wikisource writes small capitals in lower case, the page shows capitals). Letters,
accents, digits and punctuation still count. Wikisource drops footnote call markers and omits
some running heads, so a perfect reading still costs a point or so on some pages.

``--quiz`` runs the whole ``QuizService`` on each case instead (OCR, then generation and
verification within the 120 s deadline), to measure the end-to-end latency and the share of
the OCR in the cost of a quiz.
"""

import asyncio
import io
import json
import re
import statistics
import time
import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pypdfium2 as pdfium
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from evals.corpus.manifest import CORPUS_DIR, Entry, load_manifest
from evals.report import _table
from quiztonic.config import Settings
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import QuizOptions
from quiztonic.ingestion.normalize import normalize_text
from quiztonic.ingestion.pdf import expected_text_pages
from quiztonic.ingestion.sources import FileSource, normalize_ocr_text, read_pages
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.ocr import transcribe_pages
from quiztonic.llm.port import VisionModel
from quiztonic.llm.prompts import prompt_version
from quiztonic.service import QuizService

CaseSet = Literal["wikisource", "synthetic", "images", "latency"]
CASE_SETS: tuple[CaseSet, ...] = ("wikisource", "synthetic", "images", "latency")
CaseFormat = Literal["pdf", "image"]
IMAGE_FORMATS = frozenset({"png", "jpeg", "webp"})  # those an upload may be (F-36)
TARGET_CER = 0.03  # N-2, PRD section 10.3: readable printed pages
WRAP_DPI = 150  # the scale of the corpus image PDFs: a 1,280 px scan is a 614 pt page
LATENCY_SOURCE = "gen-fr-pdf-31-scanned-pages"
LATENCY_PAGES = 30
SYNTHETIC_CASES = (
    "gen-fr-pdf-scan-copier",
    "gen-fr-pdf-scan-skewed",
    "gen-en-pdf-scan-low-dpi",
    "gen-en-pdf-scan-sideways",
    "gen-fr-pdf-phone-photo",
    "gen-fr-pdf-wikisource-sandwich",
    "gen-mixed-pdf-text-and-scan",
)
VECTOR_SOURCE = "../mini/revolution_francaise.txt"  # CC0 text of the mini suite
VECTOR_PAGES = 3
# Pages whose truth follows conventions a transcript cannot match exactly: LaTeX formulas, the
# layout of tables, the labels of a figure. They are scored, apart from running text.
SPECIAL_CATEGORIES = frozenset({"formulas", "table", "figure"})

_SPACES = re.compile(r"\s+")
_LEADER = re.compile(r"(?:\.\s*){3,}|[-_]{4,}")
_SPACE_BEFORE = re.compile(r"\s+([!?;:»])")
_SPACE_AFTER = re.compile(r"«\s+")


# --- scoring --------------------------------------------------------------------------------


def comparable(text: str) -> str:
    """``text`` as compared for the CER: layout, case and typographic spacing set aside."""
    text = normalize_text(text).replace("|", " ")
    text = _LEADER.sub(" ", text)  # leaders: dots in the scan, "..." asked, absent in Wikisource
    text = _SPACES.sub(" ", text)
    text = _SPACE_AFTER.sub("«", _SPACE_BEFORE.sub(r"\1", text))
    return text.strip().casefold()


def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance between ``a`` and ``b`` (insertions, deletions, substitutions).

    Row by row, vectorized: a row's insertions are ``min over k <= j of (c[k] + j - k)``, a
    cumulative minimum, so a 3,000-character page takes milliseconds.
    """
    if len(a) < len(b):
        a, b = b, a
    if not b:
        return len(a)
    codes = np.frombuffer(b.encode("utf-32-le"), dtype=np.uint32)
    index = np.arange(len(b) + 1, dtype=np.int64)
    previous = index.copy()
    candidates = np.empty(len(b) + 1, dtype=np.int64)
    for i, char in enumerate(a, start=1):
        cost = (codes != ord(char)).astype(np.int64)
        candidates[0] = i
        np.minimum(previous[:-1] + cost, previous[1:] + 1, out=candidates[1:])
        previous = np.minimum.accumulate(candidates - index) + index
    return int(previous[-1])


def cer(truth: str, hypothesis: str) -> tuple[float, int, int]:
    """CER of ``hypothesis`` against ``truth``, with the edit distance and the truth length."""
    reference, candidate = comparable(truth), comparable(hypothesis)
    distance = edit_distance(reference, candidate)
    return (
        (distance / len(reference) if reference else float(bool(candidate))),
        distance,
        len(reference),
    )


# --- cases ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class OcrCase:
    """A PDF or an image to read, and the expected text of its pages (1-based; empty: timed
    only)."""

    id: str
    set: CaseSet
    language: str
    categories: tuple[str, ...]
    data: bytes
    truth: Mapping[int, str] = field(default_factory=dict)
    file_format: CaseFormat = "pdf"

    @property
    def filename(self) -> str:
        return f"{self.id}.{'pdf' if self.file_format == 'pdf' else 'img'}"


def jpeg_pdf(jpeg: bytes, dpi: int = WRAP_DPI) -> bytes:
    """A one-page PDF showing ``jpeg`` as is (no re-encoding), the page sized at ``dpi``."""
    pdf = pdfium.PdfDocument.new()
    try:
        image = pdfium.PdfImage.new(pdf)
        image.load_jpeg(io.BytesIO(jpeg), inline=True)
        width_px, height_px = image.get_px_size()
        width, height = width_px * 72 / dpi, height_px * 72 / dpi
        image.set_matrix(pdfium.PdfMatrix().scale(width, height))
        page = pdf.new_page(width, height)
        page.insert_obj(image)
        page.gen_content()
        page.close()
        buffer = io.BytesIO()
        pdf.save(buffer)
        return buffer.getvalue()
    finally:
        pdf.close()


def first_pages(data: bytes, count: int) -> bytes:
    """A PDF of the first ``count`` pages of ``data``."""
    source = pdfium.PdfDocument(data)
    target = pdfium.PdfDocument.new()
    try:
        target.import_pages(source, list(range(min(count, len(source)))))
        buffer = io.BytesIO()
        target.save(buffer)
        return buffer.getvalue()
    finally:
        target.close()
        source.close()


def vector_text_pdf(text: str, pages: int = VECTOR_PAGES) -> tuple[bytes, dict[int, str]]:
    """A PDF of ``text`` whose glyphs are filled paths (no text layer), and its page truth.

    Like a "print to PDF" that outlines the fonts: the layout and the outlining are those of the
    corpus generator and of the format study (``make_dirty_pdfs.py``, ``_outline_page``).
    """
    from evals.corpus import generate

    layout = generate._layout(text)[:pages]
    pdf = pdfium.PdfDocument(generate._text_pdf(layout))
    try:
        for index in range(len(pdf)):
            generate._research()._outline_page(pdf, index, keep_font="no font is kept")
        buffer = io.BytesIO()
        pdf.save(buffer)
    finally:
        pdf.close()
    truth = generate._page_truth(layout)
    return buffer.getvalue(), {int(page): value for page, value in truth.items()}


def _file(corpus_dir: Path, entry: Entry) -> Path:
    if entry.path is None:
        raise FileNotFoundError(f"{entry.id} has no file")
    path = corpus_dir / entry.path
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing: run `make reading-fetch` in that checkout")
    return path


def _truth(corpus_dir: Path, entry: Entry) -> dict[int, str]:
    if entry.ground_truth is None:
        return {}
    path = corpus_dir / entry.ground_truth
    if path.suffix == ".json":
        raw: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
        return {int(page): text for page, text in raw.items()}
    return {1: path.read_text(encoding="utf-8")}


def _readable_image(entry: Entry) -> bool:
    """An image upload the product decodes and sends to OCR: today a 422 ``no_text_detected``
    without OCR (the reading bench has none), not a 413 or a damaged file."""
    return (
        entry.format in IMAGE_FORMATS
        and entry.submit == "upload"
        and entry.expected.today.code == "no_text_detected"
    )


def parse_sets(names: Sequence[str]) -> list[CaseSet]:
    """The case sets named, in their usual order; an unknown name is a ``ValueError``."""
    unknown = sorted(set(names) - set(CASE_SETS))
    if unknown:
        raise ValueError(f"unknown case set {unknown[0]!r}")
    return [name for name in CASE_SETS if name in names]


def load_cases(sets: Sequence[CaseSet], corpus_dir: Path = CORPUS_DIR) -> list[OcrCase]:
    """The cases of ``sets``, from the manifest and files of ``corpus_dir``."""
    entries = {entry.id: entry for entry in load_manifest(corpus_dir / "manifest.yaml")}
    cases: list[OcrCase] = []
    if "wikisource" in sets:
        for entry in entries.values():
            if entry.id.startswith("ws-") and entry.ground_truth:
                cases.append(
                    OcrCase(
                        id=entry.id,
                        set="wikisource",
                        language=entry.language,
                        categories=tuple(entry.categories),
                        data=jpeg_pdf(_file(corpus_dir, entry).read_bytes()),
                        truth=_truth(corpus_dir, entry),
                    )
                )
    if "synthetic" in sets:
        for case_id in SYNTHETIC_CASES:
            entry = entries[case_id]
            cases.append(
                OcrCase(
                    id=entry.id,
                    set="synthetic",
                    language=entry.language,
                    categories=tuple(entry.categories),
                    data=_file(corpus_dir, entry).read_bytes(),
                    truth=_truth(corpus_dir, entry),
                )
            )
        data, truth = vector_text_pdf((corpus_dir / VECTOR_SOURCE).read_text(encoding="utf-8"))
        cases.append(
            OcrCase(
                id="vector-fr-revolution-francaise",
                set="synthetic",
                language="fr",
                categories=("pdf", "synthetic", "vector_text"),
                data=data,
                truth=truth,
            )
        )
    if "images" in sets:
        for entry in entries.values():
            if _readable_image(entry):
                cases.append(
                    OcrCase(
                        id=entry.id,
                        set="images",
                        language=entry.language,
                        categories=tuple(entry.categories),
                        data=_file(corpus_dir, entry).read_bytes(),
                        truth=_truth(corpus_dir, entry),
                        file_format="image",
                    )
                )
    if "latency" in sets:
        entry = entries[LATENCY_SOURCE]
        cases.append(
            OcrCase(
                id=f"{entry.id}-first-{LATENCY_PAGES}",
                set="latency",
                language=entry.language,
                categories=tuple(entry.categories),
                data=first_pages(_file(corpus_dir, entry).read_bytes(), LATENCY_PAGES),
            )
        )
    return cases


# --- run ------------------------------------------------------------------------------------


class _TimedVisionModel:
    """Wraps the vision model to time each page and attribute its cost to that page."""

    def __init__(self, model: VisionModel) -> None:
        self._model = model
        self.model_id = model.model_id
        self.duration_s: dict[int, float] = {}
        self.cost_usd: dict[int, float | None] = {}
        self.calls: dict[int, int] = {}

    async def ainvoke(
        self,
        messages: Sequence[BaseMessage],
        schema: type[Any],
        *,
        timeout_s: float,
        tags: Sequence[str],
        callbacks: Sequence[BaseCallbackHandler] = (),
        temperature: float | None = None,
    ) -> Any:
        """One call; a page's second call (its retry) adds to its duration and cost."""
        page = next(int(tag.removeprefix("page:")) for tag in tags if tag.startswith("page:"))
        page_tracker = CostTracker()
        started = time.monotonic()
        try:
            return await self._model.ainvoke(
                messages,
                schema,
                timeout_s=timeout_s,
                tags=tags,
                callbacks=[*callbacks, page_tracker],
                temperature=temperature,
            )
        finally:
            self.duration_s[page] = self.duration_s.get(page, 0.0) + time.monotonic() - started
            self.calls[page] = self.calls.get(page, 0) + 1
            usage = page_tracker.breakdown().by_task.get("ocr")
            if usage is not None:
                self.cost_usd[page] = (self.cost_usd.get(page) or 0.0) + usage.cost_usd
            else:
                self.cost_usd.setdefault(page, None)


PageStatus = Literal["read", "empty", "failed", "text_layer", "skipped"]


class PageResult(BaseModel):
    """One page: what the product would use, and how far it is from the truth."""

    case: str
    set: CaseSet
    page: int
    language: str
    categories: list[str]
    status: PageStatus
    cer: float | None  # None: no truth for this page
    distance: int | None
    truth_chars: int
    duration_s: float | None  # OCR calls, None when the page was not sent
    cost_usd: float | None
    text: str  # the normalized text the document would hold for this page
    calls: int | None = None  # 2 when the page got its second call (retry or upright image)


class CaseResult(BaseModel):
    case: str
    set: CaseSet
    pages: int
    ocr_pages: int
    failed: int
    render_s: float  # extraction and rendering of the pages to read
    ocr_s: float  # the parallel OCR phase, wall clock
    cost_usd: float
    error: str | None = None


class OcrReport(BaseModel):
    day: str
    model: str
    reasoning: str | None
    prompt: str | None = None  # version of llm/prompts/ocr.md
    max_output_tokens: int | None = None
    dpi: int | None = None  # reports before the rendering by longest side
    side_px: int | None = None  # longest side of a rendered page, in pixels
    budget_s: float
    max_concurrency: int
    sets: list[CaseSet]
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cases: list[CaseResult]
    pages: list[PageResult]


async def _run_case(
    case: OcrCase, model: VisionModel, settings: Settings
) -> tuple[CaseResult, list[PageResult]]:
    started = time.monotonic()
    pages, _ = await asyncio.to_thread(
        read_pages,
        FileSource(data=case.data, filename=case.filename),
        case.file_format,
        settings.limits,
        ocr_side_px=settings.ocr.side_px,
    )
    render_s = time.monotonic() - started
    images = {n: p.image for n, p in enumerate(pages, start=1) if p.image is not None}
    timed = _TimedVisionModel(model)
    tracker = CostTracker()
    started = time.monotonic()
    run = await transcribe_pages(
        timed,
        images,
        budget_s=settings.ocr.budget_s,
        max_concurrency=settings.ocr.max_concurrency,
        callbacks=[tracker],
        expect_text=expected_text_pages(pages),
    )
    ocr_s = time.monotonic() - started
    transcripts = run.transcripts
    results: list[PageResult] = []
    for number, page in enumerate(pages, start=1):
        status: PageStatus
        text = ""
        if number in transcripts.texts:
            status, text = "read", normalize_ocr_text(transcripts.texts[number])
        elif number in transcripts.failed:
            status = "failed"
        elif number in transcripts.empty:
            status = "empty"
        elif page.text is not None:
            status = "text_layer"
        else:
            status = "skipped"
        if not text and page.text is not None:
            text = normalize_text(page.text)  # the product keeps the text layer it has
        truth = case.truth.get(number)
        score = cer(truth, text) if truth is not None else None
        results.append(
            PageResult(
                case=case.id,
                set=case.set,
                page=number,
                language=case.language,
                categories=list(case.categories),
                status=status,
                cer=None if score is None else score[0],
                distance=None if score is None else score[1],
                truth_chars=0 if score is None else score[2],
                duration_s=timed.duration_s.get(number),
                cost_usd=timed.cost_usd.get(number),
                text=text,
                calls=timed.calls.get(number),
            )
        )
    summary = CaseResult(
        case=case.id,
        set=case.set,
        pages=len(pages),
        ocr_pages=len(images),
        failed=len(transcripts.failed),
        render_s=render_s,
        ocr_s=ocr_s,
        cost_usd=tracker.breakdown().total_usd,
    )
    return summary, results


async def run_ocr_check(
    cases: Sequence[OcrCase],
    *,
    settings: Settings,
    model: VisionModel,
    budget_usd: float,
    sets: Sequence[CaseSet],
    today: date | None = None,
) -> OcrReport:
    """Read every case in turn (its pages in parallel) until ``budget_usd`` is spent."""
    case_results: list[CaseResult] = []
    page_results: list[PageResult] = []
    spent = 0.0
    stopped = False
    for case in cases:
        if spent >= budget_usd:
            stopped = True
            break
        try:
            summary, pages = await _run_case(case, model, settings)
        except QuizTonicError as exc:  # a 413, a credit limit: recorded, the run goes on
            case_results.append(
                CaseResult(
                    case=case.id,
                    set=case.set,
                    pages=0,
                    ocr_pages=0,
                    failed=0,
                    render_s=0.0,
                    ocr_s=0.0,
                    cost_usd=0.0,
                    error=exc.code,
                )
            )
            continue
        spent += summary.cost_usd
        case_results.append(summary)
        page_results.extend(pages)
    return OcrReport(
        day=(today or date.today()).isoformat(),
        model=settings.models.ocr,
        reasoning=settings.reasoning.ocr,
        prompt=prompt_version("ocr"),
        max_output_tokens=settings.ocr.max_output_tokens,
        side_px=settings.ocr.side_px,
        budget_s=settings.ocr.budget_s,
        max_concurrency=settings.ocr.max_concurrency,
        sets=list(sets),
        budget_usd=budget_usd,
        spent_usd=spent,
        stopped_by_budget=stopped,
        cases=case_results,
        pages=page_results,
    )


# --- report ---------------------------------------------------------------------------------


def report_stem(report: OcrReport) -> str:
    slug = report.model.replace("/", "-") + (f"@{report.reasoning}" if report.reasoning else "")
    prompt = f"_p{report.prompt[:6]}" if report.prompt else ""
    size = f"{report.side_px}px" if report.side_px else f"{report.dpi}dpi"
    return f"{report.day}_ocr_{slug}_{size}{prompt}_{'-'.join(report.sets)}"


def _pct(value: float | None) -> str:
    return "n/d" if value is None else f"{value * 100:.1f} %"


def _usd(value: float | None) -> str:
    return "n/d" if value is None else f"{value:.5f} $"


def _seconds(value: float | None) -> str:
    return "n/d" if value is None else f"{value:.1f} s"


def _p95(values: Sequence[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(0.95 * (len(ordered) - 1)))]


class GroupStats(BaseModel):
    pages: int
    scored: int
    micro_cer: float | None  # total distance over total truth length, failed pages at 100 %
    micro_cer_read: float | None  # the same over the pages read (failures set apart)
    median_cer: float | None
    within_target: int  # scored pages with CER <= TARGET_CER
    failed: int
    second_calls: int = 0  # pages called twice (rejected answer retried, or turned page)
    cost_per_ocr_page: float | None
    median_page_s: float | None
    p95_page_s: float | None


def group_stats(pages: Sequence[PageResult]) -> GroupStats:
    scored = [p for p in pages if p.cer is not None and p.distance is not None]
    chars = sum(p.truth_chars for p in scored)
    read = [p for p in scored if p.status != "failed"]
    read_chars = sum(p.truth_chars for p in read)
    costs = [p.cost_usd for p in pages if p.cost_usd is not None and p.status != "failed"]
    durations = [p.duration_s for p in pages if p.duration_s is not None and p.status != "failed"]
    return GroupStats(
        pages=len(pages),
        scored=len(scored),
        micro_cer=sum(p.distance or 0 for p in scored) / chars if chars else None,
        micro_cer_read=sum(p.distance or 0 for p in read) / read_chars if read_chars else None,
        median_cer=statistics.median(p.cer or 0.0 for p in scored) if scored else None,
        within_target=sum(1 for p in scored if (p.cer or 0.0) <= TARGET_CER),
        failed=sum(1 for p in pages if p.status == "failed"),
        second_calls=sum(1 for p in pages if (p.calls or 0) > 1),
        cost_per_ocr_page=statistics.fmean(costs) if costs else None,
        median_page_s=statistics.median(durations) if durations else None,
        p95_page_s=_p95(durations),
    )


def _groups(report: OcrReport) -> dict[str, list[PageResult]]:
    groups: dict[str, list[PageResult]] = defaultdict(list)
    for page in report.pages:
        special = SPECIAL_CATEGORIES.intersection(page.categories)
        name = "formules, tableaux, figure" if special else "texte courant"
        if page.set == "wikisource":
            groups[f"Wikisource, {name}"].append(page)
        elif page.set == "synthetic":
            groups["Scans générés"].append(page)
        elif page.set == "images" and "ocr_truth" in page.categories:
            groups[f"Images de pages Wikisource, {name}"].append(page)
        elif page.set == "images":
            groups["Autres images (captures, photos, page blanche)"].append(page)
        else:
            groups["Latence (30 pages)"].append(page)
    return groups


def report_to_markdown(report: OcrReport) -> str:
    lines = [
        f"# OCR : {report.model}" + (f" (effort {report.reasoning})" if report.reasoning else ""),
        "",
        f"Le {report.day}, prompt {report.prompt or 'n/d'}, "
        + (
            f"sortie plafonnée à {report.max_output_tokens} jetons"
            if report.max_output_tokens
            else "sortie non plafonnée"
        )
        + (
            f", rendu à {report.side_px} pixels sur le plus grand côté,"
            if report.side_px
            else f", rendu à {report.dpi} dpi,"
        )
        + f" {report.max_concurrency} pages en parallèle, budget OCR de {report.budget_s:g} s par"
        f" document. Dépense : {report.spent_usd:.4f} $"
        f" sur un plafond de {report.budget_usd:g} $"
        + (" (arrêt au plafond)." if report.stopped_by_budget else "."),
        "",
        "CER : distance d'édition sur la longueur de la vérité, après normalisation du produit ;"
        " casse, espaces, barres de tableau et points de conduite mis de côté. Une page échouée"
        " compte pour 100 % dans le CER global. Une page non envoyée à l'OCR est notée sur sa"
        " couche texte.",
        "",
        "## Par groupe",
        "",
    ]
    rows = []
    for name, pages in _groups(report).items():
        stats = group_stats(pages)
        rows.append(
            [
                name,
                str(stats.pages),
                _pct(stats.micro_cer),
                _pct(stats.micro_cer_read),
                _pct(stats.median_cer),
                f"{stats.within_target}/{stats.scored}",
                str(stats.failed),
                str(stats.second_calls),
                _usd(stats.cost_per_ocr_page),
                _seconds(stats.median_page_s),
                _seconds(stats.p95_page_s),
            ]
        )
    lines += _table(
        [
            "Groupe",
            "Pages",
            "CER global",
            "CER des pages lues",
            "CER médian",
            f"Pages ≤ {TARGET_CER:.0%}",
            "Échecs",
            "Seconds appels",
            "Coût par page OCR",
            "Durée médiane d'une page",
            "p95",
        ],
        rows,
    )
    lines += ["## Par document", ""]
    lines += _table(
        ["Document", "Pages", "Pages OCR", "Échecs", "Rendu", "Phase OCR", "Coût", "Erreur"],
        [
            [
                c.case,
                str(c.pages),
                str(c.ocr_pages),
                str(c.failed),
                _seconds(c.render_s),
                _seconds(c.ocr_s),
                _usd(c.cost_usd),
                c.error or "",
            ]
            for c in report.cases
        ],
    )
    lines += ["## Par page", ""]
    lines += _table(
        [
            *("Document", "Page", "Statut", "Appels", "CER"),
            *("Caractères", "Durée", "Coût", "Catégories"),
        ],
        [
            [
                p.case,
                str(p.page),
                p.status,
                "" if p.calls is None else str(p.calls),
                _pct(p.cer),
                str(p.truth_chars),
                _seconds(p.duration_s),
                _usd(p.cost_usd),
                ", ".join(c for c in p.categories if c not in ("ocr_truth", "image", "scan")),
            ]
            for p in report.pages
        ],
    )
    return "\n".join(lines)


def _free_stem(out_dir: Path, stem: str) -> str:
    """``stem``, or ``stem-2``, ``stem-3``…: a repeated measurement never overwrites the last."""
    candidate, index = stem, 1
    while (out_dir / f"{candidate}.json").exists():
        index += 1
        candidate = f"{stem}-{index}"
    return candidate


def write_report(report: OcrReport, out_dir: Path) -> Path:
    """Write the report as JSON (transcripts included) and Markdown; return the Markdown path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _free_stem(out_dir, report_stem(report))
    (out_dir / f"{stem}.json").write_text(report.model_dump_json(indent=2) + "\n", "utf-8")
    markdown = out_dir / f"{stem}.md"
    markdown.write_text(report_to_markdown(report) + "\n", encoding="utf-8")
    return markdown


# --- whole quiz -----------------------------------------------------------------------------


class QuizCaseResult(BaseModel):
    """One quiz on a case: what the OCR read, what was delivered, how long and how much."""

    case: str
    set: CaseSet
    requested: int
    delivered: int
    latency_s: float
    ocr_pages: list[int]
    ocr_failed_pages: list[int]
    skipped_pages: list[int]
    citations: int
    ocr_citations: int
    cost_usd: float
    cost_by_task: dict[str, float]
    warnings: list[str]
    error: str | None = None


class QuizCheckReport(BaseModel):
    day: str
    model: str
    reasoning: str | None
    generation_model: str
    verification_model: str
    deadline_s: float
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cases: list[QuizCaseResult]


async def run_quiz_check(
    cases: Sequence[OcrCase],
    *,
    settings: Settings,
    service: QuizService,
    count: int,
    budget_usd: float,
    seed: int = 7,
    today: date | None = None,
) -> QuizCheckReport:
    """Generate one quiz of ``count`` questions per case, in turn, until the budget is spent."""
    results: list[QuizCaseResult] = []
    spent = 0.0
    stopped = False
    for case in cases:
        if spent >= budget_usd:
            stopped = True
            break
        started = time.monotonic()
        try:
            quiz = await service.generate(
                FileSource(data=case.data, filename=case.filename),
                QuizOptions(count=count, seed=seed),
                request_id=f"ocr-check-{case.id}",
                trace_id=uuid.uuid7(),
                api_key_id="ocr-check",
            )
        except QuizTonicError as exc:
            results.append(
                QuizCaseResult(
                    case=case.id,
                    set=case.set,
                    requested=count,
                    delivered=0,
                    latency_s=time.monotonic() - started,
                    ocr_pages=[],
                    ocr_failed_pages=[],
                    skipped_pages=[],
                    citations=0,
                    ocr_citations=0,
                    cost_usd=0.0,
                    cost_by_task={},
                    warnings=[],
                    error=exc.code,
                )
            )
            continue
        report = quiz.report
        citations = [c for q in quiz.quiz.questions for c in q.citations]
        spent += report.cost.total_usd
        results.append(
            QuizCaseResult(
                case=case.id,
                set=case.set,
                requested=count,
                delivered=report.delivered,
                latency_s=report.latency_ms / 1000,
                ocr_pages=report.ocr_pages,
                ocr_failed_pages=report.ocr_failed_pages,
                skipped_pages=report.skipped_pages,
                citations=len(citations),
                ocr_citations=sum(1 for c in citations if c.origin == "ocr"),
                cost_usd=report.cost.total_usd,
                cost_by_task={task: usage.cost_usd for task, usage in report.cost.by_task.items()},
                warnings=list(report.warnings),
            )
        )
    return QuizCheckReport(
        day=(today or date.today()).isoformat(),
        model=settings.models.ocr,
        reasoning=settings.reasoning.ocr,
        generation_model=settings.models.generation,
        verification_model=settings.models.verification,
        deadline_s=settings.generation.deadline_s,
        budget_usd=budget_usd,
        spent_usd=spent,
        stopped_by_budget=stopped,
        cases=results,
    )


def quiz_report_to_markdown(report: QuizCheckReport) -> str:
    lines = [
        f"# Quiz de bout en bout avec OCR : {report.model}"
        + (f" (effort {report.reasoning})" if report.reasoning else ""),
        "",
        f"Le {report.day}, génération {report.generation_model}, vérification"
        f" {report.verification_model}, échéance {report.deadline_s:g} s. Dépense :"
        f" {report.spent_usd:.4f} $ sur un plafond de {report.budget_usd:g} $"
        + (" (arrêt au plafond)." if report.stopped_by_budget else "."),
        "",
    ]
    rows = []
    for case in report.cases:
        ocr_cost = case.cost_by_task.get("ocr", 0.0)
        share = ocr_cost / case.cost_usd if case.cost_usd else None
        rows.append(
            [
                case.case,
                f"{case.delivered}/{case.requested}",
                _seconds(case.latency_s),
                str(len(case.ocr_pages)),
                ", ".join(map(str, case.ocr_failed_pages)) or "aucune",
                f"{case.ocr_citations}/{case.citations}",
                _usd(case.cost_usd),
                _usd(ocr_cost),
                _pct(share),
                ", ".join(case.warnings) or "",
                case.error or "",
            ]
        )
    lines += _table(
        [
            "Document",
            "Livrées",
            "Latence",
            "Pages OCR",
            "Pages OCR échouées",
            "Citations OCR",
            "Coût du quiz",
            "dont OCR",
            "Part OCR",
            "Avertissements",
            "Erreur",
        ],
        rows,
    )
    return "\n".join(lines)


def quiz_report_stem(report: QuizCheckReport) -> str:
    slug = report.model.replace("/", "-") + (f"@{report.reasoning}" if report.reasoning else "")
    return f"{report.day}_ocr-quiz_{slug}"


def write_quiz_report(report: QuizCheckReport, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _free_stem(out_dir, quiz_report_stem(report))
    (out_dir / f"{stem}.json").write_text(report.model_dump_json(indent=2) + "\n", "utf-8")
    markdown = out_dir / f"{stem}.md"
    markdown.write_text(quiz_report_to_markdown(report) + "\n", encoding="utf-8")
    return markdown
