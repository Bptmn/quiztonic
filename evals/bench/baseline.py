"""Plain-LLM baseline: what a model alone makes of the whole document in one call (C-35).

QuizTonic plans zones, generates one question per slot, checks, verifies and replaces. The
baseline asks one model for the whole quiz at once: the document's full extracted text (the text
QuizTonic reads, ``pins.ingestion``), the same count, difficulty and type mix as the benchmark
tier, literal citations, and the product's own generation rules: ``baseline_prompt.md`` includes
the rule fragments of ``llm/prompts/rules/`` that the generation prompts are assembled from, the
rules the product's default settings append (``system_sections``, such as deciding quotes), and a
self-review against the verifier's criteria (``llm/prompts/verify/``), C-59. Nothing is checked or
retried by the pipeline: what comes back is what a user would get from one well-guided call.

The answer is turned into the benchmark's report format (``SuiteReport``, questions included),
so the free deterministic metrics, ``answer-check`` and the judge apply unchanged. QuizTonic's own
prechecks (``precheck``) grade every question: a question that fails the option or key structure
is unusable and not delivered; any other failure (citation not verbatim, correct option without
citation, inverted stem, wrong language) is counted against the contract QuizTonic guarantees.

Results go to ``evals/results/<bench>/baselines/``, never to ``runs/`` or the history: they are a
different system, ``quality compare`` does not apply to them.
"""

import hashlib
import json
import random
import subprocess
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, cast

import structlog
from langchain_core.embeddings import Embeddings
from langchain_core.messages import BaseMessage
from pydantic import BaseModel

from evals.bench import stats
from evals.bench.ingestion import IngestionPin, run_pin, source_of
from evals.bench.manifest import REPO_ROOT, RESULTS_DIR, BenchDocument, Benchmark
from evals.judge import CRITERIA, judge_question
from evals.replay import read_report, run_budgeted
from evals.report import DocumentReport, SuiteReport, build_report, md_table, pct
from evals.runner import tracked
from quiztonic.config import GenerationSettings, Settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError, UpstreamUnavailable
from quiztonic.domain.options import (
    Difficulty,
    QuestionType,
    QuizOptions,
    resolve_distribution,
)
from quiztonic.domain.quiz import Citation, Question
from quiztonic.generation.checks import Failure, precheck
from quiztonic.generation.generator import (
    DIFFICULTY_RUBRIC,
    rubric_version,
    system_rule_names,
    system_sections,
)
from quiztonic.generation.planner import Slot, coverage_at_n
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion
from quiztonic.generation.stems import inverted_stem
from quiztonic.generation.verifier import gather_evidence
from quiztonic.ingestion.language import detect_fr_en
from quiztonic.ingestion.normalize import find_quote
from quiztonic.ingestion.sources import ingest
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.llm.prompts import expand, render_text
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

logger = structlog.get_logger("evals.bench.baseline")

PROMPT_PATH = Path(__file__).with_name("baseline_prompt.md")
TASK = "baseline"

# Conservative sizing for the estimate and the context-window check: French and English prose
# runs about 3.5 to 4 characters a token; 3 overstates the input. One delivered question (stem,
# 4 options, explanation, citations) takes about 300 output tokens in the product's runs; 450
# leaves room. A model that reasons spends more output tokens than it returns: the estimate
# multiplies them by 3 unless reasoning is off.
CHARS_PER_TOKEN = 3.0
OUTPUT_TOKENS_PER_QUESTION = 450
REASONING_OUTPUT_FACTOR = 3
MAX_OUTPUT_TOKENS = 32_000
# Later steps on the stored questions (evals/results/bench-v1/components, 2026-12-04):
# answer-check with gpt-oss-120b cost 0.00015 $ a call; the judge 0.024 $ a question.
ANSWER_CHECK_USD_PER_QUESTION = 0.0002
JUDGE_USD_PER_QUESTION = 0.024

# Default arms, chosen from the OpenRouter catalog on 2026-12-04 for a spread of price and family:
# the product's own generator alone (what plan, verification and replacement add), a current
# OpenAI model at the same price, and a current Gemini Flash several times dearer.
DEFAULT_MODELS = (
    "anthropic/claude-haiku-5.5",
    "openai/gpt-6-luna",
    "google/gemini-3.8-flash",
)


class BaselineCitation(BaseModel):
    quote: str
    supports_options: list[int]


class BaselineQuestion(BaseModel):
    type: Literal["single", "multiple"]
    difficulty: Literal["easy", "medium", "hard"]
    stem: str
    options: list[str]
    correct_indices: list[int]
    explanation: str
    citations: list[BaselineCitation]


class BaselineQuiz(BaseModel):
    questions: list[BaselineQuestion]


