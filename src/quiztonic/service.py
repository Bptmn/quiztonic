"""``QuizService``: the transport-agnostic entry point of quiz generation
(docs/architecture.md#request-flow).

It turns a source and options into a ``QuizResult`` and knows nothing about HTTP: the API, a CLI
or a future UI all call ``generate``. A request runs ingestion (with OCR of unreadable pages),
indexing, then the generation graph, all under one deadline and one cost tracker. The traced
method ``_run`` is the root LangSmith run, under the trace id the caller gives ``generate``; its
children (ingestion, OCR, indexing) only ever record sizes, never the document.
"""

import asyncio
import math
import random
import secrets
import time
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from typing import Any, Literal, cast
from uuid import UUID

import anyio.to_thread
import structlog
from langchain_core.embeddings import Embeddings
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from quiztonic.config import Settings
from quiztonic.domain.document import Document, OcrTranscripts
from quiztonic.domain.errors import QuizTonicError, UpstreamUnavailable
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import CostBreakdown, QuizResult
from quiztonic.generation.assemble import assemble
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones, focus_passages, plannable_difficulty_counts
from quiztonic.generation.runtime import (
    AttemptBudget,
    Deadline,
    GenerationContext,
    ResultCollector,
    SlotResult,
)
from quiztonic.ingestion.detect import FileFormat, detect_file
from quiztonic.ingestion.pdf import expected_text_pages
from quiztonic.ingestion.sources import (
    PAGED_FORMATS,
    FileSource,
    Source,
    UrlSource,
    build_paged_document,
    file_fingerprint,
    ingest,
    ingest_page,
    read_pages,
)
from quiztonic.ingestion.web import PageFetcher, safe_host
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.ocr import OcrRun, transcribe_pages
from quiztonic.llm.port import ModelSet, VisionModel
from quiztonic.observability.tracing import (
    TAGS,
    config_hash,
    graph_config,
    outcome_metadata,
    trace_metadata,
)
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

logger = structlog.get_logger("quiztonic.service")

# Margin of the hard stop over the cooperative deadline (docs/architecture.md#three-level-deadline).
HARD_TIMEOUT_MARGIN_S = 5.0


# The document as read, with the OCR transcripts of its pages when OCR ran (None otherwise).
type DocumentHook = Callable[[Document, OcrTranscripts | None], None]


def _summarize_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Root-run inputs shown in LangSmith: sizes and options, never the document itself."""
    source = inputs.get("source")
    summary: dict[str, Any]
    if isinstance(source, FileSource):
        summary = {"type": "file", "filename": source.filename, "bytes": len(source.data)}
    elif isinstance(source, UrlSource):
        summary = {"type": "url", "host": safe_host(source.url)}  # never the path or query
    else:
        summary = {
            "type": getattr(source, "format", None),
            "chars": len(getattr(source, "text", "")),
        }
    return {"source": summary, "options": inputs.get("options")}


def _hide_inputs(_: dict[str, Any]) -> dict[str, Any]:
    return {}


def _summarize_document(document: Document | None) -> dict[str, Any]:
    """Ingestion-run output shown in LangSmith: type, sizes and fingerprint, never the text."""
    if document is None:  # the run failed
        return {}
    return {
        "source_type": document.source_type,
        "chars": document.stats.chars,
        "pages": document.stats.pages,
        "skipped_pages": document.stats.skipped_pages,
        "damaged_pages": document.stats.damaged_pages,
        "ocr_pages": document.stats.ocr_pages,
        "ocr_failed_pages": document.stats.ocr_failed_pages,
        "sections": len(document.sections),
        "passages": len(document.passages),
        "language": document.language,
        "fingerprint": document.fingerprint,
    }


def _summarize_index(index: PassageIndex | None) -> dict[str, Any]:
    """Indexing-run output shown in LangSmith: sizes only."""
    if index is None:  # the run failed
        return {}
    return {"passages": index.size, "dimensions": index.dimensions}


def _summarize_ocr(run: OcrRun | None) -> dict[str, Any]:
    """OCR-run output shown in LangSmith: page numbers and duration, never the transcripts."""
    if run is None:  # the run failed
        return {}
    transcripts = run.transcripts
    return {
        "read": sorted(transcripts.texts),
        "empty": sorted(transcripts.empty),
        "failed": sorted(transcripts.failed),
        "elapsed_s": round(run.elapsed_s, 2),
    }


@traceable(
    run_type="chain", name="ocr", process_inputs=_hide_inputs, process_outputs=_summarize_ocr
)
async def _ocr(
    model: VisionModel,
    images: Mapping[int, bytes],
    *,
    budget_s: float,
    max_concurrency: int,
    tracker: CostTracker,
    expect_text: frozenset[int],
) -> OcrRun:
    run = await transcribe_pages(
        model,
        images,
        budget_s=budget_s,
        max_concurrency=max_concurrency,
        callbacks=[tracker],
        expect_text=expect_text,
    )
    usage = tracker.breakdown().by_task.get("ocr")
    logger.info(
        "ocr_finished",
        pages=len(images),
        read=len(run.transcripts.texts),
        empty=len(run.transcripts.empty),
        failed=len(run.transcripts.failed),
        budget_s=round(budget_s, 1),
        elapsed_ms=round(run.elapsed_s * 1000),
        cost_usd=usage.cost_usd if usage else 0.0,
    )
    return run


def _ocr_budget(settings: Settings, deadline: Deadline) -> float:
    """The OCR phase's own time budget, which leaves the generation its minimum attempt time."""
    left = deadline.remaining() - settings.generation.min_attempt_s
    return max(min(settings.ocr.budget_s, left), 1.0)


