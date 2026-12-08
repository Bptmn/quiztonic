"""The variables table of docs/configuration.md lists every setting of config.py, and only those.

Only table rows count, so the prose may quote misspelled names as examples. A row may abbreviate
the names of one group: after ``QUIZTONIC_MODELS__GENERATION``, a bare ``__VERIFICATION`` means
``QUIZTONIC_MODELS__VERIFICATION``.
"""

import re
from collections.abc import Iterator
from pathlib import Path

from pydantic import BaseModel

from quiztonic.config import Settings

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "configuration.md"

# Settings read under a third-party standard name, without the QUIZTONIC_ prefix.
THIRD_PARTY = {"OPENROUTER_API_KEY"}
_CODE = re.compile(r"`([A-Z_][A-Z0-9_]*)`")


def _env_names(model: type[BaseModel], prefix: str) -> Iterator[str]:
    """Environment names of a settings model, nested groups joined by ``__``."""
    for name, field in model.model_fields.items():
        annotation = field.annotation
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            yield from _env_names(annotation, f"{prefix}{name.upper()}__")
            continue
        aliases = getattr(field.validation_alias, "choices", None)
        if aliases:  # a third-party standard name such as OPENROUTER_API_KEY
            yield next(str(a) for a in aliases if str(a).isupper())
        else:
            yield f"{prefix}{name.upper()}"


def _code_names() -> set[str]:
    prefix = Settings.model_config.get("env_prefix", "")
    delimiter = Settings.model_config.get("env_nested_delimiter")
    assert prefix == "QUIZTONIC_" and delimiter == "__", "update _env_names to the new scheme"
    return set(_env_names(Settings, prefix))


def _doc_names() -> set[str]:
    names: set[str] = set()
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        group = ""
        for name in _CODE.findall(line):
            if name.startswith("__") and group:
                names.add(group + name[2:])
            elif name.startswith("QUIZTONIC_") or name in THIRD_PARTY:
                names.add(name)
                group = name.rsplit("__", 1)[0] + "__" if "__" in name else ""
    return names


def test_every_setting_is_documented() -> None:
    missing = sorted(_code_names() - _doc_names())
    assert not missing, f"settings missing from docs/configuration.md: {missing}"


def test_every_documented_setting_exists() -> None:
    documented = {n for n in _doc_names() if n.startswith("QUIZTONIC_")}
    unknown = sorted(documented - _code_names())
    assert not unknown, f"docs/configuration.md names settings config.py lacks: {unknown}"
