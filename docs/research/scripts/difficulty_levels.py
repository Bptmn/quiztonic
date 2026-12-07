"""Free, offline numbers for docs/research/DIFFICULTY_LEVELS.md (DESIGN C-new).

    PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py stored RUN.json...

``stored`` re-reads the documents of recorded quality bench runs exactly as the runs read them
(``evals.replay.recorded_documents``: same text, OCR transcripts replayed) and computes, per
difficulty:

- for delivered questions: the distinct passages behind the key (``answer_passage_count``) and
  the medium rewording feature (``evals.report.reworded``, at most 4 copied words);
- for the rejected first attempt of every initial hard slot: whether the new ``hard_one_passage``
  precheck would refuse it, crossed with why it was refused then (its difficulty, a precheck,
  something else). Accepted first attempts are delivered questions, counted with them.

``ordering`` reads answer-check reports of the hurried reader (``retrieved_passage``) with the
runs they read, and splits the accuracy by difficulty and type, and by whether the retrieved
passage is one the question cites (a hit) or not.

No model call, no network.

    PYTHONPATH=. uv run python docs/research/scripts/difficulty_levels.py ordering ANSWER.json
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from evals.answer import extract_answer_items
from evals.replay import read_reports, recorded_documents
from evals.report import reworded
from quiztonic.cli.measure.common import offline_settings
from quiztonic.generation.checks import answer_passage_count

DATASETS = Path("evals/datasets")
RUNS = Path("evals/results/bench-v1/runs")
PRECHECK_CODES = {
    "citation_not_found",
    "citation_out_of_focus",
    "options_invalid",
    "key_invalid",
    "negated_stem",
    "answer_unsupported",
    "wrong_language",
}


def _pairs(citations: list[dict[str, Any]]) -> list[tuple[str, list[int]]]:
    return [(c["passage_id"], list(c.get("supports_options", []))) for c in citations]


def stored(paths: list[Path]) -> None:
    settings = offline_settings()
    stems, reports = read_reports(paths)
    for stem, (_, report) in zip(stems, reports, strict=True):
        documents = {}
        for doc_report in report.documents:
            try:
                documents |= recorded_documents(
                    [report], [doc_report.id], "bench-v1", settings, DATASETS
                )
            except ValueError as error:
                print(f"  skipped: {error}")
        delivered: dict[str, Counter[str]] = {}
        first: Counter[str] = Counter()
        for doc_report in report.documents:
            if doc_report.id not in documents:
                continue
            document = documents[doc_report.id]
            known = {p.id for p in document.passages}
            for question in doc_report.questions:
                counts = delivered.setdefault(question["difficulty"], Counter())
                n = answer_passage_count(
                    document, _pairs(question["citations"]), question["correct_indices"]
                )
                counts["questions"] += 1
                counts["two_passages"] += n >= 2
                counts["reworded"] += reworded(question)
            for slot in doc_report.slots:
                # Rejected first attempts are in the history; accepted ones are delivered
                # questions, counted above (questions do not name their slot).
                if slot.difficulty != "hard" or slot.replacement_of is not None:
                    continue
                if not slot.history or slot.history[0].attempt != 1:
                    continue
                row = slot.history[0]
                if row.candidate is None:
                    first["call_failed"] += 1
                    continue
                codes = {f["code"] for f in row.failures}
                if "difficulty_matches" in codes:
                    verdict = "refused_difficulty"
                elif codes & PRECHECK_CODES:
                    verdict = "refused_precheck"
                else:
                    verdict = "refused_other"
                citations = row.candidate.get("citations", [])
                key = row.candidate.get("correct_indices", [])
                if any(c["passage_id"] not in known for c in citations):
                    first[f"{verdict}:unknown_passage"] += 1
                    continue
                n = answer_passage_count(document, _pairs(citations), key)
                first[f"{verdict}:{'two' if n >= 2 else 'one'}"] += 1
        print(f"# {stem}")
        for difficulty, counts in delivered.items():
            q = counts["questions"]
            print(
                f"  delivered {difficulty}: {q} questions, two distinct passages "
                f"{counts['two_passages']} ({counts['two_passages'] / q:.0%}), reworded "
                f"{counts['reworded']} ({counts['reworded'] / q:.0%})"
            )
        print("  hard first attempts:", dict(sorted(first.items())))


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval of a proportion."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def ordering(answer_path: Path) -> None:
    """Hurried reader per difficulty, single-answer questions only.

    With ``options_only`` in the same report, the reading measure is the share solved with the
    retrieved passage among the questions the same model does not guess without the document:
    general knowledge solves many questions whatever their level, so the raw rate does not order
    the levels.
    """
    answer = json.loads(answer_path.read_text(encoding="utf-8"))
    runs = [RUNS / f"{source}.json" for source in answer["sources"]]
    _, reports = read_reports(runs)
    items = extract_answer_items(reports)
    calls: dict[int, dict[str, Any]] = {}
    for outcome in answer["outcomes"]:
        if outcome["correct"] is not None:
            calls.setdefault(outcome["item_index"], {})[outcome["condition"]] = outcome
    table: dict[str, Counter[str]] = {}
    for index, by_condition in calls.items():
        item = items[index]
        read = by_condition.get("retrieved_passage")
        if item.type != "single" or read is None:
            continue
        row = table.setdefault(item.difficulty, Counter())
        row["n"] += 1
        row["read"] += read["correct"]
        row["hit"] += read["passage_id"] in item.cited_passage_ids
        guess = by_condition.get("options_only")
        if guess is not None:
            row["guess_n"] += 1
            row["guessed"] += guess["correct"]
            if not guess["correct"]:
                row["unguessed"] += 1
                row["read_unguessed"] += read["correct"]
    print(f"# {answer_path.stem} ({', '.join(answer['sources'])}), single-answer questions")
    for difficulty in ("easy", "medium", "hard"):
        row = table.get(difficulty)
        if row is None:
            continue
        n = row["n"]
        line = (
            f"  {difficulty:6} {n:3}: with the passage {row['read'] / n:.0%}, "
            f"it is a cited one {row['hit'] / n:.0%}"
        )
        if row["guess_n"]:
            m, k = row["unguessed"], row["read_unguessed"]
            low, high = wilson(k, m)
            line += (
                f"; guessed without it {row['guessed'] / row['guess_n']:.0%}; not guessed {m}, "
                f"solved with the passage {k}/{m} = {k / max(m, 1):.0%} [{low:.0%} ; {high:.0%}]"
            )
        print(line)


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "stored":
        stored([Path(a) for a in args])
    elif command == "ordering":
        for a in args:
            ordering(Path(a))
    else:
        raise SystemExit(f"unknown command {command!r}")
