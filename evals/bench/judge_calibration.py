"""Calibration of the evaluation judge against the bench-v1 verifier reference (N-3).

The reference (``components/verifier/labels-final.json``, bench-v1 1.2.0) labels every option of
220 candidate questions true, false or undetermined, and says whether the cited passages support
the options labelled true. It therefore covers two of the judge's five criteria:

* ``key_exact``: a key option not true, or another option not false, is a defect (the
  ``strict`` rule from before C-26, which the judge applies since it recomputes the criterion
  from its option verdicts). The ``lenient`` rule is the definition of
  docs/product.md#101-definitions: the options true by the document are exactly the key, so an
  undetermined distractor is no defect.
* ``faithfulness``: the cited passages do not support every true option (``support`` not
  ``yes``).

``distractors_plausible``, ``difficulty_matches`` and ``self_contained`` have no reference: the
report gives the judge's pass rates on sound items, without sensitivity or specificity.

The 204 high-confidence items hold no defect, and the whole reference only 12. So the measure
adds defects planted in high-confidence sound items (``evals.replay.plant_defects``), whose
truth follows from the reference labels: ``wrong_key`` and ``true_distractor`` are key defects,
``wrong_passage`` a faithfulness defect. Each planted kind is scored on its own criterion only.
Scores are given on the high-confidence items (planted defects and sound items) and on all
items, per split: prompts and settings are tuned on ``dev`` and reported on ``test``.

The judge sees each item as it sees a delivered question in a benchmark run (``evals.runner``):
the candidate, its cited passages and the top-3 evidence passages per option.
"""

import hashlib
import json
import random
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Literal, cast, get_args

from langchain_core.embeddings import Embeddings
from pydantic import BaseModel

from evals.bench import stats
from evals.bench.annotate import Item, items_from_jsonl
from evals.judge import judge_candidate
from evals.replay import (
    ReplayItem,
    percentile,
    plant_defects,
    question_to_candidate,
    run_budgeted,
)
from evals.report import SuiteReport, md_table
from evals.runner import tracked
from quiztonic.domain.document import Document
from quiztonic.domain.errors import QuizTonicError
from quiztonic.generation.assemble import MULTIPLE_SUFFIX
from quiztonic.generation.schemas import CandidateQuestion
from quiztonic.generation.verifier import gather_evidence
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.llm.prompts import prompt_version
from quiztonic.retrieval.embeddings import TrackableEmbeddings
from quiztonic.retrieval.index import PassageIndex

COMPONENT = "verifier"
ITEM_FILES = ("items-human.jsonl", "items-llm.jsonl")
LABELS_FILE = "labels-final.json"
REFERENCE_NAME = "LLM reference (Claude, adjudicated)"

Kind = Literal["natural", "wrong_key", "true_distractor", "wrong_passage"]
PlantedKind = Literal["wrong_key", "true_distractor", "wrong_passage"]
PLANTED_KINDS: tuple[PlantedKind, ...] = get_args(PlantedKind)
Criterion = Literal["key_exact", "key_exact_lenient", "faithfulness"]
SCORED: tuple[Criterion, ...] = get_args(Criterion)
PEDAGOGICAL = ("distractors_plausible", "difficulty_matches", "self_contained")
Stratum = Literal["high", "all"]
STRATA: tuple[Stratum, ...] = get_args(Stratum)
# The criterion each planted kind breaks; the other criteria do not score it.
_PLANTED_CRITERIA: dict[PlantedKind, frozenset[Criterion]] = {
    "wrong_key": frozenset({"key_exact", "key_exact_lenient"}),
    "true_distractor": frozenset({"key_exact", "key_exact_lenient"}),
    "wrong_passage": frozenset({"faithfulness"}),
}
# Judge cost per call measured by the calibration of 2026-12-04 (default judge, 88 calls).
DEFAULT_CALL_USD = 0.024


