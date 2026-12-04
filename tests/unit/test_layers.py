"""The dependency rule between packages (DESIGN section 2), checked on every import.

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
    "config": frozenset({"observability.logging"}),
    "ingestion": BASE,
    "llm": BASE,
    # The embeddings adapter is a model call: it shares the cost tracker, the response cache
    # and the upstream error mapping of llm.
    "retrieval": BASE | {"llm"},
    "generation": BASE | {"ingestion", "llm", "retrieval"},
    # Trace metadata names the prompt and rubric versions and the costs of a generation.
    "observability.tracing": BASE | {"generation", "llm"},
    "service": BASE | {"generation", "ingestion", "llm", "observability.tracing", "retrieval"},
    # A live diagnostic that renders the real prompts: above generation.
    "smoke": BASE | {"generation", "llm"},
    # The composition root: builds the real dependencies for the API and the CLI.
    "wiring": BASE | {"llm", "retrieval", "service"},
    "api": BASE | {"service", "wiring"},
    "cli": BASE | {"cli_bench", "cli_costs", "cli_tracing", "service", "wiring"},
    "cli_tracing": BASE,
    "cli_costs": BASE,
    "cli_bench": BASE | {"cli", "cli_costs", "cli_tracing", "service", "wiring"},
}

# The measurement commands still reach into the packages they measure. They are to leave the
# product's command line (project review, decision 2); each entry goes with them.
KNOWN_EXCEPTIONS = {
    ("cli", "generation"),  # replay-verifier reads the verifier's EVIDENCE_K
    ("cli_bench", "ingestion"),  # bench commands re-read documents
    ("cli_bench", "llm"),  # judge calibration builds its own models and cost tracker
    ("cli_costs", "llm"),  # the response cache's spending summary
}


def _unit(parts: tuple[str, ...]) -> str:
    """The layer a module belongs to: its top-level name, observability split in two."""
    names = list(parts)
    if names and names[-1] == "__init__":
        names.pop()
    if not names:
        return "__init__"
    if names[0] == "observability" and len(names) > 1:
        return f"observability.{names[1]}"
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


def test_every_module_has_a_layer() -> None:
    units = {_unit(p.relative_to(ROOT).with_suffix("").parts) for p in ROOT.rglob("*.py")}
    assert units <= ALLOWED.keys(), f"give these modules a layer: {sorted(units - ALLOWED.keys())}"


def test_imports_follow_the_dependency_rule() -> None:
    edges = _imports()
    violations = {edge for edge in edges if edge[1] not in ALLOWED.get(edge[0], frozenset())}
    new = {edge: edges[edge] for edge in violations - KNOWN_EXCEPTIONS}
    assert not new, f"imports against DESIGN section 2: {new}"
    fixed = KNOWN_EXCEPTIONS - violations
    assert not fixed, f"no longer needed, remove from KNOWN_EXCEPTIONS: {sorted(fixed)}"


def test_the_rule_catches_a_forbidden_import() -> None:
    # domain depends on nothing: an import of llm from it must be reported.
    assert "llm" not in ALLOWED["domain"]
    assert _unit(("observability", "tracing")) == "observability.tracing"
    assert _unit(("api", "routes")) == "api" and _unit(("__init__",)) == "__init__"
