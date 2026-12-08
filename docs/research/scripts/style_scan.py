"""Deterministic style rules tried on stored questions (cost-levers.md section 3, lever b).

Counts, for each rule, the accepted questions and the rejected attempts (by verifier reason) it
would flag. Usage, from the repository root: python docs/research/scripts/style_scan.py
"""

import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path("evals/results/bench-v1/runs")
RULES = {
    # The stem refers to the document (verifier criterion self_contained).
    "self_ref": re.compile(
        r"\b(according to the (text|passage|document|author)|in the (text|passage|document)"
        r"|as described|selon (le|ce) (texte|document|passage|auteur)"
        r"|d'apres (le|ce) (texte|document|passage|l'auteur)|dans (le|ce) (texte|passage|document)"
        r"|le (texte|document|passage) (indique|affirme|explique|decrit|mentionne))\b"
    ),
    "all_none": re.compile(
        r"\b(all of the above|none of the above"
        r"|toutes les (reponses|propositions) (ci-dessus|precedentes)"
        r"|aucune des (reponses|propositions))\b"
    ),
    "index_ref_in_explanation": re.compile(
        r"\b(option|reponse|answer|choix|proposition) ?([0-3]|[a-d])\b(?![a-z])"
    ),
}


def _plain(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    return folded.encode("ascii", "ignore").decode()


def _items(report: dict[str, object]) -> list[tuple[dict[str, object], str]]:
    items: list[tuple[dict[str, object], str]] = []
    for document in report["documents"]:  # type: ignore[attr-defined]
        for slot in document["slots"]:
            for record in slot.get("history", []):
                if record.get("candidate"):
                    codes = ",".join(sorted({f["code"] for f in record["failures"]}))
                    items.append((record["candidate"], f"rejected:{codes}"))
        items.extend((question, "accepted") for question in document["questions"])
    return items


def main() -> None:
    hits: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for path in sorted(RUNS.glob("*_dev_*.json")) + sorted(RUNS.glob("*_full_*.json")):
        report = json.loads(path.read_text(encoding="utf-8"))["report"]
        for item, label in _items(report):
            fields = {
                "self_ref": _plain(str(item["stem"])),
                "all_none": " | ".join(_plain(str(o)) for o in item["options"]),  # type: ignore[attr-defined]
                "index_ref_in_explanation": _plain(str(item.get("explanation", ""))),
            }
            for name, rule in RULES.items():
                if rule.search(fields[name]):
                    hits[name][label] += 1
    for name in RULES:
        print(name, dict(hits[name]))


if __name__ == "__main__":
    main()