class CalibrationItem(BaseModel):
    """A reference item, as is (``natural``) or with a planted defect.

    ``reference`` and ``support`` are the reference labels of the base item; options keep their
    order and text in every planted kind, so the labels still apply to the planted candidate.
    """

    id: str
    base: str
    document_id: str
    split: str
    confidence: str
    kind: Kind
    replay: ReplayItem
    reference: list[str]
    support: str

    def in_stratum(self, stratum: Stratum) -> bool:
        return stratum == "all" or self.confidence == "high"

    def truth(self, criterion: Criterion) -> bool | None:
        """Whether the item has a defect on ``criterion``; ``None`` when it does not score it."""
        if self.kind != "natural" and criterion not in _PLANTED_CRITERIA[self.kind]:
            return None
        key = set(self.replay.candidate.correct_indices)
        if criterion == "faithfulness":
            return self.kind == "wrong_passage" or self.support != "yes"
        for index, label in enumerate(self.reference):
            if index in key:
                if label != "true":
                    return True
            elif criterion == "key_exact":
                if label != "false":  # an undetermined distractor is a defect (strict rule)
                    return True
            elif label == "true":
                # docs/product.md#101-definitions: only a true distractor breaks the key
                return True
        return False


class JudgeOutcome(BaseModel):
    """One judged item; ``criteria`` is ``None`` when the call failed."""

    item: str
    criteria: dict[str, bool] | None
    options: list[str] = []
    error: str | None = None
    latency_s: float | None = None

    def flagged(self, criterion: Criterion, key: Sequence[int]) -> bool | None:
        """Whether the judge failed the item on ``criterion``; ``None`` without a verdict.

        Both readings of the key are computed from the option statuses: ``key_exact`` (strict)
        also fails on any option not judged correct or incorrect.
        """
        if self.criteria is None:
            return None
        if criterion == "faithfulness":
            return not self.criteria["faithfulness"]
        correct = {i for i, status in enumerate(self.options) if status == "correct"}
        if correct != set(key) or "" in self.options:
            return True
        return criterion == "key_exact" and any(
            status != "incorrect" for i, status in enumerate(self.options) if i not in key
        )


class Rates(BaseModel):
    positives: int
    caught: int
    negatives: int
    passed: int
    sensitivity: float | None
    sensitivity_interval: tuple[float, float] | None
    specificity: float | None
    specificity_interval: tuple[float, float] | None


class OptionAgreement(BaseModel):
    """Judge status against the reference label, per option of the natural items."""

    options: int
    percent: float
    kappa: float
    confusion: dict[str, dict[str, int]]  # reference label -> judge status -> count


class CalibrationReport(BaseModel):
    date: str
    dataset: str
    dataset_version: str
    reference: str
    split: str
    reason: str | None  # why the test split was read (required there)
    model: str
    reasoning: str | None
    prompt: str  # "judge.md" or the candidate prompt file
    prompt_version: str
    seed: int
    clean: int
    plant: dict[str, int]
    limit: int | None = None  # only the first items of the seeded order were judged
    budget_usd: float
    spent_usd: float
    stopped_by_budget: bool
    cost_per_call_usd: float | None
    input_tokens_per_call: float | None
    output_tokens_per_call: float | None
    latency_p50_s: float | None
    latency_p95_s: float | None
    items: list[CalibrationItem]
    outcomes: list[JudgeOutcome]


def load_reference(component_dir: Path) -> tuple[list[Item], dict[str, dict[str, object]]]:
    """The reference items and their final labels."""
    items: list[Item] = []
    for name in ITEM_FILES:
        items += items_from_jsonl((component_dir / name).read_text(encoding="utf-8"))
    raw = json.loads((component_dir / LABELS_FILE).read_text(encoding="utf-8"))
    return items, raw["labels"]


