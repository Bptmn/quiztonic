"""The two indicators of the easy definition (docs/research/quality-phase.md §2.3), on stored runs.
Free, offline.

1. ``anchoring OUT.jsonl RUN.json [RUN.json ...]``: the anchoring score of every delivered question
   (``evals.anchoring``), written one JSON line per question, then summarised per run and per
   difficulty: share anchored (score >= 0.5), share fully anchored (score = 1), and, for a run with
   several difficulties, easy against medium (Fisher exact test).
2. ``reference``: anchoring on the questions of the three model-reference sets (easy-single r1,
   the lever sample, the verifier reference) against their defect labels.
3. ``sentence-items OUT.json BUDGET_USD`` (paid, about 0.02 $): the ``cited_sentence`` condition of
   ``answer-check`` on the verifier reference items, rejected ones included (``answer-check`` reads
   delivered questions only): gpt-oss-120b sees the stem, the options shuffled with seed 0 and the
   item's quotes. Needs the API key: ``LANGSMITH_TRACING=false uv run --env-file .env``.
4. ``sentence ITEMS.json ANSWER.json [ANSWER.json ...]``: the ``cited_sentence`` outcomes of
   ``answer-check`` reports, per difficulty, joined with anchoring and with the reference labels
   (delivered questions through the reports, the verifier reference through ``ITEMS.json``).
   Default-condition reports of the same runs, when given, add the questions the model does not
   guess without the document: there, answering with the quote shows the quote carries the answer.

Usage: ``PYTHONPATH=. uv run python docs/research/scripts/easy_indicators.py <command> ...``
"""

import asyncio
import json
import math
import sys
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from evals.anchoring import ANCHORED, question_anchoring
from evals.bench.annotate import Item, human_defect, items_from_jsonl

RUNS = Path("evals/results/bench-v1/runs")
COMPONENTS = Path("evals/results/bench-v1/components")
VERIFIER = Path("evals/datasets/bench-v1/components/verifier")
REFERENCES = {
    "easy-single r1": (COMPONENTS / "easy-single-reference", ["items.jsonl"]),
    "lever sample": (COMPONENTS / "easy-single-levers", ["items.jsonl"]),
    "verifier reference": (VERIFIER, ["items-human.jsonl", "items-llm.jsonl"]),
}
Z95 = 1.959964
# Questions of one document are correlated (docs/research/benchmark-strategy.md §4.3).
DESIGN_EFFECT = 2.0


def _citations(citations: Iterable[dict[str, Any]]) -> list[tuple[str, list[int]]]:
    return [(c.get("quote", ""), list(c.get("supports_options", []))) for c in citations]


def _wilson(k: float, n: float) -> tuple[float, float]:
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


def _rate(k: int, n: int) -> str:
    if n == 0:
        return "0/0"
    lo, hi = _wilson(k, n)
    return f"{k}/{n} ({k / n:.0%}, {lo:.0%}-{hi:.0%})"


def _bins(scores: list[float]) -> str:
    edges = [("0", lambda s: s == 0), ("<0.5", lambda s: 0 < s < ANCHORED)]
    edges += [("0.5-<1", lambda s: ANCHORED <= s < 1), ("1", lambda s: s == 1)]
    return ", ".join(f"{name}: {sum(test(s) for s in scores)}" for name, test in edges)


# --- 1. anchoring on runs ----------------------------------------------------------------------


def run_rows(path: Path) -> list[dict[str, Any]]:
    """The delivered questions of one run, in the answer check's item order, with anchoring."""
    report = json.loads(path.read_text(encoding="utf-8"))["report"]
    rows = []
    for document in report["documents"]:
        for question in document["questions"]:
            rows.append(
                {
                    "source": path.stem,
                    "document": document["id"],
                    "question": question["id"],
                    "difficulty": question["difficulty"],
                    "type": question["type"],
                    "stem": question["stem"],
                    "options": question["options"],
                    "correct_indices": question["correct_indices"],
                    "quotes": [c["quote"] for c in question["citations"]],
                    "anchoring": round(
                        question_anchoring(
                            question["options"],
                            question["correct_indices"],
                            _citations(question["citations"]),
                        ),
                        4,
                    ),
                }
            )
    return rows


def _summary(name: str, rows: list[dict[str, Any]]) -> None:
    scores = [r["anchoring"] for r in rows]
    anchored = sum(s >= ANCHORED for s in scores)
    full = sum(s == 1 for s in scores)
    print(f"  [{name}] anchored {_rate(anchored, len(rows))}; fully {_rate(full, len(rows))}")
    print(f"      distribution: {_bins(scores)}")


