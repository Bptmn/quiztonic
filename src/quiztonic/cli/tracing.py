"""LangSmith tracing of CLI commands: off by default, ``--langsmith`` to opt in
(docs/operations.md#5-langsmith-traces).

``LANGSMITH_TRACING=true`` in ``.env`` is meant for the API (one trace per quiz). The CLI tools
make hundreds or thousands of model calls per run, so they never trace unless asked, whatever
the environment says. LangChain's automatic tracer reads the LangSmith tracing context before
the environment, so ``tracing_context(enabled=False)`` is enough to silence it.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated, Any

import typer
from langsmith.run_helpers import trace, tracing_context

LangSmithFlag = Annotated[
    bool,
    typer.Option(
        "--langsmith/--no-langsmith",
        help="Send this run's traces to LangSmith (needs LANGSMITH_API_KEY). Off by default, "
        "whatever LANGSMITH_TRACING says.",
    ),
]

CLI_TAGS = ["quiztonic", "cli"]


def tracing_off_by_default(ctx: typer.Context) -> None:
    """Disable tracing for the whole command; ``command_tracing`` re-enables it on request."""
    ctx.with_resource(tracing_context(enabled=False))


@contextmanager
def command_tracing(
    langsmith: bool, *, root: str | None = None, inputs: dict[str, Any] | None = None
) -> Iterator[None]:
    """Tracing of a command's work: off unless ``--langsmith`` was given.

    When on, ``root`` names one run that every run of the block nests under, so a replay of a
    thousand questions is one trace, not a thousand. Without ``root`` the code inside makes its
    own roots: the evaluations make one per document (its quiz and its judge calls).
    """
    if not langsmith:
        with tracing_context(enabled=False):
            yield
        return
    if not os.environ.get("LANGSMITH_API_KEY"):
        raise typer.BadParameter(
            "needs LANGSMITH_API_KEY in the environment (uv run --env-file .env, or a make "
            "target, loads it from .env)",
            param_hint="--langsmith",
        )
    with tracing_context(enabled=True):
        if root is None:
            yield
        else:
            with trace(root, run_type="chain", inputs=inputs or {}, tags=CLI_TAGS):
                yield
