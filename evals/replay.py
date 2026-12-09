"""Replay recorded candidates through another verifier model and compare the verdicts."""

import asyncio
import hashlib
import itertools
import json
import random
import re
import statistics
import time
from collections import Counter
from collections.abc import Awaitable, Callable, Iterable, Sequence
from datetime import date
from pathlib import Path
from typing import Any, Literal, cast, get_args

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from evals.bench.profiles import profile_of
from evals.bench.subsets import check_one_subset, subset_of
from evals.report import DocumentReport, SuiteReport, md_table, pct, text_sha256
from evals.runner import DATASETS_DIR, load_manifest, source_for, suite_folder, tracked
from quiztonic.config import Limits, Settings
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.domain.options import Difficulty, QuestionType
from quiztonic.generation.assemble import MULTIPLE_SUFFIX
from quiztonic.generation.generator import format_passage
from quiztonic.generation.schemas import CandidateCitation, CandidateQuestion, Verification
from quiztonic.generation.verifier import (
    EVIDENCE_K,
    aggregate,
    build_verification_messages,
    gather_evidence,
)
from quiztonic.ingestion.detect import detect_file
from quiztonic.ingestion.sources import (
    PAGED_FORMATS,
    FileSource,
    Source,
    build_paged_document,
    file_fingerprint,
    ingest,
    read_pages,
)
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

VERIFIER_CODES = frozenset(
    {"faithfulness", "key_exact", "distractors_plausible", "difficulty_matches", "self_contained"}
)
_CRITICAL_CODES = frozenset({"faithfulness", "key_exact"})
INVALID_OUTPUT = "verifier_output_invalid"
_STEM_CHARS = 120

DefectKind = Literal["wrong_key", "true_distractor", "wrong_passage", "uncited_true_distractor"]
DEFAULT_SEED = 0
DEFAULT_PER_KIND = 50
DEFECT_KINDS: tuple[DefectKind, ...] = get_args(DefectKind)
_EXPECTED_CODE: dict[DefectKind, str] = {
    "wrong_key": "key_exact",
    "true_distractor": "key_exact",
    "wrong_passage": "faithfulness",
    "uncited_true_distractor": "key_exact",
}


class ReplayItem(BaseModel):
    source: str
    document_id: str
    difficulty: Difficulty
    type: QuestionType
    candidate: CandidateQuestion
    reference_accepted: bool
    reference_codes: list[str]
    defect: DefectKind | None = None  # set on items planted by ``plant_defects``
    # wrong_passage only: mean distance, in passages, between each cited passage and its swap.
    neighbour_distance: float | None = None
    delivered: bool = False  # a question of the run's quiz, not a rejected attempt


class OptionRecord(BaseModel):
    """The verifier's verdict on one option, with the passages it says justify it."""

    index: int
    status: str
    evidence_passage_ids: list[str]


class ReplayOutcome(BaseModel):
    """One replayed item; the identity fields are copied from it for traceability."""

    item_index: int
    accepted: bool | None  # None: the call failed, or the verifier output was invalid
    codes: list[str]
    error: str | None
    source: str
    document_id: str
    stem: str
    reference_codes: list[str]
    # Top-k mode: ids of the retrieved evidence passages, in document order. None in
    # full-document mode (every passage) and when the evidence was never gathered.
    evidence_ids: list[str] | None = None
    # Per-option verdicts of a returned verification (empty when the call failed).
    option_verdicts: list[OptionRecord] = []
    # Rationale of each criterion the verifier failed, by failure code (empty when none failed).
    criterion_rationales: dict[str, str] = {}
    latency_s: float | None = None  # duration of the verification call, failed ones included


def evidence_label(evidence_k: int | None) -> str:
    """``top<k>`` for top-k evidence per option, ``full`` for the whole document."""
    return "full" if evidence_k is None else f"top{evidence_k}"


DEFAULT_EVIDENCE = evidence_label(EVIDENCE_K)


def full_evidence(document: Document) -> list[str]:
    """Every passage of the document, formatted like retrieved evidence, in document order."""
    return [format_passage(document, passage.id) for passage in document.passages]


class ReplayMetrics(BaseModel):
    """``errors`` are failed calls, ``invalid_outputs`` unusable verdicts; neither is judged."""

    items: int
    errors: int
    invalid_outputs: int
    agreement: float | None  # None when no outcome was judged
    reference_rejected: int
    caught_by_code: dict[str, dict[str, int]]
    missed_critical: int
    extra_rejections: int
    extra_by_code: dict[str, int]


def question_to_candidate(question: dict[str, Any]) -> CandidateQuestion:
    return CandidateQuestion(
        type=question["type"],
        stem=question["stem"],
        options=question["options"],
        correct_indices=question["correct_indices"],
        explanation=question["explanation"],
        citations=[
            CandidateCitation(
                passage_id=c["passage_id"],
                quote=c["quote"],
                supports_options=c["supports_options"],
            )
            for c in question["citations"]
        ],
    )


