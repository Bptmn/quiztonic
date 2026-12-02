"""``QuizService``: the transport-agnostic entry point of quiz generation (DESIGN section 3).

It turns a source and options into a ``QuizResult`` and knows nothing about HTTP: the API, a CLI
or a future UI all call ``generate``. The root LangSmith run is the traced internal method.
"""

import asyncio
import math
import random
import secrets
import time
from collections.abc import Callable, Sequence
from typing import Any, Literal, cast
from uuid import UUID

import anyio.to_thread
import structlog
from langchain_core.embeddings import Embeddings
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from quiztonic.config import Settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.report import CostBreakdown, QuizResult
from quiztonic.generation.assemble import assemble
from quiztonic.generation.graph import build_graph
from quiztonic.generation.planner import build_zones, focus_passages
from quiztonic.generation.runtime import (
    AttemptBudget,
    Deadline,
    GenerationContext,
    ResultCollector,
    SlotResult,
)
from quiztonic.ingestion.sources import PdfSource, Source, ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelSet
from quiztonic.observability.tracing import TAGS, graph_config, trace_metadata
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

logger = structlog.get_logger("quiztonic.service")

# Margin of the hard stop over the cooperative deadline (DESIGN section 7.4).
HARD_TIMEOUT_MARGIN_S = 5.0


def _summarize_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Root-run inputs shown in LangSmith: sizes and options, never the document itself."""
    source = inputs.get("source")
    summary: dict[str, Any]
    if isinstance(source, PdfSource):
        summary = {"type": "pdf", "filename": source.filename, "bytes": len(source.data)}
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


@traceable(
    run_type="chain",
    name="ingestion",
    process_inputs=_hide_inputs,
    process_outputs=_summarize_document,
)
async def _ingest(source: Source, settings: Settings) -> Document:
    return await anyio.to_thread.run_sync(ingest, source, settings.limits)


@traceable(
    run_type="chain",
    name="indexing",
    process_inputs=_hide_inputs,
    process_outputs=_summarize_index,
)
async def _build_index(document: Document, embeddings: Embeddings) -> PassageIndex:
    return await PassageIndex.build(document, embeddings)


def _target_language(
    options: QuizOptions, document: Document
) -> tuple[Literal["fr", "en"], bool, list[str]]:
    """Return the quiz language, whether stems can be language-checked, and warnings."""
    warnings: list[str] = []
    if document.stats.skipped_pages:
        warnings.append("pages_skipped")
    if document.stats.damaged_pages:
        warnings.append("text_layer_damaged")
    doc_language = document.language
    if options.language is not None:
        language = options.language
    elif doc_language != "other":
        language = doc_language
    else:
        language = "en"
        warnings.append("language_unsupported")
    return language, doc_language != "other", warnings


class QuizService:
    def __init__(
        self, *, settings: Settings, models: ModelSet, embeddings: TrackableEmbeddings
    ) -> None:
        self._settings = settings
        self._models = models
        self._embeddings = embeddings
        self._graph = build_graph(settings.generation)

    async def generate(
        self,
        source: Source,
        options: QuizOptions,
        *,
        request_id: str,
        trace_id: UUID,
        api_key_id: str,
        on_slots: Callable[[Sequence[SlotResult]], None] | None = None,
    ) -> QuizResult:
        started = time.monotonic()
        deadline = Deadline(self._settings.generation.deadline_s)
        seed = options.seed if options.seed is not None else secrets.randbelow(2**31)
        options = options.model_copy(update={"seed": seed})
        tracker = CostTracker()
        status = 200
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
        except BaseException:
            status = 500
            raise
        finally:
            report = result.report if result else None
            logger.info(
                "quiz_generated",
                status=status,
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
    ) -> QuizResult:
        settings = self._settings
        seed = cast("int", options.seed)
        document = await _ingest(source, settings)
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
                )
            )
        language, check_language, warnings = _target_language(options, document)

        index = await _build_index(
            document, cast("Embeddings", self._embeddings.with_tracker(tracker))
        )
        focus = focus_passages(document, options.focus)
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
        try:
            async with asyncio.timeout(max(deadline.remaining(), 0.0) + HARD_TIMEOUT_MARGIN_S):
                state = await self._graph.ainvoke(
                    {},
                    graph_config(
                        tracker=tracker, max_concurrency=settings.generation.max_concurrency
                    ),
                    context=ctx,
                )
            results = list(state.get("results", []))
        except TimeoutError:
            # Safety net: the questions accepted so far are in the collector.
            logger.warning("graph_hard_timeout", trace_id=trace_id)

        if on_slots is not None:
            on_slots(results)

        cost: CostBreakdown = tracker.breakdown()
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
            run.add_metadata(
                {
                    "delivered": result.report.delivered,
                    "partial_reason": result.report.partial_reason,
                    "cost_usd": cost.total_usd,
                    "cost_complete": cost.complete,
                }
            )
        return result