@traceable(
    run_type="chain",
    name="ingestion",
    process_inputs=_hide_inputs,
    process_outputs=_summarize_document,
)
async def _ingest(
    source: Source,
    settings: Settings,
    *,
    ocr_model: VisionModel | None,
    tracker: CostTracker,
    deadline: Deadline,
    on_document: DocumentHook | None = None,
    fetcher: PageFetcher | None = None,
) -> Document:
    """Ingest ``source``; the pages without usable text of a PDF, a presentation or an image go
    through OCR (F-35, F-36, F-39).

    An upload's format comes from its content (``detect_file``, in a thread: it decodes a text
    file); a Markdown or plain-text file is read as the same text sent as JSON (F-40), any other
    format by its adapter (F-39, F-41). OCR runs on a paged format (``PAGED_FORMATS``: PDF,
    PowerPoint or OpenDocument slides, image) when it is enabled and a vision model is wired:
    the pages to read are chosen and drawn in a thread (a PDF page rendered, a slide's pictures
    laid out), transcribed in parallel, then joined with the text read. A web page is fetched
    by ``fetcher`` (F-6), then its main text extracted in a thread.
    """
    limits = settings.limits
    if isinstance(source, UrlSource):
        page = await (fetcher or PageFetcher(settings.web)).fetch(source.url)
        document = await anyio.to_thread.run_sync(ingest_page, page, limits)
        if on_document is not None:
            on_document(document, None)
        return document
    file_format: FileFormat = "text"  # a JSON source; an upload's format is read below
    if isinstance(source, FileSource):
        detected = await anyio.to_thread.run_sync(detect_file, source.data, source.filename, limits)
        source = detected.text_source() or source
        file_format = detected.format
    if not (
        isinstance(source, FileSource)
        and file_format in PAGED_FORMATS
        and settings.ocr.enabled
        and ocr_model is not None
    ):
        document = await anyio.to_thread.run_sync(ingest, source, limits)
        if on_document is not None:
            on_document(document, None)
        return document
    pages, paged = await anyio.to_thread.run_sync(
        partial(read_pages, source, file_format, limits, ocr_side_px=settings.ocr.side_px)
    )
    images = {n: page.image for n, page in enumerate(pages, start=1) if page.image is not None}
    transcripts = None
    if images:
        run = await _ocr(
            ocr_model,
            images,
            budget_s=_ocr_budget(settings, deadline),
            max_concurrency=settings.ocr.max_concurrency,
            tracker=tracker,
            expect_text=expected_text_pages(pages),
        )
        transcripts = run.transcripts
    document = await anyio.to_thread.run_sync(
        partial(
            build_paged_document,
            pages,
            file_fingerprint(source),
            limits,
            transcripts,
            paged=paged,
        )
    )
    if on_document is not None:
        on_document(document, transcripts)
    return document


@traceable(
    run_type="chain",
    name="indexing",
    process_inputs=_hide_inputs,
    process_outputs=_summarize_index,
)
async def _build_index(document: Document, embeddings: Embeddings) -> PassageIndex:
    return await PassageIndex.build(document, embeddings)