def extract_replay_items(reports: Sequence[tuple[str, SuiteReport]]) -> list[ReplayItem]:
    """Replayable candidates of recorded runs, labelled with the reference verdict.

    A delivered ``multiple`` question loses the suffix the assembly appended to its stem
    (in the document's language), so the verifier sees the candidate as it was generated.
    """
    suffixes: dict[str, str] = dict(MULTIPLE_SUFFIX.items())
    items: list[ReplayItem] = []
    for source, report in reports:
        for document in report.documents:
            suffix = suffixes.get(document.language, "")
            for slot in document.slots:
                for row in slot.history:
                    if row.candidate is None:
                        continue
                    codes = {failure["code"] for failure in row.failures}
                    verifier = sorted(codes & VERIFIER_CODES)
                    # A duplicate is judged after the verifier accepted the question.
                    if not verifier and codes != {"duplicate"}:
                        continue
                    items.append(
                        ReplayItem(
                            source=source,
                            document_id=document.id,
                            difficulty=slot.difficulty,
                            type=slot.type,
                            candidate=CandidateQuestion.model_validate(row.candidate),
                            reference_accepted=not verifier,
                            reference_codes=verifier,
                        )
                    )
            for question in document.questions:
                candidate = question_to_candidate(question)
                if question["type"] == "multiple" and suffix:
                    stem = candidate.stem.removesuffix(suffix)
                    candidate = candidate.model_copy(update={"stem": stem})
                items.append(
                    ReplayItem(
                        source=source,
                        document_id=document.id,
                        difficulty=question["difficulty"],
                        type=question["type"],
                        candidate=candidate,
                        reference_accepted=True,
                        reference_codes=[],
                        delivered=True,
                    )
                )
    return items


def filter_items(
    items: Sequence[ReplayItem],
    *,
    delivered_only: bool = False,
    difficulties: Sequence[Difficulty] = (),
) -> list[ReplayItem]:
    """The items to replay: only delivered questions (``delivered``), only these difficulties."""
    return [
        item
        for item in items
        if (not delivered_only or item.delivered)
        and (not difficulties or item.difficulty in difficulties)
    ]


async def replay_item(
    model: StructuredModel,
    document: Document,
    index: PassageIndex | None,
    item: ReplayItem,
    *,
    timeout_s: float,
    item_index: int,
    evidence_k: int | None = EVIDENCE_K,
    quote_faithfulness: bool = False,
) -> ReplayOutcome:
    """Verify one recorded candidate with ``model``.

    ``evidence_k`` passages are retrieved per option from ``index``, as in the product
    (docs/retrieval.md#three-uses-of-search);
    ``None`` gives the verifier every passage of the document instead, with the same prompt, and
    needs no index. ``quote_faithfulness`` is the verifier lever of C-50. Model failures
    and an invalid verifier output are non-verdicts (``accepted=None``).
    """
    candidate = item.candidate
    identity: dict[str, Any] = {
        "item_index": item_index,
        "source": item.source,
        "document_id": item.document_id,
        "stem": candidate.stem,
        "reference_codes": item.reference_codes,
    }
    cited_ids = list(dict.fromkeys(c.passage_id for c in candidate.citations))
    started: float | None = None
    try:
        if evidence_k is None:
            evidence = full_evidence(document)
        else:
            if index is None:
                raise ValueError("retrieved evidence needs a passage index")
            evidence = await gather_evidence(
                index, document, candidate.stem, candidate.options, k=evidence_k
            )
            identity["evidence_ids"] = _block_ids(evidence)
        messages = build_verification_messages(
            document,
            candidate,
            cited_ids,
            evidence,
            difficulty=item.difficulty,
            question_type=item.type,
            quote_faithfulness=quote_faithfulness,
        )
        started = time.monotonic()
        verification = await model.ainvoke(
            messages,
            Verification,
            timeout_s=timeout_s,
            tags=["task:verification", "replay"],
        )
    except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
        if started is not None:
            identity["latency_s"] = time.monotonic() - started
        return ReplayOutcome(**identity, accepted=None, codes=[], error=type(exc).__name__)
    identity["latency_s"] = time.monotonic() - started
    identity["criterion_rationales"] = {
        code: verdict.rationale
        for code, verdict in (
            ("faithfulness", verification.faithfulness),
            ("distractors_plausible", verification.distractors_plausible),
            ("difficulty_matches", verification.difficulty_matches),
            ("self_contained", verification.self_contained),
        )
        if not verdict.passed
    }
    identity["option_verdicts"] = [
        OptionRecord(
            index=verdict.index,
            status=verdict.status,
            evidence_passage_ids=list(verdict.evidence_passage_ids),
        )
        for verdict in verification.options
    ]
    outcome = aggregate(candidate, verification, strict=True)
    codes = sorted({failure.code for failure in outcome.failures})
    if INVALID_OUTPUT in codes:
        return ReplayOutcome(**identity, accepted=None, codes=[], error=INVALID_OUTPUT)
    return ReplayOutcome(**identity, accepted=outcome.accepted, codes=codes, error=None)