def _contrast(rows: list[dict[str, Any]], low: str, high: str) -> None:
    a = [r for r in rows if r["difficulty"] == low]
    b = [r for r in rows if r["difficulty"] == high]
    if not a or not b:
        return
    ka = sum(r["anchoring"] >= ANCHORED for r in a)
    kb = sum(r["anchoring"] >= ANCHORED for r in b)
    p = fisher_two_sided(ka, len(a) - ka, kb, len(b) - kb)
    gap = ka / len(a) - kb / len(b)
    print(f"  {low} vs {high}: {gap * 100:+.0f} points, Fisher p = {p:.3g}")


def anchoring(out: Path, run_paths: list[Path]) -> None:
    rows = [row for path in run_paths for row in run_rows(path)]
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    for path in run_paths:
        mine = [r for r in rows if r["source"] == path.stem]
        print(f"== {path.stem}: {len(mine)} questions")
        for difficulty in ("easy", "medium", "hard"):
            for qtype in ("single", "multiple"):
                part = [r for r in mine if (r["difficulty"], r["type"]) == (difficulty, qtype)]
                if part:
                    _summary(f"{difficulty} {qtype}", part)
        _contrast(mine, "easy", "medium")
        _contrast(mine, "easy", "hard")
        _contrast(mine, "medium", "hard")
    print(f"written: {out}")


# --- 2. reference labels ---------------------------------------------------------------------


def _difficulties() -> dict[tuple[str, str, str], str]:
    """(run, document, slot or question id) -> difficulty, for the runs the references read."""
    found: dict[tuple[str, str, str], str] = {}
    runs = {item.run for _, items, _ in reference_items() for item in items}
    for run in sorted(runs):
        report = json.loads((RUNS / f"{run}.json").read_text(encoding="utf-8"))["report"]
        for document in report["documents"]:
            for slot in document["slots"]:
                found[(run, document["id"], slot["id"])] = slot["difficulty"]
            for question in document["questions"]:
                found[(run, document["id"], question["id"])] = question["difficulty"]
    return found


def reference_items() -> list[tuple[str, list[Item], dict[str, Any]]]:
    sets = []
    for name, (folder, files) in REFERENCES.items():
        items = [i for f in files for i in items_from_jsonl((folder / f).read_text("utf-8"))]
        labels = json.loads((folder / "labels-final.json").read_text("utf-8"))["labels"]
        sets.append((name, items, labels))
    return sets


def reference_rows() -> list[dict[str, Any]]:
    difficulty = _difficulties()
    rows = []
    for name, items, labels in reference_items():
        for item in items:
            label = labels.get(item.item)
            defect = human_defect(item, label) if label else None
            if defect is None or label is None:
                continue
            rows.append(
                {
                    "set": name,
                    "item": item.item,
                    "run": item.run,
                    "document": item.document,
                    "slot": item.slot,
                    "accepted": item.accepted,
                    "difficulty": difficulty.get(
                        (item.run, item.document, item.slot.split("#")[0]), "?"
                    ),
                    "type": item.type,
                    "option_defect": defect,
                    "support": label.get("support"),
                    "defect": defect or label.get("support") != "yes",
                    "anchoring": question_anchoring(
                        item.options, item.key, _citations(item.citations)
                    ),
                }
            )
    return rows


def _enrichment(name: str, rows: list[dict[str, Any]], flagged: str) -> None:
    flag = [r for r in rows if r[flagged]]
    rest = [r for r in rows if not r[flagged]]
    df, dr = sum(r["defect"] for r in flag), sum(r["defect"] for r in rest)
    p = fisher_two_sided(df, len(flag) - df, dr, len(rest) - dr)
    ratio = (df / len(flag)) / (dr / len(rest)) if flag and rest and dr else float("nan")
    print(
        f"  [{name}] defects among flagged {_rate(df, len(flag))}, among the others "
        f"{_rate(dr, len(rest))}; ratio {ratio:.1f}, Fisher p = {p:.3g}"
    )


