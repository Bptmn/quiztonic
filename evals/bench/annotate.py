"""Human labels for the verifier: pick candidate questions, label them blind, score agreement.

The annotated set is a permanent part of the benchmark (``components/verifier/``, added in a
MINOR version): the reference against which the verifier and the judge are measured (PRD N-2,
N-3). Steps:

1. ``select_items`` draws candidates from recorded runs: delivered questions and candidates the
   LLM verifier rejected, stratified so both verdicts, both question types and both splits are
   present, with the rejections on the key (where the undetermined-option rule lives) favoured.
   ``components/verifier/selection.yaml`` fixes, before the reference run, which documents
   each subset draws from: the human annotator labels readable documents in domains he knows,
   Claude labels every subset (``load_selection``). A subset may give one annotator a
   ``focus``: a smaller set of its items, mostly the candidates the verifier rejected only
   because an option stayed undetermined (``focus_items``), with the same item ids.
2. ``build_page`` writes one local HTML page: the question, its options to label true, false
   or undetermined from the document, then whether the cited passages support the options
   marked true. The page never shows the verifier verdict, the generator's key or the judge
   (annotation is blind, docs/research/BENCHMARK_STRATEGY.md §6). Labels stay in the browser
   and are exported as JSON.
3. ``agreement`` compares two annotators; ``verifier_scores`` compares the labels with the
   verifier's verdicts (TPR and TNR on defects, with Wilson intervals), under the strict rule
   recorded in the run or under rule (b) (``rule_b_flags``, from recorded blind verdicts).
4. ``corrected_labels`` lays a person's spot-check labels over the model reference, in memory:
   the reference file is never rewritten, and ``changed_verdicts`` names the contested items.
"""

import json
import random
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any, Literal, get_args

import yaml

from evals.bench import stats
from evals.bench.run import BenchRun
from evals.key_rules import MissingBlindVerdict, candidate_key, verdict_from_detail
from quiztonic.generation.schemas import CandidateQuestion

OptionLabel = Literal["true", "false", "undetermined"]
# Rejections by the LLM verifier; deterministic prechecks (citations, duplicates) are left out.
VERIFIER_CODES = frozenset({"key_exact", "answer_unsupported", "distractors_plausible"})


@dataclass(frozen=True)
class Item:
    item: str
    document: str
    split: str
    language: str
    run: str
    slot: str
    type: str
    stem: str
    options: list[str]
    key: list[int]
    citations: list[dict[str, Any]]
    accepted: bool
    codes: list[str]
    # Options the verifier left undetermined, and options where its "correct" verdicts differ
    # from the key (an undetermined key option counts there too), from the ``key_exact`` failure
    # detail; both empty for a delivered question.
    undetermined: list[int] = field(default_factory=list)
    disputed: list[int] = field(default_factory=list)

    def rule_b_case(self) -> bool:
        """Rejected only because an option stayed undetermined: the key itself was confirmed."""
        return (
            not self.accepted
            and self.codes == ["key_exact"]
            and bool(self.undetermined)
            and not self.disputed
        )

    def blind(self) -> dict[str, Any]:
        """What the annotator sees: no key, no verdict, no rejection code."""
        return {
            "item": self.item,
            "document": self.document,
            "type": self.type,
            "stem": self.stem,
            "options": self.options,
            "citations": [{"quote": c.get("quote", "")} for c in self.citations],
        }


def _candidates(run: BenchRun, run_name: str, splits: dict[str, str]) -> Iterable[Item]:
    for doc in run.report.documents:
        for question in doc.questions:
            yield Item(
                item="", document=doc.id, split=splits.get(doc.id, "?"), language=doc.language,
                run=run_name, slot=question["id"], type=question["type"], stem=question["stem"],
                options=question["options"], key=question["correct_indices"],
                citations=question["citations"], accepted=True, codes=[],
            )  # fmt: skip
        for slot in doc.slots:
            for row in slot.history:
                codes = sorted({f["code"] for f in row.failures})
                if row.candidate is None or not VERIFIER_CODES & set(codes):
                    continue
                c = row.candidate
                undetermined: set[int] = set()
                disputed: set[int] = set()
                for failure in row.failures:
                    if failure["code"] == "key_exact":
                        verdict = verdict_from_detail(c["correct_indices"], failure.get("detail"))
                        undetermined |= verdict.undetermined
                        disputed |= verdict.judged_correct ^ verdict.expected
                yield Item(
                    item="", document=doc.id, split=splits.get(doc.id, "?"), language=doc.language,
                    run=run_name, slot=f"{slot.id}#{row.attempt}", type=slot.type, stem=c["stem"],
                    options=c["options"], key=c["correct_indices"],
                    citations=c.get("citations", []), accepted=False, codes=codes,
                    undetermined=sorted(undetermined), disputed=sorted(disputed),
                )  # fmt: skip