_BLOCK_ID = re.compile(r'<passage id="([^"]+)"')


def _block_ids(blocks: Sequence[str]) -> list[str]:
    """Passage ids of formatted ``<passage id="...">`` blocks, in their order."""
    return [match.group(1) for block in blocks if (match := _BLOCK_ID.match(block))]


def _missed_critical(accepted: bool | None, reference_codes: Sequence[str]) -> bool:
    """The replay accepted a question the reference rejected for faithfulness or its key."""
    return accepted is True and bool(_CRITICAL_CODES & set(reference_codes))


def replay_metrics(items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome]) -> ReplayMetrics:
    """Compare replay verdicts to the reference.

    Non-verdicts count only in ``errors`` (failed calls) or ``invalid_outputs``.
    """
    errors = 0
    invalid = 0
    agreed = 0
    reference_rejected = 0
    missed_critical = 0
    extra = 0
    total_by_code: Counter[str] = Counter()
    rejected_by_code: Counter[str] = Counter()
    extra_by_code: Counter[str] = Counter()
    for outcome in outcomes:
        if outcome.accepted is None:
            if outcome.error == INVALID_OUTPUT:
                invalid += 1
            else:
                errors += 1
            continue
        item = items[outcome.item_index]
        agreed += outcome.accepted == item.reference_accepted
        if item.reference_accepted:
            if not outcome.accepted:
                extra += 1
                extra_by_code.update(outcome.codes)
            continue
        reference_rejected += 1
        if _missed_critical(outcome.accepted, item.reference_codes):
            missed_critical += 1
        for code in item.reference_codes:
            total_by_code[code] += 1
            rejected_by_code[code] += not outcome.accepted
    judged = len(outcomes) - errors - invalid
    return ReplayMetrics(
        items=len(items),
        errors=errors,
        invalid_outputs=invalid,
        agreement=agreed / judged if judged else None,
        reference_rejected=reference_rejected,
        caught_by_code={
            code: {"total": total, "rejected": rejected_by_code[code]}
            for code, total in sorted(total_by_code.items())
        },
        missed_critical=missed_critical,
        extra_rejections=extra,
        extra_by_code=dict(sorted(extra_by_code.items())),
    )


class ReplayReport(BaseModel):
    date: str
    suite: str
    model: str
    reasoning: str | None
    sources: list[str]
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cost_per_verification_usd: float | None
    output_tokens_per_call: float | None
    metrics: ReplayMetrics
    # Evidence given to the verifier: ``top<k>`` passages per option, or ``full`` (document).
    evidence: str = DEFAULT_EVIDENCE
    input_tokens_per_call: float | None = None
    timeout_s: float | None = None  # per verification call
    latency_p50_s: float | None = None  # verification calls, failed ones included
    latency_p95_s: float | None = None
    outcomes: list[ReplayOutcome]
    # Per planted kind: items judged, rejected for any reason, rejected with the expected code.
    defect_detection: dict[str, dict[str, int]] = {}
    seed: int | None = None  # planted runs only
    per_kind: int | None = None  # planted runs only
    wrong_passage_mean_distance: float | None = None
    # C-50: the verifier judged faithfulness on the quotes alone.
    quote_faithfulness: bool = False
    # Item filters: only the delivered questions, only these difficulties (empty: all).
    delivered_only: bool = False
    difficulties: list[str] = []


def replay_stem(
    day: date,
    model: str,
    reasoning: str | None,
    source_stems: Sequence[str],
    planted: Sequence[str] = (),
    seed: int | None = None,
    per_kind: int | None = None,
    evidence: str = DEFAULT_EVIDENCE,
    suite: str = "mini",
    variant: str = "",
) -> str:
    """File stem of a replay report.

    Sources of different suites can share file names (``<date>_<config>_r1``), so a suite
    other than ``mini`` is named; ``mini`` and the default evidence keep earlier names. ``variant``
    names a verifier lever or an item filter (``replay_variant``), empty for earlier reports.
    """
    slug = model.replace("/", "-") + (f"@{reasoning}" if reasoning else "")
    if evidence != DEFAULT_EVIDENCE:
        slug += f"_{evidence}"  # the default keeps the names of earlier reports
    if variant:
        slug += f"_{variant}"
    digest = hashlib.sha256("\n".join(sorted(source_stems)).encode()).hexdigest()[:8]
    kinds = f"_plant-{'+'.join(sorted(planted))}" if planted else ""
    if planted and (
        (seed or 0) != DEFAULT_SEED or (per_kind or DEFAULT_PER_KIND) != DEFAULT_PER_KIND
    ):
        kinds += f"_s{seed or 0}_n{per_kind or DEFAULT_PER_KIND}"
    scope = "" if suite == "mini" else f"_{suite}"
    return f"{day.isoformat()}_replay{scope}_{slug}{kinds}_{digest}"


