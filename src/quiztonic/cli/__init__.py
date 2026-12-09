"""``quiztonic``: the product's command line, plus the measurement commands in a checkout.

The installed package (the Docker image) has two commands, ``hash-key`` and ``config`` (check and
tidy the configuration, quiztonic.cli.config_command). The measurement
commands (the quality and reading benches, replays, checks: ``quiztonic.cli.measure``) need the
``evals`` folder of the repository, so they are added only when the checkout this package was
installed from has it, never from the current directory.
"""

from typing import Annotated

import typer

from quiztonic.cli import config_command
from quiztonic.cli.tracing import tracing_off_by_default
from quiztonic.domain.api_keys import generate_api_key, hash_api_key

app = typer.Typer(help="QuizTonic command line.", no_args_is_help=True)
app.add_typer(config_command.app, name="config")


@app.callback()
def main(ctx: typer.Context) -> None:
    """QuizTonic command line."""
    # No command traces to LangSmith unless given --langsmith, even with LANGSMITH_TRACING=true.
    tracing_off_by_default(ctx)


@app.command("hash-key")
def hash_key(
    plain: Annotated[
        bool,
        typer.Option("--plain", help="Print only the key, then its hash, one per line (scripts)."),
    ] = False,
) -> None:
    """Generate an API key and its SHA-256 hash."""
    key = generate_api_key()
    if plain:
        typer.echo(key)
        typer.echo(hash_api_key(key))
        return
    typer.echo(f"API key (give it to the client, shown only once): {key}")
    typer.echo(f"Hash: {hash_api_key(key)}")
    typer.echo("Store only the hash, in QUIZTONIC_API_KEY_HASHES (comma-separated); never the key.")


def _add_measurement_commands() -> None:
    from quiztonic.cli import measure

    if measure.evals_root() is not None:
        measure.register(app)


_add_measurement_commands()
