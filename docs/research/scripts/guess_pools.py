"""Build answer-check inputs from the candidates a recorded benchmark run rejected.

`quiztonic answer-check` reads the delivered questions of a run report. This script writes a
report of the same shape whose questions are the rejected candidates of one or more runs, plus a
sidecar JSON giving, for each question in extraction order, its run, document, slot, attempt and
rejection category. Citations are cut to the first one, so answer-check makes no single-passage
call: only the options-only condition is measured.

Usage (free; the answer check that follows is paid):

    uv run python docs/research/scripts/guess_pools.py \
        --run evals/results/bench-v1/runs/2026-12-03_full_4627ea8a_nojudge.json \
        --out <dir>/rejected_candidates.json
    uv run --env-file <main checkout>/.env quiztonic answer-check --suite bench-v1 \
        --from <dir>/rejected_candidates.json --model openai/gpt-oss-120b --budget-usd 0.08 \
        --out <dir>
"""

import argparse
import json
import re
from pathlib import Path
from typing import Any

DISAGREES = re.compile(r"disagrees on options")
UNDETERMINED = re.compile(r"not determinable")
PRECHECKS = {"citation_not_found", "key_invalid", "self_contained", "timeout", "duplicate"}


def category(failures: list[dict[str, str]]) -> str:
    """One label per rejected attempt, from its failure codes and the key_exact detail."""
    codes = {f["code"] for f in failures}
    if codes & PRECHECKS:
        return "precheck"
    key = [f["detail"] for f in failures if f["code"] == "key_exact"]
    if key and any(DISAGREES.search(d) for d in key):
        return "key_contested"
    if key and all(UNDETERMINED.search(d) for d in key):
        return (
            "undetermined_only"
            if codes <= {"key_exact", "distractors_plausible"}
            else ("undetermined_and_difficulty")
        )
    if codes == {"difficulty_matches"}:
        return "difficulty_only"
    if codes == {"distractors_plausible"}:
        return "distractors_only"
    return "other"


def build(runs: list[Path]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    base: dict[str, Any] | None = None
    documents: list[dict[str, Any]] = []
    meta: list[dict[str, Any]] = []
    for path in runs:
        wrapper = json.loads(path.read_text(encoding="utf-8"))
        report = wrapper["report"]
        if base is None:
            base = wrapper
        for document in report["documents"]:
            questions = []
            for slot in document["slots"]:
                for row in slot["history"]:
                    candidate = row["candidate"]
                    if candidate is None or len(candidate.get("options", [])) != 4:
                        continue
                    first = candidate["citations"][:1]
                    questions.append(
                        {
                            "id": f"{slot['id']}-a{row['attempt']}",
                            "type": candidate["type"],
                            "difficulty": slot["difficulty"],
                            "stem": candidate["stem"],
                            "options": candidate["options"],
                            "correct_indices": candidate["correct_indices"],
                            "explanation": candidate.get("explanation", ""),
                            "citations": [{"passage_id": c["passage_id"]} for c in first],
                        }
                    )
                    meta.append(
                        {
                            "run": path.stem,
                            "document": document["id"],
                            "slot": slot["id"],
                            "attempt": row["attempt"],
                            "category": category(row["failures"]),
                            "codes": sorted({f["code"] for f in row["failures"]}),
                        }
                    )
            documents.append({**document, "questions": questions})
    if base is None:
        raise ValueError("no run given")
    report = {**base["report"], "documents": documents}
    return {**base, "report": report}, meta


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report, meta = build(args.run)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    sidecar = args.out.with_name(args.out.stem + ".meta.json")
    sidecar.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    counts: dict[str, int] = {}
    for row in meta:
        counts[row["category"]] = counts.get(row["category"], 0) + 1
    print(f"{len(meta)} rejected candidates -> {args.out}; by category: {counts}")


if __name__ == "__main__":
    main()
