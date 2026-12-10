"""``quiztonic config``: tidy an old ``.env`` and read a setting's configured value (C-68).

``.env`` holds the credentials; settings that differ from the code's defaults go in the optional
``quiztonic.toml`` (docs/configuration.md#settings-file). A ``.env`` made from the former
``.env.example`` copied every default, which freezes them: a value in ``.env`` beats a code
default, so a new default never reached it. ``check`` lists its lines that repeat a default, and
those that would better live in the settings file, and the settings still under a former name
(``RENAMED_SETTINGS``); ``migrate`` removes, moves or renames them on the user's yes, after a
backup. ``start.sh`` runs ``migrate`` and ``get``, so the shell never repeats
the defaults.

No command prints a value read from ``.env``: only names, and where a setting would go.
"""

import io
import json
import os
import re
import tempfile
import textwrap
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any

import typer
from dotenv.parser import parse_stream
from pydantic import ValidationError

from quiztonic.config import (
    ADDRESS_VARIABLE,
    CONFIG_FILE_VARIABLE,
    RENAMED_SETTINGS,
    ConfigFileError,
    SettingSpec,
    config_file_path,
    parse_setting,
    setting_specs,
)

app = typer.Typer(
    help="Check and tidy the configuration (.env, quiztonic.toml).", no_args_is_help=True
)

# Exit code of `check` when it found lines to tidy (0: nothing to do).
TIDY_EXIT = 3


class Verdict(StrEnum):
    DEFAULT = "default"  # repeats the code default: removed
    MOVE = "move"  # a setting of its own: moved to the settings file
    KEEP = "keep"  # stays in .env, for the reason given
    RENAME = "rename"  # a former name (RENAMED_SETTINGS): rewritten under its new name
    UNKNOWN = "unknown"  # a QUIZTONIC_ name no setting has, or a value a setting refuses


@dataclass(frozen=True)
class Finding:
    name: str
    verdict: Verdict
    spec: SettingSpec | None = None
    value: Any = None  # the parsed value, for a move; never printed
    reason: str = ""


@dataclass(frozen=True)
class _Line:
    text: str
    key: str | None  # upper-cased; None for a comment, a blank or an unreadable line
    value: str | None
    commented_key: str | None  # `# QUIZTONIC_X=…`: the name of a commented-out setting


def _read_lines(text: str) -> list[_Line]:
    """``.env`` line by line, each read alone as python-dotenv reads it (as pydantic-settings
    and uv do). A line that does not parse alone (a quoted value spanning lines) is kept as is."""
    lines: list[_Line] = []
    for raw in text.splitlines(keepends=True):
        bindings = list(parse_stream(io.StringIO(raw)))
        key = value = commented = None
        if len(bindings) == 1 and not bindings[0].error and bindings[0].key:
            key, value = bindings[0].key.upper(), bindings[0].value
        else:
            stripped = raw.strip()
            if stripped.startswith("#"):
                inner = stripped.lstrip("#").strip()
                name = inner.split("=", 1)[0].strip().upper()
                if "=" in inner and name.startswith("QUIZTONIC_"):
                    commented = name
        lines.append(_Line(raw, key, value, commented))
    return lines


def _toml_value(table: dict[str, Any], spec: SettingSpec) -> tuple[bool, Any]:
    node: Any = table
    for part in spec.path:
        if not isinstance(node, dict) or part not in node:
            return False, None
        node = node[part]
    return True, node


def _read_toml(path: Path | None) -> dict[str, Any]:
    if path is None or not path.is_file():
        return {}
    with path.open("rb") as file:
        return tomllib.load(file)


