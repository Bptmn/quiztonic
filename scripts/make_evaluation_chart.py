"""Draw the chart of EVALUATION.md from the recorded comparison with plain models: free, offline.

It reads the table that ``quiztonic quality baseline-compare`` wrote in
``evals/results/bench-v1/baselines/2026-12-08_dev_comparison.md`` and writes
``docs/images/evaluation-chart.svg``: questions passing every product check, and document
coverage, for QuizTonic and each plain model. No dependency beyond the standard library;
``tests/unit/test_evaluation_chart.py`` fails if the committed chart differs from a fresh one.

    uv run python scripts/make_evaluation_chart.py
"""

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "evals/results/bench-v1/baselines/2026-12-08_dev_comparison.md"
OUTPUT = ROOT / "docs/images/evaluation-chart.svg"

NAMES = {
    "QuizTonic": "QuizTonic",
    "anthropic/claude-opus-5.5": "Opus 5.5 alone",
    "anthropic/claude-haiku-5.5": "Haiku 5.5 alone",
    "openai/gpt-6-luna": "GPT-6 Luna alone",
    "google/gemini-3.8-flash": "Gemini 3.8 Flash alone",
}


@dataclass(frozen=True)
class System:
    name: str
    compliant: int
    asked: int
    coverage: float


def read_systems(source: Path = SOURCE) -> list[System]:
    """One entry per column of the comparison table, QuizTonic first."""
    rows: dict[str, list[str]] = {}
    for line in source.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and not line.startswith("|---"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            rows[cells[0]] = cells[1:]
    systems = []
    for kind, model, contract, coverage in zip(
        rows["System"],
        rows["Generation model"],
        rows["Meeting the contract (deterministic checks)"],
        rows["Document coverage"],
        strict=True,
    ):
        passed = re.match(r"(\d+)/(\d+)", contract)
        share = re.match(r"([\d.]+)%", coverage)
        if passed is None or share is None:
            raise ValueError(f"unexpected cells: {contract!r}, {coverage!r}")
        name = NAMES["QuizTonic"] if kind == "QuizTonic" else NAMES[model.strip("`")]
        systems.append(
            System(name, int(passed.group(1)), int(passed.group(2)), float(share.group(1)))
        )
    return systems


WIDTH, ROW, TOP, LABEL, BAR = 760, 34, 78, 170, 170
PANEL_GAP = 40


def _panel(
    x0: int, title: str, systems: list[System], values: list[float], top: float, texts: list[str]
) -> list[str]:
    parts = [f'<text class="title" x="{x0}" y="56">{escape(title)}</text>']
    for index, (system, value, text) in enumerate(zip(systems, values, texts, strict=True)):
        y = TOP + index * ROW
        width = max(2.0, BAR * value / top)
        css = "qt" if system.name == "QuizTonic" else "other"
        parts.append(
            f'<text class="label{" strong" if css == "qt" else ""}" x="{x0 + LABEL - 10}" '
            f'y="{y + 15}" text-anchor="end">{escape(system.name)}</text>'
        )
        parts.append(
            f'<rect class="track" x="{x0 + LABEL}" y="{y + 4}" width="{BAR}" height="16" rx="4"/>'
        )
        parts.append(
            f'<rect class="{css}" x="{x0 + LABEL}" y="{y + 4}" width="{width:.1f}" '
            f'height="16" rx="4"/>'
        )
        parts.append(
            f'<text class="value{" strong" if css == "qt" else ""}" '
            f'x="{x0 + LABEL + BAR + 8}" y="{y + 16}">{escape(text)}</text>'
        )
    return parts


def render(systems: list[System]) -> str:
    asked = systems[0].asked
    height = TOP + len(systems) * ROW + 40
    panel_width = (WIDTH - PANEL_GAP) // 2
    body = [
        f'<text class="heading" x="0" y="22">QuizTonic against one call to a plain model, '
        f"same 16 documents, {asked} questions asked</text>",
        *_panel(
            0,
            f"Questions passing every check (of {asked})",
            systems,
            [s.compliant for s in systems],
            asked,
            [str(s.compliant) for s in systems],
        ),
        *_panel(
            panel_width + PANEL_GAP,
            "Share of the document covered",
            systems,
            [s.coverage for s in systems],
            100,
            [f"{s.coverage:.0f} %" for s in systems],
        ),
        f'<text class="note" x="0" y="{height - 8}">One run per system, December 2026; gaps under '
        "about 6 points are noise. Source: evals/results/bench-v1/PLAIN_LLM.md</text>",
    ]
    style = (
        "text{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;fill:#14213D}"
        ".heading{font-size:16px;font-weight:700}.title{font-size:13px;font-weight:600}"
        ".label,.value{font-size:13px}.strong{font-weight:700}.note{font-size:11px;fill:#3D4A63}"
        ".track{fill:#E6ECE8}.qt{fill:#1F7A4D}.other{fill:#8A94A6}"
        "@media (prefers-color-scheme: dark){text{fill:#E6EDF3}.note{fill:#9DA7B3}"
        ".track{fill:#21262D}.qt{fill:#3FB27F}.other{fill:#6E7681}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH + 40} {height}" '
        f'width="{WIDTH + 40}" height="{height}" role="img" '
        f'aria-label="Questions passing every check and document coverage, QuizTonic against '
        f'four plain models">\n<style>{style}</style>\n<g transform="translate(10,0)">\n'
        + "\n".join(body)
        + "\n</g>\n</svg>\n"
    )


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(read_systems()), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