@dataclass(frozen=True)
class Arm:
    """One model of the baseline, written ``provider/model`` or ``provider/model@effort``."""

    model: str
    reasoning: str | None = None

    @classmethod
    def parse(cls, text: str) -> Arm:
        model, _, effort = text.partition("@")
        return cls(model=model, reasoning=effort or None)

    @property
    def label(self) -> str:
        return self.model if self.reasoning is None else f"{self.model}@{self.reasoning}"

    @property
    def slug(self) -> str:
        return self.label.replace("/", "-")


PRODUCT_SECTIONS = "$product_sections"


def product_sections(settings: GenerationSettings | None = None) -> str:
    """The rules the product's generation settings append to its system prompt (C-59).

    The product's defaults unless ``settings`` is given. ``hard_grid`` changes the generator's
    output schema, which the baseline's single call does not have: it is refused.
    """
    settings = settings or GenerationSettings()
    if "hard_grid" in system_rule_names(settings):
        raise ValueError("the plain-LLM baseline has no hard grid (C-53): turn hard_grid off")
    return "\n\n".join(system_sections(settings))


def prompt_text(settings: GenerationSettings | None = None) -> str:
    """``baseline_prompt.md`` assembled: fragments included, the settings' rules in place."""
    sections = product_sections(settings)
    if "$" in sections:
        raise ValueError("a product rule fragment holds a $, which the template would read")
    return expand(PROMPT_PATH.read_text(encoding="utf-8")).replace(PRODUCT_SECTIONS, sections)


def prompt_version() -> str:
    """First 12 hex characters of the SHA-256 of the assembled prompt (``prompt_text``)."""
    return hashlib.sha256(prompt_text().encode("utf-8")).hexdigest()[:12]


def _counts[K: str](dist: Mapping[K, float], count: int) -> str:
    resolved = resolve_distribution(dist, count)
    return ", ".join(f"{n} {key}" for key, n in resolved.items() if n)


def baseline_messages(text: str, options: QuizOptions, language: str) -> list[BaseMessage]:
    return render_text(
        prompt_text(),
        name="baseline",
        count=str(options.count),
        language=language,
        difficulty_counts=_counts(options.difficulty, options.count),
        type_counts=_counts(options.types, options.count),
        difficulty_rubric=DIFFICULTY_RUBRIC,
        document=text,
    )


def input_tokens(text: str) -> int:
    """Overstated input size of one call: the document plus the prompt."""
    return (len(text) + len(prompt_text())) // int(CHARS_PER_TOKEN) + 1


def output_tokens(count: int, reasoning: bool) -> int:
    return count * OUTPUT_TOKENS_PER_QUESTION * (REASONING_OUTPUT_FACTOR if reasoning else 1)


def fits(text: str, count: int, context_length: int | None) -> bool:
    """Whether the call fits the model's context window (unknown window: assumed to fit)."""
    if context_length is None:
        return True
    return input_tokens(text) + output_tokens(count, reasoning=False) <= context_length


# --- grading one answer --------------------------------------------------------------------


@dataclass(frozen=True)
class Graded:
    """One returned question: usable or not, its first failed check, its resolved citations."""

    question: BaselineQuestion
    failure: Failure | None  # first QuizTonic precheck failure, or None (contract met)
    citations: list[Citation]  # the quotes found verbatim in the document
    quotes: int

    @property
    def usable(self) -> bool:
        return self.failure is None or self.failure.code not in {"options_invalid", "key_invalid"}


def _span_passage(document: Document, start: int, end: int) -> str:
    """A passage holding the whole span, else the one where it starts (passages overlap)."""
    holding = [p for p in document.passages if p.start <= start and end <= p.end]
    if holding:
        return holding[0].id
    return next(p.id for p in document.passages if p.start <= start < p.end)


def _resolve(document: Document, citation: BaselineCitation) -> Citation | None:
    found = find_quote(document.text, citation.quote)
    if found is None:
        return None
    start, end = found
    passage = document.passage(_span_passage(document, start, end))
    return Citation(
        passage_id=passage.id,
        page=document.page_at(start),
        char_start=start,
        char_end=end,
        quote=document.text[start:end],
        origin=passage.origin,
        supports_options=list(citation.supports_options),
    )


