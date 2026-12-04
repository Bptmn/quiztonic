"""Blind cue-annotation batches from two benchmark runs, mixed without marks.

Usage (from the repository root)::

    PYTHONPATH=. uv run python docs/research/scripts/cue_batches.py \
        --run base=evals/results/bench-v1/runs/<base>.json \
        --run cand=evals/results/bench-v1/runs/<cand>.json \
        --out <scratch dir> --keys <repo dir>/keys.json

Writes ``batch1.jsonl`` ... ``batchN.jsonl`` (title, type, stem, options A-D in a fresh seeded
order; no key, no version, no document id) to ``--out`` and the key of every item (version,
document, question index, type, difficulty, key letters) to ``--keys``. Keep ``--keys`` out of
the annotators' folder. The two versions of one slot (same document, same index) always land in
different batches, so one annotator never compares them. Read the labels back with
``cue_stats.py``. Guide: ``docs/research/results/guessability/cue_guide.md``.
"""

import argparse
import json
import random
from pathlib import Path
from typing import Any

from evals.bench.manifest import Benchmark

LETTERS = "ABCD"


def _load(path: Path) -> list[dict[str, Any]]:
    report = json.loads(path.read_text(encoding="utf-8"))["report"]
    documents: list[dict[str, Any]] = report["documents"]
    return documents


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="append", required=True, help="version=path, twice")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keys", type=Path, required=True)
    parser.add_argument("--batches", type=int, default=6)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    runs = dict(item.split("=", 1) for item in args.run)
    if len(runs) != 2 or args.batches % 2:
        parser.error("give exactly two --run and an even --batches")
    titles = {d.id: d.title for d in Benchmark.load().manifest.documents}
    rng = random.Random(args.seed)  # noqa: S311 - reproducible batches, not security
    half = args.batches // 2
    slot_batch: dict[tuple[str, int], int] = {}
    batches: list[list[dict[str, Any]]] = [[] for _ in range(args.batches)]
    keys: dict[str, dict[str, Any]] = {}
    used: set[str] = set()
    for offset, (version, path) in enumerate(runs.items()):
        for document in _load(Path(path)):
            for index, question in enumerate(document["questions"]):
                slot = (document["id"], index)
                if slot not in slot_batch:
                    slot_batch[slot] = rng.randrange(args.batches)
                batch = (slot_batch[slot] + offset * half) % args.batches
                order = list(range(len(question["options"])))
                rng.shuffle(order)
                item_id = f"k{rng.randrange(10_000):04d}"
                while item_id in used:
                    item_id = f"k{rng.randrange(10_000):04d}"
                used.add(item_id)
                batches[batch].append(
                    {
                        "id": item_id,
                        "document_title": titles[document["id"]],
                        "type": question["type"],
                        "stem": question["stem"],
                        "options": {
                            LETTERS[i]: question["options"][o] for i, o in enumerate(order)
                        },
                    }
                )
                keys[item_id] = {
                    "version": version,
                    "document": document["id"],
                    "index": index,
                    "type": question["type"],
                    "difficulty": question["difficulty"],
                    "key": sorted(LETTERS[order.index(c)] for c in question["correct_indices"]),
                }
    args.out.mkdir(parents=True, exist_ok=True)
    for number, items in enumerate(batches, start=1):
        rng.shuffle(items)
        lines = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items)
        (args.out / f"batch{number}.jsonl").write_text(lines, encoding="utf-8")
    args.keys.parent.mkdir(parents=True, exist_ok=True)
    args.keys.write_text(json.dumps(keys, ensure_ascii=False), encoding="utf-8")
    print(f"{len(keys)} items in {args.batches} batches: {[len(b) for b in batches]}")


if __name__ == "__main__":
    main()
