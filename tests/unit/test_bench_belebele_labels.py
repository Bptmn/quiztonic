import json
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from evals.bench.belebele import BelebeleItem, inverted_pairs
from evals.bench.belebele_labels import build_label_report, label_counts, label_markdown
from quiztonic.cli import app


def _item(pair: str, language: str, question: str, key: int = 1) -> BelebeleItem:
    return BelebeleItem(
        id=f"{pair}-{language}",
        pair=pair,
        language=language,  # type: ignore[arg-type]
        link=f"https://{pair}",
        question_number=1,
        passage="A passage.",
        question=question,
        options=["a", "b", "c", "d"],
        correct_index=key,
    )


ITEMS = [
    _item("p1", "fr", "Que dit le passage ?"),
    _item("p1", "en", "What does the passage say?"),
    _item("p2", "fr", "Laquelle n'est pas dite ?"),
    _item("p2", "en", "Which is NOT stated?"),
]


def _label(options: list[str], answer: int | None = None) -> dict[str, object]:
    label: dict[str, object] = {"options": options, "rationale": "L1", "comment": ""}
    if answer is not None:
        label["answer"] = answer
    return label


LABELS = {
    "p1-fr": _label(["false", "true", "false", "false"], 1),  # sound, right answer
    "p1-en": _label(["false", "true", "undetermined", "false"], 2),  # wrong answer
    "p2-fr": _label(["true", "false", "true", "true"], 1),  # inverted pattern
    "p2-en": _label(["true", "false", "true"]),  # wrong option count: not labelled
}


def test_label_counts_compare_each_option_with_the_human_key() -> None:
    counts = label_counts(ITEMS, LABELS)
    assert counts.items == 4 and counts.labelled == 3
    assert (counts.answered, counts.answer_correct) == (3, 2)
    assert (counts.key_true, counts.key_false, counts.key_undetermined) == (2, 1, 0)
    assert (counts.distractor_true, counts.distractor_undetermined) == (1, 1)
    assert (counts.sound, counts.sound_lenient, counts.inverted_pattern) == (1, 2, 1)


def test_label_report_counts_inverted_questions_apart() -> None:
    inverted = inverted_pairs(ITEMS)
    assert inverted == frozenset({"p2"})
    report = build_label_report(
        dataset="bench-v1",
        dataset_version="1.2.0",
        items=ITEMS,
        items_sha256="ab" * 32,
        inverted=inverted,
        label_file={"annotator": "claude", "labels": LABELS},
        today=date(2026, 12, 3),
    )
    assert report.counts["affirmative"].sound == 1 and report.counts["inverted"].sound == 0
    assert report.counts["inverted"].inverted_pattern == 1
    text = label_markdown(report)
    assert "Bonne réponse trouvée" in text and "50.0 %" in text
    with pytest.raises(ValueError, match="unknown items"):
        build_label_report(
            dataset="bench-v1",
            dataset_version="1.2.0",
            items=ITEMS,
            items_sha256="ab" * 32,
            inverted=inverted,
            label_file={"annotator": "claude", "labels": {"zz-fr": LABELS["p1-fr"]}},
        )


def test_belebele_labels_command_scores_the_frozen_sample(tmp_path: Path) -> None:
    from evals.bench.belebele import ITEMS_FILE, items_from_jsonl
    from evals.bench.manifest import Benchmark

    bench = Benchmark.load("bench-v1")
    path = bench.folder / "components" / "belebele" / ITEMS_FILE
    first = items_from_jsonl(path.read_text(encoding="utf-8"))[0]
    options = ["false"] * 4
    options[first.correct_index] = "true"
    labels = tmp_path / "labels.json"
    labels.write_text(
        json.dumps(
            {
                "annotator": "claude",
                "labels": {first.id: {"options": options, "answer": first.correct_index}},
            }
        ),
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        app, ["bench", "belebele-labels", "--labels", str(labels), "--out", str(tmp_path)]
    )
    assert result.exit_code == 0, result.output
    assert "Right answer 1/1" in result.output
    assert len(list(tmp_path.glob("*_belebele-labels_bench-v1_claude_*.md"))) == 1