def grade(question: BaselineQuestion, document: Document, language: str) -> Graded:
    """Run QuizTonic's prechecks on one returned question, citations resolved in the whole text."""
    resolved = [_resolve(document, c) for c in question.citations]
    citations = [c for c in resolved if c is not None]
    candidate = CandidateQuestion(
        type=question.type,
        stem=question.stem,
        options=question.options,
        correct_indices=question.correct_indices,
        explanation=question.explanation,
        citations=[
            CandidateCitation(
                # A quote not found keeps a passage id that precheck accepts, so it fails on the
                # quote itself (citation_not_found), as in the product.
                passage_id=c.passage_id if c is not None else document.passages[0].id,
                quote=raw.quote,
                supports_options=raw.supports_options,
            )
            for raw, c in zip(question.citations, resolved, strict=True)
        ],
    )
    ids = {p.id for p in document.passages}
    outcome = precheck(
        candidate,
        slot=Slot(id="s-01", zone_id=0, difficulty=question.difficulty, type=question.type),
        document=document,
        allowed_ids=ids,
        focus_ids=ids,
        language=cast("Literal['fr', 'en']", language),
    )
    failure = outcome if isinstance(outcome, Failure) else None
    return Graded(question, failure, citations, len(question.citations))


def to_question(number: int, graded: Graded) -> Question:
    q = graded.question
    return Question(
        id=f"q-{number:02d}",
        type=q.type,
        difficulty=q.difficulty,
        stem=q.stem,
        options=list(q.options),
        correct_indices=list(q.correct_indices),
        explanation=q.explanation,
        citations=graded.citations,
    )


def _mix_matches(questions: Sequence[BaselineQuestion], options: QuizOptions) -> bool:
    if len(questions) != options.count:
        return False
    difficulty = resolve_distribution(options.difficulty, options.count)
    types = resolve_distribution(options.types, options.count)
    got_d: Counter[Difficulty] = Counter(q.difficulty for q in questions)
    got_t: Counter[QuestionType] = Counter(q.type for q in questions)
    return all(got_d[k] == v for k, v in difficulty.items()) and all(
        got_t[k] == v for k, v in types.items()
    )


def _longest(question: Question) -> bool:
    longest = max(len(option) for option in question.options)
    return len(question.options[question.correct_indices[0]]) == longest


def document_report(
    *,
    document_id: str,
    document: Document,
    options: QuizOptions,
    language: str,
    format_: str,
    answer: BaselineQuiz,
    cost_usd: float,
    input_tokens_: int,
    output_tokens_: int,
    latency_s: float,
) -> tuple[DocumentReport, list[dict[str, Any]]]:
    """The benchmark report of one answer, and one grading row per returned question."""
    returned = answer.questions[: options.count]  # extra questions are not delivered
    graded = [grade(q, document, language) for q in returned]
    usable = [g for g in graded if g.usable]
    questions = [to_question(n, g) for n, g in enumerate(usable, start=1)]
    quotes = sum(g.quotes for g in graded)
    found = sum(len(g.citations) for g in graded)
    span = (min(p.start for p in document.passages), max(p.end for p in document.passages))
    offsets = [c.char_start for q in questions for c in q.citations]
    texts = [q.stem + " " + " ".join(q.options) for q in questions]
    metrics: dict[str, float] = {
        "returned": float(len(answer.questions)),
        "delivery_rate": len(questions) / options.count,
        "contract_rate": sum(g.failure is None for g in graded) / options.count,
        "citations_valid": found / quotes if quotes else 0.0,
        "coverage": coverage_at_n(span, offsets, len(questions)),
        "mix_matches": float(_mix_matches(answer.questions, options)),
        "cost_usd": cost_usd,
        "latency_s": latency_s,
    }
    if questions:
        metrics["cost_per_delivered_usd"] = cost_usd / len(questions)
        metrics["negated_stem_rate"] = sum(
            inverted_stem(q.stem) is not None for q in questions
        ) / len(questions)
        metrics["wrong_language_rate"] = sum(detect_fr_en(t) != language for t in texts) / len(
            texts
        )
    single = [q for q in questions if q.type == "single"]
    if single:
        metrics["correct_first_option_rate"] = sum(q.correct_indices[0] == 0 for q in single) / len(
            single
        )
        metrics["correct_longest_option_rate"] = sum(_longest(q) for q in single) / len(single)
    failures = Counter(g.failure.code for g in graded if g.failure is not None)
    report = DocumentReport(
        id=document_id,
        language=language,
        format=format_,
        requested=options.count,
        delivered=len(questions),
        attempts=1,
        first_pass_rejections=sum(g.failure is not None for g in graded),
        rejections=dict(sorted(failures.items())),
        cost_by_task={TASK: cost_usd},
        latency_s=latency_s,
        metrics=metrics,
        questions=[q.model_dump(mode="json") for q in questions],
        usage_by_task={
            TASK: {
                "input_tokens": input_tokens_,
                "output_tokens": output_tokens_,
                "calls": 1,
                "cost_usd": cost_usd,
            }
        },
    )
    rows = [
        {
            "index": i,
            "usable": g.usable,
            "failure": None if g.failure is None else g.failure.code,
            "quotes": g.quotes,
            "quotes_found": len(g.citations),
        }
        for i, g in enumerate(graded)
    ]
    return report, rows