def quiz_language(options: QuizOptions, document: Document) -> tuple[Literal["fr", "en"], bool]:
    """The quiz language, and whether the stems can be checked against the document language.

    The requested language wins; else the document's; a document in another language gets an
    English quiz whose stems are not language-checked.
    """
    checkable = document.language != "other"
    if options.language is not None:
        return options.language, checkable
    return (document.language if document.language != "other" else "en"), checkable


# A call returned no cost or was cut by a timeout: the total is a lower bound (F-26).
COST_INCOMPLETE_WARNING = "cost_incomplete"
# The document (or its focus) holds no two distinct passages: hard questions, which combine facts
# from two of them, were asked as medium (F-10, C-48).
HARD_AS_MEDIUM_WARNING = "hard_as_medium"


def report_warnings(options: QuizOptions, document: Document) -> list[str]:
    """The report's warnings about how the document was read (docs/api.md#response)."""
    stats = document.stats
    warnings = [
        code
        for code, present in (
            ("pages_skipped", stats.skipped_pages),
            ("text_layer_damaged", stats.damaged_pages),
            ("pages_ocr_failed", stats.ocr_failed_pages),
        )
        if present
    ]
    if document.source_type == "html" and document.url is None:
        # A text sent as such, read as HTML (docs/ingestion.md#upload-formats).
        warnings.append("html_converted")
    if options.language is None and document.language == "other":
        warnings.append("language_unsupported")
    return warnings


