"""Per-document evaluation shared by the quality bench (``quiztonic quality run``, DESIGN C-25).

Generate, measure and judge one manifest document; ``evals.bench.run`` loops over a tier and
writes the run. Also loads dataset manifests for the commands that re-read recorded runs.
"""

import hashlib
import json
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal, cast

import structlog
import yaml
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableConfig
from langchain_core.runnables.config import var_child_runnable_config
from langsmith import traceable
from pydantic import BaseModel, ConfigDict

from evals.judge import CRITERIA, judge_question
from evals.metrics import deterministic_metrics
from evals.report import AttemptRow, DocumentReading, DocumentReport, SlotRecord
from quiztonic.config import Settings
from quiztonic.domain.document import Document, OcrTranscripts
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import QuizOptions
from quiztonic.domain.quiz import Question
from quiztonic.generation.checks import answer_passage_count
from quiztonic.generation.generator import rubric_version
from quiztonic.generation.runtime import SlotResult
from quiztonic.generation.verifier import gather_evidence
from quiztonic.ingestion.sources import FileSource, Source, TextSource
from quiztonic.llm.cache import CacheStats, ResponseCache
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.llm.prompts import prompt_version
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex
from quiztonic.service import QuizService

logger = structlog.get_logger("evals.runner")

DATASETS_DIR = Path(__file__).parent / "datasets"
EVAL_API_KEY_ID = "eval"
PROMPTS = ("generation", "verification", "judge")


class ManifestEntry(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    path: str
    format: Literal["text", "markdown", "pdf"]
    language: Literal["fr", "en"]
    license: str
    source_url: str | None
    options: QuizOptions


def suite_folder(suite: str) -> str:
    """Dataset folder of a recorded run: a quality bench run names its suite ``bench-v1:<tier>``."""
    return suite.split(":", 1)[0]


def _manifest_path(suite: str, datasets_dir: Path) -> Path:
    return datasets_dir / suite_folder(suite) / "manifest.yaml"


def is_benchmark(suite: str, datasets_dir: Path = DATASETS_DIR) -> bool:
    """A frozen quality bench folder (DESIGN C-25): run it with ``quiztonic quality run``."""
    path = _manifest_path(suite, datasets_dir)
    if not path.is_file():
        return False
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return isinstance(raw, dict) and raw.get("kind") == "quiztonic-bench"


def load_manifest(suite: str, datasets_dir: Path = DATASETS_DIR) -> list[ManifestEntry]:
    """Main files of a frozen quality bench, or the entries of a plain list manifest.

    They serve the commands that re-read a recorded run (replay, retrieval, answer and key-rule
    checks); new runs go through ``quiztonic quality run``. The list form is the format of the
    retired eval suites (``mini``, ``fiction``, ``long``), kept for small test datasets.
    """
    raw = yaml.safe_load(_manifest_path(suite, datasets_dir).read_text(encoding="utf-8"))
    if isinstance(raw, dict) and raw.get("kind") == "quiztonic-bench":
        from evals.bench.manifest import Benchmark
        from evals.bench.run import entry_for

        bench = Benchmark(datasets_dir / suite_folder(suite))
        return [entry_for(bench, document) for document in bench.manifest.documents]
    return [ManifestEntry.model_validate(item) for item in raw]


def source_for(entry: ManifestEntry, suite_dir: Path) -> Source:
    path = suite_dir / entry.path
    if entry.format == "pdf":
        return FileSource(data=path.read_bytes(), filename=path.name)
    text = path.read_text(encoding="utf-8")
    return TextSource(text=text, format="markdown" if entry.format == "markdown" else "plain")


def prompt_versions() -> dict[str, str]:
    """Versions of the prompt templates and of the difficulty rubric injected into them."""
    return {
        **{name: prompt_version(name) for name in PROMPTS},
        "difficulty_rubric": rubric_version(),
    }


# The OCR route (model, effort) changes the text read, not the quiz pipeline: the ingestion pin
# of a benchmark run carries it (``evals.bench.ingestion.run_pin``), so earlier hashes stay valid.
_NOT_HASHED = {"ocr"}


def config_hash(settings: Settings) -> str:
    """First 8 hex characters of the SHA-256 of the sorted model ids and prompt versions.

    The reasoning settings join the payload only when at least one is set, and the cost levers
    of DESIGN C-38 (with the batch prompt's version) only when one is on: the prompt cache is on by
    default since DESIGN 0.29, whose generation prompt changed anyway. The distractor levers
    (DESIGN C-43, with the easy-distractor fragment's version) join it only when one is on, and so
    does the quote-faithfulness lever of the verifier (DESIGN C-50, with its fragment's version),
    and the widening of quotes to whole sentences (DESIGN C-51).
    """
    models = settings.models.model_dump(exclude=_NOT_HASHED)
    payload: dict[str, Any] = {
        "models": sorted(models.values()),
        "prompts": sorted(f"{name}={version}" for name, version in prompt_versions().items()),
    }
    reasoning = settings.reasoning.model_dump(exclude=_NOT_HASHED)
    if any(value is not None for value in reasoning.values()):
        payload["reasoning"] = reasoning  # absent when unset, so earlier hashes stay valid
    generation = settings.generation
    if generation.prompt_cache or generation.batch_size > 1:  # DESIGN C-38
        payload["cost_levers"] = {
            "prompt_cache": generation.prompt_cache,
            "batch_size": generation.batch_size,
        }
        if generation.batch_size > 1:
            payload["prompts"].append(f"generation_batch={prompt_version('generation_batch')}")
    if generation.easy_distractors or generation.key_length_check:  # DESIGN C-43
        payload["distractor_levers"] = {
            "easy_distractors": generation.easy_distractors,
            "key_length_check": generation.key_length_check,
        }
        if generation.easy_distractors:
            payload["prompts"].append(f"easy_distractors={prompt_version('easy_distractors')}")
    if generation.hard_grid:  # DESIGN C-53
        payload["hard_levers"] = {"hard_grid": True}
        payload["prompts"].append(f"hard_grid={prompt_version('hard_grid')}")
    if generation.deciding_quotes:  # DESIGN C-new
        payload["quote_rules"] = {"deciding_quotes": True}
        payload["prompts"].append(f"deciding_quotes={prompt_version('deciding_quotes')}")
    if generation.quote_faithfulness:  # DESIGN C-50
        payload["verifier_levers"] = {"quote_faithfulness": True}
        payload["prompts"].append(f"verification_quotes={prompt_version('verification_quotes')}")
    if generation.quote_extension != "off":  # DESIGN C-51
        payload["quote_levers"] = {"quote_extension": generation.quote_extension}
    # DESIGN C-52, C-54: on by default since C-54, so the default hash carries it; 0 drops it.
    if generation.verification_hedge_s > 0:
        payload["latency_levers"] = {"verification_hedge_s": generation.verification_hedge_s}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:8]