def replay_of(item: Item, report: SuiteReport) -> ReplayItem:
    """The candidate behind a reference item, from the run it was drawn from.

    A delivered ``multiple`` question loses the suffix the assembly appended to its stem, as in
    ``evals.replay.extract_replay_items``: a planted ``true_distractor`` turns it into a single.
    ``ValueError`` when the run does not hold the item as recorded.
    """
    document = next((d for d in report.documents if d.id == item.document), None)
    if document is None:
        raise ValueError(f"{item.item}: no document {item.document!r} in the run")
    if item.accepted:
        question = next((q for q in document.questions if q["id"] == item.slot), None)
        if question is None:
            raise ValueError(f"{item.item}: no delivered question {item.slot!r}")
        candidate = question_to_candidate(question)
        if question["type"] == "multiple":
            suffix = MULTIPLE_SUFFIX.get(cast("Literal['fr', 'en']", document.language), "")
            candidate = candidate.model_copy(update={"stem": candidate.stem.removesuffix(suffix)})
        difficulty, question_type = question["difficulty"], question["type"]
    else:
        slot_id, _, attempt = item.slot.partition("#")
        slot = next((s for s in document.slots if s.id == slot_id), None)
        row = (
            next((r for r in slot.history if r.attempt == int(attempt)), None)
            if slot is not None and attempt.isdigit()
            else None
        )
        if slot is None or row is None or row.candidate is None:
            raise ValueError(f"{item.item}: no recorded attempt {item.slot!r}")
        candidate = CandidateQuestion.model_validate(row.candidate)
        difficulty, question_type = slot.difficulty, slot.type
    if candidate.options != item.options or candidate.correct_indices != item.key:
        raise ValueError(f"{item.item}: the run's candidate differs from the reference item")
    return ReplayItem(
        source=item.item,
        document_id=item.document,
        difficulty=difficulty,
        type=question_type,
        candidate=candidate,
        reference_accepted=True,
        reference_codes=[],
    )


def build_pool(
    items: Sequence[Item], labels: Mapping[str, Mapping[str, object]], report: SuiteReport
) -> list[CalibrationItem]:
    """Every labelled reference item as a natural calibration item."""
    pool: list[CalibrationItem] = []
    for item in items:
        label = labels.get(item.item)
        if label is None:
            continue
        pool.append(
            CalibrationItem(
                id=item.item,
                base=item.item,
                document_id=item.document,
                split=item.split,
                confidence=str(label["confidence"]),
                kind="natural",
                replay=replay_of(item, report),
                reference=[str(o) for o in cast("list[object]", label["options"])],
                support=str(label.get("support", "")),
            )
        )
    return pool


def select_items(
    pool: Sequence[CalibrationItem],
    documents: Mapping[str, Document],
    *,
    split: str,
    clean: int,
    plant: Mapping[PlantedKind, int],
    seed: int,
) -> list[CalibrationItem]:
    """The calibration sample of one split, in a seeded random order.

    Every item of the split below high confidence (all its natural defects), ``clean`` sound
    high-confidence items drawn with ``random.Random(f"{seed}:clean")``, and per planted kind
    up to the count asked, planted in the split's sound high-confidence items by
    ``plant_defects`` (same seed). The order is shuffled so a budget stop cuts every group.
    """
    in_split = [c for c in pool if c.split == split and c.kind == "natural"]
    lower = [c for c in in_split if c.confidence != "high"]
    sound = [c for c in in_split if c.confidence == "high" and not c.truth("key_exact")]
    rng = random.Random(f"{seed}:clean")  # noqa: S311 - not crypto
    chosen = rng.sample(sound, min(clean, len(sound)))
    by_id = {c.id: c for c in sound}
    planted: list[CalibrationItem] = []
    for kind, count in plant.items():
        if count <= 0:
            continue
        made = plant_defects(
            [c.replay for c in sound], dict(documents), [kind], per_kind=count, seed=seed
        )
        for replay in made:
            base = by_id[replay.source]
            planted.append(
                base.model_copy(update={"id": f"{base.id}+{kind}", "kind": kind, "replay": replay})
            )
    selected = lower + chosen + planted
    random.Random(f"{seed}:order").shuffle(selected)  # noqa: S311 - not crypto
    return selected


