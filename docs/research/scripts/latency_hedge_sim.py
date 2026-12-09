"""Simulated p95 per document if stalled verification calls were hedged (latency.md, free).

For every stored ``dev`` run of bench-v1 up to the reference, a slot that lost ``k`` attempts to
the 60 s call timeout (the verifier's, latency.md section 3.3.2) is assumed to finish
``k * (60 - H - 5)`` seconds earlier with a hedge at ``H`` seconds: the hedge answers in the
verifier's median 5 s. The regeneration the timeout also caused is not counted, which makes the
gain conservative on that side; assuming the timed-out slot ends the document makes it
optimistic on the other (the timed replays support it: a 60 s timeout plus one attempt outlasts
the other slots). The p95 is the linear interpolation the reports use.

Usage: ``python docs/research/scripts/latency_hedge_sim.py``
"""

import glob
import json
import statistics
from typing import Any

TIMEOUT_S = 60.0
VERIFY_MEDIAN_S = 5.0
HEDGES_S = (15.0, 20.0, 25.0)
# Runs made before this study, up to the reference; the runs of this study carry the levers.
LAST_RUN = "2026-12-07_dev_47c6db2c_nojudge.json"
STUDY_RUNS = ("3349b5aa",)


def p95(values: list[float]) -> float:
    ordered = sorted(values)
    rank = (len(ordered) - 1) * 0.95
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def serial_timeouts(document: dict[str, Any]) -> int:
    return max(
        (
            sum(1 for h in slot["history"] for f in h["failures"] if f["code"] == "timeout")
            for slot in document["slots"]
        ),
        default=0,
    )


def main() -> None:
    rows = []
    paths = sorted(glob.glob("evals/results/bench-v1/runs/2026-12-0[47]_dev*.json"))
    names = [p.split("/")[-1] for p in paths]
    kept = [
        p for p in paths[: names.index(LAST_RUN) + 1] if not any(code in p for code in STUDY_RUNS)
    ]
    for path in kept:
        with open(path, encoding="utf-8") as file:
            report = json.load(file)["report"]
        base = [d["latency_s"] for d in report["documents"]]
        hedged = {
            h: p95(
                [
                    d["latency_s"] - (TIMEOUT_S - h - VERIFY_MEDIAN_S) * serial_timeouts(d)
                    for d in report["documents"]
                ]
            )
            for h in HEDGES_S
        }
        rows.append((path.split("/")[-1], p95(base), *hedged.values()))
        print(
            f"{rows[-1][0][:48]:48} p95 {rows[-1][1]:5.0f}",
            *(f"H{h:.0f} {v:5.0f}" for h, v in hedged.items()),
        )
    for i, name in enumerate(["base", *(f"H{h:.0f}" for h in HEDGES_S)], start=1):
        values = [r[i] for r in rows]
        print(
            f"{name}: mean p95 {statistics.mean(values):.0f} s, runs at or under 90 s: "
            f"{sum(v <= 90 for v in values)}/{len(values)}"
        )


if __name__ == "__main__":
    main()
