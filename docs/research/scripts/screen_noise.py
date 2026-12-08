"""Noise of a screening comparison, from stored dev repeats (free, no model call).

Pairs every two runs of one configuration (identical code and models, so any difference is
noise) and compares them twice with `evals.bench.compare`: on the whole dev split, then
restricted to the `screen` subset (`compare --subset screen`). Prints, per metric, the mean
half-width of the 95 % interval the verdicts use (union of the t and bootstrap intervals), and
the verdicts screen gave on these identical pairs. Pairs that dev refuses (an ingestion change
between them) are left out of both columns. Figures in evals/results/bench-v1/SCREEN.md.
Usage: PYTHONPATH=. uv run python docs/research/scripts/screen_noise.py
"""

from collections import defaultdict
from itertools import combinations
from pathlib import Path

from evals.bench.compare import IncomparableRuns, compare
from evals.bench.manifest import Benchmark
from evals.bench.run import load_run

RUNS = Path("evals/results/bench-v1/runs")
# Repeats of one configuration and one request profile, every one a fresh sample (no cache copy).
GROUPS = {
    "801e2fcf": ["2026-12-07_dev_801e2fcf_nojudge", "2026-12-07_dev_801e2fcf_nojudge-2",
                 "2026-12-07_dev_801e2fcf_nojudge-3"],
    "f6d0da0a": ["2026-12-04_dev_f6d0da0a_nojudge", "2026-12-04_dev_f6d0da0a_nojudge-2",
                 "2026-12-04_dev_f6d0da0a_nojudge-3"],
    "243cce92": ["2026-12-04_dev_243cce92_nojudge", "2026-12-04_dev_243cce92_nojudge-2",
                 "2026-12-04_dev_243cce92_nojudge-3"],
    "4627ea8a": ["2026-12-03_dev_4627ea8a_nojudge_r1", "2026-12-03_dev_4627ea8a_nojudge_r2"],
    "5a5c6f66": ["2026-12-04_dev_5a5c6f66_nojudge", "2026-12-04_dev_5a5c6f66_nojudge-2"],
    "f6d0da0a easy": ["2026-12-04_dev-easy-single_f6d0da0a_nojudge_r1",
                      "2026-12-04_dev-easy-single_f6d0da0a_nojudge_r2"],
}  # fmt: skip
RELATIVE = {"cost_per_delivered_usd", "latency_s"}  # reported as a share of the baseline


def main() -> None:
    manifest = Benchmark.load("bench-v1").manifest
    widths: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"dev": [], "screen": []})
    verdicts: dict[str, list[str]] = defaultdict(list)
    pairs = 0
    for stems in GROUPS.values():
        runs = [load_run(RUNS / f"{stem}.json") for stem in stems]
        for a, b in combinations(runs, 2):
            try:
                results = {
                    "dev": compare(manifest, [a], [b]),
                    "screen": compare(manifest, [a], [b], subset="screen"),
                }
            except IncomparableRuns:
                continue
            pairs += 1
            for side, result in results.items():
                for m in result.metrics:
                    if m.verdict == "not measured":
                        continue
                    half = (max(m.t_high, m.boot_high) - min(m.t_low, m.boot_low)) / 2
                    widths[m.metric][side].append(
                        half / m.baseline if m.metric in RELATIVE else half
                    )
                    if side == "screen":
                        verdicts[m.metric].append(m.verdict)
    print(f"{pairs} pairs of identical-configuration dev runs\n")
    print("| Metric | dev ± | screen ± | ratio | screen verdicts on identical pairs |")
    print("|---|---|---|---|---|")
    for metric, sides in widths.items():
        dev, screen = (sum(v) / len(v) for v in (sides["dev"], sides["screen"]))
        unit = " % (relative)" if metric in RELATIVE else " pts"
        counts = {v: verdicts[metric].count(v) for v in sorted(set(verdicts[metric]))}
        print(
            f"| {metric} | {dev * 100:.1f}{unit} | {screen * 100:.1f}{unit} | "
            f"{screen / dev:.2f} | {counts} |"
        )


if __name__ == "__main__":
    main()
