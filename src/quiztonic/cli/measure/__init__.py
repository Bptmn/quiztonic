"""Measurement commands: the quality and reading benches, replays and checks (DESIGN C-25, C-37).

They run the code in the repository's ``evals`` folder, which the installed package does not
ship. ``evals_root`` finds it next to the ``src`` folder this package was installed from (an
editable install, as ``uv sync`` makes); the former ``sys.path`` entry for the current
directory imported whatever ``evals`` folder the command was run from.
"""

import sys
from pathlib import Path

import typer

_CHECKOUT = Path(__file__).resolve().parents[4]  # <checkout>/src/quiztonic/cli/measure/


def evals_root() -> Path | None:
    """The checkout holding ``evals/``, or None for an installed package (the Docker image)."""
    if (_CHECKOUT / "evals" / "__init__.py").is_file() and (_CHECKOUT / "pyproject.toml").is_file():
        return _CHECKOUT
    return None


def import_evals() -> None:
    """Make the checkout's ``evals`` package importable."""
    root = evals_root()
    if root is None:
        raise typer.BadParameter("this command needs a checkout of the repository (evals/)")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))


def register(app: typer.Typer) -> None:
    """Add every measurement command to ``app``."""
    # Importing a module registers its commands on the Typer apps below.
    from quiztonic.cli.measure import (
        annotate,
        baseline,
        belebele,
        judge,
        ocr,
        reading,
        replays,
        reviews,
    )
    from quiztonic.cli.measure.quality import quality_app

    del annotate, baseline, belebele, judge  # their commands sit on quality_app
    app.add_typer(replays.replay_app)
    app.add_typer(ocr.ocr_app)
    app.add_typer(quality_app, name="quality")
    app.add_typer(reading.reading_app, name="reading")
    app.add_typer(reviews.reviews_app, name="reviews")
    # Former name of `quality` (DESIGN C-37), kept hidden for one version.
    app.add_typer(quality_app, name="bench", hidden=True, deprecated=True)