def reference() -> None:
    rows = reference_rows()
    for row in rows:
        row["unanchored"] = row["anchoring"] < ANCHORED
    print("== anchoring against the model reference (defect: key or support)")
    for name in REFERENCES:
        _enrichment(name, [r for r in rows if r["set"] == name], "unanchored")
    _enrichment("pooled", rows, "unanchored")
    _enrichment("pooled, easy only", [r for r in rows if r["difficulty"] == "easy"], "unanchored")
    print("  by difficulty (all reference items):")
    for difficulty in ("easy", "medium", "hard"):
        part = [r for r in rows if r["difficulty"] == difficulty]
        if part:
            _summary(difficulty, part)
    print("  every defect:")
    for row in rows:
        if row["defect"]:
            print(
                f"    {row['set']:<19} {row['item']:<11} {row['difficulty']:<6} {row['type']:<8} "
                f"accepted={row['accepted']!s:<5} option_defect={row['option_defect']!s:<5} "
                f"support={row['support']:<7} anchoring={row['anchoring']:.2f}"
            )


# --- 3. answer with the cited sentence alone ---------------------------------------------------


def sentence_items(out: Path, budget_usd: float) -> None:
    """Paid: the verifier reference items answered with their quotes only."""
    from evals.answer import AnswerItem, AnswerOutcome, answer_call, shuffle_item
    from evals.candidates import Candidate, apply_candidate
    from evals.replay import run_budgeted
    from evals.runner import tracked
    from quiztonic.cli.measure.common import eval_settings
    from quiztonic.llm.costs import CostTracker
    from quiztonic.wiring import open_wiring

    difficulty = _difficulties()
    folder, files = REFERENCES["verifier reference"]
    items = [i for f in files for i in items_from_jsonl((folder / f).read_text("utf-8"))]
    answer_items = [
        AnswerItem(
            source=item.run,
            document_id=item.document,
            difficulty=difficulty[(item.run, item.document, item.slot.split("#")[0])],  # type: ignore[arg-type]
            type=item.type,  # type: ignore[arg-type]
            stem=item.stem,
            options=item.options,
            correct_indices=item.key,
            cited_passage_ids=list(dict.fromkeys(c["passage_id"] for c in item.citations)),
            cited_quotes=list(dict.fromkeys((c["passage_id"], c["quote"]) for c in item.citations)),
        )
        for item in items
    ]
    settings = apply_candidate(
        eval_settings(), "verification", Candidate(model="openai/gpt-oss-120b", reasoning=None)
    )
    outcomes: dict[int, AnswerOutcome] = {}
    tracker = CostTracker()

    async def run() -> bool:
        async with open_wiring(settings) as wiring:
            model = wiring.models.verification

            async def one(index: int) -> None:
                options, key = shuffle_item(answer_items[index], index, seed=0)
                outcomes[index] = await answer_call(
                    model,
                    answer_items[index],
                    index,
                    "cited_sentence",
                    None,
                    options=options,
                    key=key,
                    document=None,
                    timeout_s=settings.generation.llm_timeout_s,
                )

            with tracked(tracker):
                return await run_budgeted(
                    len(answer_items), one, tracker=tracker, budget_usd=budget_usd, concurrency=10
                )

    stopped = asyncio.run(run())
    spent = tracker.breakdown().total_usd
    rows = [
        {"item": items[i].item, **outcomes[i].model_dump(mode="json")} for i in sorted(outcomes)
    ]
    payload = {"model": "openai/gpt-oss-120b", "seed": 0, "spent_usd": spent,
               "stopped_by_budget": stopped, "outcomes": rows}  # fmt: skip
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    errors = sum(r["correct"] is None for r in rows)
    print(f"{len(rows)} items, {errors} errors, spent {spent:.5f} USD, stopped {stopped}: {out}")


def _guessed(answer_paths: list[Path]) -> dict[tuple[str, int], bool]:
    """(source, item index) -> guessed with the options only, from default-condition reports."""
    found = {}
    for path in answer_paths:
        answer = json.loads(path.read_text(encoding="utf-8"))
        if len(answer["sources"]) != 1:
            continue
        for outcome in answer["outcomes"]:
            if outcome["condition"] == "options_only" and outcome["correct"] is not None:
                found[(answer["sources"][0], outcome["item_index"])] = outcome["correct"]
    return found


def sentence_rows(answer_paths: list[Path]) -> list[dict[str, Any]]:
    rows = []
    guessed = _guessed(answer_paths)
    for path in answer_paths:
        answer = json.loads(path.read_text(encoding="utf-8"))
        sources = answer["sources"]
        questions = [row for source in sources for row in run_rows(RUNS / f"{source}.json")]
        for outcome in answer["outcomes"]:
            if outcome["condition"] != "cited_sentence" or outcome["correct"] is None:
                continue
            index = outcome["item_index"]
            rows.append(
                {
                    **questions[index],
                    "answerable": outcome["correct"],
                    "guessed": guessed.get((sources[0], index)) if len(sources) == 1 else None,
                }
            )
    return rows


