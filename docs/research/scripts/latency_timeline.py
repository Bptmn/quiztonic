"""Critical path of each document from a timed replay of a quality bench run (latency.md).

Input: the JSON lines written by the timing patch (``latency_replay_timing.patch``) when a run
is replayed from the response cache with ``QT_TIMING=<file>``: one ``doc`` line per document,
``ingested``, ``indexed`` and ``graph_done`` marks, and one ``node`` line per graph node run
(start ``t0``, end ``t``, slot, attempt). Prints, per document, slowest first: total time,
ingestion and index time, slots, peak of slots in flight, longest wait of a first-wave slot
before its first node (the concurrency cap), first-wave and replacement-wave durations, and the
slot that ends the first wave with its time per node.

Usage: ``python docs/research/scripts/latency_timeline.py timing.jsonl``
"""

import json
import sys
from collections import defaultdict
from typing import Any


def documents(path: str) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as lines:
        events = [json.loads(line) for line in lines]
    for event in events:
        if event["ev"] == "doc":
            docs.append({"id": event["id"], "t": event["t"], "ev": []})
        elif docs:
            docs[-1]["ev"].append(event)
    return docs


def mark(events: list[dict[str, Any]], name: str) -> float | None:
    return next((e["t"] for e in events if e["ev"] == name), None)


def row(doc: dict[str, Any]) -> str | None:
    events, start = doc["ev"], doc["t"]
    ingested, indexed, done = (mark(events, n) for n in ("ingested", "indexed", "graph_done"))
    if ingested is None or indexed is None or done is None:
        return None  # document still running when the file was read
    nodes = [e for e in events if e["ev"] == "node"]
    plan_end = next(e["t"] for e in nodes if e["node"] == "plan")
    replans = [e for e in nodes if e["node"] == "replan"]
    per_slot: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        if node["slot"]:
            per_slot[node["slot"]].append(node)
    spans = {
        slot: (min(n["t0"] for n in ns), max(n["t"] for n in ns)) for slot, ns in per_slot.items()
    }
    in_flight = peak = 0
    for _, step in sorted(
        [(s, 1) for s, _ in spans.values()] + [(e, -1) for _, e in spans.values()]
    ):
        in_flight += step
        peak = max(peak, in_flight)
    first_wave_end = replans[0]["t0"] if replans else done
    first_wave = [slot for slot, (s, _) in spans.items() if s < first_wave_end]
    later = [slot for slot, (s, _) in spans.items() if s >= first_wave_end]
    critical = max(first_wave, key=lambda slot: spans[slot][1])
    by_node: dict[str, float] = defaultdict(float)
    for node in per_slot[critical]:
        by_node[node["node"]] += node["t"] - node["t0"]
    queue = max(spans[slot][0] - plan_end for slot in first_wave)
    return (
        f"{doc['id'][:32]:32} total {done - start:5.1f} ingest {ingested - start:4.1f} "
        f"index {indexed - ingested:4.1f} slots {len(spans):2} peak {peak:2} queue {queue:5.1f} "
        f"wave0 {first_wave_end - plan_end:5.1f} after {done - first_wave_end:5.1f} "
        f"critical {critical} ({per_slot[critical][0]['diff']}) "
        f"{ {k: round(v, 1) for k, v in by_node.items()} } replacements {later}"
    )


if __name__ == "__main__":
    rows = [(d["t"], r) for d in documents(sys.argv[1]) if (r := row(d)) is not None]
    for _, line in sorted(rows, key=lambda x: -float(x[1].split()[2])):
        print(line)
