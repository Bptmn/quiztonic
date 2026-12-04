"""Items and blind batches for the model reference of one easy-single run (QUALITY_PHASE.md §4).

1. ``items``: every delivered question of the run becomes an annotation item
   (``evals.bench.annotate.Item``, ids ``es-0001``...), written as JSONL next to the labels.
   Items carry the key and are never shown to an annotator.
2. ``batches``: blind batches for the Claude annotators, outside the repository: per batch, the
   blind items (``Item.blind``: no key, no verdict) and each document's text as the run read it,
   with numbered lines (``L00001``) for the rationales. Never commit them: they hold the text.
3. ``final``: the reference from the Claude, Mistral and arbitration label files
   (``reference_labels``), plus the disputed items when no arbitration file is given yet.

Usage (free, offline):
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py items RUN.json OUT.jsonl
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py batches ITEMS.jsonl DIR N
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py final ITEMS.jsonl \
      CLAUDE.json MISTRAL.json [ARBITRATION.json] OUT.json
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

from evals.bench.annotate import (
    Item,
    _candidates,
    disputed_items,
    items_from_jsonl,
    items_to_jsonl,
    reference_labels,
)
from evals.bench.run import load_run
from quiztonic.cli.measure.annotate import _texts_as_read
from quiztonic.cli.measure.common import load_bench, offline_settings

DATASET = "bench-v1"


def build_items(run_path: Path, out: Path) -> None:
    bench = load_bench(DATASET)
    splits = {d.id: d.split for d in bench.manifest.documents}
    run = load_run(run_path)
    delivered = [i for i in _candidates(run, run_path.stem, splits) if i.accepted]
    items = [replace(item, item=f"es-{n:04d}") for n, item in enumerate(delivered, start=1)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    print(f"{len(items)} delivered questions from {run_path.stem} written: {out}")


def _numbered(text: str) -> str:
    return "\n".join(f"L{n:05d} {line}" for n, line in enumerate(text.splitlines(), start=1))


def build_batches(items_path: Path, folder: Path, count: int) -> None:
    items = items_from_jsonl(items_path.read_text(encoding="utf-8"))
    texts = _texts_as_read(DATASET, items, offline_settings())
    by_document: dict[str, list[Item]] = {}
    for item in items:
        by_document.setdefault(item.document, []).append(item)
    # Greedy split by text length, longest documents first.
    loads = [0] * count
    batches: list[list[str]] = [[] for _ in range(count)]
    for document in sorted(by_document, key=lambda d: -len(texts[d])):
        target = loads.index(min(loads))
        batches[target].append(document)
        loads[target] += len(texts[document])
    folder.mkdir(parents=True, exist_ok=True)
    for index, documents in enumerate(batches, start=1):
        payload = {
            "batch": index,
            "documents": [
                {
                    "document": document,
                    "items": [item.blind() for item in by_document[document]],
                    "text": _numbered(texts[document]),
                }
                for document in sorted(documents)
            ],
        }
        path = folder / f"batch-{index}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        n = sum(len(by_document[d]) for d in documents)
        print(f"{path}: {len(documents)} documents, {n} items, {loads[index - 1]} characters")


def build_final(items_path: Path, files: list[Path], out: Path) -> None:
    items = items_from_jsonl(items_path.read_text(encoding="utf-8"))
    primary, second = (json.loads(p.read_text(encoding="utf-8")) for p in files[:2])
    arbitrated = (
        json.loads(files[2].read_text(encoding="utf-8")) if len(files) > 2 else {"labels": {}}
    )
    disputed = disputed_items(items, primary, second)
    print(f"disputed ({len(disputed)}): {', '.join(disputed)}")
    labels = reference_labels(items, primary, second, arbitrated)
    result = {
        "benchmark": DATASET,
        "annotator": "référence LLM (Claude, arbitrée)",
        "rule": "evals.bench.annotate.reference_labels",
        "labels": labels,
    }
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(labels)}/{len(items)} items in the reference: {out}")


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "items":
        build_items(Path(args[0]), Path(args[1]))
    elif command == "batches":
        build_batches(Path(args[0]), Path(args[1]), int(args[2]))
    elif command == "final":
        build_final(Path(args[0]), [Path(a) for a in args[1:-1]], Path(args[-1]))
    else:
        raise SystemExit(f"unknown command {command!r}")