class QuizService:
    """Generates quizzes; built once (``wiring.open_wiring``) and shared by every request."""

    def __init__(
        self,
        *,
        settings: Settings,
        models: ModelSet,
        embeddings: TrackableEmbeddings,
        fetcher: PageFetcher | None = None,
    ) -> None:
        self._settings = settings
        self._models = models
        self._embeddings = embeddings
        # Fetches web pages by address (F-6); tests give one with a fake resolver.
        self._fetcher = fetcher or PageFetcher(settings.web)
        self._graph = build_graph(settings.generation)
        # The quality bench's configuration fingerprint, in every trace
        # (docs/operations.md#5-langsmith-traces).
        self._config_hash = config_hash(settings)

    async def generate(
        self,
        source: Source,
        options: QuizOptions,
        *,
        request_id: str,
        trace_id: UUID,
        api_key_id: str,
        on_slots: Callable[[Sequence[SlotResult]], None] | None = None,
        on_document: DocumentHook | None = None,
    ) -> QuizResult:
        """Make a quiz from ``source``.

        The two hooks serve the measurement commands, never the API: ``on_slots`` receives each
        slot's results, ``on_document`` the document as read, with the OCR transcripts of its
        pages when OCR ran, so that a replay reads the same text.
        """
        started = time.monotonic()
        deadline = Deadline(self._settings.generation.deadline_s)
        seed = options.seed if options.seed is not None else secrets.randbelow(2**31)
        options = options.model_copy(update={"seed": seed})
        tracker = CostTracker()
        status: int | None = 200
        cancelled = False
        result: QuizResult | None = None
        try:
            result = await self._run(
                source,
                options,
                request_id=request_id,
                trace_id=str(trace_id),
                api_key_id=api_key_id,
                tracker=tracker,
                deadline=deadline,
                started=started,
                on_slots=on_slots,
                on_document=on_document,
                langsmith_extra={
                    "run_id": trace_id,
                    "metadata": {
                        "request_id": request_id,
                        "api_key_id": api_key_id,
                        "seed": seed,
                    },
                    "tags": TAGS,
                },
            )
            return result
        except QuizTonicError as exc:
            status = exc.status
            raise
        except asyncio.CancelledError:  # shutdown, or a caller that gave up: no response sent
            status, cancelled = None, True
            raise
        except BaseException:
            status = 500
            raise
        finally:
            report = result.report if result else None
            logger.info(
                "quiz_generated",
                status=status,
                **({"cancelled": True} if cancelled else {}),
                latency_ms=round((time.monotonic() - started) * 1000),
                cost_usd=tracker.breakdown().total_usd,
                delivered=report.delivered if report else 0,
                requested=options.count,
                trace_id=str(trace_id),
                api_key_id=api_key_id,
            )

    @traceable(run_type="chain", name="quiz_generation", process_inputs=_summarize_inputs)
    async def _run(
        self,
        source: Source,
        options: QuizOptions,
        *,
        request_id: str,
        trace_id: str,
        api_key_id: str,
        tracker: CostTracker,
        deadline: Deadline,
        started: float,
        on_slots: Callable[[Sequence[SlotResult]], None] | None = None,
        on_document: DocumentHook | None = None,
    ) -> QuizResult:
        settings = self._settings
        seed = cast("int", options.seed)
        document = await _ingest(
            source,
            settings,
            ocr_model=self._models.ocr,
            tracker=tracker,
            deadline=deadline,
            on_document=on_document,
            fetcher=self._fetcher,
        )
        run = get_current_run_tree()  # None when tracing is off
        if run is not None:
            run.add_metadata(
                trace_metadata(
                    request_id=request_id,
                    api_key_id=api_key_id,
                    document=document,
                    options=options,
                    models=settings.models,
                    reasoning=settings.reasoning,
                    seed=seed,
                    config=self._config_hash,
                )
            )
        language, check_language = quiz_language(options, document)
        warnings = report_warnings(options, document)

        # Indexing calls the embeddings provider: it counts against the deadline too (N-8), and
        # must leave time for one attempt (min_attempt_s). Ending later, it would start a graph
        # in which no attempt can run: a 422 "no question" blaming the document for the
        # provider's slowness, where the right answer is this 503.
        budget = deadline.remaining() - settings.generation.min_attempt_s
        try:
            async with asyncio.timeout(max(budget, 0.0)):
                index = await _build_index(
                    document, cast("Embeddings", self._embeddings.with_tracker(tracker))
                )
        except TimeoutError:
            raise UpstreamUnavailable(
                "The embeddings provider did not index the document before the deadline."
            ) from None
        focus = focus_passages(document, options.focus)
        _, hard_as_medium = plannable_difficulty_counts(options.difficulty_counts(), focus)
        if hard_as_medium:
            warnings.append(HARD_AS_MEDIUM_WARNING)
        ctx = GenerationContext(
            document=document,
            index=index,
            options=options,
            language=language,
            check_language=check_language,
            focus_ids={p.id for p in focus},
            zones=build_zones(focus, options.count),
            models=self._models,
            embeddings_model_id=settings.models.embeddings,
            budget=AttemptBudget(
                math.ceil(settings.generation.attempt_budget_factor * options.count)
            ),
            deadline=deadline,
            collector=ResultCollector(index),
            settings=settings.generation,
            rng=random.Random(seed),  # noqa: S311 - reproducible slot plan, not security
        )

        results: list[SlotResult] = []
        hard_stop = asyncio.timeout(max(deadline.remaining(), 0.0) + HARD_TIMEOUT_MARGIN_S)
        try:
            async with hard_stop:
                state = await self._graph.ainvoke(
                    {},
                    graph_config(
                        tracker=tracker,
                        max_concurrency=settings.generation.max_concurrency,
                        config=self._config_hash,
                    ),
                    context=ctx,
                )
            results = list(state.get("results", []))
        except TimeoutError:
            if not hard_stop.expired():
                raise  # a timeout the graph should have handled: a bug, not the deadline
            # Safety net: the questions accepted so far are in the collector.
            logger.warning("graph_hard_timeout", trace_id=trace_id)
        finally:
            # A batch call no slot awaits any more (hard stop, a slot that ended first) would
            # run on, and bill, after the response (C-38).
            for task in ctx.first_candidates.values():
                task.cancel()

        if on_slots is not None:
            on_slots(results)

        cost: CostBreakdown = tracker.breakdown()
        if not cost.complete:
            warnings = [*warnings, COST_INCOMPLETE_WARNING]
        try:
            result = assemble(
                ctx,
                results,
                cost=cost,
                latency_ms=round((time.monotonic() - started) * 1000),
                request_id=request_id,
                trace_id=trace_id,
                warnings=warnings,
            )
        finally:
            if run is not None:
                run.add_metadata({"cost": cost.model_dump(mode="json"), "requested": options.count})
        if run is not None:
            report = result.report
            run.add_metadata(
                {
                    **outcome_metadata(
                        delivered=report.delivered,
                        requested=report.requested,
                        latency_ms=report.latency_ms,
                        first_pass_rejections=report.first_pass_rejections,
                    ),
                    "partial_reason": report.partial_reason,
                    "cost_usd": cost.total_usd,
                    "cost_complete": cost.complete,
                }
            )
            # Each model call carries its own cost (CostedChatOpenRouter). The embeddings are
            # plain HTTP requests without a run: their cost is the root run's own (C-7).
            embeddings = cost.by_task.get("embeddings")
            if embeddings is not None and embeddings.cost_usd:
                run.set(usage_metadata={"total_cost": embeddings.cost_usd})
        return result