async def judge_items(
    *,
    items: Sequence[CalibrationItem],
    documents: Mapping[str, Document],
    model: StructuredModel,
    embeddings: TrackableEmbeddings,
    tracker: CostTracker,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    prompt: str | None = None,
) -> tuple[list[CalibrationItem], list[JudgeOutcome], bool]:
    """Judge the items under a spend cap; returns the launched items, outcomes and the stop flag.

    Model failures, timeouts and invalid outputs are outcomes without criteria.
    """
    outcomes: dict[int, JudgeOutcome] = {}
    with tracked(tracker):
        tracked_embeddings = cast("Embeddings", embeddings.with_tracker(tracker))
        indexes: dict[str, PassageIndex] = {}
        for document_id in dict.fromkeys(item.document_id for item in items):
            indexes[document_id] = await PassageIndex.build(
                documents[document_id], tracked_embeddings
            )

        async def run_one(position: int) -> None:
            item = items[position]
            document = documents[item.document_id]
            candidate = item.replay.candidate
            started: float | None = None
            try:
                evidence = await gather_evidence(
                    indexes[item.document_id], document, candidate.stem, candidate.options
                )
                started = time.monotonic()
                verdict = await judge_candidate(
                    model,
                    document,
                    candidate,
                    difficulty=item.replay.difficulty,
                    question_type=item.replay.type,
                    evidence=evidence,
                    prompt=prompt,
                    timeout_s=timeout_s,
                    tags=("task:judge", "calibration"),
                )
            except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
                latency = None if started is None else time.monotonic() - started
                outcomes[position] = JudgeOutcome(
                    item=item.id, criteria=None, error=type(exc).__name__, latency_s=latency
                )
                return
            outcomes[position] = JudgeOutcome(
                item=item.id,
                criteria=verdict.criteria,
                options=verdict.options,
                latency_s=time.monotonic() - started,
            )

        stopped = await run_budgeted(
            len(items),
            run_one,
            tracker=tracker,
            budget_usd=budget_usd,
            concurrency=concurrency,
            reserve_in_flight=True,
        )
    launched = sorted(outcomes)
    return [items[i] for i in launched], [outcomes[i] for i in launched], stopped


def rates(
    items: Sequence[CalibrationItem],
    outcomes: Sequence[JudgeOutcome],
    criterion: Criterion,
    stratum: Stratum,
) -> Rates:
    """Sensitivity and specificity of the judge on ``criterion``, with Wilson intervals."""
    positives = caught = negatives = passed = 0
    for item, outcome in zip(items, outcomes, strict=True):
        truth = item.truth(criterion)
        flagged = outcome.flagged(criterion, item.replay.candidate.correct_indices)
        if truth is None or flagged is None or not item.in_stratum(stratum):
            continue
        if truth:
            positives += 1
            caught += flagged
        else:
            negatives += 1
            passed += not flagged
    return Rates(
        positives=positives,
        caught=caught,
        negatives=negatives,
        passed=passed,
        sensitivity=caught / positives if positives else None,
        sensitivity_interval=stats.wilson(caught, positives) if positives else None,
        specificity=passed / negatives if negatives else None,
        specificity_interval=stats.wilson(passed, negatives) if negatives else None,
    )


def detection_by_kind(
    items: Sequence[CalibrationItem], outcomes: Sequence[JudgeOutcome], criterion: Criterion
) -> dict[str, tuple[int, int]]:
    """Per kind, (defects the judge saw, defects it failed on ``criterion``)."""
    counts: dict[str, list[int]] = {}
    for item, outcome in zip(items, outcomes, strict=True):
        flagged = outcome.flagged(criterion, item.replay.candidate.correct_indices)
        if item.truth(criterion) and flagged is not None:
            row = counts.setdefault(item.kind, [0, 0])
            row[0] += 1
            row[1] += flagged
    return {kind: (n, caught) for kind, (n, caught) in counts.items()}


def option_agreement(
    items: Sequence[CalibrationItem], outcomes: Sequence[JudgeOutcome], *, stratum: Stratum = "all"
) -> OptionAgreement:
    """Judge status against the reference label, per option of the natural items."""
    status_of = {"correct": "true", "incorrect": "false", "not_determinable": "undetermined"}
    reference: list[str] = []
    judged: list[str] = []
    confusion: dict[str, Counter[str]] = {}
    for item, outcome in zip(items, outcomes, strict=True):
        if item.kind != "natural" or outcome.criteria is None or not item.in_stratum(stratum):
            continue
        for label, status in zip(item.reference, outcome.options, strict=False):
            if status not in status_of:
                continue
            reference.append(label)
            judged.append(status_of[status])
            confusion.setdefault(label, Counter())[status_of[status]] += 1
    return OptionAgreement(
        options=len(reference),
        percent=stats.percent_agreement(reference, judged) if reference else float("nan"),
        kappa=stats.cohen_kappa(reference, judged) if reference else float("nan"),
        confusion={label: dict(row) for label, row in sorted(confusion.items())},
    )


def pedagogical_rates(
    items: Sequence[CalibrationItem], outcomes: Sequence[JudgeOutcome]
) -> dict[str, tuple[int, int]]:
    """Per criterion without reference, (sound natural items judged, items passed)."""
    judged = [
        outcome
        for item, outcome in zip(items, outcomes, strict=True)
        if item.kind == "natural" and outcome.criteria is not None and not item.truth("key_exact")
    ]
    return {
        criterion: (len(judged), sum(bool(o.criteria and o.criteria[criterion]) for o in judged))
        for criterion in PEDAGOGICAL
    }


