"""Versioned prompt files (package data), rendered with ``string.Template``.

A prompt is a Markdown file in ``llm/prompts/``: the system part, a ``---USER---`` line, then the
user part, with ``$name`` placeholders. Its version is the hash of its text, which reports and
traces carry, so that a measurement always says which prompt text it measured.

Rules shared by several prompts live once, as fragments in ``llm/prompts/rules/`` (generation
rules) and ``llm/prompts/verify/`` (verifier criteria). A line ``@include rules/stem`` is replaced
by that fragment's text, before anything else, so the version hashes the assembled text: moving a
rule into a fragment leaves the prompt, and its version, unchanged (C-59). The plain-model
baseline assembles its prompt from the same fragments.
"""

import hashlib
import re
from importlib import resources
from string import Template
from typing import Literal

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

_SEPARATOR = "\n---USER---\n"
_INCLUDE = re.compile(r"^@include ([a-z_]+(?:/[a-z_]+)?)$", re.MULTILINE)
_MAX_INCLUDE_DEPTH = 4


def _file(name: str) -> str:
    return (resources.files("quiztonic.llm") / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def expand(text: str, *, _depth: int = 0) -> str:
    """Replace every ``@include <name>`` line with the fragment ``prompts/<name>.md``.

    The fragment's trailing newlines are dropped and the line keeps its own, so a fragment holds
    exactly the text it replaces. Fragments may include others, a few levels deep.
    """
    if _depth > _MAX_INCLUDE_DEPTH:
        raise ValueError("prompt includes nest too deeply")
    return _INCLUDE.sub(
        lambda match: expand(_file(match.group(1)), _depth=_depth + 1).rstrip("\n"), text
    )


def _read(name: str) -> str:
    return expand(_file(name))


def prompt_text(name: str) -> str:
    """The assembled text of a prompt or fragment, includes resolved, before substitution."""
    return _read(name)


def prompt_version(name: str) -> str:
    """First 12 hex characters of the SHA-256 of the assembled prompt text."""
    return hashlib.sha256(_read(name).encode("utf-8")).hexdigest()[:12]


def render(
    name: Literal[
        "generation",
        "generation_batch",
        "verification",
        "judge",
        "answer",
        "blind",
        "annotation",
        "ocr",
    ],
    **variables: str,
) -> list[BaseMessage]:
    """Render a prompt into a system and a user message.

    Raises ``KeyError`` when a template variable is missing. Substitution is single-pass, so a
    ``$`` inside a substituted value (for example passage text) is never interpreted.
    """
    return render_text(_read(name), name=name, **variables)


def fragment(
    name: Literal[
        "easy_distractors",
        "verification_quotes",
        "hard_grid",
        "deciding_quotes",
        "guess_resistance",
    ],
) -> str:
    """A prompt fragment (no ``---USER---`` part), appended to a system prompt by its setting."""
    return _read(name).strip()


def with_system_section(messages: list[BaseMessage], section: str) -> list[BaseMessage]:
    """Append ``section`` to the system message, after a blank line."""
    system, *rest = messages
    if not isinstance(system, SystemMessage) or not isinstance(system.content, str):
        raise TypeError("the first message must be a plain-text system message")
    return [SystemMessage(f"{system.content}\n\n{section}"), *rest]


def with_user_section(messages: list[BaseMessage], section: str) -> list[BaseMessage]:
    """Append ``section`` to the last (user) message, after a blank line."""
    *rest, user = messages
    if not isinstance(user, HumanMessage) or not isinstance(user.content, str):
        raise TypeError("the last message must be a plain-text user message")
    return [*rest, HumanMessage(f"{user.content}\n\n{section}")]


def render_text(text: str, *, name: str = "prompt", **variables: str) -> list[BaseMessage]:
    """``render`` for a prompt given as text, such as a candidate prompt tried offline."""
    system, separator, user = text.partition(_SEPARATOR)
    if not separator:
        raise ValueError(f"prompt {name!r} has no ---USER--- separator")
    return [
        SystemMessage(Template(system.strip()).substitute(variables)),
        HumanMessage(Template(user.strip()).substitute(variables)),
    ]


def with_cache_breakpoint(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Mark the system message as a prompt-cache breakpoint (C-38).

    The system text becomes one content block carrying ``cache_control``, which OpenRouter passes
    to providers that need it (Anthropic) and others ignore. The text itself is unchanged.
    """
    system, *rest = messages
    if not isinstance(system, SystemMessage) or not isinstance(system.content, str):
        return messages
    block = {"type": "text", "text": system.content, "cache_control": {"type": "ephemeral"}}
    return [SystemMessage([block]), *rest]
