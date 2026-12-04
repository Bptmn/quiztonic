"""Read the command line the way a test can trust, whatever terminal runs it.

Never parse Typer's rich ``--help`` text: its boxes, colours and line wrapping follow the
terminal, and CI forces a styled one (``GITHUB_ACTIONS``), so a test that passes locally fails
there. That happened twice on 2026-12-04. Ask the command tree instead (``command_names``,
``option_names``); for an error message, compare ``plain(result.output)``, which drops styling,
box borders and line breaks.
"""

import re
from typing import Any

import typer
from typer.main import get_command

_STYLING = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_BOX_DRAWING = re.compile("[─-╿]")

# Typer 0.29 runs on its own copy of Click (``typer._click``), not on the ``click`` package: the
# helpers duck-type its objects instead of importing either.
Command = Any


def _is_group(command: Command) -> bool:
    return hasattr(command, "list_commands")


def command(app: typer.Typer, *path: str) -> Command:
    """The command reached by ``path`` (``()`` for the application itself)."""
    current: Command = get_command(app)
    for name in path:
        assert _is_group(current), f"{current.name!r} has no sub-command {name!r}"
        found = current.get_command(current.context_class(current), name)
        assert found is not None, f"no command {name!r} under {current.name or 'quiztonic'!r}"
        current = found
    return current


def command_names(app: typer.Typer, *path: str) -> set[str]:
    """Names of the visible sub-commands under ``path``, as ``--help`` would list them."""
    group = command(app, *path)
    assert _is_group(group), f"{group.name!r} is not a command group"
    context = group.context_class(group)
    return {
        name for name in group.list_commands(context) if not group.get_command(context, name).hidden
    }


def option_names(app: typer.Typer, *path: str) -> set[str]:
    """Every flag the command accepts, ``--no-x`` forms included (``--help`` is not listed)."""
    return {
        flag
        for param in command(app, *path).params
        if param.param_type_name == "option"
        for flag in (*param.opts, *param.secondary_opts)
    }


def plain(output: str) -> str:
    """CLI output without styling, box borders or line wrapping: words separated by one space."""
    return " ".join(_BOX_DRAWING.sub(" ", _STYLING.sub("", output)).split())
