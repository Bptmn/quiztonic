"""Optional LangSmith experiment: the same per-document evaluation, run through ``aevaluate``."""

import hashlib
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, Protocol

from langsmith import Client, aevaluate

from evals.report import DocumentReport


class _HasId(Protocol):
    @property
    def id(self) -> str: ...


def _scores(results: dict[str, float]) -> dict[str, Any]:
    return {"results": [{"key": key, "score": value} for key, value in results.items()]}


def _deterministic_evaluator(outputs: dict[str, Any]) -> dict[str, Any]:
    return _scores(outputs["document"]["metrics"])


def _judge_evaluator(outputs: dict[str, Any]) -> dict[str, Any]:
    return _scores({f"judge_{key}": v for key, v in outputs["document"]["judge"].items()})


async def run_experiment[E: _HasId](
    *,
    name: str,
    suite: str,
    manifest_bytes: bytes,
    entries: Sequence[E],
    evaluate: Callable[[E], Awaitable[DocumentReport]],
    client: Client,
) -> dict[str, DocumentReport]:
    """Run ``evaluate`` for every manifest entry under a LangSmith experiment.

    The target generates and judges one document (traced as usual); the evaluators publish the
    deterministic metrics and the judge rates as feedback. Documents run one at a time. The
    dataset only holds document ids (never document text) and is keyed on the manifest content.
    """
    dataset_name = f"quiztonic-{suite}-{hashlib.sha256(manifest_bytes).hexdigest()[:8]}"
    if not client.has_dataset(dataset_name=dataset_name):
        dataset = client.create_dataset(dataset_name=dataset_name)
        client.create_examples(
            dataset_id=dataset.id, inputs=[{"document_id": entry.id} for entry in entries]
        )
    by_id = {entry.id: entry for entry in entries}
    done: dict[str, DocumentReport] = {}

    async def target(inputs: dict[str, Any]) -> dict[str, Any]:
        document_id = inputs["document_id"]
        report = await evaluate(by_id[document_id])
        done[document_id] = report
        return {"document": report.model_dump(mode="json")}

    await aevaluate(
        target,
        data=dataset_name,
        evaluators=[_deterministic_evaluator, _judge_evaluator],
        experiment_prefix=name,
        max_concurrency=0,
        client=client,
    )
    return done
