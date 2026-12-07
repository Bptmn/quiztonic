"""Widened quotes on the delivered questions of the citation-support reference (free, offline).

docs/research/citation-support.md §6. Applies ``generation.quotes.sentence_span`` to the stored
citations of the 268 labelled questions (``levels-reference/hard`` and ``medium-mixed``), prints
quote lengths before and after, and scores the judgments of
``evals/results/bench-v1/components/quote-extension/judgments.json``.

  PYTHONPATH=. uv run python docs/research/scripts/quote_extension.py MODE [DUMP.jsonl]

MODE is ``sentence``, ``sentence_next`` or ``sentence_cut``. DUMP, outside the repository (it holds
document text), receives each question with its quotes before and after, for the annotator.
"""

import json
import statistics
import sys
from pathlib import Path
from typing import Any

from docs.research.scripts.levels_reference import _items, _labels, wrong_key
from evals.bench.manifest import RESULTS_DIR
from evals.replay import read_report, recorded_documents
from evals.runner import DATASETS_DIR
from quiztonic.cli.measure.common import offline_settings
from quiztonic.generation.quotes import QUOTE_EXTENSION_MAX_CHARS, QuoteExtension, sentence_span

COMPONENTS = RESULTS_DIR / "bench-v1" / "components"
REFERENCE = COMPONENTS / "levels-reference"
JUDGMENTS = COMPONENTS / "quote-extension" / "judgments.json"
SETS = (("hard", "hard"), ("medium-mixed", "medium"))


def widened_rows(mode: QuoteExtension) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for folder, level in SETS:
        items = _items(REFERENCE / folder / "items.jsonl")
        labels = _labels(REFERENCE / folder / "labels-final.json")["labels"]
        runs = [
            read_report(RESULTS_DIR / "bench-v1" / "runs" / f"{stem}.json")
            for stem in sorted({item.run for item in items})
        ]
        ids = sorted({item.document for item in items})
        documents = recorded_documents(runs, ids, "bench-v1", offline_settings(), DATASETS_DIR)
        for item in items:
            label = labels.get(item.item)
            if label is None:
                continue
            document = documents[item.document]
            sections = {section.id: section for section in document.sections}
            quotes = []
            for citation in item.citations:
                section = sections[document.passage(citation["passage_id"]).section_id]
                start, end = sentence_span(
                    document.text,
                    citation["char_start"],
                    citation["char_end"],
                    lo=section.start,
                    hi=section.end,
                    mode=mode,
                    max_chars=QUOTE_EXTENSION_MAX_CHARS,
                )
                quotes.append({"before": citation["quote"], "after": document.text[start:end]})
            if wrong_key(item, label):
                status = "wrong_key"
            else:
                status = "good" if label.get("support") == "yes" else "faulty"
            rows.append(
                {
                    "item": item.item,
                    "level": level,
                    "status": status,
                    "stem": item.stem,
                    "options": item.options,
                    "key": item.key,
                    "rationale": label.get("rationale"),
                    "quotes": quotes,
                }
            )
    return rows


def main(mode: QuoteExtension, dump: Path | None) -> None:
    rows = widened_rows(mode)
    if dump is not None:
        dump.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), "utf-8")
    quotes = [q for row in rows for q in row["quotes"]]
    print(f"{mode}, cap {QUOTE_EXTENSION_MAX_CHARS}: {len(rows)} questions, {len(quotes)} quotes")
    for side in ("before", "after"):
        lengths = [len(q[side]) for q in quotes]
        per_question = [sum(len(q[side]) for q in row["quotes"]) for row in rows]
        print(
            f"  {side}: quote median {statistics.median(lengths):.0f}, max {max(lengths)}; "
            f"quotes of a question median {statistics.median(per_question):.0f}"
        )
    print(f"  quotes widened: {sum(q['before'] != q['after'] for q in quotes)}")
    judgments = json.loads(JUDGMENTS.read_text(encoding="utf-8"))
    if mode == "sentence":
        fixed_items = {item for item, verdict in judgments["faulty"].items() if verdict["fixed"]}
    elif mode == "sentence_cut":
        fixed_items = set(judgments["sentence_cut"]["faulty_fixed"])
    else:
        return
    for level in ("hard", "medium"):
        right = [r for r in rows if r["level"] == level and r["status"] != "wrong_key"]
        faulty = [r for r in right if r["status"] == "faulty"]
        fixed = sum(r["item"] in fixed_items for r in faulty)
        after = len(faulty) - fixed
        print(
            f"  {level}: faulty {len(faulty)}/{len(right)} -> {after}/{len(right)} "
            f"({after / len(right):.1%}), fixed {fixed}"
        )


if __name__ == "__main__":
    chosen = sys.argv[1]
    if chosen not in ("sentence", "sentence_next", "sentence_cut"):
        raise SystemExit("MODE is sentence, sentence_next or sentence_cut")
    main(chosen, Path(sys.argv[2]) if len(sys.argv) > 2 else None)  # type: ignore[arg-type]
