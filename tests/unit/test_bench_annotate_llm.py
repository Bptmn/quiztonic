from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import BaseMessage
from pydantic import BaseModel
from typer.testing import CliRunner

import quiztonic.cli as cli_module
from evals.bench.annotate import Item, agreement, items_to_jsonl
from evals.bench.annotate_llm import (
    DocumentAnnotation,
    ItemAnnotation,
    annotation_messages,
    check_annotation,
    format_items,
    run_annotation,
)
from quiztonic.config import Settings
from quiztonic.domain.errors import UpstreamUnavailable
from quiztonic.llm.port import ModelOutputError
from tests.support.cli import patch_measure_settings
from tests.support.service import CostedModel


def _item(item: str, document: str, **changes: Any) -> Item:
    fields: dict[str, Any] = {
        "item": item,
        "document": document,
        "split": "dev",
        "language": "fr",
        "run": "run",
        "slot": "s1",
        "type": "single",
        "stem": f"Question {item} ?",
        "options": ["A", "B", "C", "D"],
        "key": [2],
        "citations": [{"passage_id": "p-0001", "quote": "une citation"}],
        "accepted": False,
        "codes": ["key_exact"],
        **changes,
    }
    return Item(**fields)


ITEMS = [_item("v1-h-0001", "doc-a"), _item("v1-h-0002", "doc-a"), _item("v1-h-0003", "doc-b")]


def _answer(items: Sequence[Item], labels: Sequence[str] = ("false", "false", "true", "false")):
    return DocumentAnnotation(
        items=[
            ItemAnnotation(
                item=i.item,
                rationale="L1",
                options=list(labels),  # type: ignore[arg-type]
                support="yes",
                comment="",
            )
            for i in items
        ]
    )


def test_the_annotator_sees_the_blind_item_only() -> None:
    text = format_items(ITEMS[:1])
    assert "Item: v1-h-0001" in text and "2) C" in text and 'Cited quote: "une citation"' in text
    assert "key_exact" not in text and "Correct" not in text and "p-0001" not in text
    messages = annotation_messages("Texte du document.", ITEMS[:1])
    assert "<document>\nTexte du document.\n</document>" in str(messages[1].content)


def test_check_annotation_refuses_a_missing_item_or_a_wrong_option_count() -> None:
    labels = check_annotation(ITEMS[:2], _answer(ITEMS[:2]))
    assert labels == {
        i.item: {
            "options": ["false", "false", "true", "false"],
            "support": "yes",
            "comment": "",
            "rationale": "L1",
        }
        for i in ITEMS[:2]
    }
    assert check_annotation(ITEMS[:2], _answer(ITEMS[:1])) is None
    assert check_annotation(ITEMS[:1], _answer(ITEMS[:1], ("true", "false"))) is None


def _settings() -> Settings:
    return Settings(_env_file=None, openrouter_api_key="sk-or-test", api_key_hashes=["0" * 64])


async def test_run_annotation_labels_each_document_once_and_lists_failures() -> None:
    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        text = str(messages[1].content)
        if "Texte B" in text:
            return ModelOutputError("not json")
        return _answer([i for i in ITEMS if f"Item: {i.item}" in text])

    model = CostedModel("mistralai/annotator", script, "annotation")
    run = await run_annotation(
        benchmark="bench-v1",
        items=ITEMS,
        texts={"doc-a": "Texte A", "doc-b": "Texte B"},
        model=model,  # type: ignore[arg-type]
        reasoning=None,
        budget_usd=1.0,
        concurrency=2,
        timeout_s=5.0,
    )
    assert len(model.calls) == 2
    assert sorted(run.labels) == ["v1-h-0001", "v1-h-0002"]
    assert run.failed == {"doc-b": "ModelOutputError"}
    # The double records a cost for answered calls only.
    assert run.spent_usd == pytest.approx(0.001) and run.annotator == "mistralai/annotator"
    other = {"labels": {k: dict(v) for k, v in run.labels.items()}}
    assert agreement(ITEMS, run.model_dump(), other).percent == 1.0


async def test_run_annotation_retries_a_busy_provider_only() -> None:
    attempts: dict[str, int] = {}

    def script(
        schema: type[BaseModel], messages: Sequence[BaseMessage], tags: Sequence[str]
    ) -> BaseModel | Exception:
        text = str(messages[1].content)
        doc = "doc-a" if "Texte A" in text else "doc-b"
        attempts[doc] = attempts.get(doc, 0) + 1
        if doc == "doc-a" and attempts[doc] < 3:
            return UpstreamUnavailable("429 from a shared pool")
        if doc == "doc-b":
            return UpstreamUnavailable("still busy")
        return _answer([i for i in ITEMS if f"Item: {i.item}" in text])

    run = await run_annotation(
        benchmark="bench-v1",
        items=ITEMS,
        texts={"doc-a": "Texte A", "doc-b": "Texte B"},
        model=CostedModel("mistralai/annotator", script, "annotation"),  # type: ignore[arg-type]
        reasoning=None,
        budget_usd=1.0,
        concurrency=2,
        timeout_s=5.0,
        retries=2,
        retry_wait_s=0.0,
    )
    assert attempts == {"doc-a": 3, "doc-b": 3}
    assert sorted(run.labels) == ["v1-h-0001", "v1-h-0002"]
    assert run.failed == {"doc-b": "UpstreamUnavailable"}


def test_annotate_llm_refuses_the_family_of_the_generator_or_verifier(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    patch_measure_settings(monkeypatch, _settings)
    items = tmp_path / "items.jsonl"
    items.write_text(items_to_jsonl(ITEMS), encoding="utf-8")
    base = ["quality", "annotate-llm", "--items", str(items), "--out", str(tmp_path / "l.json")]
    for model in ("anthropic/claude-x", "openai/gpt-x"):
        result = CliRunner().invoke(
            cli_module.app, [*base, "--model", model, "--budget-usd", "0.1"]
        )
        assert result.exit_code == 2 and "family" in result.output
    result = CliRunner().invoke(cli_module.app, [*base, "--model", "m/x", "--budget-usd", "0"])
    assert result.exit_code == 2
