"""Items and blind batches for the model reference of one easy-single run
(docs/research/quality-phase.md §4).

1. ``items``: every delivered question of the run becomes an annotation item
   (``evals.bench.annotate.Item``, ids ``es-0001``... or another PREFIX), written as JSONL next to
   the labels.
   Items carry the key and are never shown to an annotator.
2. ``batches``: blind batches for the Claude annotators, outside the repository: per batch, the
   blind items (``Item.blind``: no key, no verdict) and each document's text as the run read it,
   with numbered lines (``L00001``) for the rationales. Never commit them: they hold the text.
3. ``final``: the reference from the Claude, Mistral and arbitration label files
   (``reference_labels``), plus the disputed items when no arbitration file is given yet.
4. ``rejected``: the first attempts the LLM verifier rejected in one or more runs (ids
   ``esr-0001``...), to measure how many sound questions it turns down
   (docs/research/quality-phase.md §5, point 3). Precheck rejections never reached the verifier and
   are left out.

Usage (free, offline):
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py items \
      RUN.json OUT.jsonl [PREFIX]
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py batches ITEMS.jsonl DIR N
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py final ITEMS.jsonl \
      CLAUDE.json MISTRAL.json [ARBITRATION.json] OUT.json
  PYTHONPATH=. uv run python docs/research/scripts/easy_reference_items.py rejected \
      RUN.json [RUN.json ...] OUT.jsonl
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
# Every criterion of the LLM verifier (docs/verification.md#llm-verifier), wider than
# ``VERIFIER_CODES``.
LLM_VERIFIER_CODES = frozenset(
    {"key_exact", "answer_unsupported", "distractors_plausible", "difficulty_matches",
     "self_contained"}
)  # fmt: skip


def build_items(run_path: Path, out: Path, prefix: str = "es") -> None:
    bench = load_bench(DATASET)
    splits = {d.id: d.split for d in bench.manifest.documents}
    run = load_run(run_path)
    delivered = [i for i in _candidates(run, run_path.stem, splits) if i.accepted]
    items = [replace(item, item=f"{prefix}-{n:04d}") for n, item in enumerate(delivered, start=1)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    print(f"{len(items)} delivered questions from {run_path.stem} written: {out}")


def build_rejected(run_paths: list[Path], out: Path) -> None:
    """First attempts of original slots that the LLM verifier rejected, from every run given."""
    bench = load_bench(DATASET)
    splits = {d.id: d.split for d in bench.manifest.documents}
    found: list[Item] = []
    for run_path in run_paths:
        run = load_run(run_path)
        for doc in run.report.documents:
            for slot in doc.slots:
                if slot.replacement_of is not None or not slot.history:
                    continue
                row = slot.history[0]
                codes = sorted({f["code"] for f in row.failures})
                if row.attempt != 1 or row.candidate is None:
                    continue
                if not LLM_VERIFIER_CODES & set(codes):
                    continue
                c = row.candidate
                item = Item(
                    item="", document=doc.id, split=splits.get(doc.id, "?"),
                    language=doc.language, run=run_path.stem, slot=f"{slot.id}#1",
                    type=slot.type, stem=c["stem"], options=c["options"],
                    key=c["correct_indices"], citations=c.get("citations", []),
                    accepted=False, codes=codes,
                )  # fmt: skip
                found.append(item)
    items = [replace(item, item=f"esr-{n:04d}") for n, item in enumerate(found, start=1)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(items_to_jsonl(items), encoding="utf-8")
    documents = len({i.document for i in items})
    print(f"{len(items)} rejected first attempts on {documents} documents written: {out}")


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
        build_items(Path(args[0]), Path(args[1]), *args[2:3])
    elif command == "batches":
        build_batches(Path(args[0]), Path(args[1]), int(args[2]))
    elif command == "rejected":
        build_rejected([Path(a) for a in args[:-1]], Path(args[-1]))
    elif command == "final":
        build_final(Path(args[0]), [Path(a) for a in args[1:-1]], Path(args[-1]))
    else:
        raise SystemExit(f"unknown command {command!r}")