def sentence(items_path: Path, answer_paths: list[Path]) -> None:
    rows = sentence_rows(answer_paths)
    for source in sorted({r["source"] for r in rows}):
        mine = [r for r in rows if r["source"] == source]
        print(f"== {source}: {len(mine)} questions answered with their quotes only")
        for difficulty in ("easy", "medium", "hard"):
            part = [r for r in mine if r["difficulty"] == difficulty]
            if part:
                k = sum(r["answerable"] for r in part)
                print(f"  [{difficulty}] answerable {_rate(k, len(part))}")
        easy = [r for r in mine if r["difficulty"] == "easy"]
        medium = [r for r in mine if r["difficulty"] == "medium"]
        if easy and medium:
            ke, km = sum(r["answerable"] for r in easy), sum(r["answerable"] for r in medium)
            p = fisher_two_sided(ke, len(easy) - ke, km, len(medium) - km)
            print(
                f"  easy vs medium: {(ke / len(easy) - km / len(medium)) * 100:+.0f} points, "
                f"Fisher p = {p:.3g}"
            )
    both = defaultdict(int)
    for row in rows:
        if row["difficulty"] == "easy":
            both[(row["anchoring"] >= ANCHORED, row["answerable"])] += 1
    print("  easy questions, anchored x answerable:", dict(both))
    easy = [r for r in rows if r["difficulty"] == "easy" and r["guessed"] is not None]
    for guessed in (False, True):
        part = [r for r in easy if r["guessed"] is guessed]
        k = sum(r["answerable"] for r in part)
        label = "guessed" if guessed else "not guessed"
        print(f"  easy questions {label} without the document: answerable {_rate(k, len(part))}")
    references = reference_rows()
    labelled = {(r["run"], r["document"], r["slot"]): r for r in references}
    joined = []
    for row in rows:
        label = labelled.get((row["source"], row["document"], row["question"]))
        if label and label["set"] != "verifier reference":
            joined.append({**label, "unanswerable": not row["answerable"]})
    by_item = {r["item"]: r for r in references if r["set"] == "verifier reference"}
    verifier = json.loads(items_path.read_text(encoding="utf-8"))
    for outcome in verifier["outcomes"]:
        if outcome["correct"] is not None and outcome["item"] in by_item:
            joined.append({**by_item[outcome["item"]], "unanswerable": not outcome["correct"]})
    if joined:
        print("== answerable with the quotes against the model reference")
        for name in REFERENCES:
            _enrichment(name, [r for r in joined if r["set"] == name], "unanswerable")
        _enrichment("pooled", joined, "unanswerable")
        easy = [r for r in joined if r["difficulty"] == "easy"]
        _enrichment("pooled, easy only", easy, "unanswerable")
        part = [r for r in joined if r["set"] == "verifier reference"]
        for difficulty in ("easy", "medium", "hard"):
            sub = [r for r in part if r["difficulty"] == difficulty]
            k = sum(not r["unanswerable"] for r in sub)
            print(f"  verifier reference [{difficulty}] answerable {_rate(k, len(sub))}")
        for row in joined:
            if row["defect"] or row["unanswerable"]:
                print(
                    f"    {row['set']:<19} {row['item']:<11} defect={row['defect']!s:<5} "
                    f"unanswerable={row['unanswerable']!s:<5} anchoring={row['anchoring']:.2f}"
                )
    print("== unanswerable easy questions")
    for row in rows:
        if row["difficulty"] == "easy" and not row["answerable"]:
            answer = " | ".join(row["options"][i] for i in row["correct_indices"])
            print(f"  {row['source'][-12:]} {row['document']} {row['question']}: {row['stem']}")
            print(f"      answer: {answer}; anchoring {row['anchoring']:.2f}")
            print(f"      quotes: {row['quotes']}")


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "anchoring":
        anchoring(Path(args[0]), [Path(a) for a in args[1:]])
    elif command == "reference":
        reference()
    elif command == "sentence-items":
        sentence_items(Path(args[0]), float(args[1]))
    elif command == "sentence":
        sentence(Path(args[0]), [Path(a) for a in args[1:]])
    else:
        raise SystemExit(f"unknown command {command!r}")