class CatalogCheckFailed(Exception):
    """The startup catalog check failed; measuring now would mislabel the benchmark data."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors) or "catalog check failed")
        self.errors = errors


@contextmanager
def tracked(tracker: CostTracker) -> Iterator[None]:
    """Make model calls inside the block report their cost to ``tracker``."""
    current = dict(var_child_runnable_config.get() or {})
    config = cast("RunnableConfig", {**current, "callbacks": [tracker]})
    token = var_child_runnable_config.set(config)
    try:
        yield
    finally:
        var_child_runnable_config.reset(token)


def _slot_record(result: SlotResult) -> SlotRecord:
    slot = result.slot
    return SlotRecord(
        id=slot.id,
        zone_id=slot.zone_id,
        difficulty=slot.difficulty,
        type=slot.type,
        replacement_of=slot.replacement_of,
        status=result.status,
        attempts=result.attempts,
        history=[
            AttemptRow(
                attempt=record.attempt,
                candidate=(
                    record.candidate.model_dump(mode="json")
                    if record.candidate is not None
                    else None
                ),
                failures=[{"code": f.code, "detail": f.detail} for f in record.failures],
            )
            for record in result.history
        ],
    )


def _document_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """Inputs of a document's trace: its id and options, never its text."""
    entry = inputs["entry"]
    return {
        "document_id": entry.id,
        "format": entry.format,
        "options": entry.options.model_dump(mode="json", by_alias=True),
    }


def _document_outputs(report: DocumentReport | None) -> dict[str, Any]:
    """Outputs of a document's trace: counts and cost, not the questions."""
    if report is None:  # the run failed
        return {}
    return {
        "delivered": report.delivered,
        "requested": report.requested,
        "error": report.error,
        "cost_usd": sum(report.cost_by_task.values()) + report.judge_cost_usd,
    }


def _hide_inputs(_: dict[str, Any]) -> dict[str, Any]:
    return {}


