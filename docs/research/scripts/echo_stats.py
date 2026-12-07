"""Does an echo between the stem and the key explain why easy questions can be guessed?

docs/research/quality-phase.md §4.7. Two commands:

1. ``similarities`` (paid, a fraction of a cent): for every delivered question of the given runs,
   in the answer check's item order (``evals.answer.extract_answer_items``), the cosine between the
   stem and each option with the product's embedding model, and the content words they share
   (accent-folded, stopwords out, 5-letter prefixes). Writes one JSON line per question; the
   vectors themselves are not kept.
2. ``analyze`` (free, offline): joins those lines with the answer-check reports of the same runs
   (options only, shuffled per item: the chosen option is mapped back to the run's order) and
   prints, per group of documents, how often the key is the option closest to the stem, how often
   the guesser picks the closest option, and how much of the guessing the echo accounts for. The
   first report of each run feeds these figures (the decision rule was fixed on it); when a run
   has a second report (another ``--seed``, so another option order), the command also prints
   how many questions are guessed both times, once or never: chance alone guesses a question
   twice 1 time in 16.

Usage:
  LANGSMITH_TRACING=false uv run --env-file .env python docs/research/scripts/echo_stats.py \
      similarities OUT.jsonl RUN.json [RUN.json ...]
  PYTHONPATH=. uv run python docs/research/scripts/echo_stats.py analyze SIMS.jsonl \
      ANSWER.json [ANSWER.json ...]
"""

import asyncio
import json
import math
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from evals.answer import AnswerItem, extract_answer_items, shuffle_item
from evals.replay import read_reports

RUNS = Path("evals/results/bench-v1/runs")
CHANCE = 0.25
Z95 = 1.959964
# Questions of one document are correlated (docs/research/benchmark-strategy.md §4.3).
DESIGN_EFFECT = 2.0

_STOPWORD_TEXT = """
    a au aux avec ce ces cet cette dans de des du elle elles en est et etre il ils la le les leur
    leurs lui mais meme ne ni nous on ou par pas pour plus qu que quel quelle quelles quels qui sa
    sans se ses son sont sur ta te tes ton tous tout toute toutes tres un une vos votre vous ont
    ete etait sont avait fait faire selon lors apres avant entre comme dont ainsi aussi donc
    the of and to in is was were are be been by for from with as at on an or that this which who
    whom whose what when where why how its it his her their they them than then into not no
    does did do has have had what which according document text passage
"""
STOPWORDS = frozenset(_STOPWORD_TEXT.split())


def content_words(text: str) -> set[str]:
    """Accent-folded content words of ``text``, cut to their first five letters."""
    folded = unicodedata.normalize("NFKD", text.lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    words = re.findall(r"[a-z0-9]+", folded)
    return {w[:5] for w in words if len(w) >= 3 and w not in STOPWORDS}


def _group(document_id: str) -> str:
    if document_id.startswith("fiction-"):
        return "fiction"
    if document_id.startswith("mini-"):
        return "mini"
    return "other"


async def _embed(texts: list[str]) -> tuple[list[list[float]], float]:
    from quiztonic.cli.measure.common import eval_settings
    from quiztonic.llm.costs import CostTracker
    from quiztonic.wiring import open_wiring

    settings = eval_settings()
    tracker = CostTracker()
    async with open_wiring(settings) as wiring:
        vectors = await wiring.embeddings.with_tracker(tracker).aembed_documents(texts)
    return vectors, tracker.breakdown().total_usd


def similarities(out: Path, run_paths: list[Path]) -> None:
    items: list[tuple[str, int, AnswerItem]] = []
    for path in run_paths:
        _, reports = read_reports([path])
        items += [(path.stem, i, item) for i, item in enumerate(extract_answer_items(reports))]
    texts = sorted({t for _, _, item in items for t in (item.stem, *item.options)})
    vectors, spent = asyncio.run(_embed(texts))
    unit = {t: np.asarray(v) / np.linalg.norm(v) for t, v in zip(texts, vectors, strict=True)}
    with out.open("w", encoding="utf-8") as handle:
        for source, index, item in items:
            stem_words = content_words(item.stem)
            row = {
                "source": source,
                "item_index": index,
                "document": item.document_id,
                "type": item.type,
                "stem": item.stem,
                "options": item.options,
                "correct_indices": item.correct_indices,
                "cosine": [round(float(unit[item.stem] @ unit[o]), 4) for o in item.options],
                "shared_words": [len(stem_words & content_words(o)) for o in item.options],
            }
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(items)} questions, {len(texts)} distinct texts, spent {spent:.5f} USD: {out}")


