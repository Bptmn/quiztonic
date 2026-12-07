"""Numbers behind the exit gates of docs/research/quality-phase.md. Free, offline.

1. Exact binomial bounds (Clopper-Pearson, one-sided 95 %) and pass probabilities for the
   defect gates, Wilson intervals with a design effect of 2 for the run-level rates (questions
   of one document are correlated: docs/research/benchmark-strategy.md section 4.3).
2. The verifier on the easy single-answer questions of the annotation reference (bench-v1
   components/verifier, labels-final.json): good questions kept, by outcome. The reference
   draws accepted and rejected questions in equal shares, so these are not natural rates.
3. Easy single-answer first attempts in stored runs: first-pass rejections and their codes.
4. Option lengths of the delivered single-answer questions: how often the key is the longest
   option, against chance with ties counted, and how often a conspicuously longer option (at
   least 10 characters and 10 % longer than every other, ``key_length_cue``) is the key.

Usage: PYTHONPATH=. uv run python docs/research/scripts/quality_phase_stats.py [run.json ...]
"""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from evals.bench.annotate import human_defect, items_from_jsonl, verifier_outcome
from evals.bench.stats import wilson

VERIFIER = Path("evals/datasets/bench-v1/components/verifier")
RUNS = Path("evals/results/bench-v1/runs")
DEFAULT_RUNS = ("2026-12-04_dev_f6d0da0a_nojudge-2", "2026-12-04_dev_f6d0da0a_nojudge-3")


def binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def upper_bound(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided Clopper-Pearson upper bound of a rate observed k times out of n."""
    low, high = 0.0, 1.0
    for _ in range(100):
        mid = (low + high) / 2
        low, high = (mid, high) if binom_cdf(k, n, mid) > alpha else (low, mid)
    return high


def pct(value: float) -> str:
    return f"{value * 100:.1f} %"


def gates() -> None:
    print("## Defect gates: upper bound (one-sided 95 %) after k defects in n questions")
    for n in (100, 182, 364):
        bounds = ", ".join(f"{k}: {pct(upper_bound(k, n))}" for k in range(9))
        print(f"n={n}: {bounds}")
    print("\n## P(pass) of 'at most K defects in n' for a true defect rate p")
    for n, k in ((100, 1), (182, 5), (364, 9)):
        rates = (0.01, 0.02, 0.03, 0.05)
        chances = ", ".join(f"p={p:.0%}: {binom_cdf(k, n, p):.2f}" for p in rates)
        print(f"n={n}, K={k} (bound {pct(upper_bound(k, n))}): {chances}")
    print("\n## Run-level rates, Wilson 95 % with a design effect of 2 (182 questions -> 91)")
    for name, rate in (("delivery", 1.0), ("delivery", 0.99), ("first pass", 0.12),
                       ("first pass", 0.15), ("guessed", 0.74)):  # fmt: skip
        low, high = wilson(round(rate * 91), 91)
        print(f"{name} {rate:.0%}: {pct(low)} to {pct(high)}")
    for x in (5, 7, 8):
        low, high = wilson(x, 20)
        print(f"guessed on invented-fact documents, {x}/20: {pct(low)} to {pct(high)}")
    for x in (15, 21, 24):
        low, high = wilson(x, 60)
        print(f"guessed on invented-fact documents, {x}/60: {pct(low)} to {pct(high)}")


def _difficulty(item: Any, runs: dict[str, Any]) -> str | None:
    run = runs.setdefault(item.run, json.loads((RUNS / f"{item.run}.json").read_text()))
    slot = item.slot.split("#")[0]
    for document in run["report"]["documents"]:
        if document["id"] != item.document:
            continue
        for record in [*document["slots"], *document["questions"]]:
            if record["id"] == slot:
                return str(record["difficulty"])
    return None


def reference() -> None:
    items = items_from_jsonl((VERIFIER / "items-human.jsonl").read_text(encoding="utf-8"))
    items += items_from_jsonl((VERIFIER / "items-llm.jsonl").read_text(encoding="utf-8"))
    labels = json.loads((VERIFIER / "labels-final.json").read_text(encoding="utf-8"))["labels"]
    runs: dict[str, Any] = {}
    groups: dict[tuple[str | None, str], Counter[str]] = defaultdict(Counter)
    for item in items:
        label = labels.get(item.item)
        defect = human_defect(item, label) if label else None
        if defect is None:
            continue
        group = groups[(_difficulty(item, runs), item.type)]
        group["labelled"] += 1
        group["defects"] += defect
        group[f"{'defect' if defect else 'good'}:{verifier_outcome(item)}"] += 1
    print("\n## Annotation reference: good questions kept by the verifier (rule b, no blind check)")
    for (difficulty, kind), counts in sorted(groups.items(), key=str):
        good = counts["labelled"] - counts["defects"]
        kept = counts["good:delivered"] + counts["good:rule_b"]
        low, high = wilson(kept, good) if good else (math.nan, math.nan)
        interval = f"{pct(low)} to {pct(high)}"
        print(f"{difficulty} {kind}: {dict(counts)}; kept {kept}/{good} ({interval})")


def first_attempts(stems: list[str]) -> None:
    print("\n## Easy single-answer first attempts in stored runs")
    for stem in stems:
        path = Path(stem) if stem.endswith(".json") else RUNS / f"{stem}.json"
        report = json.loads(path.read_text(encoding="utf-8"))["report"]
        tried = rejected = 0
        codes: Counter[str] = Counter()
        for document in report["documents"]:
            for slot in document["slots"]:
                easy = slot["difficulty"] == "easy" and slot["type"] == "single"
                if slot["replacement_of"] is not None or slot["attempts"] == 0 or not easy:
                    continue
                tried += 1
                first = slot["history"][0] if slot["history"] else None
                if first is not None and first["attempt"] == 1:
                    rejected += 1
                    codes.update(failure["code"] for failure in first["failures"])
        print(f"{path.stem}: {rejected}/{tried} rejected at the first attempt; {dict(codes)}")


def option_lengths(stems: list[str]) -> None:
    print("\n## Option lengths of delivered single-answer questions")
    for stem in stems:
        path = Path(stem) if stem.endswith(".json") else RUNS / f"{stem}.json"
        report = json.loads(path.read_text(encoding="utf-8"))["report"]
        n = longest = unique = unique_key = outliers = outlier_key = 0
        chance = 0.0
        for document in report["documents"]:
            for question in document["questions"]:
                if len(question["correct_indices"]) != 1:
                    continue
                lengths = [len(" ".join(option.split())) for option in question["options"]]
                key = question["correct_indices"][0]
                n += 1
                top = max(lengths)
                longest += lengths[key] == top
                chance += lengths.count(top) / len(lengths)
                if lengths.count(top) == 1:
                    unique += 1
                    unique_key += lengths[key] == top
                ordered = sorted(lengths, reverse=True)
                if ordered[0] - ordered[1] >= 10 and ordered[0] >= 1.1 * ordered[1]:
                    outliers += 1
                    outlier_key += lengths.index(ordered[0]) == key
        print(
            f"{path.stem}: {n} questions; key longest (ties) {longest} ({longest / n:.0%}), "
            f"chance {chance:.1f} ({chance / n:.0%}); unique longest {unique}, key {unique_key} "
            f"({unique_key / max(unique, 1):.0%}, chance 25 %); conspicuous option {outliers}, "
            f"key {outlier_key}"
        )


if __name__ == "__main__":
    gates()
    reference()
    first_attempts(sys.argv[1:] or list(DEFAULT_RUNS))
    option_lengths(sys.argv[1:] or list(DEFAULT_RUNS))
