import asyncio
import sys
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from quiztonic.api.auth import generate_api_key, hash_api_key
from quiztonic.config import Settings
from quiztonic.observability.logging import configure_logging

app = typer.Typer(help="QuizTonic command line.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """QuizTonic command line."""


@app.command("hash-key")
def hash_key() -> None:
    """Generate an API key and its SHA-256 hash."""
    key = generate_api_key()
    typer.echo(f"API key (give it to the client, shown only once): {key}")
    typer.echo(f"Hash: {hash_api_key(key)}")
    typer.echo("Store only the hash, in QUIZTONIC_API_KEY_HASHES (comma-separated); never the key.")


def _eval_settings() -> Settings:
    """Load settings; the evaluation does not serve HTTP, so API key hashes are optional."""
    try:
        return Settings()
    except ValidationError as exc:
        only_hashes_missing = all(
            error["loc"] == ("api_key_hashes",) and error["type"] == "missing"
            for error in exc.errors()
        )
        if not only_hashes_missing:
            raise
    return Settings(api_key_hashes=[])


@app.command("eval")
def eval_command(
    suite: Annotated[str, typer.Option(help="Evaluation suite to run (only 'mini').")],
    out: Annotated[Path, typer.Option(help="Directory of the JSON and Markdown reports.")] = Path(
        "evals/results"
    ),
    no_langsmith: Annotated[
        bool, typer.Option("--no-langsmith", help="Do not send a LangSmith experiment.")
    ] = False,
    no_judge: Annotated[
        bool, typer.Option("--no-judge", help="Skip the LLM judge (cheaper tuning runs).")
    ] = False,
    repeat: Annotated[
        int,
        typer.Option(
            min=1, help="Run the suite N times and add a mean/min/max summary (measures noise)."
        ),
    ] = 1,
) -> None:
    """Run an evaluation suite against the real models (costs a few cents)."""
    # The ``evals`` package lives at the repository root, outside the installed package.
    sys.path.insert(0, str(Path.cwd()))
    from evals.runner import CatalogCheckFailed, load_manifest, run_eval

    try:
        load_manifest(suite)
    except FileNotFoundError:
        raise typer.BadParameter(f"unknown suite {suite!r}", param_hint="--suite") from None
    configure_logging()
    try:
        report_path = asyncio.run(
            run_eval(
                suite,
                out,
                _eval_settings(),
                use_langsmith=not no_langsmith,
                use_judge=not no_judge,
                repeat=repeat,
            )
        )
    except CatalogCheckFailed as exc:
        typer.echo("Catalog check failed, evaluation aborted:", err=True)
        for error in exc.errors:
            typer.echo(f"  - {error}", err=True)
        raise typer.Exit(code=1) from None
    typer.echo(f"Report written: {report_path} (and the .json next to it)")