def _wrong_key(item: ReplayItem, rng: random.Random) -> ReplayItem | None:
    candidate = item.candidate
    correct = sorted(set(candidate.correct_indices))
    wrong = [i for i in range(len(candidate.options)) if i not in correct]
    if not correct or not wrong:
        return None
    dropped, added = rng.choice(correct), rng.choice(wrong)
    key = sorted((set(correct) - {dropped}) | {added})
    return _planted(item, "wrong_key", candidate.model_copy(update={"correct_indices": key}))


def _true_distractor(item: ReplayItem, rng: random.Random) -> ReplayItem | None:
    candidate = item.candidate
    if item.type != "multiple" or len(set(candidate.correct_indices)) < 2:
        return None
    kept = rng.choice(sorted(set(candidate.correct_indices)))
    update: dict[str, Any] = {"type": "single", "correct_indices": [kept]}
    return _planted(item, "true_distractor", candidate.model_copy(update=update), "single")


def _uncited_true_distractor(item: ReplayItem, rng: random.Random) -> ReplayItem | None:
    """``true_distractor`` without the evidence of the other true options in the cited passages.

    Only the citations supporting the kept option remain (supporting only it), and the explanation,
    which justified every true option, becomes the kept quotes. An item is eligible when some kept
    option leaves at least one passage uncited.
    """
    candidate = item.candidate
    correct = sorted(set(candidate.correct_indices))
    if item.type != "multiple" or len(correct) < 2:
        return None
    cited = {c.passage_id for c in candidate.citations}

    def kept_citations(kept: int) -> list[CandidateCitation]:
        return [
            c.model_copy(update={"supports_options": [kept]})
            for c in candidate.citations
            if kept in c.supports_options
        ]

    eligible = [
        kept
        for kept in correct
        if (citations := kept_citations(kept)) and {c.passage_id for c in citations} != cited
    ]
    if not eligible:
        return None
    kept = rng.choice(eligible)
    citations = kept_citations(kept)
    update: dict[str, Any] = {
        "type": "single",
        "correct_indices": [kept],
        "citations": citations,
        "explanation": " ".join(c.quote for c in citations),
    }
    return _planted(item, "uncited_true_distractor", candidate.model_copy(update=update), "single")


def _neighbour(
    document: Document, passage_id: str, excluded: set[str], quotes: Sequence[str]
) -> tuple[str, int] | None:
    """Nearest passage in document order (next, then previous, then further) free of the quotes."""
    ids = [p.id for p in document.passages]
    position = ids.index(passage_id)
    for distance in range(1, len(ids)):
        for at in (position + distance, position - distance):
            if not 0 <= at < len(ids) or ids[at] in excluded:
                continue
            text = document.passage_text(ids[at]).casefold()
            if not any(quote.casefold() in text for quote in quotes):
                return ids[at], distance
    return None


def _wrong_passage(item: ReplayItem, document: Document) -> ReplayItem | None:
    candidate = item.candidate
    cited = list(dict.fromkeys(c.passage_id for c in candidate.citations))
    quotes = [c.quote for c in candidate.citations]
    swaps: dict[str, str] = {}
    distances: list[int] = []
    for passage_id in cited:
        found = _neighbour(document, passage_id, set(cited), quotes)
        if found is None:
            return None
        swaps[passage_id] = found[0]
        distances.append(found[1])
    citations = [
        c.model_copy(update={"passage_id": swaps[c.passage_id]}) for c in candidate.citations
    ]
    planted = _planted(item, "wrong_passage", candidate.model_copy(update={"citations": citations}))
    return planted.model_copy(update={"neighbour_distance": sum(distances) / len(distances)})


def _planted(
    item: ReplayItem,
    kind: DefectKind,
    candidate: CandidateQuestion,
    question_type: QuestionType | None = None,
) -> ReplayItem:
    return item.model_copy(
        update={
            "candidate": candidate,
            "type": question_type or item.type,
            "reference_accepted": False,
            "reference_codes": [_EXPECTED_CODE[kind]],
            "defect": kind,
        }
    )


