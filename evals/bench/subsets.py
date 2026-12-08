"""Document subsets of a tier: cheap stage-1 screening runs (C-60).

A model or prompt swap costs 2 to 5 $ on the whole ``dev`` split. A subset runs a fixed,
stratified share of a tier's documents instead, to see whether a large effect shows before
paying for the full split. Stage 2 then runs the full tier with the same configuration: the
response cache (C-30) replays the subset's calls, so it pays mostly for the other documents.

A subset is defined here, outside the frozen folder, like the request profiles
(``evals.bench.profiles``). A run records it (``Pins.subset``, the stem, the report header, the
history); ``quality compare`` refuses to mix a subset run with a full run unless told to
restrict every run to the subset's documents (``--subset``), which is how a stored full ``dev``
run serves as a free baseline for a screening run. The replays refuse to read a subset run with
a full run.

A subset's definition never changes once a run used it (``tests/unit/test_bench_subsets.py``
pins it): another list is another name. Adding one is one entry in ``SUBSETS`` and one in the
CLI's ``SubsetName``.
"""

import json
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

from evals.bench.ingestion import IngestionPin, texts_digest
from evals.report import build_report

if TYPE_CHECKING:
    from evals.bench.manifest import BenchDocument, Benchmark
    from evals.bench.run import BenchRun

SCREEN = "screen"
# What a run without a subset reads: every document of its tier.
FULL = "full tier"


class DocumentSubset(BaseModel):
    """A fixed list of documents of one tier of one benchmark."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    bench: str
    tier: str
    documents: tuple[str, ...]
    # For the run report and HISTORY.md.
    label: str

    def select(self, bench: Benchmark, tier: str) -> list[BenchDocument]:
        """The subset's documents in the tier's order; ``ValueError`` when it does not fit."""
        if bench.name != self.bench or tier != self.tier:
            raise ValueError(
                f"subset {self.name!r} is a part of {self.bench}'s {self.tier!r} tier, "
                f"not of {bench.name}'s {tier!r}: run it with --tier {self.tier}"
            )
        documents = bench.manifest.documents_for(tier)
        missing = sorted(set(self.documents) - {d.id for d in documents})
        if missing:
            raise ValueError(f"subset {self.name!r} names documents outside {tier}: {missing}")
        return [d for d in documents if d.id in self.documents]


SUBSETS: dict[str, DocumentSubset] = {
    SCREEN: DocumentSubset(
        name=SCREEN,
        bench="bench-v1",
        tier="dev",
        # Stratified on length, language, genre and format: two short courses (FR, EN), one
        # invented-fact fiction (the only guessability test immune to world knowledge), a
        # 20-question history book, lecture notes, a long guide. 68 questions of dev's 182.
        documents=(
            "mini-fr-photosynthese",
            "mini-en-vaccines",
            "fiction-en-halvren-tide-clock",
            "long-fr-thiers-revolution",
            "hal-fr-magnetostatique",
            "anssi-fr-cybersecurite-startups",
        ),
        label="6 stratified dev documents, 68 questions: stage-1 screening only",
    ),
}


def get_subset(name: str) -> DocumentSubset:
    """The subset ``name``; ``ValueError`` naming the known ones otherwise."""
    try:
        return SUBSETS[name]
    except KeyError:
        known = ", ".join(SUBSETS)
        raise ValueError(f"unknown document subset {name!r} (known: {known})") from None


def subset_of(raw: object) -> str | None:
    """Subset of a stored run JSON (parsed): ``pins.subset``, ``None`` for a full-tier run."""
    if isinstance(raw, dict):
        pins = raw.get("pins")
        if isinstance(pins, dict):
            value = pins.get("subset")
            if isinstance(value, str):
                return value
    return None


def describe(name: str | None) -> str:
    """One line for a report header."""
    if name is None:
        return "none (every document of the tier)"
    subset = SUBSETS.get(name)
    label = subset.label if subset is not None else "subset unknown to this code"
    return f"`{name}` ({label})"


def run_subsets(sources: Sequence[Path]) -> list[tuple[str, str | None]]:
    """``(stem, subset)`` of each run file (``None`` for a full-tier run)."""
    return [
        (path.stem, subset_of(json.loads(path.read_text(encoding="utf-8")))) for path in sources
    ]


def check_one_subset(subsets: Sequence[tuple[str, str | None]]) -> None:
    """Refuse runs of different document sets (``(stem, subset)`` pairs) read together.

    A screening run read a few documents of its tier: averaging it with a full run would mix
    two workloads. ``ValueError`` naming the runs of each set.
    """
    by_subset: dict[str, list[str]] = {}
    for stem, subset in subsets:
        by_subset.setdefault(subset or FULL, []).append(stem)
    if len(by_subset) > 1:
        detail = "; ".join(f"{s}: {', '.join(stems)}" for s, stems in sorted(by_subset.items()))
        raise ValueError(
            f"the runs read different document subsets ({detail}); replay the runs of one "
            "subset at a time"
        )


def restrict(run: BenchRun, subset: DocumentSubset) -> BenchRun:
    """``run`` as if it had read only ``subset``'s documents (for ``compare --subset``).

    The report is rebuilt from the kept documents, the pins list them, and the ingestion pin
    keeps their texts with a new digest, so a full run restricted to the subset compares with a
    run of the subset exactly as two runs of the subset would. ``ValueError`` for a run of
    another tier or another subset.
    """
    pins = run.pins
    if pins.tier != subset.tier:
        raise ValueError(f"subset {subset.name!r} is part of {subset.tier}, not of {pins.tier}")
    if pins.subset not in (None, subset.name):
        raise ValueError(f"the run read subset {pins.subset!r}, not {subset.name!r}")
    keep = set(subset.documents)
    documents = [d for d in run.report.documents if d.id in keep]
    report = run.report
    rebuilt = build_report(
        suite=report.suite,
        day=date.fromisoformat(report.date),
        config_hash=report.config_hash,
        models=report.models,
        prompt_versions=report.prompt_versions,
        documents=documents,
        judge_skipped=report.judge_skipped,
        reasoning=report.reasoning,
    )
    ingestion = pins.ingestion
    if ingestion is not None:
        texts = {doc: value for doc, value in ingestion.texts.items() if doc in keep}
        ingestion = IngestionPin(sha256=texts_digest(texts), texts=texts)
    return run.model_copy(
        update={
            "pins": pins.model_copy(
                update={
                    "documents": [d for d in pins.documents if d in keep],
                    "ingestion": ingestion,
                    "subset": subset.name,
                }
            ),
            "report": rebuilt,
        }
    )
