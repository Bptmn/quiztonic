"""``quiztonic reading``: the reading bench, files only and no model (DESIGN C-37).

``reading check`` compares today's ingestion of the quality bench's files with the recorded
fingerprints. The multi-format corpus half runs from the Makefile (``make reading-fetch``,
``make reading-check``), under ``python -I``.
"""

import json
from typing import Annotated

import typer

from quiztonic.cli.measure.common import (
    DatasetOption,
    load_bench,
    offline_settings,
)
from quiztonic.cli.measure.quality import quality_app

reading_app = typer.Typer(
    help="Reading bench: how files are read, no model (corpus: make reading-check).",
    no_args_is_help=True,
)


@reading_app.command("check")
@quality_app.command("check", hidden=True)  # `quiztonic bench check` before C-37
def check_command(
    dataset: DatasetOption = "bench-v1",
    update: Annotated[bool, typer.Option(help="Record the current fingerprints.")] = False,
) -> None:
    """Compare today's ingestion of the quality bench's files with the recorded one (free)."""
    bench = load_bench(dataset)
    from evals.bench import ingestion

    now = ingestion.current(bench, offline_settings())
    path = ingestion.recorded_path(bench)
    if update or not path.exists():
        ingestion.write(path, now)
        typer.echo(f"Fingerprints of {len(now)} files written: {path}")
        return
    differences = ingestion.compare(json.loads(path.read_text(encoding="utf-8")), now)
    for file, change in differences:
        typer.echo(f"diff {file}: {change}")
    typer.echo(f"{len(now)} files, {len(differences)} difference(s) with {path}")
    if differences:
        typer.echo("The ingestion changed: runs on either side do not read the same text.")
        raise typer.Exit(code=1)
