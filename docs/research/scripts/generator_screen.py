"""Guessability on the screening subset, from stored answer checks (free, no model call).

Restricts `answer-check` reports to the six `screen` documents (C-60): every outcome's
`item_index` points into the delivered questions of the run it read, rebuilt here with
`evals.answer.extract_answer_items`. Prints, per answer check, the options-only guessability
(all, single, multiple, per difficulty) with a Wilson 95 % interval, the share of single
questions whose key is the longest option, and for hard two-passage questions the necessity
indicators (`single_passage` + `cited_passages`, C-48). Then the noise: the gap in screen
guessability between answer checks of identical-config runs.
Figures in evals/results/bench-v1/GENERATOR_SCREEN.md.
Usage: PYTHONPATH=. uv run python docs/research/scripts/generator_screen.py [STEM=LABEL ...]
"""

import json
import math
import sys
from itertools import combinations
from pathlib import Path

from evals.answer import AnswerItem, AnswerOutcome, answer_metrics, extract_answer_items
from evals.bench.run import load_run
from evals.bench.subsets import SCREEN, get_subset

RESULTS = Path("evals/results/bench-v1")
SCREEN_DOCS = set(get_subset(SCREEN).documents)
# Answer checks (gpt-oss-120b, options only, seed 0) of identical-config dev runs: the gaps
# between two of them, restricted to screen, measure the noise of a screen guessability figure.
NOISE_GROUPS = {
    "4627ea8a": ["084bec91", "c3522c31"],
    "243cce92": ["d495145a", "e5dd0a9c", "44e2c9e6"],
    "f6d0da0a easy-single": ["44cf8c2e", "4da7f586"],
}


def _answer_file(stem: str) -> Path:
    hits = sorted(
        p
        for p in RESULTS.rglob(f"*answer_openai-gpt-oss-120b_{stem}*.json")
        if json.loads(p.read_text())["seed"] == 0
    )
    if not hits:
        raise FileNotFoundError(stem)
    return hits[0]


def _items(sources: list[str]) -> list[AnswerItem]:
    reports = [(s, load_run(RESULTS / "runs" / f"{s}.json").report) for s in sources]
    return extract_answer_items(reports)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    z, p = 1.96, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)


def screen_view(stem: str) -> tuple[list[AnswerItem], list[AnswerOutcome]]:
    raw = json.loads(_answer_file(stem).read_text())
    items = _items(raw["sources"])
    outcomes = [AnswerOutcome.model_validate(o) for o in raw["outcomes"]]
    kept = [o for o in outcomes if items[o.item_index].document_id in SCREEN_DOCS]
    return items, kept


def guessability(stem: str) -> tuple[int, int]:
    _, outcomes = screen_view(stem)
    judged = [o for o in outcomes if o.condition == "options_only" and o.correct is not None]
    return sum(bool(o.correct) for o in judged), len(judged)


def describe(stem: str, label: str) -> None:
    items, outcomes = screen_view(stem)
    m = answer_metrics(items, outcomes)
    t = m.options_only
    lo, hi = wilson(t.correct, t.total)
    print(f"\n{label} ({stem}): guessable {t.correct}/{t.total} = {t.correct / t.total:.1%}"
          f" [{lo:.1%}, {hi:.1%}], errors {m.errors}")  # fmt: skip
    for name, tally in [*m.by_type.items(), *m.by_difficulty.items()]:
        print(f"  {name}: {tally.correct}/{tally.total}")
    asked = {o.item_index for o in outcomes if o.condition == "options_only"}
    singles = [items[i] for i in asked if items[i].type == "single"]
    longest = sum(
        len(it.options[it.correct_indices[0]]) == max(len(o) for o in it.options) for it in singles
    )
    print(f"  key is the longest option (single, ties): {longest}/{len(singles)}")
    by_doc: dict[str, list[bool]] = {}
    for o in outcomes:
        if o.condition == "options_only" and o.correct is not None:
            by_doc.setdefault(items[o.item_index].document_id, []).append(bool(o.correct))
    print("  per document: " + ", ".join(
        f"{d.split('-', 2)[-1]} {sum(v)}/{len(v)}" for d, v in sorted(by_doc.items())))  # fmt: skip
    if m.single_passage_questions:
        print(f"  hard two-passage questions {m.single_passage_questions}: solved with one "
              f"passage {m.single_passage_solved}; with all cited passages "
              f"{m.cited_passages.correct}/{m.cited_passages.total}; each passage needed "
              f"{m.necessity_each_needed}/{m.necessity_judged}")  # fmt: skip


def noise() -> None:
    print("\nNoise: screen guessability gaps between identical-config runs")
    gaps = []
    for group, stems in NOISE_GROUPS.items():
        rates = {s: guessability(s) for s in stems}
        for a, b in combinations(stems, 2):
            (ka, na), (kb, nb) = rates[a], rates[b]
            gap = ka / na - kb / nb
            gaps.append(gap)
            print(f"  {group}: {ka}/{na} vs {kb}/{nb}: {gap * 100:+.1f} pts")
    rms = math.sqrt(sum(g * g for g in gaps) / len(gaps))
    mean = sum(map(abs, gaps)) / len(gaps) * 100
    print(f"  {len(gaps)} pairs: mean |gap| {mean:.1f} pts, max {max(map(abs, gaps)) * 100:.1f},"
          f" rms {rms * 100:.1f} (95 % ≈ ±{1.96 * rms * 100:.0f})")  # fmt: skip


def main() -> None:
    for arg in sys.argv[1:]:
        stem, _, label = arg.partition("=")
        describe(stem, label or stem)
    noise()


if __name__ == "__main__":
    main()