class _Evaluator:
    def __init__(
        self,
        *,
        service: QuizService,
        judge: StructuredModel | None,
        settings: Settings,
        embeddings: TrackableEmbeddings,
        suite_dir: Path,
        cache: ResponseCache | None = None,
    ) -> None:
        self._service = service
        self._judge = judge
        self._settings = settings
        self._embeddings = embeddings
        self._suite_dir = suite_dir
        self._cache = cache

    def _cache_usage(self, before: CacheStats | None) -> CacheStats | None:
        """What the response cache replayed for this document (documents run one at a time)."""
        if self._cache is None or before is None:
            return None
        return self._cache.stats - before

    # One trace per document when tracing is on (CLI --langsmith): its quiz_generation run and
    # its judge calls nest under it. A no-op when tracing is off, the CLI default.
    @traceable(
        run_type="chain",
        name="eval_document",
        process_inputs=_document_inputs,
        process_outputs=_document_outputs,
    )
    async def __call__(self, entry: ManifestEntry) -> DocumentReport:
        base = DocumentReport(
            id=entry.id,
            language=entry.language,
            format=entry.format,
            requested=entry.options.count,
        )
        started = time.monotonic()
        cache_before = self._cache.stats if self._cache is not None else None
        slot_results: list[SlotResult] = []
        # The document the service read (with OCR): the metrics, the judge and the replays
        # (through DocumentReport.reading) see the text the questions were made from.
        read: list[tuple[Document, OcrTranscripts | None]] = []
        try:
            source = source_for(entry, self._suite_dir)
            result = await self._service.generate(
                source,
                entry.options,
                request_id=str(uuid.uuid7()),
                trace_id=uuid.uuid7(),
                api_key_id=EVAL_API_KEY_ID,
                on_slots=lambda results: slot_results.extend(results),
                on_document=lambda document, ocr: read.append((document, ocr)),
            )
        except QuizTonicError as exc:
            logger.warning("eval_document_failed", document=entry.id, code=exc.code)
            return base.model_copy(
                update={
                    "error": exc.code,
                    "slots": [_slot_record(r) for r in slot_results],
                    "latency_s": time.monotonic() - started,
                    "metrics": {
                        "delivery_rate": 0.0,
                        "latency_s": time.monotonic() - started,
                    },
                    "cache": self._cache_usage(cache_before),
                }
            )
        document, ocr = read[0]
        report = result.report
        judged = (
            await self._judge_quiz(self._judge, document, result.quiz.questions)
            if self._judge is not None
            else {}
        )
        return base.model_copy(
            update={
                "delivered": report.delivered,
                "partial_reason": report.partial_reason,
                "attempts": report.attempts,
                "regenerations": report.regenerations,
                "replacements": report.replacements,
                "first_pass_rejections": report.first_pass_rejections,
                "rejections": dict(report.rejections),
                "cost_by_task": {t: u.cost_usd for t, u in report.cost.by_task.items()},
                "latency_s": report.latency_ms / 1000,
                "metrics": deterministic_metrics(result, document),
                "slots": [_slot_record(r) for r in slot_results],
                "questions": [q.model_dump(mode="json") for q in result.quiz.questions],
                "answer_passages": [
                    answer_passage_count(
                        document,
                        [(c.passage_id, c.supports_options) for c in q.citations],
                        q.correct_indices,
                    )
                    for q in result.quiz.questions
                ],
                "reading": DocumentReading.of(document, ocr),
                "usage_by_task": {
                    task: {
                        "input_tokens": u.input_tokens,
                        "output_tokens": u.output_tokens,
                        "calls": u.calls,
                        "cost_usd": u.cost_usd,
                    }
                    for task, u in report.cost.by_task.items()
                },
                **judged,
                "cache": self._cache_usage(cache_before),
            }
        )

    @traceable(run_type="chain", name="judge", process_inputs=_hide_inputs)
    async def _judge_quiz(
        self, judge: StructuredModel, document: Document, questions: list[Question]
    ) -> dict[str, Any]:
        tracker = CostTracker()
        verdicts: list[dict[str, bool]] = []
        errors = 0
        with tracked(tracker):
            index = await PassageIndex.build(
                document, cast("Embeddings", self._embeddings.with_tracker(tracker))
            )
            for question in questions:
                try:
                    evidence = await gather_evidence(
                        index, document, question.stem, question.options
                    )
                    verdicts.append(await judge_question(judge, document, question, evidence))
                except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
                    errors += 1
                    logger.warning(
                        "eval_judge_failed", question=question.id, error=type(exc).__name__
                    )
        rates = (
            {c: sum(v[c] for v in verdicts) / len(verdicts) for c in CRITERIA} if verdicts else {}
        )
        return {
            "judge": rates,
            "judged": len(verdicts),
            "judge_errors": errors,
            "judge_cost_usd": tracker.breakdown().total_usd,
        }
