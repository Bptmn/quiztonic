"""A model of another family labels the verifier items like a person would (bench-v1 1.1.0).

Each document is sent once, whole, with all its blind items (``Item.blind``: no key, no verdict),
under the rules of the annotation guide (prompt ``annotation``). The result is a label file in
the format the annotation page exports, so ``quality agreement`` compares it with any other
annotator. A document whose answer is missing an item, or has the wrong number of option labels,
is left unlabelled and listed in ``failed``. A provider that is busy (``UpstreamUnavailable``,
such as a 429 from a shared pool) is retried after a growing wait; such a refusal costs nothing.
"""

import asyncio
import json
from collections.abc import Mapping, Sequence
from typing import Any, Literal

from pydantic import BaseModel

from evals.bench.annotate import Item
from evals.replay import run_budgeted
from evals.runner import tracked
from quiztonic.domain.errors import QuizTonicError, UpstreamUnavailable
from quiztonic.llm.costs import CostTracker
from quiztonic.llm.port import ModelOutputError, StructuredModel
from quiztonic.llm.prompts import prompt_version, render

OptionLabel = Literal["true", "false", "undetermined"]
Support = Literal["yes", "partial", "no"]


class ItemAnnotation(BaseModel):
    item: str
    rationale: str  # written before the labels, kept for the arbitration of disagreements
    options: list[OptionLabel]
    support: Support
    comment: str


class DocumentAnnotation(BaseModel):
    items: list[ItemAnnotation]


def format_items(items: Sequence[Item]) -> str:
    blocks = []
    for item in items:
        blind = item.blind()
        lines = [f"Item: {blind['item']}", f"Type: {blind['type']}", f"Stem: {blind['stem']}"]
        lines += [f"{index}) {option}" for index, option in enumerate(blind["options"])]
        lines += [f'Cited quote: "{c["quote"]}"' for c in blind["citations"]]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def annotation_messages(text: str, items: Sequence[Item]) -> list[Any]:
    return render("annotation", items=format_items(items), document=text)


def check_annotation(items: Sequence[Item], answer: DocumentAnnotation) -> dict[str, Any] | None:
    """Page-format labels of the document, or ``None`` when the answer does not fit its items."""
    by_id = {a.item: a for a in answer.items}
    labels: dict[str, Any] = {}
    for item in items:
        found = by_id.get(item.item)
        if found is None or len(found.options) != len(item.options):
            return None
        labels[item.item] = {
            "options": list(found.options),
            "support": found.support,
            "comment": found.comment,
            "rationale": found.rationale,
        }
    return labels


class AnnotationRun(BaseModel):
    """A label file (``benchmark``, ``annotator``, ``labels``) plus how it was made."""

    benchmark: str
    annotator: str
    labels: dict[str, Any]
    model: str
    reasoning: str | None
    prompt_version: str
    documents: int
    failed: dict[str, str]  # document id -> error
    spent_usd: float
    stopped_by_budget: bool

    def to_json(self) -> str:
        return json.dumps(self.model_dump(mode="json"), ensure_ascii=False, indent=1) + "\n"


async def run_annotation(
    *,
    benchmark: str,
    items: Sequence[Item],
    texts: Mapping[str, str],
    model: StructuredModel,
    reasoning: str | None,
    budget_usd: float,
    concurrency: int,
    timeout_s: float,
    retries: int = 0,
    retry_wait_s: float = 30.0,
) -> AnnotationRun:
    """One call per document under a spend cap (``run_budgeted``); failed documents are listed.

    A busy provider is retried ``retries`` times, waiting ``retry_wait_s`` times the attempt number.
    """
    documents = sorted({item.document for item in items})
    by_document = {doc: [i for i in items if i.document == doc] for doc in documents}
    labels: dict[str, Any] = {}
    failed: dict[str, str] = {}
    tracker = CostTracker()

    async def run_one(index: int) -> None:
        document = documents[index]
        chosen = by_document[document]
        for attempt in range(retries + 1):
            try:
                answer = await model.ainvoke(
                    annotation_messages(texts[document], chosen),
                    DocumentAnnotation,
                    timeout_s=timeout_s,
                    tags=["task:annotation", "annotation"],
                )
                break
            except UpstreamUnavailable as exc:
                if attempt == retries:
                    failed[document] = type(exc).__name__
                    return
                await asyncio.sleep(retry_wait_s * (attempt + 1))
            except (ModelOutputError, TimeoutError, QuizTonicError) as exc:
                failed[document] = type(exc).__name__
                return
        else:  # every attempt ends in break or return; this keeps `answer` defined for mypy
            return
        found = check_annotation(chosen, answer)
        if found is None:
            failed[document] = "items_mismatch"
            return
        labels.update(found)

    with tracked(tracker):
        stopped = await run_budgeted(
            len(documents), run_one, tracker=tracker, budget_usd=budget_usd, concurrency=concurrency
        )
    return AnnotationRun(
        benchmark=benchmark,
        annotator=model.model_id,
        labels={key: labels[key] for key in sorted(labels)},
        model=model.model_id,
        reasoning=reasoning,
        prompt_version=prompt_version("annotation"),
        documents=len(documents),
        failed=dict(sorted(failed.items())),
        spent_usd=tracker.breakdown().total_usd,
        stopped_by_budget=stopped,
    )
