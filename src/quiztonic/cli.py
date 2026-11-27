import typer

from quiztonic.api.auth import generate_api_key, hash_api_key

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
