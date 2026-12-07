"""Model reference of the medium and hard single-answer runs (docs/research/difficulty-levels.md).

The protocol of the easy reference (``easy_reference_items.py``), plus one label: the cognitive
level a question demands (``evals/results/bench-v1/components/levels-reference/INSTRUCTIONS.md``).
Two blind Claude passes on differently split batches; the items whose defect verdict or level
differ go to an arbitration that sees both labels as A and B in a seeded random order.

1. ``items RUN.json OUT.jsonl PREFIX [LEVEL]``: the delivered questions of a run (key kept, never
   shown), only those of one difficulty when LEVEL is given (the medium questions of a mixed run).
2. ``batches ITEMS.jsonl DIR N``: N blind batches, outside the repository (they hold the text),
   as JSON and as a readable Markdown copy.
3. ``disputes ITEMS.jsonl A.json B.json DIR SEED``: the arbitration batch and its A/B order.
   ``strict ITEMS.jsonl A.json B.json DIR SEED``: the same batch for the items both passes call
   hard, re-read with the explicit reading of "each of them needed"
   (docs/research/difficulty-levels.md §7.3).
4. ``final ITEMS.jsonl A.json B.json [ARBITRATION.json [STRICT.json]] OUT.json``: the reference.
   Options and support follow ``reference_labels`` (rule of GUIDE.md §10); the level is the one
   both passes gave (confidence ``high``), else the arbitration's (``low``), else left out; the
   strict check, when given, replaces the level of the items it re-read.
5. ``score ITEMS.jsonl FINAL.json TARGET``: the gates of the profile against the reference, with
   Wilson 95 % intervals.
6. ``mix NEW.jsonl OLD.jsonl DIR SEED``: one blind strict reading of a candidate against a baseline
   (§7.5): the items of both on the candidate's documents, shuffled per document under neutral
   ids ``x-NNNN`` (``DIR/items-blind.jsonl``, ``DIR/mapping.json``); then ``batches`` with one
   batch per document. ``unmix ITEMS.jsonl MAPPING.json LABELS.json``: level, wrong key and weak
   citation per source.

Usage (free, offline):
  PYTHONPATH=. uv run python docs/research/scripts/levels_reference.py <command> ...
"""

import json
import math
import random
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import Any

from docs.research.scripts.easy_reference_items import _numbered, build_batches, build_items
from evals.bench.annotate import (
    Item,
    human_defect,
    items_from_jsonl,
    items_to_jsonl,
    reference_labels,
)
from evals.bench.run import load_run
from quiztonic.cli.measure.annotate import _texts_as_read
from quiztonic.cli.measure.common import offline_settings

DATASET = "bench-v1"
LEVELS = ("easy", "medium", "hard")


def render_markdown(batch: Path) -> Path:
    """A readable copy of a blind batch: the numbered text as lines, then the questions."""
    payload = json.loads(batch.read_text(encoding="utf-8"))
    lines: list[str] = []
    for document in payload["documents"]:
        lines += [f"# Document {document['document']}", "", "## Text", "", document["text"], ""]
        lines += ["## Questions", ""]
        for item in document["items"]:
            lines += [f"### {item['item']}", "", f"Stem: {item['stem']}", ""]
            lines += [f"{chr(65 + i)}) {option}" for i, option in enumerate(item["options"])]
            lines += ["", "Quotes:"] + [f"- « {c['quote']} »" for c in item["citations"]]
            for side in ("A", "B"):
                if side in item:
                    lines += ["", f"Label {side}: {json.dumps(item[side], ensure_ascii=False)}"]
            lines.append("")
    out = batch.with_suffix(".md")
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def build_level_items(run_path: Path, out: Path, prefix: str, level: str) -> None:
    """The delivered questions of one difficulty, renumbered from 1."""
    build_items(run_path, out, prefix)
    run = load_run(run_path)
    wanted = {
        (doc.id, question["id"])
        for doc in run.report.documents
        for question in doc.questions
        if question["difficulty"] == level
    }
    kept = [i for i in _items(out) if (i.document, i.slot) in wanted]
    items = [replace(i, item=f"{prefix}-{n:04d}") for n, i in enumerate(kept, start=1)]
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    print(f"{len(items)} {level} questions kept: {out}")