def failed_report(
    document_id: str, options: QuizOptions, language: str, format_: str, error: str, latency: float
) -> DocumentReport:
    return DocumentReport(
        id=document_id,
        language=language,
        format=format_,
        requested=options.count,
        error=error,
        attempts=1,
        latency_s=latency,
        metrics={"delivery_rate": 0.0, "latency_s": latency},
    )


# --- the run ---------------------------------------------------------------------------------


class BaselinePins(BaseModel):
    bench: str
    version: str
    manifest_sha256: str
    tier: str
    documents: list[str]
    model: str
    reasoning: str | None
    prompt_version: str
    difficulty_rubric: str
    temperature: float
    max_tokens: int
    commit: str
    dirty: bool
    started_at: str
    ingestion: IngestionPin


class BaselineRun(BaseModel):
    """A baseline run: ``pins`` and ``report`` as in a benchmark run, so the component commands
    (``answer-check``, ``baseline-judge``) read it unchanged."""

    pins: BaselinePins
    budget_usd: float
    spent_usd: float
    stopped_for_budget: bool
    unfit: dict[str, str]  # document id -> why it was not sent (context window)
    grading: dict[str, list[dict[str, Any]]]  # document id -> one row per returned question
    report: SuiteReport


def config_hash(arm: Arm) -> str:
    payload = {"model": arm.model, "reasoning": arm.reasoning, "prompt": prompt_version()}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:8]