def _closest(values: list[float]) -> int | None:
    """Index of the strictly highest value, or None on a tie."""
    top = max(values)
    best = [i for i, v in enumerate(values) if v == top]
    return best[0] if len(best) == 1 else None


def _wilson(k: float, n: float) -> tuple[float, float]:
    """Wilson interval with the design effect (counts divided by it)."""
    if n == 0:
        return 0.0, 1.0
    k, n = k / DESIGN_EFFECT, n / DESIGN_EFFECT
    p = k / n
    denominator = 1 + Z95 * Z95 / n
    centre = (p + Z95 * Z95 / (2 * n)) / denominator
    half = Z95 / denominator * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Fisher exact test on [[a, b], [c, d]]: tables at most as likely as the observed one."""
    row1, col1, n = a + b, a + c, a + b + c + d

    def p_of(x: int) -> float:
        return math.comb(col1, x) * math.comb(n - col1, row1 - x) / math.comb(n, row1)

    observed = p_of(a)
    low, high = max(0, row1 + col1 - n), min(row1, col1)
    return min(1.0, sum(p_of(x) for x in range(low, high + 1) if p_of(x) <= observed * 1.0000001))


def _rows(sims: Path, answer_paths: list[Path]) -> list[dict[str, Any]]:
    by_key = {
        (r["source"], r["item_index"]): r
        for r in (json.loads(line) for line in sims.read_text(encoding="utf-8").splitlines())
    }
    rows = []
    for path in answer_paths:
        report = json.loads(path.read_text(encoding="utf-8"))
        (source,) = report["sources"]
        for outcome in report["outcomes"]:
            if outcome["condition"] != "options_only" or outcome["correct"] is None:
                continue
            row = by_key[(source, outcome["item_index"])]
            if row["type"] != "single":
                continue
            item = AnswerItem(
                source=source,
                document_id=row["document"],
                difficulty="easy",
                type="single",
                stem=row["stem"],
                options=row["options"],
                correct_indices=row["correct_indices"],
                cited_passage_ids=[],
            )
            order_options, _ = shuffle_item(item, outcome["item_index"], seed=report["seed"])
            chosen = [  # an out-of-range answer is wrong and maps to no option
                row["options"].index(order_options[i])
                for i in outcome["chosen"]
                if 0 <= i < len(order_options)
            ]
            rows.append({**row, "guessed": outcome["correct"], "chosen": chosen})
    return rows


def _report(name: str, rows: list[dict[str, Any]], signal: str) -> None:
    n = len(rows)
    if n == 0:
        return
    key_top = [r for r in rows if _closest(r[signal]) == r["correct_indices"][0]]
    rest = [r for r in rows if r not in key_top]
    guessed = sum(r["guessed"] for r in rows)
    g_top = sum(r["guessed"] for r in key_top)
    g_rest = sum(r["guessed"] for r in rest)
    single_choice = [r for r in rows if len(r["chosen"]) == 1]
    chose_top = sum(_closest(r[signal]) == r["chosen"][0] for r in single_choice)
    wrong = [r for r in single_choice if not r["guessed"]]
    wrong_top = sum(_closest(r[signal]) == r["chosen"][0] for r in wrong)
    lo, hi = _wilson(len(key_top), n)
    excess = guessed - CHANCE * n
    excess_rest = g_rest - CHANCE * len(rest)
    p = fisher_two_sided(g_top, len(key_top) - g_top, g_rest, len(rest) - g_rest)
    rate = lambda k, m: f"{k}/{m} ({k / m:.0%})" if m else "0/0"  # noqa: E731
    print(f"  [{name}] {signal}: {n} questions, guessed {rate(guessed, n)}")
    print(f"    key closest to the stem: {rate(len(key_top), n)}, Wilson {lo:.0%}-{hi:.0%}")
    print(
        f"    guessed when key closest {rate(g_top, len(key_top))}, otherwise "
        f"{rate(g_rest, len(rest))}; Fisher p = {p:.3f}"
    )
    share = 1 - excess_rest / excess if excess > 0 else float("nan")
    print(
        f"    excess over chance {excess:.1f}, left on the others {excess_rest:.1f}: "
        f"echo accounts for {share:.0%}"
    )
    print(
        f"    guesser picks the closest option {rate(chose_top, len(single_choice))}; "
        f"when wrong {rate(wrong_top, len(wrong))}"
    )


def _margins(rows: list[dict[str, Any]]) -> None:
    """What a precheck rejecting a key much closer to the stem than every distractor would hit."""
    print("  precheck simulation (cosine margin of the key over the closest distractor):")
    for threshold in (0.02, 0.05, 0.08, 0.10, 0.15):
        flagged = [
            r
            for r in rows
            if r["cosine"][r["correct_indices"][0]]
            - max(c for i, c in enumerate(r["cosine"]) if i != r["correct_indices"][0])
            >= threshold
        ]
        fiction = [r for r in flagged if _group(r["document"]) == "fiction"]
        fiction_all = [r for r in rows if _group(r["document"]) == "fiction"]
        g_f = sum(r["guessed"] for r in fiction)
        print(
            f"    margin >= {threshold:.2f}: {len(flagged)}/{len(rows)} questions flagged "
            f"({len(flagged) / len(rows):.0%}); fiction {len(fiction)}/{len(fiction_all)}, "
            f"guessed {g_f}/{len(fiction)}"
        )


def _stability(sims: Path, answer_paths: list[Path]) -> None:
    by_question: dict[tuple[str, int], list[bool]] = defaultdict(list)
    groups: dict[tuple[str, int], str] = {}
    for path in answer_paths:
        for row in _rows(sims, [path]):
            by_question[(row["source"], row["item_index"])].append(row["guessed"])
            groups[(row["source"], row["item_index"])] = _group(row["document"])
    twice = {q: v for q, v in by_question.items() if len(v) == 2}
    if not twice:
        return
    print("== guessed with two option orders (chance: both 6 %, once 38 %, never 56 %)")
    for name in ("fiction", "mini", "other"):
        counts = [sum(v) for q, v in twice.items() if groups[q] == name]
        if counts:
            n = len(counts)
            print(
                f"  [{name}] {n} questions: both {counts.count(2)} ({counts.count(2) / n:.0%}), "
                f"once {counts.count(1)}, never {counts.count(0)}"
            )


def analyze(sims: Path, answer_paths: list[Path]) -> None:
    firsts: dict[str, Path] = {}
    for path in answer_paths:
        (source,) = json.loads(path.read_text(encoding="utf-8"))["sources"]
        firsts.setdefault(source, path)
    rows = _rows(sims, list(firsts.values()))
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[_group(row["document"])].append(row)
    for signal in ("cosine", "shared_words"):
        print(f"== {signal}")
        for name in ("fiction", "mini", "other"):
            _report(name, groups[name], signal)
        for source in sorted({r["source"] for r in rows}):
            _report(
                f"fiction, {source}",
                [r for r in groups["fiction"] if r["source"] == source],
                signal,
            )
    _margins(rows)
    _stability(sims, answer_paths)


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "similarities":
        similarities(Path(args[0]), [Path(a) for a in args[1:]])
    elif command == "analyze":
        analyze(Path(args[0]), [Path(a) for a in args[1:]])
    else:
        raise SystemExit(f"unknown command {command!r}")
