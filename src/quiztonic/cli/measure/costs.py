"""Spend controls of the measurement commands: the judge is opt-in, model calls are replayed.

The LLM judge costs about 0.024 $ a question, several times the generation: ``quality run``
calls it only with ``--judge`` (DESIGN C-30). The response cache (DESIGN C-30) is on by default
for ``quality run``, ``baseline`` and ``baseline-judge``, and off everywhere else, the API
included: ``--no-cache`` calls every model afresh.
"""

import subprocess
from pathlib import Path
from typing import Annotated

import typer

from quiztonic.llm.cache import ResponseCache

JudgeFlag = Annotated[
    bool,
    typer.Option(
        "--judge/--no-judge",
        help="Run the LLM judge (~0.024 $ a question). Off by default (DESIGN C-30): turn it on "
        "for a change that affects correctness, or for a version's milestone run.",
    ),
]

CacheFlag = Annotated[
    bool,
    typer.Option(
        "--cache/--no-cache",
        help="Replay identical model calls from the local response cache (.cache/quiztonic/), "
        "with their recorded cost and duration, so only changed calls are paid. --no-cache "
        "calls every model afresh.",
    ),
]

CACHE_RELATIVE_PATH = Path(".cache/quiztonic/llm.sqlite")


def default_cache_path(cwd: Path | None = None) -> Path:
    """``.cache/quiztonic/llm.sqlite`` in the main checkout, so its git worktrees share it.

    Outside git, the same path under ``cwd``.
    """
    return main_checkout(cwd) / CACHE_RELATIVE_PATH


def main_checkout(cwd: Path | None = None) -> Path:
    """The main checkout of the repository ``cwd`` is in, worktrees included; else ``cwd``."""
    base = cwd or Path.cwd()
    try:
        common = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "-C", str(base), "rev-parse", "--path-format=absolute", "--git-common-dir"],  # noqa: S607
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except OSError, subprocess.CalledProcessError:
        return base
    return Path(common).parent


def response_cache(enabled: bool) -> ResponseCache | None:
    """The response cache of a measurement command, or ``None`` with ``--no-cache``."""
    return ResponseCache(default_cache_path()) if enabled else None


def cache_summary(cache: ResponseCache | None) -> str:
    """One line on what the cache replayed, for the end of a command."""
    if cache is None:
        return "Response cache: off (--no-cache), every model call was paid."
    stats = cache.stats
    unknown = (
        f" ({stats.replayed_unknown} replayed calls without a recorded cost)"
        if stats.replayed_unknown
        else ""
    )
    return (
        f"Response cache: {stats.hits}/{stats.calls} model calls and "
        f"{stats.embedding_hits}/{stats.embedding_calls} embeddings calls replayed, "
        f"{stats.replayed_usd:.4f} USD not spent{unknown} ({cache.path})."
    )
