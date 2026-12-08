"""Cost breakdown per task of stored bench runs (cost-levers.md section 2). Free, offline.

Usage: python docs/research/scripts/cost_breakdown.py evals/results/bench-v1/runs/<run>.json ...
"""

import json
import sys
from collections import Counter
from pathlib import Path

HAIKU_INPUT_USD = 0.10e-6  # Claude Haiku 5.5, per token, prompts under 100K tokens
HAIKU_OUTPUT_USD = 0.50e-6


def breakdown(path: Path) -> None:
    report = json.loads(path.read_text(encoding="utf-8"))["report"]
    totals = report["totals"]
    tasks = totals["tokens_by_task"]
    delivered = totals["delivered"]
    total = sum(task["cost_usd"] for task in tasks.values())
    print(f"\n== {path.name}: {delivered}/{totals['requested']} delivered, {total:.4f} $")
    print(f"   per delivered question {total / delivered:.5f} $")
    for name, task in tasks.items():
        calls = task["calls"]
        print(
            f"   {name:12s} {task['cost_usd']:.4f} $ ({100 * task['cost_usd'] / total:4.1f} %), "
            f"{calls:.0f} calls, {task['input_tokens'] / calls:.0f} in "
            f"and {task['output_tokens'] / calls:.0f} out per call"
        )
    generation = tasks["generation"]
    paid_in = generation["input_tokens"] * HAIKU_INPUT_USD
    paid_out = generation["output_tokens"] * HAIKU_OUTPUT_USD
    print(
        f"   generation at list price: input {paid_in:.4f} $, output {paid_out:.4f} $ "
        f"(reported {generation['cost_usd']:.4f} $; the gap is the prompt cache)"
    )
    rejections: Counter[str] = Counter()
    attempts: Counter[str] = Counter()
    accepted: Counter[str] = Counter()
    for document in report["documents"]:
        for slot in document["slots"]:
            attempts[slot["difficulty"]] += slot["attempts"]
            accepted[slot["difficulty"]] += slot["status"] == "accepted"
            for record in slot.get("history", []):
                rejections.update(failure["code"] for failure in record["failures"])
    print(f"   rejections {dict(rejections)}")
    ratio = {level: round(attempts[level] / max(1, accepted[level]), 2) for level in attempts}
    print(f"   attempts per delivered question by difficulty {ratio}")
    verification = tasks["verification"]
    wasted = generation["cost_usd"] * (generation["calls"] - delivered) / generation["calls"]
    wasted += (
        verification["cost_usd"] * max(0, verification["calls"] - delivered) / verification["calls"]
    )
    print(f"   spent on rejected attempts ~{wasted:.4f} $ ({100 * wasted / total:.0f} %)")


if __name__ == "__main__":
    for argument in sys.argv[1:]:
        breakdown(Path(argument))