def _labels(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _items(path: Path) -> list[Item]:
    return items_from_jsonl(path.read_text(encoding="utf-8"))


def level_disputes(items: list[Item], a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """Items whose defect verdict or level differs between the two passes."""
    disputed = []
    for item in items:
        la, lb = a["labels"].get(item.item), b["labels"].get(item.item)
        if la is None or lb is None:
            continue
        if human_defect(item, la) != human_defect(item, lb) or la.get("level") != lb.get("level"):
            disputed.append(item.item)
    return disputed


def both_hard(items: list[Item], a: dict[str, Any], b: dict[str, Any]) -> list[str]:
    """Items both passes call hard: the strict check re-reads them
    (docs/research/difficulty-levels.md §7.3)."""
    return [
        item.item
        for item in items
        if a["labels"].get(item.item, {}).get("level") == "hard"
        and b["labels"].get(item.item, {}).get("level") == "hard"
    ]


def build_disputes(
    items_path: Path, files: list[Path], folder: Path, seed: int, *, strict: bool = False
) -> None:
    items = _items(items_path)
    a, b = (_labels(p) for p in files)
    disputed = set(both_hard(items, a, b) if strict else level_disputes(items, a, b))
    rng = random.Random(seed)  # noqa: S311 - a reproducible A/B order, not a secret
    texts = _texts_as_read(DATASET, [i for i in items if i.item in disputed], offline_settings())
    order: dict[str, str] = {}
    documents: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        if item.item not in disputed:
            continue
        first_is_a = rng.random() < 0.5
        order[item.item] = "pass1=A" if first_is_a else "pass1=B"
        la, lb = a["labels"][item.item], b["labels"][item.item]
        shown_a, shown_b = (la, lb) if first_is_a else (lb, la)
        keep = ("options", "support", "rationale", "level", "level_features", "level_rationale")
        documents.setdefault(item.document, []).append(
            item.blind()
            | {
                "A": {k: shown_a.get(k) for k in keep},
                "B": {k: shown_b.get(k) for k in keep},
            }
        )
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "documents": [
            {"document": d, "items": rows, "text": _numbered(texts[d])}
            for d, rows in sorted(documents.items())
        ]
    }
    (folder / "arbitration.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (folder / "arbitration-order.json").write_text(
        json.dumps({"seed": seed, "order": order}, indent=1) + "\n", encoding="utf-8"
    )
    print(f"{len(disputed)} disputed items on {len(documents)} documents: {folder}")
    print(render_markdown(folder / "arbitration.json"))


def build_final(items_path: Path, files: list[Path], out: Path) -> None:
    items = _items(items_path)
    a, b = _labels(files[0]), _labels(files[1])
    arbitration = _labels(files[2]) if len(files) > 2 else {"labels": {}}
    strict = _labels(files[3]) if len(files) > 3 else {"labels": {}}
    labels = reference_labels(items, a, b, arbitration)
    for item in items:
        label = labels.get(item.item)
        la, lb = a["labels"].get(item.item, {}), b["labels"].get(item.item, {})
        arbitrated = arbitration["labels"].get(item.item)
        if label is None:
            continue
        if la.get("level") is not None and la.get("level") == lb.get("level"):
            label |= {"level": la["level"], "level_confidence": "high"}
            label |= {"level_features": la.get("level_features", [])}
        elif arbitrated is not None and arbitrated.get("level") in LEVELS:
            label |= {"level": arbitrated["level"], "level_confidence": "low"}
            label |= {"level_features": arbitrated.get("level_features", [])}
            if label.get("source") != "arbitration":
                label["level_source"] = "arbitration"
        else:
            label.pop("level", None)
        checked = strict["labels"].get(item.item)
        if checked is not None and checked.get("level") in LEVELS and "level" in label:
            # Both passes said hard; the strict check re-read it with the explicit reading.
            label["level_before_strict_check"] = label["level"]
            label |= {"level": checked["level"], "level_source": "strict-check"}
            label |= {"level_features": checked.get("level_features", [])}
    result = {
        "benchmark": DATASET,
        "annotator": "référence LLM (Claude, deux passes à l'aveugle, arbitrée)",
        "rule": "docs/research/scripts/levels_reference.py final",
        "labels": labels,
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with_level = sum("level" in label for label in labels.values())
    print(f"{len(labels)}/{len(items)} items, {with_level} with a level: {out}")


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval of a proportion, in [0, 1]."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def _rate(successes: int, n: int) -> str:
    low, high = wilson(successes, n)
    share = successes / n if n else 0.0
    return f"{successes}/{n} = {share:.1%} [{low:.1%} ; {high:.1%}]"


def wrong_key(item: Item, label: dict[str, Any]) -> bool:
    """A key option not true, or another option true: the question has no single right answer."""
    options = label["options"]
    return any(
        (index in item.key and value != "true") or (index not in item.key and value == "true")
        for index, value in enumerate(options)
    )


def score(items_path: Path, final_path: Path, target: str) -> None:
    items = _items(items_path)
    labels = _labels(final_path)["labels"]
    scored = [(item, labels[item.item]) for item in items if item.item in labels]
    wrong = [item for item, label in scored if wrong_key(item, label)]
    right = [(item, label) for item, label in scored if not wrong_key(item, label)]
    weak = [item for item, label in right if label.get("support") != "yes"]
    undetermined = [
        item
        for item, label in right
        if any(v == "undetermined" for i, v in enumerate(label["options"]) if i not in item.key)
    ]
    leveled = [(item, label) for item, label in scored if "level" in label]
    levels = Counter(label["level"] for _, label in leveled)
    agree = levels[target]
    features = Counter(
        f for _, label in leveled if label["level"] == "medium" for f in label["level_features"]
    )
    confidence = Counter(label.get("confidence") for _, label in scored)
    print(f"items {len(items)}, labelled {len(scored)}, confidence {dict(confidence)}")
    print(f"wrong key: {_rate(len(wrong), len(scored))} {[i.item for i in wrong]}")
    print(
        f"citation not proving (right key): {_rate(len(weak), len(right))} {[i.item for i in weak]}"
    )
    print(f"distractor undetermined (right key, tracked): {_rate(len(undetermined), len(right))}")
    print(f"level agreement ({target}): {_rate(agree, len(leveled))}; levels {dict(levels)}")
    print(f"medium features: {dict(sorted(features.items()))}")
    low = Counter(label.get("level_confidence") for _, label in leveled)
    print(f"level confidence: {dict(low)}")


def build_mix(new_path: Path, old_path: Path, folder: Path, seed: int) -> None:
    """Candidate and baseline items of the candidate's documents, mixed under neutral ids."""
    new = _items(new_path)
    documents = {item.document for item in new}
    old = [item for item in _items(old_path) if item.document in documents]
    rng = random.Random(seed)  # noqa: S311 - a reproducible order, not a secret
    by_document: dict[str, list[Item]] = {}
    for item in old + new:
        by_document.setdefault(item.document, []).append(item)
    mixed: list[Item] = []
    mapping: dict[str, str] = {}
    for document in sorted(by_document):
        group = by_document[document]
        rng.shuffle(group)
        for item in group:
            neutral = f"x-{len(mixed) + 1:04d}"
            mapping[neutral] = item.item
            mixed.append(replace(item, item=neutral))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "items-blind.jsonl").write_text(items_to_jsonl(mixed), encoding="utf-8")
    (folder / "mapping.json").write_text(json.dumps(mapping, indent=1) + "\n", encoding="utf-8")
    print(f"{len(old)} baseline and {len(new)} candidate items on {len(by_document)} documents")


def unmix(items_path: Path, mapping_path: Path, labels_path: Path) -> None:
    """Per source prefix of a mixed reading: levels, wrong key, weak citation (right key)."""
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    labels = _labels(labels_path)["labels"]
    rows: dict[str, list[tuple[Item, dict[str, Any]]]] = {}
    for item in _items(items_path):
        rows.setdefault(mapping[item.item].split("-")[0], []).append((item, labels[item.item]))
    for source, pairs in sorted(rows.items()):
        levels = Counter(label["level"] for _, label in pairs)
        wrong = sum(wrong_key(item, label) for item, label in pairs)
        weak = sum(
            not wrong_key(item, label) and label.get("support") != "yes" for item, label in pairs
        )
        print(f"{source}: {len(pairs)} items, levels {dict(levels)}, wrong {wrong}, weak {weak}")
        print(f"  hard: {_rate(levels['hard'], len(pairs))}")


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "items" and len(args) > 3:
        build_level_items(Path(args[0]), Path(args[1]), args[2], args[3])
    elif command == "items":
        build_items(Path(args[0]), Path(args[1]), args[2])
    elif command == "batches":
        build_batches(Path(args[0]), Path(args[1]), int(args[2]))
        for batch in sorted(Path(args[1]).glob("batch-*.json")):
            print(render_markdown(batch))
    elif command == "disputes":
        build_disputes(Path(args[0]), [Path(args[1]), Path(args[2])], Path(args[3]), int(args[4]))
    elif command == "strict":
        paths = [Path(args[1]), Path(args[2])]
        build_disputes(Path(args[0]), paths, Path(args[3]), int(args[4]), strict=True)
    elif command == "final":
        build_final(Path(args[0]), [Path(a) for a in args[1:-1]], Path(args[-1]))
    elif command == "score":
        score(Path(args[0]), Path(args[1]), args[2])
    elif command == "mix":
        build_mix(Path(args[0]), Path(args[1]), Path(args[2]), int(args[3]))
    elif command == "unmix":
        unmix(Path(args[0]), Path(args[1]), Path(args[2]))
    else:
        raise SystemExit(f"unknown command {command!r}")
