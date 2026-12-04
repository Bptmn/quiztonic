"""Copy bench run JSONs without one document, for a free paired compare (COST_LEVERS.md section 4).

Used when an ingestion change (here the OCR, C-36) moved the text of one document only: the copies
drop that document and the ingestion pin, so `quiztonic quality compare` reads the others.
Usage: python docs/research/scripts/drop_document.py <document-id> <out-dir> <run.json> ...
"""

import json
import sys
from pathlib import Path


def main() -> None:
    document, out = sys.argv[1], Path(sys.argv[2])
    for name in sys.argv[3:]:
        run = json.loads(Path(name).read_text(encoding="utf-8"))
        report = run["report"]
        report["documents"] = [d for d in report["documents"] if d["id"] != document]
        run["pins"]["ingestion"] = None
        run["pins"]["documents"] = [d for d in run["pins"]["documents"] if d != document]
        (out / Path(name).name).write_text(json.dumps(run), encoding="utf-8")


if __name__ == "__main__":
    main()