def candidate_prompt_version(text: str) -> str:
    """Version of a candidate prompt, computed like ``prompt_version``."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def report_stem(report: CalibrationReport) -> str:
    slug = report.model.replace("/", "-") + (f"@{report.reasoning}" if report.reasoning else "")
    return f"{report.date}_judge-calibration_{report.split}_{slug}_{report.prompt_version}"


def build_report(
    *,
    dataset: str,
    dataset_version: str,
    split: str,
    reason: str | None,
    model: str,
    reasoning: str | None,
    prompt_file: Path | None,
    seed: int,
    clean: int,
    plant: Mapping[PlantedKind, int],
    budget_usd: float,
    tracker: CostTracker,
    limit: int | None = None,
    stopped: bool,
    items: Sequence[CalibrationItem],
    outcomes: Sequence[JudgeOutcome],
    today: date | None = None,
) -> CalibrationReport:
    breakdown = tracker.breakdown()
    usage = breakdown.by_task.get("judge")
    calls = usage.calls if usage else 0
    latencies = [o.latency_s for o in outcomes if o.latency_s is not None]
    if prompt_file is None:
        prompt, version = "judge.md", prompt_version("judge")
    else:
        prompt = prompt_file.as_posix()
        version = candidate_prompt_version(prompt_file.read_text(encoding="utf-8"))
    return CalibrationReport(
        date=(today or date.today()).isoformat(),
        dataset=dataset,
        dataset_version=dataset_version,
        reference=REFERENCE_NAME,
        split=split,
        reason=reason,
        model=model,
        reasoning=reasoning,
        prompt=prompt,
        prompt_version=version,
        seed=seed,
        clean=clean,
        plant=dict(plant),
        limit=limit,
        budget_usd=budget_usd,
        spent_usd=breakdown.total_usd,
        stopped_by_budget=stopped,
        cost_per_call_usd=usage.cost_usd / calls if usage and calls else None,
        input_tokens_per_call=usage.input_tokens / calls if usage and calls else None,
        output_tokens_per_call=usage.output_tokens / calls if usage and calls else None,
        latency_p50_s=percentile(latencies, 50),
        latency_p95_s=percentile(latencies, 95),
        items=list(items),
        outcomes=list(outcomes),
    )


def write_reports(report: CalibrationReport, out_dir: Path) -> Path:
    """Write ``<stem>.json`` and ``<stem>.md``; returns the Markdown path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = report_stem(report)
    (out_dir / f"{stem}.json").write_text(report.model_dump_json(indent=1) + "\n", encoding="utf-8")
    markdown = out_dir / f"{stem}.md"
    markdown.write_text(to_markdown(report), encoding="utf-8")
    return markdown


def read_report(path: Path) -> CalibrationReport:
    return CalibrationReport.model_validate_json(path.read_text(encoding="utf-8"))


_CRITERION_NAMES: dict[Criterion, str] = {
    "key_exact": "Exact key (strict rule, C-26)",
    "key_exact_lenient": "Exact key (docs/product.md#101-definitions definition)",
    "faithfulness": "Citation faithfulness",
}
_KIND_NAMES = {
    "natural": "reference defects",
    "wrong_key": "planted wrong key",
    "true_distractor": "planted true distractor",
    "wrong_passage": "planted shifted citation",
}
_STRATUM_NAMES = {"high": "high confidence", "all": "all items"}


def _rate(value: float | None, interval: tuple[float, float] | None, part: int, whole: int) -> str:
    if value is None or interval is None:
        return "n/a (0)"
    return f"{value:.0%} [{interval[0]:.0%}; {interval[1]:.0%}] ({part}/{whole})"


