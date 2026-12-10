"""The variables table of docs/configuration.md lists every setting of config.py, and only those,
with the code's defaults.

Only table rows count, so the prose may quote misspelled names as examples. A row may abbreviate
the names of one group: after ``QUIZTONIC_MODELS__GENERATION``, a bare ``__VERIFICATION`` means
``QUIZTONIC_MODELS__VERIFICATION``. Its default cell gives one value per name, in order (or one
value for all), each in backticks or the word ``empty``; ``required`` marks the credentials, and a
link to models-and-costs.md sends the model ids to its routing table, which owns them.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

from quiztonic.config import (
    ADDRESS_VARIABLE,
    CONFIG_FILE_VARIABLE,
    SettingSpec,
    parse_setting,
    setting_specs,
)

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "configuration.md"
MODELS_DOC = ROOT / "docs" / "models-and-costs.md"

# Settings read under a third-party standard name, without the QUIZTONIC_ prefix.
THIRD_PARTY = {"OPENROUTER_API_KEY"}
# Variables the table documents that are not settings: the path of the settings file itself.
NOT_SETTINGS = {CONFIG_FILE_VARIABLE, ADDRESS_VARIABLE}
_CODE = re.compile(r"`([A-Z_][A-Z0-9_]*)`")
_VALUE = re.compile(r"`([^`]*)`|\bempty\b")


@dataclass(frozen=True)
class Row:
    names: list[str]
    default: str


def _rows() -> list[Row]:
    rows: list[Row] = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        names: list[str] = []
        group = ""
        for name in _CODE.findall(cells[0]):
            if name.startswith("__") and group:
                names.append(group + name[2:])
            elif name.startswith("QUIZTONIC_") or name in THIRD_PARTY:
                names.append(name)
                group = name.rsplit("__", 1)[0] + "__" if "__" in name else ""
        if names and len(cells) > 1:
            rows.append(Row(names, cells[1]))
    return rows


def _specs() -> dict[str, SettingSpec]:
    return {spec.env_name: spec for spec in setting_specs()}


def _doc_names() -> set[str]:
    return {name for row in _rows() for name in row.names}


def test_every_setting_is_documented() -> None:
    missing = sorted(set(_specs()) - _doc_names())
    assert not missing, f"settings missing from docs/configuration.md: {missing}"


def test_every_documented_setting_exists() -> None:
    unknown = sorted(_doc_names() - set(_specs()) - NOT_SETTINGS)
    assert not unknown, f"docs/configuration.md names settings config.py lacks: {unknown}"


def _model_defaults() -> dict[str, str]:
    """The routing table of models-and-costs.md: task, then the default model id."""
    defaults: dict[str, str] = {}
    for line in MODELS_DOC.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 3:
            task = re.match(r"`([a-z_]+)`", cells[0])
            model = re.match(r"`([^`]+)`", cells[2])
            if task and model:
                defaults[task.group(1)] = model.group(1)
    return defaults


def _documented_defaults() -> list[tuple[SettingSpec, str]]:
    """Each documented setting with the default the table shows for it."""
    specs = _specs()
    pairs: list[tuple[SettingSpec, str]] = []
    for row in _rows():
        if set(row.names) <= NOT_SETTINGS:
            continue
        if "required" in row.default:
            assert all(specs[name].required for name in row.names), row.names
            continue
        if "models-and-costs.md" in row.default:
            models = _model_defaults()
            pairs.extend((specs[name], models[specs[name].path[-1]]) for name in row.names)
            continue
        values = [match.group(1) or "" for match in _VALUE.finditer(row.default)]
        if len(values) == 1:
            values *= len(row.names)
        assert len(values) == len(row.names), f"one default per name in the row of {row.names}"
        pairs.extend(zip((specs[name] for name in row.names), values, strict=True))
    return pairs


def test_every_setting_has_a_documented_default() -> None:
    documented = {spec.env_name for spec, _ in _documented_defaults()}
    missing = sorted(name for name, spec in _specs().items() if not spec.required)
    assert sorted(set(missing) - documented) == []


_DEFAULTS = _documented_defaults()


@pytest.mark.parametrize(("spec", "shown"), _DEFAULTS, ids=[spec.env_name for spec, _ in _DEFAULTS])
def test_the_documented_default_is_the_code_default(spec: SettingSpec, shown: str) -> None:
    assert parse_setting(spec, shown) == spec.default, (
        f"docs/configuration.md shows {shown!r} for {spec.env_name}; config.py has {spec.default!r}"
    )
