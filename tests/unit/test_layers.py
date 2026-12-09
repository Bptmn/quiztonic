"""The dependency rule between packages (docs/architecture.md#layering-rule), checked on every
import.

The rule is read from the source with ``ast`` (no extra dependency), function-level imports
included. A new top-level module must be given its place in ``ALLOWED``.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "src" / "quiztonic"

# Usable by every layer: settings, domain models, logging, the version, the PNG codec.
BASE = frozenset({"__init__", "config", "domain", "observability.logging", "png"})

ALLOWED: dict[str, frozenset[str]] = {
    "__init__": frozenset(),
    "domain": frozenset(),
    "png": frozenset(),
    "observability": frozenset(),  # the package's empty __init__
    "observability.logging": frozenset(),
    "config": frozenset({"domain", "observability.logging"}),
    "ingestion": BASE,
    "llm": BASE,
    # The embeddings adapter is a model call: it shares the cost tracker, the response cache
    # and the upstream error mapping of llm.
    "retrieval": BASE | {"llm"},
    "generation": BASE | {"ingestion", "llm", "retrieval"},
    # The quiz memory: domain models in a SQLite file, no model call.
    "storage": BASE,
    # Trace metadata names the prompt and rubric versions and the costs of a generation.
    "observability.tracing": BASE | {"generation", "llm"},
    "service": BASE | {"generation", "ingestion", "llm", "observability.tracing", "retrieval"},
    # A live diagnostic that renders the real prompts: above generation.
    "smoke": BASE | {"generation", "llm"},
    # The composition root: builds the real dependencies for the API and the CLI.
    # It also installs the LangSmith client that masks document text (F-31).
    "wiring": BASE | {"llm", "observability.tracing", "retrieval", "service"},
    "api": BASE | {"service", "storage", "wiring"},
    # The product's command line adds the measurement commands when evals/ is there.
    "cli": BASE | {"cli.measure"},
    # The quality and reading benches, replays and checks measure the internals they reach
    # into; the installed package leaves them out (docs/architecture.md#layering-rule).
    "cli.measure": BASE | {"cli", "generation", "ingestion", "llm", "wiring"},
}


def _unit(parts: tuple[str, ...]) -> str:
    """The layer a module belongs to: its top-level name, with observability split in two and
    the measurement commands apart from the product's command line."""
    names = list(parts)
    if names and names[-1] == "__init__":
        names.pop()
    if not names:
        return "__init__"
    if names[0] == "observability" and len(names) > 1:
        return f"observability.{names[1]}"
    if names[:2] == ["cli", "measure"]:
        return "cli.measure"
    return names[0]


def _is_module(name: str) -> bool:
    return (ROOT / f"{name}.py").exists() or (ROOT / name / "__init__.py").exists()


def _imports() -> dict[tuple[str, str], list[str]]:
    edges: dict[tuple[str, str], list[str]] = {}
    for path in sorted(ROOT.rglob("*.py")):
        relative = path.relative_to(ROOT).with_suffix("")
        source = _unit(relative.parts)
        for node in ast.walk(ast.parse(path.read_text())):
            modules: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                if node.module == "quiztonic":  # a submodule, or a name of quiztonic/__init__
                    modules = [
                        f"quiztonic.{a.name}" if _is_module(a.name) else "quiztonic"
                        for a in node.names
                    ]
                elif node.module.startswith("quiztonic."):
                    modules = [node.module]
            elif isinstance(node, ast.Import):
                modules = [a.name for a in node.names if a.name.startswith("quiztonic")]
            for module in modules:
                target = _unit(tuple(module.split(".")[1:]))
                if target != source:
                    edges.setdefault((source, target), []).append(f"{relative}.py:{node.lineno}")
    return edges


def _evals_imports() -> dict[str, list[str]]:
    """Every import of the ``evals`` measurement package, by the layer that makes it. Relative
    imports are banned by ruff (TID252), so the absolute ones are all there is."""
    found: dict[str, list[str]] = {}
    for path in sorted(ROOT.rglob("*.py")):
        relative = path.relative_to(ROOT).with_suffix("")
        source = _unit(relative.parts)
        for node in ast.walk(ast.parse(path.read_text())):
            names: list[str] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            if any(name == "evals" or name.startswith("evals.") for name in names):
                found.setdefault(source, []).append(f"{relative}.py:{node.lineno}")
    return found


def test_every_module_has_a_layer() -> None:
    units = {_unit(p.relative_to(ROOT).with_suffix("").parts) for p in ROOT.rglob("*.py")}
    assert units <= ALLOWED.keys(), f"give these modules a layer: {sorted(units - ALLOWED.keys())}"


def test_imports_follow_the_dependency_rule() -> None:
    edges = _imports()
    violations = {
        edge: places
        for edge, places in edges.items()
        if edge[1] not in ALLOWED.get(edge[0], frozenset())
    }
    assert not violations, f"imports against docs/architecture.md#layering-rule: {violations}"


def test_the_rule_catches_a_forbidden_import() -> None:
    # domain depends on nothing: an import of llm from it must be reported.
    assert "llm" not in ALLOWED["domain"]
    assert _unit(("observability", "tracing")) == "observability.tracing"
    assert _unit(("api", "routes")) == "api" and _unit(("__init__",)) == "__init__"
    assert _unit(("cli", "tracing")) == "cli" and _unit(("cli", "measure", "ocr")) == "cli.measure"
    # The product (the API, the service) never reaches the measurement commands.
    assert all("cli.measure" not in ALLOWED[unit] for unit in ALLOWED if unit != "cli")


def test_only_the_measurement_commands_import_evals() -> None:
    # evals/ is not in the installed package: the API and the service must never reach it.
    found = _evals_imports()
    assert set(found) <= {"cli.measure"}, f"evals imported outside cli.measure: {found}"
    assert "cli.measure" in found  # the scan sees the imports that do exist
