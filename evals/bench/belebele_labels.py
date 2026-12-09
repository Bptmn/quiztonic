"""How far an annotator can be trusted: its labels on Belebele against the human key (bench-v1).

The verifier reference of bench-v1 (``components/verifier/``) is labelled by models, not by
people. Belebele questions have a key checked by people, so the same annotator, labelling them
blind with the same guide, shows how often it confirms a right key and how often it would call a
sound question defective. The label file is in the page format (``benchmark``, ``annotator``,
``labels``); each label has one entry per option (``true``, ``false``, ``undetermined``) and,
optionally, ``answer``: the 0-based option the annotator thinks the question asks for.

Inverted questions ("which is NOT...") are counted apart: the guide labels the truth of each
option itself, so their key is a false statement and the defect rule does not apply. Their
``answer`` is still comparable with the key.
"""

import json
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from evals.bench.belebele import (
    COMPONENT,
    GROUP_LABELS,
    GROUPS,
    BelebeleItem,
    in_group,
    rate,
    share,
)
from evals.report import md_table


class LabelCounts(BaseModel):
    """One group of items: the annotator's labels compared with the human key."""

    items: int
    labelled: int
    answered: int
    answer_correct: int
    key_true: int
    key_false: int
    key_undetermined: int
    distractor_true: int  # items with at least one other option labelled true
    distractor_undetermined: int  # items with at least one other option labelled undetermined
    sound: int  # key true and every other option false: the annotator sees no defect
    sound_lenient: int  # key true and no other option true (an undetermined one is allowed)
    inverted_pattern: int  # key false and every other option true (expected on inverted items)


def label_counts(items: Sequence[BelebeleItem], labels: Mapping[str, Any]) -> LabelCounts:
    counts = dict.fromkeys(LabelCounts.model_fields, 0)
    counts["items"] = len(items)
    for item in items:
        label = labels.get(item.id)
        if label is None or len(label.get("options", [])) != len(item.options):
            continue
        options: list[str] = label["options"]
        key = options[item.correct_index]
        others = [o for k, o in enumerate(options) if k != item.correct_index]
        counts["labelled"] += 1
        counts[f"key_{key}"] += 1
        counts["distractor_true"] += "true" in others
        counts["distractor_undetermined"] += "undetermined" in others
        counts["sound"] += key == "true" and all(o == "false" for o in others)
        counts["sound_lenient"] += key == "true" and "true" not in others
        counts["inverted_pattern"] += key == "false" and all(o == "true" for o in others)
        answer = label.get("answer")
        if isinstance(answer, int):
            counts["answered"] += 1
            counts["answer_correct"] += answer == item.correct_index
    return LabelCounts(**counts)


def label_group_counts(
    items: Sequence[BelebeleItem], labels: Mapping[str, Any], inverted: frozenset[str]
) -> dict[str, LabelCounts]:
    return {
        group: label_counts([i for i in items if in_group(i.id, group, inverted)], labels)
        for group in GROUPS
    }


class LabelReport(BaseModel):
    date: str
    dataset: str
    dataset_version: str
    annotator: str
    items_sha256: str
    pairs: int
    inverted_pairs: int
    counts: dict[str, LabelCounts]
    labels: dict[str, Any]


def build_label_report(
    *,
    dataset: str,
    dataset_version: str,
    items: Sequence[BelebeleItem],
    items_sha256: str,
    inverted: frozenset[str],
    label_file: Mapping[str, Any],
    today: date | None = None,
) -> LabelReport:
    labels = label_file["labels"]
    unknown = sorted(set(labels) - {i.id for i in items})
    if unknown:
        raise ValueError(f"labels for unknown items: {', '.join(unknown[:5])}")
    return LabelReport(
        date=(today or date.today()).isoformat(),
        dataset=dataset,
        dataset_version=dataset_version,
        annotator=str(label_file["annotator"]),
        items_sha256=items_sha256,
        pairs=len({i.pair for i in items}),
        inverted_pairs=len(inverted),
        counts=label_group_counts(items, labels, inverted),
        labels={key: labels[key] for key in sorted(labels)},
    )


