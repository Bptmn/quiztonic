"""Human labels for the verifier: pick candidate questions, label them blind, score agreement.

The annotated set is a permanent part of the benchmark (``components/verifier/``, added in a
MINOR version): the reference against which the verifier and the judge are measured (PRD N-2,
N-3). Steps:

1. ``select_items`` draws candidates from recorded runs: delivered questions and candidates the
   LLM verifier rejected, stratified so both verdicts, both question types and both splits are
   present, with the rejections on the key (where the undetermined-option rule lives) favoured.
   ``components/verifier/selection.yaml`` fixes, before the reference run, which documents
   each subset draws from: the human annotator labels readable documents in domains he knows,
   Claude labels every subset (``load_selection``).
2. ``build_page`` writes one local HTML page: the question, its options to label true, false
   or undetermined from the document, then whether the cited passages support the options
   marked true. The page never shows the verifier verdict, the generator's key or the judge
   (annotation is blind, docs/research/BENCHMARK_STRATEGY.md §6). Labels stay in the browser
   and are exported as JSON.
3. ``agreement`` compares two annotators; ``verifier_scores`` compares the labels with the
   verifier's verdicts (TPR and TNR on defects, with Wilson intervals).
"""

import json
import random
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any, Literal

import yaml

from evals.bench import stats
from evals.bench.run import BenchRun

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
                yield Item(
                    item="", document=doc.id, split=splits.get(doc.id, "?"), language=doc.language,
                    run=run_name, slot=f"{slot.id}#{row.attempt}", type=slot.type, stem=c["stem"],
                    options=c["options"], key=c["correct_indices"],
                    citations=c.get("citations", []), accepted=False, codes=codes,
                )  # fmt: skip


SELECTION_FILE = "selection.yaml"


@dataclass(frozen=True)
class Subset:
    """Items one group of annotators labels: drawn from ``documents`` only."""

    name: str
    prefix: str
    count: int
    annotators: list[str]
    documents: list[str]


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
        )
        for name, spec in raw["subsets"].items()
    }
    prefixes = [s.prefix for s in subsets.values()]
    if len(prefixes) != len(set(prefixes)):
        raise ValueError("two subsets share an item prefix")
    return int(raw["seed"]), subsets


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
    )


@dataclass(frozen=True)
class VerifierScores:
    items: int
    defects: int
    tpr: float
    tpr_interval: tuple[float, float]
    tnr: float
    tnr_interval: tuple[float, float]


def verifier_scores(items: list[Item], labels: dict[str, Any]) -> VerifierScores:
    """How the verifier's verdicts match the human defect labels."""
    truth: list[bool] = []
    flagged: list[bool] = []
    for item in items:
        label = labels["labels"].get(item.item)
        defect = human_defect(item, label) if label else None
        if defect is None:
            continue
        truth.append(defect)
        flagged.append(not item.accepted)
    tpr, tnr = stats.detection_rates(truth, flagged)
    positives = sum(truth)
    negatives = len(truth) - positives
    caught = sum(f for t, f in zip(truth, flagged, strict=True) if t)
    passed = sum(not f for t, f in zip(truth, flagged, strict=True) if not t)
    return VerifierScores(
        items=len(truth),
        defects=positives,
        tpr=tpr,
        tpr_interval=stats.wilson(caught, positives),
        tnr=tnr,
        tnr_interval=stats.wilson(passed, negatives),
    )