def _toml_literal(value: Any) -> str | None:
    """The TOML text of a setting's value; ``None`` when TOML cannot hold it (no null)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str | Path):
        return json.dumps(str(value), ensure_ascii=False)
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return "[" + ", ".join(json.dumps(item, ensure_ascii=False) for item in value) + "]"
    return None


def classify(lines: list[_Line], toml: dict[str, Any], can_move: bool) -> list[Finding]:
    """What to do with each ``QUIZTONIC_*`` line of ``.env``; credentials and other tools'
    variables (``LANGSMITH_*``) are never listed. The last line of a name decides, as in dotenv.
    Settings move only to a settings file not yet written (``can_move``): one that exists may hold
    comments a rewrite would lose."""
    specs = {spec.env_name: spec for spec in setting_specs()}
    last: dict[str, _Line] = {}
    for line in lines:
        if line.key is not None:
            last[line.key] = line
    findings: list[Finding] = []
    for name, line in last.items():
        if name in RENAMED_SETTINGS:
            findings.append(_renamed(name, line, specs[RENAMED_SETTINGS[name]], can_move))
            continue
        spec = specs.get(name)
        if name in (CONFIG_FILE_VARIABLE, ADDRESS_VARIABLE) or (spec is not None and spec.secret):
            continue
        if spec is None:
            if name.startswith("QUIZTONIC_"):
                findings.append(Finding(name, Verdict.UNKNOWN, reason="no such setting"))
            continue
        try:
            value = parse_setting(spec, line.value or "")
        except ValidationError:
            findings.append(Finding(name, Verdict.UNKNOWN, spec, reason="invalid value"))
            continue
        in_toml, _ = _toml_value(toml, spec)
        if in_toml:
            findings.append(Finding(name, Verdict.KEEP, spec, reason="overrides the settings file"))
        elif value == spec.default:
            findings.append(Finding(name, Verdict.DEFAULT, spec))
        elif _toml_literal(value) is None:
            findings.append(
                Finding(name, Verdict.KEEP, spec, reason="the settings file cannot hold it")
            )
        elif not can_move:
            findings.append(
                Finding(name, Verdict.KEEP, spec, value, reason="add it to the settings file")
            )
        else:
            findings.append(Finding(name, Verdict.MOVE, spec, value))
    return findings


def _renamed(name: str, line: _Line, spec: SettingSpec, can_move: bool) -> Finding:
    """A line under a former name: removed when it repeats the default, moved to a settings file
    not yet written, else rewritten under the new name (an invalid value too: startup then names
    the problem)."""
    try:
        value = parse_setting(spec, line.value or "")
    except ValidationError:
        return Finding(name, Verdict.RENAME, spec)
    if value == spec.default:
        return Finding(name, Verdict.DEFAULT, spec)
    if can_move and _toml_literal(value) is not None:
        return Finding(name, Verdict.MOVE, spec, value)
    return Finding(name, Verdict.RENAME, spec)


def _location(spec: SettingSpec) -> str:
    """Where a setting goes in the settings file: ``[models] generation``."""
    if len(spec.path) == 1:
        return spec.path[0]
    return f"[{'.'.join(spec.path[:-1])}] {spec.path[-1]}"


def render_toml(findings: list[Finding]) -> str:
    """A settings file holding the moved settings: top-level ones first, then one table each."""
    top: list[str] = []
    tables: dict[str, list[str]] = {}
    for finding in findings:
        if finding.verdict is not Verdict.MOVE or finding.spec is None:
            continue
        spec = finding.spec
        line = f"{spec.path[-1]} = {_toml_literal(finding.value)}"
        if len(spec.path) == 1:
            top.append(line)
        else:
            tables.setdefault(".".join(spec.path[:-1]), []).append(line)
    parts = [
        "# QuizTonic settings that differ from the defaults (docs/configuration.md).\n"
        "# Credentials stay in .env.\n"
    ]
    if top:
        parts.append("\n".join(top) + "\n")
    parts.extend(f"[{name}]\n" + "\n".join(body) + "\n" for name, body in tables.items())
    return "\n".join(parts)


def tidy_env(lines: list[_Line], removed: set[str], renamed: dict[str, str] | None = None) -> str:
    """``.env`` without the ``removed`` names, and the ``renamed`` ones under their new name. A
    paragraph (lines between blank lines) left with
    no setting goes whole, its comments with it, and so does one made only of commented-out
    settings, as the former ``.env.example`` had; any other line stays as it was."""
    paragraphs: list[list[_Line]] = [[]]
    for line in lines:
        if line.text.strip():
            paragraphs[-1].append(line)
        elif paragraphs[-1]:
            paragraphs.append([])
    kept_paragraphs: list[str] = []
    for paragraph in paragraphs:
        if not paragraph:
            continue
        settings = [line for line in paragraph if line.key is not None]
        dropped = [line for line in settings if line.key in removed]
        templates = all(
            line.commented_key is not None or line.text.lstrip().startswith("#")
            for line in paragraph
        ) and any(line.commented_key is not None for line in paragraph)
        if (settings and len(dropped) == len(settings)) or (not settings and templates):
            continue
        body = "".join(
            _rename(line, renamed or {})
            for line in paragraph
            if line.key not in removed or not line.key
        )
        kept_paragraphs.append(body if body.endswith("\n") else body + "\n")
    return "\n".join(kept_paragraphs)


def _rename(line: _Line, renamed: dict[str, str]) -> str:
    if line.key is None or line.key not in renamed:
        return line.text
    pattern = re.compile(rf"\b{re.escape(line.key)}\b", re.IGNORECASE)
    return pattern.sub(renamed[line.key], line.text, count=1)


def _write_private(path: Path, text: str) -> None:
    """Write ``path`` readable by its owner only, through a file beside it moved over the old
    one, so a failure halfway leaves the old file whole."""
    descriptor, name = tempfile.mkstemp(prefix=f"{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(text)
        temporary.chmod(0o600)
        temporary.replace(path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


@dataclass(frozen=True)
class Plan:
    env_file: Path
    toml_file: Path | None
    lines: list[_Line]
    findings: list[Finding]

    def of(self, verdict: Verdict) -> list[Finding]:
        return [f for f in self.findings if f.verdict is verdict]

    @property
    def actionable(self) -> bool:
        return bool(self.of(Verdict.DEFAULT) or self.of(Verdict.MOVE) or self.of(Verdict.RENAME))


def _toml_path(lines: list[_Line]) -> Path | None:
    """The settings file the server will read: the environment's ``QUIZTONIC_CONFIG_FILE``,
    else the one ``.env`` sets (``uv run --env-file .env`` exports it), else the default."""
    environ = dict(os.environ)
    if CONFIG_FILE_VARIABLE not in environ:
        for line in lines:
            if line.key == CONFIG_FILE_VARIABLE and line.value is not None:
                environ[CONFIG_FILE_VARIABLE] = line.value
    return config_file_path(environ)


def plan(env_file: Path) -> Plan:
    text = env_file.read_text(encoding="utf-8") if env_file.is_file() else ""
    lines = _read_lines(text)
    toml_file = _toml_path(lines)
    can_move = toml_file is not None and not toml_file.exists()
    findings = classify(lines, _read_toml(toml_file), can_move)
    return Plan(env_file, toml_file, lines, findings)


def report(current: Plan) -> list[str]:
    """What ``check`` prints: names and destinations, never a value."""
    out: list[str] = []
    toml_name = str(current.toml_file) if current.toml_file else "the settings file"
    if defaults := current.of(Verdict.DEFAULT):
        out.append(f"{len(defaults)} line(s) of {current.env_file} repeat the default value:")
        names = ", ".join(f.name for f in defaults)
        out.extend(textwrap.wrap(names, width=96, initial_indent="  ", subsequent_indent="  "))
    if moves := current.of(Verdict.MOVE):
        out.append(f"{len(moves)} setting(s) would better live in {toml_name}:")
        out.extend(f"  - {f.name} -> {_location(f.spec)}" for f in moves if f.spec)
    if renames := current.of(Verdict.RENAME):
        out.append(f"{len(renames)} setting(s) to rename in {current.env_file}:")
        out.extend(f"  - {f.name} -> {f.spec.env_name}" for f in renames if f.spec)
    if keeps := current.of(Verdict.KEEP):
        out.append(f"{len(keeps)} setting(s) stay in {current.env_file}:")
        out.extend(f"  - {f.name} ({f.reason})" for f in keeps)
    if unknown := current.of(Verdict.UNKNOWN):
        out.append(f"{len(unknown)} line(s) to fix by hand:")
        out.extend(f"  - {f.name} ({f.reason})" for f in unknown)
    return out


def apply(current: Plan, now: datetime | None = None) -> Path:
    """Remove the default lines, move the others to a new settings file, rename the former names;
    return the backup."""
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    backup = current.env_file.with_name(f"{current.env_file.name}.backup-{stamp}")
    _write_private(backup, "".join(line.text for line in current.lines))
    moves = current.of(Verdict.MOVE)
    if moves:
        if current.toml_file is None or current.toml_file.exists():
            raise RuntimeError("settings can be moved only to a settings file not yet written")
        current.toml_file.write_text(render_toml(moves), encoding="utf-8")
    removed = {f.name for f in current.findings if f.verdict in (Verdict.DEFAULT, Verdict.MOVE)}
    renamed = {f.name: f.spec.env_name for f in current.of(Verdict.RENAME) if f.spec}
    _write_private(current.env_file, tidy_env(current.lines, removed, renamed))
    return backup


EnvFile = Annotated[Path, typer.Option("--env-file", help="The .env file to read.")]


@app.command("check")
def check(env_file: EnvFile = Path(".env")) -> None:
    """List the lines of .env that repeat a default or would better live in quiztonic.toml.

    Exits with 3 when there is something to tidy (`quiztonic config migrate`), 0 otherwise.
    """
    current = _plan_or_exit(env_file)
    for line in report(current):
        typer.echo(line)
    if current.actionable:
        typer.echo("Tidy it with: uv run quiztonic config migrate")
        raise typer.Exit(TIDY_EXIT)


@app.command("migrate")
def migrate(
    env_file: EnvFile = Path(".env"),
    yes: Annotated[bool, typer.Option("--yes", help="Apply without asking.")] = False,
    indent: Annotated[str, typer.Option(hidden=True)] = "",
) -> None:
    """Remove the lines of .env that repeat a default, move the other settings to
    quiztonic.toml and rename former names, after a backup of .env; asks first unless --yes."""
    current = _plan_or_exit(env_file)
    if not current.actionable:
        return
    for line in report(current):
        typer.echo(indent + line)
    if not yes and not typer.confirm(f"{indent}Tidy {env_file} now (a backup is kept)?"):
        typer.echo(f"{indent}Left as it is. Later: uv run quiztonic config migrate")
        return
    backup = apply(current)
    moved = len(current.of(Verdict.MOVE))
    typer.echo(f"{indent}Done: {env_file} tidied, backup in {backup}.")
    if moved:
        typer.echo(f"{indent}{moved} setting(s) now in {current.toml_file}.")


@app.command("get")
def get(
    names: Annotated[list[str], typer.Argument(help="Dotted names, such as memory.path.")],
    env_file: EnvFile = Path(".env"),
) -> None:
    """Print, one line per name, the value a person set for each setting (environment, then
    .env, then quiztonic.toml); an empty line when it is left at its default. Credentials are
    refused."""
    specs = {spec.dotted: spec for spec in setting_specs() if not spec.secret}
    if unknown := [name for name in names if name not in specs]:
        typer.echo(f"Not a setting this command reads: {', '.join(unknown)}", err=True)
        raise typer.Exit(2)
    current = _plan_or_exit(env_file)
    toml = _read_toml(current.toml_file)
    for name in names:
        typer.echo(_configured(specs[name], current.lines, toml))


def _configured(spec: SettingSpec, lines: list[_Line], toml: dict[str, Any]) -> str:
    if spec.env_name in os.environ:
        return os.environ[spec.env_name]
    for line in reversed(lines):
        if line.key == spec.env_name:
            return line.value or ""
    found, value = _toml_value(toml, spec)
    return _env_text(value) if found else ""


def _plan_or_exit(env_file: Path) -> Plan:
    """The plan for ``env_file``, or a one-line error for a settings file that cannot be read."""
    try:
        return plan(env_file)
    except (ConfigFileError, tomllib.TOMLDecodeError, OSError) as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(2) from exc


def _env_text(value: Any) -> str:
    """A TOML value as an environment variable would spell it."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    return str(value)