def label_report_stem(report: LabelReport) -> str:
    slug = report.annotator.replace("/", "-").replace(" ", "-")
    return f"{report.date}_{COMPONENT}-labels_{report.dataset}_{slug}_{report.items_sha256[:8]}"


def write_label_reports(report: LabelReport, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = label_report_stem(report)
    payload = json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=1)
    (out_dir / f"{stem}.json").write_text(payload + "\n", encoding="utf-8")
    markdown = out_dir / f"{stem}.md"
    markdown.write_text(label_markdown(report), encoding="utf-8")
    return markdown


def _rows(counts: Mapping[str, LabelCounts]) -> list[list[str]]:
    rows = []
    for group in GROUPS:
        c = counts[group]
        rows.append(
            [
                GROUP_LABELS[group],
                str(c.labelled),
                rate(c.answer_correct, c.answered),
                share(c.key_true, c.labelled),
                share(c.key_false, c.labelled),
                share(c.key_undetermined, c.labelled),
                share(c.distractor_true, c.labelled),
                share(c.distractor_undetermined, c.labelled),
                rate(c.sound, c.labelled),
                rate(c.sound_lenient, c.labelled),
            ]
        )
    return rows


def label_markdown(report: LabelReport) -> str:
    plain, inverted, both = (report.counts[g] for g in ("affirmative", "inverted", "all"))
    lines = [
        f"# Reliability of an annotator on Belebele, benchmark `{report.dataset}`"
        f" {report.dataset_version}",
        "",
        f"- Date: {report.date}",
        f"- Annotator: {report.annotator}",
        f"- Questions: {both.items}, that is {report.pairs} questions asked in French and in"
        f" English, {report.inverted_pairs} of them inverted; file"
        f" `{report.items_sha256[:12]}`",
        f"- Labelled: {both.labelled}",
        "",
        "The annotator gets each passage, the question and its four options, without the answer."
        " It judges each option true, false or undeterminable, with the verifier's annotation"
        " guide, then gives the answer the question asks for. Belebele's answer was checked by"
        " people: it is the yardstick. 95% Wilson intervals in brackets.",
        "",
        "## Summary",
        "",
        f"- **Correct answer found**: {rate(both.answer_correct, both.answered)}; affirmative"
        f" questions {rate(plain.answer_correct, plain.answered)}, inverted"
        f" {rate(inverted.answer_correct, inverted.answered)}.",
        f"- **Affirmative questions judged sound** (key true, every other option"
        f" false): {rate(plain.sound, plain.labelled)}. This annotator would wrongly flag the"
        " rest as defective. If another undeterminable option is not a defect"
        f" (rule b): {rate(plain.sound_lenient, plain.labelled)}.",
        f"- **Human key judged false**, affirmative questions: "
        f"{share(plain.key_false, plain.labelled)}; undeterminable:"
        f" {share(plain.key_undetermined, plain.labelled)}.",
        "",
        "## Detail",
        "",
    ]
    lines += md_table(
        [
            "Questions",
            "Labelled",
            "Correct answer",
            "Key judged true",
            "Key judged false",
            "Key undeterminable",
            "Other option judged true",
            "Other option undeterminable",
            "No defect seen",
            "No defect seen (rule b)",
        ],
        _rows(report.counts),
    )
    lines += [
        f"On inverted questions, the guide has the option itself judged: the correct answer"
        f' is then "false" and the "No defect seen" columns do not apply. The expected'
        f" pattern (key false, other options true) shows on"
        f" {share(inverted.inverted_pattern, inverted.labelled)} of them.",
        "",
        "## Limits",
        "",
        "- Belebele has been public since 2023: the annotator may have seen some of its"
        " questions in training, which can flatter its score.",
        "- Short passages and questions written by people: long documents and the ambiguities"
        " of QuizTonic's questions are harder. This score is a ceiling on reliability, not a"
        " guarantee.",
        "- Inverted questions spotted on the English version by a word list.",
        "",
    ]
    return "\n".join(lines)