def to_markdown(report: CalibrationReport) -> str:
    items, outcomes = report.items, report.outcomes
    errors = Counter(o.error for o in outcomes if o.criteria is None)
    kinds = Counter(i.kind for i in items)
    planted = ", ".join(f"{_KIND_NAMES[k]} {n}" for k, n in sorted(kinds.items()) if k != "natural")
    cost = report.cost_per_call_usd
    lines = [
        f"# Judge calibration: {report.dataset} {report.dataset_version}, split `{report.split}`",
        "",
        f"- Date: {report.date}; judge: `{report.model}`"
        f"{f' (effort `{report.reasoning}`)' if report.reasoning else ''}; prompt "
        f"`{report.prompt}` (`{report.prompt_version}`)",
        f"- Reference: {report.reference}, `components/{COMPONENT}/{LABELS_FILE}`",
        *([f"- Read of the `test` split: {report.reason}"] if report.reason else []),
        f"- Items judged: {len(items)} ({kinds['natural']} from the reference, "
        f"{planted or 'none planted'}); seed {report.seed}, {report.clean} sound "
        "high-confidence items requested"
        + (f", first {report.limit} items of the drawn order" if report.limit else ""),
        f"- Calls without a verdict: {sum(errors.values())}"
        + (f" ({', '.join(f'{e} {n}' for e, n in sorted(errors.items()))})" if errors else ""),
        f"- Spend: {report.spent_usd:.4f} $ (budget {report.budget_usd:.2f} $"
        f"{', stopped on budget' if report.stopped_by_budget else ''}); "
        f"{'n/a' if cost is None else f'{cost:.4f} $'} per call, "
        f"{report.input_tokens_per_call or 0:.0f} input tokens and "
        f"{report.output_tokens_per_call or 0:.0f} output tokens per call",
        "",
        "## Sensitivity and specificity (95% Wilson intervals)",
        "",
        "Sensitivity: share of the defects the judge flags. Specificity: share of the sound items "
        "it lets through. N-3: at least 0.80 and 0.90.",
        "",
    ]
    rows: list[list[str]] = []
    for criterion in SCORED:
        for stratum in STRATA:
            r = rates(items, outcomes, criterion, stratum)
            rows.append(
                [
                    _CRITERION_NAMES[criterion],
                    _STRATUM_NAMES[stratum],
                    _rate(r.sensitivity, r.sensitivity_interval, r.caught, r.positives),
                    _rate(r.specificity, r.specificity_interval, r.passed, r.negatives),
                ]
            )
    lines += md_table(["Criterion", "Items", "Sensitivity", "Specificity"], rows)
    lines += ["", "## Flagged defects, by origin", ""]
    rows = []
    for criterion in SCORED:
        for kind, (n, caught) in sorted(detection_by_kind(items, outcomes, criterion).items()):
            rows.append([_CRITERION_NAMES[criterion], _KIND_NAMES[kind], f"{caught}/{n}"])
    lines += md_table(["Criterion", "Origin", "Flagged"], rows)
    lines += ["", "## Options: judge status against the reference label", ""]
    for stratum in STRATA:
        agreement = option_agreement(items, outcomes, stratum=stratum)
        lines.append(
            f"- {_STRATUM_NAMES[stratum]}: {agreement.options} options, agreement "
            f"{agreement.percent:.0%}, kappa {agreement.kappa:.2f}"
        )
    agreement = option_agreement(items, outcomes)
    labels = ("true", "false", "undetermined")
    confusion = [
        [label, *(str(agreement.confusion.get(label, {}).get(s, 0)) for s in labels)]
        for label in labels
    ]
    lines += ["", *md_table(["Reference \\ judge", *labels], confusion)]
    lines += [
        "",
        "## Pedagogical criteria (no reference)",
        "",
        "Share of the reference's sound items the judge passes: no sensitivity or "
        "specificity is possible without labels.",
        "",
    ]
    lines += md_table(
        ["Criterion", "Passed"],
        [[c, f"{p}/{n}"] for c, (n, p) in pedagogical_rates(items, outcomes).items()],
    )
    disputed = [
        [item.id, item.confidence, ", ".join(outcome.options), ", ".join(item.reference)]
        for item, outcome in zip(items, outcomes, strict=True)
        if item.kind == "natural"
        and outcome.criteria is not None
        and not item.truth("key_exact")
        and outcome.flagged("key_exact", item.replay.candidate.correct_indices)
    ]
    if disputed:
        lines += ["", "## Sound items whose key the judge disputes (strict rule)", ""]
        lines += md_table(["Item", "Confidence", "Judge statuses", "Reference"], disputed)
    return "\n".join(lines) + "\n"