def git_state(repo: Path = REPO_ROOT) -> tuple[str, bool]:
    try:
        commit = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "-C", str(repo), "rev-parse", "HEAD"],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        status = subprocess.run(  # noqa: S603
            ["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except OSError, subprocess.CalledProcessError:
        return "unknown", True
    return commit, bool(status.strip())


@dataclass(frozen=True)
class Prepared:
    """A tier's documents read once, offline: ingested text, options, language, format."""

    document: BenchDocument
    ingested: Document

    @property
    def language(self) -> str:
        return self.document.options.language or self.ingested.language


def prepare(bench: Benchmark, tier: str, settings: Settings) -> list[Prepared]:
    return [
        Prepared(d, ingest(source_of(bench, d.main), settings.limits))
        for d in bench.manifest.documents_for(tier)
    ]


def read_pin(bench: Benchmark, prepared: Sequence[Prepared], settings: Settings) -> IngestionPin:
    """What the baseline read: ``ingest`` runs no OCR, so the pin never names OCR pages (C-36)."""
    text_layer = settings.model_copy(
        update={"ocr": settings.ocr.model_copy(update={"enabled": False})}
    )
    return run_pin(bench, [p.document for p in prepared], text_layer)


async def run_baseline(
    *,
    bench: Benchmark,
    tier: str,
    prepared: Sequence[Prepared],
    ingestion: IngestionPin,
    arm: Arm,
    model: StructuredModel,
    context_length: int | None,
    temperature: float,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    retries: int = 2,
    retry_wait_s: float = 20.0,
) -> BaselineRun:
    """One call per document under a spend cap; documents that do not fit are listed apart."""
    import asyncio

    tracker = CostTracker()
    unfit = {
        p.document.id: "context_window"
        for p in prepared
        if not fits(p.ingested.text, p.document.options.count, context_length)
    }
    todo = [p for p in prepared if p.document.id not in unfit]
    reports: dict[str, DocumentReport] = {}
    grading: dict[str, list[dict[str, Any]]] = {}

    async def run_one(index: int) -> None:
        item = todo[index]
        doc, options = item.document, item.document.options
        own = CostTracker()
        started = time.monotonic()
        messages = baseline_messages(item.ingested.text, options, item.language)
        answer: BaselineQuiz | None = None
        error = ""
        for attempt in range(retries + 1):
            try:
                with tracked(own):
                    answer = await model.ainvoke(
                        messages,
                        BaselineQuiz,
                        timeout_s=timeout_s,
                        tags=[f"task:{TASK}", f"document:{doc.id}"],
                    )
                break
            except UpstreamUnavailable as exc:  # a busy provider costs nothing: retry
                error = exc.code
                if attempt < retries:
                    await asyncio.sleep(retry_wait_s * (attempt + 1))
            except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
                error = getattr(exc, "code", type(exc).__name__)
                break
        latency = time.monotonic() - started
        usage = own.breakdown()
        task = usage.by_task.get(TASK)
        tracker.record(
            TASK,
            usage.total_usd,
            task.input_tokens if task else 0,
            task.output_tokens if task else 0,
        )
        if answer is None:
            logger.warning("baseline_document_failed", document=doc.id, error=error)
            reports[doc.id] = failed_report(
                doc.id, options, item.language, doc.main.format, error, latency
            )
            return
        report, rows = document_report(
            document_id=doc.id,
            document=item.ingested,
            options=options,
            language=item.language,
            format_=doc.main.format,
            answer=answer,
            cost_usd=usage.total_usd,
            input_tokens_=task.input_tokens if task else 0,
            output_tokens_=task.output_tokens if task else 0,
            latency_s=latency,
        )
        reports[doc.id] = report
        grading[doc.id] = rows
        logger.info(
            "baseline_document_done",
            document=doc.id,
            delivered=report.delivered,
            requested=report.requested,
            seconds=round(latency, 1),
            cost_usd=round(usage.total_usd, 5),
        )

    commit, dirty = git_state()
    started_at = datetime.now(UTC).isoformat(timespec="seconds")
    stopped = await run_budgeted(
        len(todo),
        run_one,
        tracker=tracker,
        budget_usd=budget_usd,
        concurrency=concurrency,
        reserve_in_flight=True,
    )
    pins = BaselinePins(
        bench=bench.name,
        version=bench.manifest.version,
        manifest_sha256=bench.manifest_digest,
        tier=tier,
        documents=[p.document.id for p in prepared],
        model=arm.model,
        reasoning=arm.reasoning,
        prompt_version=prompt_version(),
        difficulty_rubric=rubric_version(),
        temperature=temperature,
        max_tokens=MAX_OUTPUT_TOKENS,
        commit=commit,
        dirty=dirty,
        started_at=started_at,
        ingestion=ingestion,
    )
    ordered = [reports[p.document.id] for p in prepared if p.document.id in reports]
    suite = build_report(
        suite=f"{bench.name}:{tier}:baseline",
        day=date.today(),
        config_hash=config_hash(arm),
        models={"generation": arm.model},
        prompt_versions={"baseline": prompt_version(), "difficulty_rubric": rubric_version()},
        documents=ordered,
        judge_skipped=True,
        reasoning={"generation": arm.reasoning},
    )
    return BaselineRun(
        pins=pins,
        budget_usd=budget_usd,
        spent_usd=tracker.breakdown().total_usd,
        stopped_for_budget=stopped,
        unfit=unfit,
        grading=grading,
        report=suite,
    )


def baseline_dir(bench: Benchmark, results_dir: Path = RESULTS_DIR) -> Path:
    return results_dir / bench.name / "baselines"


def run_stem(run: BaselineRun, arm: Arm) -> str:
    return f"{run.report.date}_{run.pins.tier}_{arm.slug}_{config_hash(arm)}"


def write_run(
    bench: Benchmark, run: BaselineRun, arm: Arm, results_dir: Path = RESULTS_DIR
) -> Path:
    out = baseline_dir(bench, results_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem, n = run_stem(run, arm), 1
    candidate = stem
    while (out / f"{candidate}.json").exists():
        n += 1
        candidate = f"{stem}-{n}"
    (out / f"{candidate}.json").write_text(run.model_dump_json(indent=1), encoding="utf-8")
    path = out / f"{candidate}.md"
    path.write_text(to_markdown([summarize(run, candidate)]), encoding="utf-8")
    return path


# --- estimate (free) -------------------------------------------------------------------------


class ArmEstimate(BaseModel):
    arm: str
    found: bool
    context_length: int | None
    price_in: float  # USD per token
    price_out: float
    reasoning: bool
    documents: int
    unfit: list[str]
    input_tokens: int
    output_tokens: int
    generation_usd: float
    answer_check_usd: float
    judge_usd: float

    @property
    def total_usd(self) -> float:
        return self.generation_usd + self.answer_check_usd + self.judge_usd


def catalog_row(rows: Sequence[Mapping[str, Any]], model: str) -> Mapping[str, Any] | None:
    return next((row for row in rows if row.get("id") == model), None)


def estimate_arm(
    arm: Arm, prepared: Sequence[Prepared], row: Mapping[str, Any] | None, judge_sample: int
) -> ArmEstimate:
    """Overstated spend of one arm: generation, answer-check, and the judge on a sample."""
    if row is None:
        return ArmEstimate(
            arm=arm.label,
            found=False,
            context_length=None,
            price_in=0.0,
            price_out=0.0,
            reasoning=False,
            documents=0,
            unfit=[],
            input_tokens=0,
            output_tokens=0,
            generation_usd=0.0,
            answer_check_usd=0.0,
            judge_usd=0.0,
        )
    pricing = row.get("pricing") or {}
    price_in = float(pricing.get("prompt") or 0.0)
    price_out = float(pricing.get("completion") or 0.0)
    context = row.get("context_length")
    context_length = int(context) if isinstance(context, int | float) else None
    reasoning = "reasoning" in (row.get("supported_parameters") or []) and arm.reasoning != "none"
    sent = [p for p in prepared if fits(p.ingested.text, p.document.options.count, context_length)]
    unfit = [p.document.id for p in prepared if p not in sent]
    tokens_in = sum(input_tokens(p.ingested.text) for p in sent)
    tokens_out = sum(output_tokens(p.document.options.count, reasoning) for p in sent)
    questions = sum(p.document.options.count for p in sent)
    return ArmEstimate(
        arm=arm.label,
        found=True,
        context_length=context_length,
        price_in=price_in,
        price_out=price_out,
        reasoning=reasoning,
        documents=len(sent),
        unfit=unfit,
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        generation_usd=tokens_in * price_in + tokens_out * price_out,
        answer_check_usd=questions * ANSWER_CHECK_USD_PER_QUESTION,
        judge_usd=min(judge_sample, questions) * JUDGE_USD_PER_QUESTION,
    )


def estimate_markdown(
    estimates: Sequence[ArmEstimate], *, tier: str, judge_sample: int, quiztonic_judge: bool
) -> str:
    rows = []
    for e in estimates:
        if not e.found:
            rows.append([f"`{e.arm}`", "not in the catalog", "-", "-", "-", "-", "-", "-"])
            continue
        rows.append(
            [
                f"`{e.arm}`",
                f"{e.price_in * 1e6:.2f} / {e.price_out * 1e6:.2f}",
                f"{e.documents}"
                + (f" (outside the window: {', '.join(e.unfit)})" if e.unfit else ""),
                f"{e.input_tokens:,} / {e.output_tokens:,}"
                + (" (reasoning x3)" if e.reasoning else ""),
                f"{e.generation_usd:.3f} $",
                f"{e.answer_check_usd:.3f} $",
                f"{e.judge_usd:.3f} $",
                f"{e.total_usd:.3f} $",
            ]
        )
    qt_judge = judge_sample * JUDGE_USD_PER_QUESTION if quiztonic_judge else 0.0
    generation = sum(e.generation_usd for e in estimates)
    answers = sum(e.answer_check_usd for e in estimates)
    judge = sum(e.judge_usd for e in estimates) + qt_judge
    lines = [
        f'# Estimate of the "LLM alone" baseline (tier {tier})',
        "",
        "Overstated estimate (3 characters a token, 450 output tokens a question, x3 for a "
        "reasoning model). Today's OpenRouter prices, in dollars per million tokens.",
        "",
        *md_table(
            [
                "Model",
                "Input / output price",
                "Documents",
                "Input / output tokens",
                "Generation",
                "Answer check",
                f"Judge ({judge_sample} q.)",
                "Total",
            ],
            rows,
        ),
        f"- Judge on {judge_sample} questions of the recorded QuizTonic run: "
        f"{qt_judge:.3f} $" + ("" if quiztonic_judge else " (not requested)"),
        f"- Generation total: {generation:.3f} $; answer checks: {answers:.3f} $; "
        f"judge: {judge:.3f} $",
        f"- **Total: {generation + answers + judge:.3f} $**",
        "",
    ]
    return "\n".join(lines)


# --- judge on a sample (paid) ------------------------------------------------------------------


class JudgedQuestion(BaseModel):
    document: str
    question: str
    criteria: dict[str, bool]
    error: str | None = None


class JudgeSample(BaseModel):
    source: str
    system: str
    judge_model: str
    sample: int
    seed: int
    questions: list[JudgedQuestion]
    spent_usd: float
    stopped_for_budget: bool

    def rate(self, criterion: str) -> tuple[int, int]:
        judged = [q for q in self.questions if q.error is None]
        return sum(q.criteria.get(criterion, False) for q in judged), len(judged)


def draw_sample(report: SuiteReport, size: int, seed: int) -> list[tuple[str, int]]:
    """``size`` (document, question index) pairs spread over the documents, reproducibly.

    Documents are visited in a seeded order, one question each per round (seeded too), so a
    small sample still reaches every document before taking a second question from one.
    """
    rng = random.Random(seed)  # noqa: S311 - not crypto
    pools = {d.id: list(range(len(d.questions))) for d in report.documents if d.questions}
    for pool in pools.values():
        rng.shuffle(pool)
    order = sorted(pools)
    rng.shuffle(order)
    drawn: list[tuple[str, int]] = []
    while len(drawn) < size and any(pools.values()):
        for doc in order:
            if pools[doc] and len(drawn) < size:
                drawn.append((doc, pools[doc].pop()))
    return drawn


async def judge_sample(
    *,
    source: Path,
    documents: Mapping[str, Document],
    judge: StructuredModel,
    embeddings: TrackableEmbeddings,
    size: int,
    seed: int,
    budget_usd: float,
    concurrency: int,
) -> JudgeSample:
    """Grade a reproducible sample of a run's delivered questions with the calibrated judge."""
    report = read_report(source)
    by_id = {d.id: d for d in report.documents}
    drawn = draw_sample(report, size, seed)
    tracker = CostTracker()
    indexes: dict[str, PassageIndex] = {}
    results: list[JudgedQuestion | None] = [None] * len(drawn)

    with tracked(tracker):
        for doc in sorted({d for d, _ in drawn}):
            indexes[doc] = await PassageIndex.build(
                documents[doc], cast("Embeddings", embeddings.with_tracker(tracker))
            )

    async def run_one(i: int) -> None:
        doc, index = drawn[i]
        question = Question.model_validate(by_id[doc].questions[index])
        try:
            with tracked(tracker):
                evidence = await gather_evidence(
                    indexes[doc], documents[doc], question.stem, question.options
                )
                criteria = await judge_question(judge, documents[doc], question, evidence)
            results[i] = JudgedQuestion(document=doc, question=question.id, criteria=criteria)
        except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
            results[i] = JudgedQuestion(
                document=doc, question=question.id, criteria={}, error=type(exc).__name__
            )

    stopped = await run_budgeted(
        len(drawn), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
    )
    return JudgeSample(
        source=source.stem,
        system=", ".join(sorted(set(report.models.values()))),
        judge_model=judge.model_id,
        sample=size,
        seed=seed,
        questions=[r for r in results if r is not None],
        spent_usd=tracker.breakdown().total_usd,
        stopped_for_budget=stopped,
    )


# --- comparison (free) ---------------------------------------------------------------------------


class Summary(BaseModel):
    """One system on one tier, for the comparison table."""

    name: str
    kind: Literal["quiztonic", "baseline"]
    model: str
    documents: int
    failed_documents: int
    requested: int
    delivered: int
    contract: int | None  # questions meeting every deterministic check of the product
    citations_valid: float | None
    coverage: float | None
    negated_stem: float | None
    first_option: float | None
    longest_option: float | None
    mix_matches: float | None
    cost_usd: float
    latency_mean_s: float
    latency_p95_s: float
    ingestion: str | None


def _question_rate(report: SuiteReport, test: Any) -> float | None:
    questions = [Question.model_validate(q) for d in report.documents for q in d.questions]
    if not questions:
        return None
    return sum(bool(test(q)) for q in questions) / len(questions)


def _pooled_single(report: SuiteReport, test: Any) -> float | None:
    single = [
        Question.model_validate(q)
        for d in report.documents
        for q in d.questions
        if q["type"] == "single"
    ]
    if not single:
        return None
    return sum(bool(test(q)) for q in single) / len(single)


def summarize(run: BaselineRun | Any, name: str) -> Summary:
    """Pooled metrics of a baseline run, or of a recorded QuizTonic benchmark run."""
    report: SuiteReport = run.report
    baseline = isinstance(run, BaselineRun)
    docs = report.documents
    quotes = [c for d in docs for q in d.questions for c in q["citations"]]
    if baseline:
        rows = [row for rows_ in run.grading.values() for row in rows_]
        quotes_total = sum(r["quotes"] for r in rows)
        found = sum(r["quotes_found"] for r in rows)
        citations: float | None = found / quotes_total if quotes_total else None
        contract: int | None = sum(r["failure"] is None for r in rows)
        mix: float | None = sum(d.metrics.get("mix_matches", 0.0) for d in docs) / len(docs)
        ingestion = run.pins.ingestion.sha256[:12]
    else:
        citations = 1.0 if quotes else None  # the product delivers verified quotes only
        contract = report.totals.delivered
        mix = None
        pin = getattr(run.pins, "ingestion", None)
        ingestion = pin.sha256[:12] if pin is not None else None
    coverages = [d.metrics["coverage"] for d in docs if "coverage" in d.metrics]
    latencies = [d.latency_s for d in docs]
    return Summary(
        name=name,
        kind="baseline" if baseline else "quiztonic",
        model=report.models.get("generation", "?"),
        documents=len(docs),
        failed_documents=sum(1 for d in docs if d.error),
        requested=report.totals.requested,
        delivered=report.totals.delivered,
        contract=contract,
        citations_valid=citations,
        coverage=sum(coverages) / len(coverages) if coverages else None,
        negated_stem=_question_rate(report, lambda q: inverted_stem(q.stem) is not None),
        first_option=_pooled_single(report, lambda q: q.correct_indices[0] == 0),
        longest_option=_pooled_single(report, _longest),
        mix_matches=mix,
        cost_usd=report.generation_cost_usd,
        latency_mean_s=sum(latencies) / len(latencies) if latencies else 0.0,
        latency_p95_s=report.latency_p95_s,
        ingestion=ingestion,
    )


def _opt(value: float | None) -> str:
    return "-" if value is None else pct(value)


def to_markdown(
    summaries: Sequence[Summary],
    judged: Mapping[str, JudgeSample] | None = None,
    answers: Mapping[str, float] | None = None,
) -> str:
    """Comparison table: one column per system, free metrics, then the paid ones."""
    judged = judged or {}
    answers = answers or {}
    header = ["Measure", *[f"`{s.name}`" for s in summaries]]

    def row(label: str, cell: Any) -> list[str]:
        return [label, *[cell(s) for s in summaries]]

    def judge_cell(s: Summary, criterion: str) -> str:
        sample = judged.get(s.name)
        if sample is None:
            return "-"
        ok, n = sample.rate(criterion)
        if not n:
            return "-"
        low, high = stats.wilson(ok, n)
        return f"{ok / n:.0%} ({ok}/{n}, CI {low:.0%}-{high:.0%})"

    rows = [
        row("System", lambda s: "QuizTonic" if s.kind == "quiztonic" else "LLM alone"),
        row("Generation model", lambda s: f"`{s.model}`"),
        row("Documents (failed)", lambda s: f"{s.documents} ({s.failed_documents})"),
        row(
            "Delivered questions",
            lambda s: f"{s.delivered}/{s.requested} ({s.delivered / s.requested:.0%})",
        ),
        row(
            "Meeting the contract (deterministic checks)",
            lambda s: (
                "-"
                if s.contract is None
                else f"{s.contract}/{s.requested} ({s.contract / s.requested:.0%})"
            ),
        ),
        row("Citations found verbatim", lambda s: _opt(s.citations_valid)),
        row("Document coverage", lambda s: _opt(s.coverage)),
        row('Inverted stems ("which is not")', lambda s: _opt(s.negated_stem)),
        row("Correct answer in 1st position (chance 25%)", lambda s: _opt(s.first_option)),
        row("Correct answer = longest option", lambda s: _opt(s.longest_option)),
        row("Requested mix met", lambda s: _opt(s.mix_matches)),
        row(
            "Cost per delivered question",
            lambda s: f"{s.cost_usd / s.delivered:.4f} $" if s.delivered else "-",
        ),
        row("Total cost", lambda s: f"{s.cost_usd:.3f} $"),
        row("Mean time per quiz", lambda s: f"{s.latency_mean_s:.0f} s"),
        row("p95 time per quiz", lambda s: f"{s.latency_p95_s:.0f} s"),
        row(
            "Guessable without the document (options only)",
            lambda s: _opt(answers.get(s.name)),
        ),
        row("Exact key (calibrated judge)", lambda s: judge_cell(s, "key_exact")),
        row("Citation faithfulness (calibrated judge)", lambda s: judge_cell(s, "faithfulness")),
        row(
            "Read text (ingestion fingerprint)",
            lambda s: f"`{s.ingestion}`" if s.ingestion else "not pinned",
        ),
    ]
    return "\n".join(md_table(header, rows))


__all__ = [
    "CRITERIA",
    "DEFAULT_MODELS",
    "Arm",
    "BaselineQuiz",
    "BaselineRun",
    "JudgeSample",
    "baseline_messages",
    "draw_sample",
    "estimate_arm",
    "grade",
    "judge_sample",
    "run_baseline",
    "summarize",
    "to_markdown",
]


# --- wiring of the commands --------------------------------------------------------------------


async def fetch_catalog() -> list[dict[str, Any]]:
    """The public OpenRouter model list (free, no key): prices and context windows."""
    import httpx

    from quiztonic.llm.catalog import MODELS_URL

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(MODELS_URL)
        response.raise_for_status()
        data = response.json()["data"]
    return [row for row in data if isinstance(row, dict)]


def build_model(settings: Settings, arm: Arm, cache: Any) -> StructuredModel:
    """The arm's model with the product's generation temperature, through the response cache."""
    from quiztonic.llm.openrouter import (
        GENERATION_TEMPERATURE,
        OpenRouterStructuredModel,
        provider_preferences,
    )

    return OpenRouterStructuredModel(
        model_id=arm.model,
        api_key=settings.require_openrouter_key(),
        temperature=GENERATION_TEMPERATURE,
        provider=provider_preferences(settings),
        reasoning_effort=cast("Any", arm.reasoning),
        cache=cache,
        max_tokens=MAX_OUTPUT_TOKENS,
    )


def catalog_problem(row: Mapping[str, Any] | None, arm: Arm) -> str | None:
    if row is None:
        return f"{arm.model} is not in the OpenRouter catalog"
    if "structured_outputs" not in (row.get("supported_parameters") or []):
        return f"{arm.model} does not support structured outputs"
    return None