def plant_defects(
    items: Sequence[ReplayItem],
    documents: dict[str, Document],
    kinds: Sequence[DefectKind],
    *,
    per_kind: int,
    seed: int,
) -> list[ReplayItem]:
    """Damage reference-accepted items on purpose; the right verdict is a rejection.

    For each kind (in the order given, once each), ``min(per_kind, eligible)`` items are drawn
    with ``random.Random(f"{seed}:{kind}")``, so the same inputs plant the same defects. The
    result interleaves the kinds round-robin, so a budget stop cuts every kind evenly.
    ``wrong_key`` swaps one correct index for an incorrect one; ``true_distractor`` turns a
    ``multiple`` item into a ``single`` one keeping one correct index, the others staying true
    options; ``wrong_passage`` re-cites the nearest passage that is not cited and holds none of
    the cited quotes (items without such neighbours are not eligible);
    ``uncited_true_distractor`` is ``true_distractor`` with the citations of the other true options
    dropped (see ``_uncited_true_distractor``).
    """
    accepted = [item for item in items if item.reference_accepted and item.defect is None]
    per: list[list[ReplayItem]] = []
    for kind in dict.fromkeys(kinds):
        planted: list[ReplayItem] = []
        rng = random.Random(f"{seed}:{kind}")  # noqa: S311 - not crypto
        if kind == "wrong_passage":
            built = [_wrong_passage(item, documents[item.document_id]) for item in accepted]
            eligible = [p for p in built if p is not None]
            planted += rng.sample(eligible, min(per_kind, len(eligible)))
            per.append(planted)
            continue
        if kind == "uncited_true_distractor":
            built = [_uncited_true_distractor(item, rng) for item in accepted]
            eligible = [p for p in built if p is not None]
            planted += rng.sample(eligible, min(per_kind, len(eligible)))
            per.append(planted)
            continue
        maker = _wrong_key if kind == "wrong_key" else _true_distractor
        pool = [item for item in accepted if kind != "true_distractor" or item.type == "multiple"]
        for item in rng.sample(pool, min(per_kind, len(pool))):
            if (made := maker(item, rng)) is not None:
                planted.append(made)
        per.append(planted)
    rounds = itertools.zip_longest(*per)
    return [item for row in rounds for item in row if item is not None]


def defect_detection(
    items: Sequence[ReplayItem], outcomes: Sequence[ReplayOutcome]
) -> dict[str, dict[str, int]]:
    """Per planted kind, the judged items, those rejected, and those rejected with the right code.

    ``outcomes[i].item_index`` indexes ``items``. Non-verdicts (errors, invalid outputs) are
    left out, like in ``replay_metrics``.
    """
    stats: dict[str, dict[str, int]] = {}
    for outcome in outcomes:
        item = items[outcome.item_index]
        if outcome.accepted is None or item.defect is None:
            continue
        row = stats.setdefault(item.defect, {"total": 0, "detected": 0, "expected_code": 0})
        row["total"] += 1
        row["detected"] += not outcome.accepted
        row["expected_code"] += (not outcome.accepted) and _EXPECTED_CODE[
            item.defect
        ] in outcome.codes
    return dict(sorted(stats.items()))


async def run_budgeted(
    count: int,
    run_one: Callable[[int], Awaitable[None]],
    *,
    tracker: CostTracker,
    budget_usd: float,
    concurrency: int,
    reserve_in_flight: bool = False,
) -> bool:
    """Run ``run_one(0..count-1)`` concurrently under a spend cap; True when the cap stopped it.

    A job is launched while ``spent + mean cost per finished job`` fits the budget (no estimate
    before the first one finished); in-flight jobs finish, so the spend can pass the cap by up to
    ``concurrency`` jobs. ``reserve_in_flight`` also counts the jobs still running at the mean
    cost, which keeps the spend under the cap once the first jobs have finished. The first job
    that raises cancels the others and its exception propagates.
    """
    semaphore = asyncio.Semaphore(concurrency)
    finished = 0
    running = 0
    stopped = False

    async def run(index: int) -> None:
        nonlocal finished, running
        try:
            await run_one(index)
        finally:
            finished += 1
            running -= 1
            semaphore.release()

    # A task group: the first job that fails cancels the others and stops launching new ones,
    # instead of paying for the rest of the run before the error surfaces.
    try:
        async with asyncio.TaskGroup() as group:
            for index in range(count):
                await semaphore.acquire()
                spent = tracker.breakdown().total_usd
                pending = 1 + (running if reserve_in_flight else 0)
                if finished and spent + pending * spent / finished > budget_usd:
                    semaphore.release()
                    stopped = True
                    break
                running += 1
                group.create_task(run(index))
    except ExceptionGroup as failures:
        raise failures.exceptions[0] from failures
    return stopped


def _suite_report(raw: object) -> SuiteReport:
    if isinstance(raw, dict) and {"pins", "report"} <= raw.keys():
        raw = raw["report"]
    return SuiteReport.model_validate(raw)


def read_report(path: Path) -> SuiteReport:
    """A suite report, or the report inside a recorded benchmark run (pins and report)."""
    return _suite_report(json.loads(path.read_text(encoding="utf-8")))


def check_one_profile(profiles: Sequence[tuple[str, str]]) -> None:
    """Refuse runs of different request profiles (``(stem, profile)`` pairs) read together.

    The profiles asked different questions (another difficulty and type mix): replaying them
    together would average two workloads. ``ValueError`` naming the runs of each profile.
    """
    by_profile: dict[str, list[str]] = {}
    for stem, profile in profiles:
        by_profile.setdefault(profile, []).append(stem)
    if len(by_profile) > 1:
        detail = "; ".join(f"{p}: {', '.join(stems)}" for p, stems in sorted(by_profile.items()))
        raise ValueError(
            f"the runs were recorded under different request profiles ({detail}); "
            "replay the runs of one profile at a time"
        )


