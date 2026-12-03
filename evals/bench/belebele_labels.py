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
from evals.report import _table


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
        f"# Fiabilité d'un annotateur sur Belebele, benchmark `{report.dataset}`"
        f" {report.dataset_version}",
        "",
        f"- Date : {report.date}",
        f"- Annotateur : {report.annotator}",
        f"- Questions : {both.items}, soit {report.pairs} questions posées en français et en"
        f" anglais, dont {report.inverted_pairs} inversées ; fichier"
        f" `{report.items_sha256[:12]}`",
        f"- Étiquetées : {both.labelled}",
        "",
        "L'annotateur reçoit chaque passage, la question et ses quatre options, sans la réponse."
        " Il juge chaque option vraie, fausse ou indéterminable, avec le guide d'annotation du"
        " vérifieur, puis donne la réponse que la question demande. La réponse de Belebele a été"
        " vérifiée par des personnes : elle sert d'étalon. Intervalles de Wilson à 95 % entre"
        " crochets.",
        "",
        "## En bref",
        "",
        f"- **Bonne réponse trouvée** : {rate(both.answer_correct, both.answered)} ; questions"
        f" affirmatives {rate(plain.answer_correct, plain.answered)}, inversées"
        f" {rate(inverted.answer_correct, inverted.answered)}.",
        f"- **Questions affirmatives jugées sans défaut** (clé vraie, toutes les autres options"
        f" fausses) : {rate(plain.sound, plain.labelled)}. Le reste serait signalé à tort comme"
        " défectueux par cet annotateur. Si une autre option indéterminable n'est pas un défaut"
        f" (règle b) : {rate(plain.sound_lenient, plain.labelled)}.",
        f"- **Clé humaine jugée fausse**, questions affirmatives : "
        f"{share(plain.key_false, plain.labelled)} ; indéterminable :"
        f" {share(plain.key_undetermined, plain.labelled)}.",
        "",
        "## Détail",
        "",
    ]
    lines += _table(
        [
            "Questions",
            "Étiquetées",
            "Bonne réponse",
            "Clé jugée vraie",
            "Clé jugée fausse",
            "Clé indéterminable",
            "Autre option jugée vraie",
            "Autre option indéterminable",
            "Aucun défaut vu",
            "Aucun défaut vu (règle b)",
        ],
        _rows(report.counts),
    )
    lines += [
        f"Sur les questions inversées, le guide fait juger l'option elle-même : la bonne réponse"
        f" est alors « fausse » et les colonnes « Aucun défaut vu » ne s'appliquent pas. Le motif"
        f" attendu (clé fausse, autres options vraies) apparaît sur"
        f" {share(inverted.inverted_pattern, inverted.labelled)} d'entre elles.",
        "",
        "## Limites",
        "",
        "- Belebele est public depuis 2023 : l'annotateur a pu en voir des questions à"
        " l'entraînement, ce qui peut flatter son score.",
        "- Passages courts et questions écrites par des personnes : les documents longs et les"
        " ambiguïtés des questions de QuizTonic sont plus difficiles. Ce score est un plafond de"
        " fiabilité, pas une garantie.",
        "- Questions inversées repérées sur la version anglaise par une liste de mots.",
        "",
    ]
    return "\n".join(lines)
