"""Compare two versions from blind cue labels (``cue_batches.py`` + ``cue_guide.md``).

Usage (from the repository root)::

    PYTHONPATH=. uv run python docs/research/scripts/cue_stats.py \
        --keys <dir>/keys.json --labels <dir> --base base --cand cand

Reads every ``*_labels.jsonl`` of ``--labels`` and prints a Markdown table per subset (all
questions, real documents with single answers, fiction): the layperson's eliminated distractors
per question, the share with at least two, sure-and-right picks, the expert's accuracy and the
eliminations by cue. Differences are paired by document (mean of the per-document gaps, Student
95 % interval and cluster bootstrap); items without a label are listed and left out.
"""

import argparse
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from evals.bench.stats import bootstrap_ci, mean_ci

Item = dict[str, Any]
CUES = ("stem", "absurd", "logic", "absolute", "odd")


def _metrics(item: Item) -> dict[str, float]:
    key = set(item["key"])
    eliminated = set(item["label"]["lay_elim"])
    distractors = eliminated - key
    lay_right = set(item["label"]["lay_pick"]) == key
    return {
        "elim": len(distractors),
        "ge2": float(len(distractors) >= 2),
        "elim_key": float(bool(eliminated & key)),
        "sure_right": float(lay_right and bool(item["label"]["lay_confident"])),
        "lay_right": float(lay_right),
        "expert_right": float(set(item["label"]["expert_pick"]) == key),
    }


ROWS = (
    ("elim", "Distracteurs écartés par le profane, par question", False),
    ("ge2", "Questions avec au moins deux distracteurs écartés", True),
    ("sure_right", "Profane sûr de lui et juste", True),
    ("lay_right", "Profane juste", True),
    ("elim_key", "Profane qui écarte une bonne réponse", True),
    ("expert_right", "Claude avec ses connaissances : juste", True),
)


def _fmt(value: float, percent: bool) -> str:
    return f"{value * 100:.0f} %" if percent else f"{value:.2f}"


def _gap(value: float, percent: bool) -> str:
    return f"{value * 100:+.1f} pt" if percent else f"{value:+.2f}"


def table(items: list[Item], base: str, cand: str, title: str) -> str:
    by_version = {v: [i for i in items if i["version"] == v] for v in (base, cand)}
    docs = sorted(
        {i["document"] for i in by_version[base]}
        & {i["document"] for i in items if i["version"] == cand}
    )
    lines = [
        f"### {title}",
        "",
        f"{len(by_version[base])} questions `{base}`, {len(by_version[cand])} `{cand}`, "
        f"{len(docs)} documents appariés.",
        "",
        f"| Mesure | `{base}` | `{cand}` | Écart apparié par document, IC 95 % (t) | Bootstrap |",
        "|---|---|---|---|---|",
    ]
    for name, label, percent in ROWS:
        means = {}
        for version, group in by_version.items():
            values = [_metrics(i)[name] for i in group]
            means[version] = sum(values) / len(values) if values else float("nan")
        gaps = []
        for doc in docs:
            per = {
                v: [_metrics(i)[name] for i in by_version[v] if i["document"] == doc]
                for v in (base, cand)
            }
            gaps.append(sum(per[cand]) / len(per[cand]) - sum(per[base]) / len(per[base]))
        mean, low, high = mean_ci(gaps)
        b_low, b_high = bootstrap_ci(gaps)
        lines.append(
            f"| {label} | {_fmt(means[base], percent)} | {_fmt(means[cand], percent)} | "
            f"{_gap(mean, percent)} [{_gap(low, percent)} ; {_gap(high, percent)}] | "
            f"[{_gap(b_low, percent)} ; {_gap(b_high, percent)}] |"
        )
    lines += [
        "",
        "| Indice des éliminations (toutes options) | " + f"`{base}` | `{cand}` |",
        "|---|---|---|",
    ]
    counts = {
        v: Counter(c for i in group for c in i["label"]["lay_elim"].values())
        for v, group in by_version.items()
    }
    for cue in CUES:
        lines.append(f"| `{cue}` | {counts[base][cue]} | {counts[cand][cue]} |")
    knowledge = {v: Counter(i["label"]["knowledge"] for i in g) for v, g in by_version.items()}
    lines += ["", f"| Savoir de l'expert | `{base}` | `{cand}` |", "|---|---|---|"]
    for level in ("general", "domain", "specific", "none"):
        lines.append(f"| `{level}` | {knowledge[base][level]} | {knowledge[cand][level]} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keys", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--cand", required=True)
    args = parser.parse_args()
    keys: dict[str, Item] = json.loads(args.keys.read_text(encoding="utf-8"))
    labels: dict[str, Item] = {}
    for path in sorted(args.labels.glob("*_labels.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                label = json.loads(line)
                labels[label["id"]] = label
    missing = sorted(set(keys) - set(labels))
    items = [
        {**key, "label": labels[item_id]} for item_id, key in keys.items() if item_id in labels
    ]
    subsets: list[tuple[str, Callable[[Item], bool]]] = [
        ("Toutes les questions", lambda i: True),
        (
            "Documents réels, réponse unique",
            lambda i: not i["document"].startswith(("fiction-", "mini-")) and i["type"] == "single",
        ),
        (
            "Documents réels, réponse multiple",
            lambda i: (
                not i["document"].startswith(("fiction-", "mini-")) and i["type"] == "multiple"
            ),
        ),
        ("Fiction (faits inventés)", lambda i: i["document"].startswith("fiction-")),
    ]
    print(f"{len(items)} items labelled, {len(missing)} missing: {missing}\n")
    for title, keep in subsets:
        print(table([i for i in items if keep(i)], args.base, args.cand, title))


if __name__ == "__main__":
    main()