def run_profiles(sources: Sequence[Path]) -> list[tuple[str, str]]:
    """``(stem, request profile)`` of each run file (``mixed`` for runs before profiles)."""
    return [
        (path.stem, profile_of(json.loads(path.read_text(encoding="utf-8")))) for path in sources
    ]


def read_reports(sources: Sequence[Path]) -> tuple[list[str], list[tuple[str, SuiteReport]]]:
    """The reports of ``sources``, which must share one request profile and one document
    subset (``ValueError``)."""
    stems = [path.stem for path in sources]
    raws = [json.loads(path.read_text(encoding="utf-8")) for path in sources]
    check_one_profile([(stem, profile_of(raw)) for stem, raw in zip(stems, raws, strict=True)])
    check_one_subset([(stem, subset_of(raw)) for stem, raw in zip(stems, raws, strict=True)])
    return stems, [(stem, _suite_report(raw)) for stem, raw in zip(stems, raws, strict=True)]


def recorded_documents(
    reports: Sequence[SuiteReport],
    document_ids: Iterable[str],
    suite: str,
    settings: Settings,
    datasets_dir: Path,
) -> dict[str, Document]:
    """The documents ``document_ids`` read as the runs ``reports`` read them.

    A run that kept its reading (``DocumentReport.reading``) gets the same text: the PDF pages OCR
    read take the recorded transcripts, and the text must hash to the recorded SHA-256, so a
    change of the ingestion since the run is refused instead of replayed on other passages. An
    earlier run is read again with today's ingestion, without OCR, and refused when OCR read
    pages of the document. ``ValueError`` for a document refused, or that the manifest lacks.
    """
    entries = {entry.id: entry for entry in load_manifest(suite, datasets_dir)}
    unique = list(dict.fromkeys(document_ids))
    unknown = sorted(set(unique) - entries.keys())
    if unknown:
        raise ValueError(f"documents absent from the {suite!r} manifest: {', '.join(unknown)}")
    folder = datasets_dir / suite_folder(suite)
    return {
        document_id: _read_as_recorded(
            document_id,
            source_for(entries[document_id], folder),
            [run for report in reports for run in report.documents if run.id == document_id],
            settings.limits,
        )
        for document_id in unique
    }


def _read_as_recorded(
    document_id: str, source: Source, runs: Sequence[DocumentReport], limits: Limits
) -> Document:
    readings = {run.reading.text_sha256: run.reading for run in runs if run.reading is not None}
    if len(readings) > 1:
        raise ValueError(
            f"{document_id}: the runs read different texts of it (another ingestion or OCR "
            "model); replay them separately"
        )
    reading = next(iter(readings.values()), None)
    if reading is None and any("ocr" in run.cost_by_task for run in runs):
        raise ValueError(
            f"{document_id}: OCR read pages of it in a run made before runs kept their reading "
            "(the OCR text is lost); replay a newer run"
        )
    if reading is not None and reading.ocr is not None:
        if not isinstance(source, FileSource):
            raise ValueError(f"{document_id}: OCR transcripts recorded for a text source")
        file_format = detect_file(source.data, source.filename, limits).format
        if file_format not in PAGED_FORMATS:
            raise ValueError(
                f"{document_id}: OCR transcripts recorded for a file that has no pages"
            )
        pages, paged = read_pages(source, file_format, limits)
        transcripts = reading.ocr.transcripts()
        document = build_paged_document(
            pages, file_fingerprint(source), limits, transcripts, paged=paged
        )
    else:
        document = ingest(source, limits)
    if reading is not None and text_sha256(document.text) != reading.text_sha256:
        raise ValueError(
            f"{document_id}: today's ingestion reads another text than the run did; replay it "
            "with the code of the run, or replay a newer run"
        )
    return document


