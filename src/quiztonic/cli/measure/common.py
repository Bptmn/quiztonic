"""What the measurement commands share: settings without API keys, the bench to load, options."""

from enum import StrEnum
from typing import Annotated

import typer
from pydantic import ValidationError

from quiztonic.cli.measure import import_evals
from quiztonic.config import Settings

SUITE_HELP = "Dataset folder of the recorded runs in evals/datasets (the quality bench by default)."
DatasetOption = Annotated[
    str, typer.Option("--dataset", help="Benchmark folder in evals/datasets.")
]
TierOption = Annotated[
    str, typer.Option(help="Tier: smoke, dev, test or full (dev + test).", show_default=False)
]


class ProfileName(StrEnum):
    """Mirrors ``evals.bench.profiles.PROFILES`` (``evals`` is imported only when needed)."""

    mixed = "mixed"
    easy_single = "easy-single"
    medium_single = "medium-single"
    hard_single = "hard-single"


ProfileOption = Annotated[
    ProfileName,
    typer.Option(
        "--profile",
        help="Request profile of the whole run: mixed (the manifest's options), or "
        "easy-single, medium-single or hard-single (every question at that difficulty, single "
        "answer; count, focus and seed kept).",
    ),
]


class SubsetName(StrEnum):
    """Mirrors ``evals.bench.subsets.SUBSETS``."""

    screen = "screen"


SubsetOption = Annotated[
    SubsetName | None,
    typer.Option(
        "--subset",
        help="Document subset of the tier: screen (6 stratified dev documents, 68 questions), a "
        "cheap stage-1 screening run before the full dev split. Default: every document.",
        show_default=False,
    ),
]


def eval_settings() -> Settings:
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


def offline_settings() -> Settings:
    """Settings for commands that call no model: the OpenRouter key may be absent."""
    try:
        return eval_settings()
    except ValidationError as exc:
        allowed = {"OPENROUTER_API_KEY", "openrouter_api_key", "api_key_hashes"}
        if any(
            error["type"] != "missing" or str(error["loc"][0]) not in allowed
            for error in exc.errors()
        ):
            raise
    return Settings(openrouter_api_key="unused-offline", api_key_hashes=[])


def load_bench(name: str):  # type: ignore[no-untyped-def]  # evals is imported at run time
    import_evals()
    from evals.bench.manifest import Benchmark

    bench = Benchmark.load(name)
    if not bench.manifest_path.exists():
        raise typer.BadParameter(f"no benchmark {name!r}", param_hint="--dataset")
    return bench