SELECTION_FILE = "selection.yaml"


@dataclass(frozen=True)
class Focus:
    """The share of a subset's items one annotator labels (``focus_items``)."""

    annotator: str
    count: int
    delivered: int  # delivered questions kept for the base rates


@dataclass(frozen=True)
class Subset:
    """Items one group of annotators labels: drawn from ``documents`` only."""

    name: str
    prefix: str
    count: int
    annotators: list[str]
    documents: list[str]
    focus: Focus | None = None


def load_selection(path: Path, document_ids: Collection[str]) -> tuple[int, dict[str, Subset]]:
    """The seed and the subsets of ``selection.yaml``; ``documents: rest`` takes the others."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    known = set(document_ids)
    listed: dict[str, list[str]] = {}
    rest: str | None = None
    for name, spec in raw["subsets"].items():
        if spec["documents"] == "rest":
            if rest is not None:
                raise ValueError("only one subset can take the remaining documents")
            rest = name
            continue
        unknown = set(spec["documents"]) - known
        if unknown:
            raise ValueError(f"{name}: unknown documents {sorted(unknown)}")
        listed[name] = list(spec["documents"])
    taken = [d for docs in listed.values() for d in docs]
    if len(taken) != len(set(taken)):
        raise ValueError("a document belongs to two subsets")
    if rest is not None:
        listed[rest] = sorted(known - set(taken))
    subsets = {
        name: Subset(
            name=name,
            prefix=spec["prefix"],
            count=int(spec["count"]),
            annotators=list(spec["annotators"]),
            documents=listed[name],
            focus=_focus(name, spec),
        )
        for name, spec in raw["subsets"].items()
    }
    prefixes = [s.prefix for s in subsets.values()]
    if len(prefixes) != len(set(prefixes)):
        raise ValueError("two subsets share an item prefix")
    return int(raw["seed"]), subsets


def _focus(name: str, spec: dict[str, Any]) -> Focus | None:
    raw = spec.get("focus")
    if raw is None:
        return None
    focus = Focus(
        annotator=str(raw["annotator"]), count=int(raw["count"]), delivered=int(raw["delivered"])
    )
    if focus.annotator not in spec["annotators"]:
        raise ValueError(f"{name}: the focus annotator {focus.annotator!r} is not an annotator")
    if not 0 <= focus.delivered <= focus.count <= int(spec["count"]):
        raise ValueError(f"{name}: the focus needs 0 <= delivered <= count <= the subset count")
    return focus


def focus_items(items: list[Item], focus: Focus, *, seed: int = 0) -> list[Item]:
    """The items of ``focus.annotator``, a subset of ``items`` with the same ids.

    Rejected candidates first, up to ``count - delivered``: those rejected only because an option
    stayed undetermined (the cases the undetermined-option rule decides), then the other
    rejections without an undetermined option, then those with one and another failure. Then
    delivered questions, one document after another, up to ``count``. Each group is shuffled with
    ``random.Random(f"{seed}:focus")`` first; the result keeps the order of the item ids.
    """
    rng = random.Random(f"{seed}:focus")  # noqa: S311 - reproducible draw, not security
    pool = sorted(items, key=lambda i: i.item)
    rng.shuffle(pool)
    rejected = (
        [i for i in pool if i.rule_b_case()]
        + [i for i in pool if not i.accepted and not i.undetermined]
        + [i for i in pool if not i.accepted and i.undetermined and not i.rule_b_case()]
    )
    chosen = rejected[: focus.count - focus.delivered]
    by_doc: dict[str, list[Item]] = {}
    for item in pool:
        if item.accepted:
            by_doc.setdefault(item.document, []).append(item)
    while len(chosen) < focus.count and any(by_doc.values()):
        for queue in by_doc.values():
            if queue and len(chosen) < focus.count:
                chosen.append(queue.pop(0))
    return sorted(chosen, key=lambda i: i.item)


def select_items(
    runs: dict[str, BenchRun],
    splits: dict[str, str],
    *,
    count: int,
    seed: int = 0,
    documents: Collection[str] | None = None,
    prefix: str = "v1",
) -> list[Item]:
    """About half delivered, half rejected (key rejections first), spread over documents.

    ``documents`` restricts the draw to a subset; item ids are ``<prefix>-0001`` onwards.
    """
    rng = random.Random(seed)  # noqa: S311 - reproducible draw, not security
    pool = [
        item
        for name, run in runs.items()
        for item in _candidates(run, name, splits)
        if documents is None or item.document in documents
    ]
    rng.shuffle(pool)
    accepted = [i for i in pool if i.accepted]
    rejected = sorted((i for i in pool if not i.accepted), key=lambda i: "key_exact" not in i.codes)

    def spread(items: list[Item], quota: int) -> list[Item]:
        by_doc: dict[str, list[Item]] = {}
        for item in items:
            by_doc.setdefault(item.document, []).append(item)
        chosen: list[Item] = []
        while len(chosen) < quota and any(by_doc.values()):
            for queue in by_doc.values():
                if queue and len(chosen) < quota:
                    chosen.append(queue.pop(0))
        return chosen

    half = count // 2
    picked = spread(rejected, half)
    picked += spread(accepted, count - len(picked))
    rng.shuffle(picked)
    return [
        Item(**{**item.__dict__, "item": f"{prefix}-{n:04d}"})
        for n, item in enumerate(picked, start=1)
    ]


def items_to_jsonl(items: list[Item]) -> str:
    return "".join(json.dumps(item.__dict__, ensure_ascii=False) + "\n" for item in items)


def items_from_jsonl(text: str) -> list[Item]:
    return [Item(**json.loads(line)) for line in text.splitlines() if line.strip()]


_PAGE_TEMPLATE = Path(__file__).with_name("annotate_page.html")


def build_page(name: str, items: list[Item], documents: dict[str, str]) -> str:
    """One self-contained page; ``documents`` maps a document id to its ingested text."""
    data = {
        "name": name,
        "items": [item.blind() for item in items],
        "documents": {doc: documents[doc] for doc in sorted({i.document for i in items})},
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = _PAGE_TEMPLATE.read_text(encoding="utf-8")
    return page.replace("__TITLE__", escape(name)).replace("__DATA__", payload)


def human_defect(item: Item, label: dict[str, Any]) -> bool | None:
    """A defect by the human labels: a key option not true, or another option true or
    undetermined. ``None`` while the item is not fully labelled."""
    options: list[str | None] = label.get("options", [])
    if len(options) != len(item.options) or any(o is None for o in options):
        return None
    for index, value in enumerate(options):
        if index in item.key and value != "true":
            return True
        if index not in item.key and value != "false":
            return True
    return False


@dataclass(frozen=True)
class Agreement:
    options: int
    percent: float
    kappa: float
    ac1: float
    items: int
    defect_percent: float
    defect_kappa: float
    option_matches: int
    defect_matches: int


def agreement(items: list[Item], first: dict[str, Any], second: dict[str, Any]) -> Agreement:
    """Agreement of two label files on option labels and on the derived defect verdict."""
    a_opts: list[str] = []
    b_opts: list[str] = []
    a_def: list[bool] = []
    b_def: list[bool] = []
    for item in items:
        la, lb = first["labels"].get(item.item), second["labels"].get(item.item)
        if not la or not lb:
            continue
        for x, y in zip(la["options"], lb["options"], strict=False):
            if x and y:
                a_opts.append(x)
                b_opts.append(y)
        da, db = human_defect(item, la), human_defect(item, lb)
        if da is not None and db is not None:
            a_def.append(da)
            b_def.append(db)
    return Agreement(
        options=len(a_opts),
        percent=stats.percent_agreement(a_opts, b_opts),
        kappa=stats.cohen_kappa(a_opts, b_opts),
        ac1=stats.gwet_ac1(a_opts, b_opts),
        items=len(a_def),
        defect_percent=stats.percent_agreement(a_def, b_def),
        defect_kappa=stats.cohen_kappa(a_def, b_def),
        option_matches=sum(x == y for x, y in zip(a_opts, b_opts, strict=True)),
        defect_matches=sum(x == y for x, y in zip(a_def, b_def, strict=True)),
    )


Confidence = Literal["high", "medium", "low"]


def _usable(item: Item, label: dict[str, Any] | None) -> bool:
    return label is not None and human_defect(item, label) is not None


def disputed_items(items: list[Item], primary: dict[str, Any], second: dict[str, Any]) -> list[str]:
    """Items both annotators labelled whose defect verdicts differ: they go to arbitration."""
    disputed = []
    for item in items:
        a, b = primary["labels"].get(item.item), second["labels"].get(item.item)
        if _usable(item, a) and _usable(item, b) and human_defect(item, a) != human_defect(item, b):
            disputed.append(item.item)
    return disputed


def reference_labels(
    items: list[Item],
    primary: dict[str, Any],
    second: dict[str, Any],
    arbitrated: dict[str, Any],
) -> dict[str, Any]:
    """The verifier reference from two model annotators and an arbitration, per item.

    The rule is fixed before any label is read:

    * same label on every option: the primary labels, confidence ``high``;
    * same defect verdict, some option label differs: the primary labels, ``medium``;
    * defect verdicts differ: the arbitration's labels, ``low`` (left out until arbitrated);
    * no usable second label: the primary labels, ``medium``.

    Each label keeps ``options``, ``support``, ``comment`` and ``rationale``, plus ``confidence``
    and ``source`` (``agreement``, ``primary``, ``arbitration`` or ``primary_only``).
    """
    result: dict[str, Any] = {}
    for item in items:
        a, b = primary["labels"].get(item.item), second["labels"].get(item.item)
        if a is None or not _usable(item, a):
            continue
        confidence: Confidence
        if not _usable(item, b):
            chosen, confidence, source = a, "medium", "primary_only"
        elif list(a["options"]) == list(b["options"]):
            chosen, confidence, source = a, "high", "agreement"
        elif human_defect(item, a) == human_defect(item, b):
            chosen, confidence, source = a, "medium", "primary"
        else:
            arbitration = arbitrated["labels"].get(item.item)
            if not _usable(item, arbitration):
                continue
            chosen, confidence, source = arbitration, "low", "arbitration"
        result[item.item] = {
            "options": list(chosen["options"]),
            "support": chosen.get("support", ""),
            "comment": chosen.get("comment", ""),
            "rationale": chosen.get("rationale", ""),
            "confidence": confidence,
            "source": source,
        }
    return result


VerifierOutcome = Literal["delivered", "rule_b", "key_disputed", "other_criteria"]
VERIFIER_OUTCOMES: tuple[VerifierOutcome, ...] = get_args(VerifierOutcome)


def verifier_outcome(item: Item) -> VerifierOutcome:
    """Delivered; rejected only for an undetermined option (rule b); rejected on the key with a
    disputed option; or rejected on other criteria only."""
    if item.accepted:
        return "delivered"
    if item.rule_b_case():
        return "rule_b"
    return "key_disputed" if "key_exact" in item.codes else "other_criteria"


def defects_by_outcome(items: list[Item], labels: dict[str, Any]) -> dict[str, tuple[int, int]]:
    """Per verifier outcome: (labelled items, defects by the labels)."""
    counts = {outcome: [0, 0] for outcome in VERIFIER_OUTCOMES}
    for item in items:
        label = labels["labels"].get(item.item)
        defect = human_defect(item, label) if label else None
        if defect is None:
            continue
        counts[verifier_outcome(item)][0] += 1
        counts[verifier_outcome(item)][1] += defect
    return {outcome: (n, d) for outcome, (n, d) in counts.items()}


@dataclass(frozen=True)
class VerifierScores:
    items: int
    defects: int
    tpr: float
    tpr_interval: tuple[float, float]
    tnr: float
    tnr_interval: tuple[float, float]
    caught: int  # defects the verifier rejected
    kept: int  # sound items the verifier delivered


def verifier_scores(
    items: list[Item], labels: dict[str, Any], flagged: Mapping[str, bool] | None = None
) -> VerifierScores:
    """How the verifier's verdicts match the defect verdicts of ``labels``.

    ``flagged`` maps an item id to whether the verifier rejects it (``rule_b_flags``); without
    it, the verdict recorded in the run (strict rule) is used.
    """
    truth: list[bool] = []
    rejected: list[bool] = []
    for item in items:
        label = labels["labels"].get(item.item)
        defect = human_defect(item, label) if label else None
        if defect is None:
            continue
        truth.append(defect)
        rejected.append(not item.accepted if flagged is None else flagged[item.item])
    tpr, tnr = stats.detection_rates(truth, rejected)
    positives = sum(truth)
    negatives = len(truth) - positives
    caught = sum(f for t, f in zip(truth, rejected, strict=True) if t)
    kept = sum(not f for t, f in zip(truth, rejected, strict=True) if not t)
    return VerifierScores(
        items=len(truth),
        defects=positives,
        tpr=tpr,
        tpr_interval=stats.wilson(caught, positives),
        tnr=tnr,
        tnr_interval=stats.wilson(kept, negatives),
        caught=caught,
        kept=kept,
    )


def candidate_keys(items: list[Item], runs: Mapping[str, BenchRun]) -> dict[str, str]:
    """Item id -> ``evals.key_rules.candidate_key`` of its recorded candidate, rejected items only.

    ``runs`` maps a run stem (``Item.run``) to the run the item was drawn from; the candidate is
    the attempt ``Item.slot`` names (``<slot id>#<attempt>``). The key is how blind solver
    reports (``evals.blind``) refer to a candidate.
    """
    keys: dict[str, str] = {}
    for item in items:
        if item.accepted:
            continue
        slot_id, _, attempt = item.slot.rpartition("#")
        run = runs.get(item.run)
        if run is None:
            raise KeyError(f"{item.item}: run {item.run!r} not loaded")
        row = next(
            (
                row
                for doc in run.report.documents
                if doc.id == item.document
                for slot in doc.slots
                if slot.id == slot_id
                for row in slot.history
                if row.attempt == int(attempt) and row.candidate is not None
            ),
            None,
        )
        if row is None or row.candidate is None:
            raise KeyError(f"{item.item}: attempt {item.slot} not found in {item.run}")
        candidate = CandidateQuestion.model_validate(row.candidate)
        keys[item.item] = candidate_key(item.document, candidate)
    return keys


def rule_b_flags(
    items: list[Item], keys: Mapping[str, str], blind: Mapping[str, bool | None]
) -> dict[str, bool]:
    """Whether the verifier rejects each item under rule (b) (DESIGN C-26).

    An item rejected only because an option stayed undetermined (``Item.rule_b_case``) takes the
    recorded blind solver decision (``evals.blind.blind_decisions``): rejected unless the solver
    accepted it, so a failed call rejects, as in the product. Every other item keeps the verdict
    recorded in its run. Raises ``MissingBlindVerdict`` when no call was recorded for a case.
    """
    flags: dict[str, bool] = {}
    for item in items:
        if not item.rule_b_case():
            flags[item.item] = not item.accepted
            continue
        key = keys.get(item.item)
        if key is None or key not in blind:
            raise MissingBlindVerdict(f"{item.item}: no blind solver verdict recorded")
        flags[item.item] = blind[key] is not True
    return flags


def corrected_labels(
    items: list[Item], base: dict[str, Any], correction: dict[str, Any]
) -> dict[str, Any]:
    """``base`` with each item ``correction`` labels completely in its place, in memory.

    The labelling where a person's spot check wins over the model reference (bench-v1 1.3.0,
    GUIDE §11); incomplete labels of ``correction`` are ignored and no file is rewritten.
    """
    labels = dict(base["labels"])
    for item in items:
        label = correction["labels"].get(item.item)
        if _usable(item, label):
            labels[item.item] = label
    names = f"{base.get('annotator', '?')} + {correction.get('annotator', '?')}"
    return {**base, "annotator": names, "labels": labels}


@dataclass(frozen=True)
class ChangedVerdict:
    item: str
    before: bool  # defect by the first labels
    after: bool  # defect by the second labels


def changed_verdicts(
    items: list[Item], before: dict[str, Any], after: dict[str, Any]
) -> list[ChangedVerdict]:
    """Items both label files label completely whose defect verdicts differ."""
    changed = []
    for item in items:
        a, b = before["labels"].get(item.item), after["labels"].get(item.item)
        if _usable(item, a) and _usable(item, b):
            da, db = human_defect(item, a), human_defect(item, b)
            if da != db:
                changed.append(ChangedVerdict(item=item.item, before=bool(da), after=bool(db)))
    return changed