async def run_replay(
    *,
    sources: Sequence[Path],
    suite: str,
    settings: Settings,
    model: StructuredModel,
    embeddings: TrackableEmbeddings,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    out_dir: Path,
    today: date | None = None,
    datasets_dir: Path = DATASETS_DIR,
    plant: Sequence[DefectKind] = (),
    per_kind: int = 50,
    seed: int = 0,
    evidence_k: int | None = EVIDENCE_K,
    delivered_only: bool = False,
    difficulties: Sequence[Difficulty] = (),
) -> ReplayReport:
    """Replay the recorded candidates of ``sources`` through ``model`` under a spend cap.

    Every cited passage must exist in its re-ingested document (``ValueError`` before any
    verification otherwise). Items are launched while ``spent + mean cost per finished item``
    fits the budget; in-flight items finish. With ``plant``, only the planted items (see
    ``plant_defects``) are replayed and the report counts the defects caught. ``evidence_k``
    is passed to ``replay_item`` (``None``: the whole document), and so is the verifier lever
    ``settings.generation.quote_faithfulness``. ``delivered_only`` keeps the delivered questions
    (not the rejected attempts), ``difficulties`` the questions of these difficulties; both filter
    before planting. The Markdown and JSON reports are written to ``out_dir``.
    """
    stems, reports = read_reports(sources)
    recorded = filter_items(
        extract_replay_items(reports), delivered_only=delivered_only, difficulties=difficulties
    )
    documents = recorded_documents(
        [report for _, report in reports],
        [item.document_id for item in recorded],
        suite,
        settings,
        datasets_dir,
    )
    _check_cited_passages(recorded, documents)
    items = (
        plant_defects(recorded, documents, plant, per_kind=per_kind, seed=seed)
        if plant
        else recorded
    )

    tracker = CostTracker()
    outcomes: dict[int, ReplayOutcome] = {}
    with tracked(tracker):
        tracked_embeddings = cast("Embeddings", embeddings.with_tracker(tracker))
        prepared: dict[str, tuple[Document, PassageIndex]] = {}
        for document_id in dict.fromkeys(item.document_id for item in items):
            document = documents[document_id]
            prepared[document_id] = (
                document,
                await PassageIndex.build(document, tracked_embeddings),
            )

        async def run_one(index: int) -> None:
            item = items[index]
            document, passage_index = prepared[item.document_id]
            outcomes[index] = await replay_item(
                model,
                document,
                passage_index,
                item,
                timeout_s=timeout_s,
                item_index=index,
                evidence_k=evidence_k,
                quote_faithfulness=settings.generation.quote_faithfulness,
            )

        stopped = await run_budgeted(
            len(items), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
        )

    launched = sorted(outcomes)
    launched_items = [items[i] for i in launched]
    renumbered = [outcomes[i].model_copy(update={"item_index": n}) for n, i in enumerate(launched)]
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("verification")
    latencies = [o.latency_s for o in outcomes.values() if o.latency_s is not None]
    reasoning = settings.reasoning.verification
    report = ReplayReport(
        date=(today or date.today()).isoformat(),
        suite=suite,
        model=model.model_id,
        reasoning=reasoning,
        sources=stems,
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        cost_per_verification_usd=usage.cost_usd / usage.calls if usage and usage.calls else None,
        output_tokens_per_call=usage.output_tokens / usage.calls if usage and usage.calls else None,
        input_tokens_per_call=usage.input_tokens / usage.calls if usage and usage.calls else None,
        evidence=evidence_label(evidence_k),
        timeout_s=timeout_s,
        latency_p50_s=percentile(latencies, 50),
        latency_p95_s=percentile(latencies, 95),
        metrics=replay_metrics(launched_items, renumbered),
        outcomes=[outcomes[i] for i in launched],
        defect_detection={
            **{kind: {"total": 0, "detected": 0, "expected_code": 0} for kind in plant},
            **defect_detection(launched_items, renumbered),
        },
        seed=seed if plant else None,
        per_kind=per_kind if plant else None,
        wrong_passage_mean_distance=(
            sum(distances) / len(distances)
            if (
                distances := [
                    i.neighbour_distance for i in launched_items if i.neighbour_distance is not None
                ]
            )
            else None
        ),
        quote_faithfulness=settings.generation.quote_faithfulness,
        delivered_only=delivered_only,
        difficulties=list(difficulties),
    )
    write_replay_reports(report, out_dir, total=len(items))
    return report


def percentile(values: Sequence[float], q: int) -> float | None:
    """The ``q``-th percentile (inclusive method), ``None`` without values."""
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return statistics.quantiles(values, n=100, method="inclusive")[q - 1]


def _check_cited_passages(items: Sequence[ReplayItem], documents: dict[str, Document]) -> None:
    """Refuse items citing a passage the re-ingested document does not have."""
    known = {document_id: {p.id for p in doc.passages} for document_id, doc in documents.items()}
    missing = sorted(
        {
            f"{item.document_id}:{citation.passage_id}"
            for item in items
            for citation in item.candidate.citations
            if citation.passage_id not in known[item.document_id]
        }
    )
    if missing:
        raise ValueError(
            f"cited passages absent from the re-ingested documents: {', '.join(missing)}"
        )


def replay_variant(report: ReplayReport) -> str:
    """``quotes`` for the quote-faithfulness lever, then the item filters, joined by ``_``."""
    parts = ["quotes"] if report.quote_faithfulness else []
    if report.delivered_only:
        parts.append("delivered")
    parts.extend(report.difficulties)
    return "_".join(parts)


def report_stem(report: ReplayReport) -> str:
    return replay_stem(
        date.fromisoformat(report.date),
        report.model,
        report.reasoning,
        report.sources,
        list(report.defect_detection),
        report.seed,
        report.per_kind,
        report.evidence,
        report.suite,
        replay_variant(report),
    )


def write_replay_reports(report: ReplayReport, out_dir: Path, *, total: int) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report_stem(report)
    (out_dir / f"{stem}.json").write_text(replay_to_json(report), encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(replay_to_markdown(report, total=total), encoding="utf-8")


def replay_to_json(report: ReplayReport) -> str:
    return (
        json.dumps(report.model_dump(mode="json"), sort_keys=True, indent=2, ensure_ascii=False)
        + "\n"
    )


def usd(value: float | None) -> str:
    """An amount in dollars to six decimals for the reports, ``n/a`` when unknown."""
    return "n/a" if value is None else f"{value:.6f} $"


def _short(stem: str) -> str:
    return stem if len(stem) <= _STEM_CHARS else stem[: _STEM_CHARS - 1] + "…"


def replay_to_markdown(report: ReplayReport, *, total: int) -> str:
    metrics = report.metrics
    lines = [
        f"# Verifier replay, suite `{report.suite}`",
        "",
        f"- Date: {report.date}",
        f"- Model: `{report.model}`",
        f"- Reasoning: {report.reasoning or 'model default'}",
        "- Sources: " + ", ".join(f"`{s}`" for s in report.sources),
        "- Evidence: "
        + (
            "whole document"
            if report.evidence == "full"
            else f"{report.evidence.removeprefix('top')} passages per option"
        ),
        "- Faithfulness judged on: "
        + ("the quotes alone" if report.quote_faithfulness else "the cited passages"),
        "- Items: "
        + ("delivered questions" if report.delivered_only else "delivered and rejected questions")
        + (f", levels {', '.join(report.difficulties)}" if report.difficulties else ""),
        f"- Replayed items: {len(report.outcomes)} / {total}",
        f"- Errors: {metrics.errors}",
        f"- Invalid verifier outputs: {metrics.invalid_outputs}",
        "- Agreement with the reference: "
        + ("n/a" if metrics.agreement is None else pct(metrics.agreement)),
        f"- Missed critical rejections: {metrics.missed_critical}",
        f"- Extra rejections: {metrics.extra_rejections}",
        f"- Total cost: {usd(report.spent_usd)}",
        f"- Cost per verification: {usd(report.cost_per_verification_usd)}",
        "- Input tokens per call: "
        + (
            "n/a" if report.input_tokens_per_call is None else f"{report.input_tokens_per_call:.0f}"
        ),
        "- Output tokens per call: "
        + (
            "n/a"
            if report.output_tokens_per_call is None
            else f"{report.output_tokens_per_call:.0f}"
        ),
        "- Call latency p50 / p95: "
        + (
            "n/a"
            if report.latency_p50_s is None or report.latency_p95_s is None
            else f"{report.latency_p50_s:.1f} s / {report.latency_p95_s:.1f} s"
        )
        + ("" if report.timeout_s is None else f" (timeout per call: {report.timeout_s:.0f} s)"),
        f"- Budget cap: {report.budget_usd:.4f} $ ("
        + ("reached, replay stopped" if report.stopped_by_budget else "not reached")
        + ")",
        "",
        "## Reference rejections by reason",
        "",
        *md_table(
            ["Reason", "Reference rejections", "Caught"],
            [
                [f"`{code}`", str(c["total"]), str(c["rejected"])]
                for code, c in metrics.caught_by_code.items()
            ],
        ),
    ]
    if report.defect_detection:
        lines += [
            "## Planted defects",
            "",
            "The detection rate of `wrong_passage` is a lower bound: the neighbouring passage can "
            "still support the answer (passages overlap by 150 characters and only the quotes "
            "are excluded, not paraphrases) and the evidence the verifier retrieves from the "
            "whole document can contain the original passage.",
            "",
            *md_table(
                ["Defect", "Items", "Detected", "Detected with the expected reason"],
                [
                    [f"`{kind}`", str(c["total"]), str(c["detected"]), str(c["expected_code"])]
                    for kind, c in report.defect_detection.items()
                ],
            ),
            *(
                [
                    "Mean distance of the neighbouring passage for `wrong_passage`: "
                    f"{report.wrong_passage_mean_distance:.2f} passage(s).",
                    "",
                ]
                if report.wrong_passage_mean_distance is not None
                else []
            ),
        ]
    if metrics.extra_by_code:
        lines += [
            "## Extra rejections by reason",
            "",
            *md_table(
                ["Reason", "Rejections"],
                [[f"`{k}`", str(v)] for k, v in metrics.extra_by_code.items()],
            ),
        ]
    missed = [o for o in report.outcomes if _missed_critical(o.accepted, o.reference_codes)]
    lines += ["## Missed critical rejections", ""]
    if missed:
        lines += md_table(
            ["Source", "Document", "Reference reasons", "Stem"],
            [
                [
                    f"`{o.source}`",
                    f"`{o.document_id}`",
                    ", ".join(f"`{code}`" for code in o.reference_codes),
                    _short(o.stem),
                ]
                for o in missed
            ],
        )
    else:
        lines += ["None.", ""]
    return "\n".join(lines)
