"""The product's command line without the repository (docs/architecture.md#layering-rule): the
Docker image ships ``src/quiztonic`` alone, so the measurement commands and ``evals`` must stay out
of it."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from quiztonic.cli import app, measure
from tests.support.cli import command_names

LIST_COMMANDS = """
import json, sys
from typer.main import get_command
import quiztonic.cli as cli
command = get_command(cli.app)
names = command.list_commands(command.context_class(command))
print(json.dumps({"names": names, "evals": "evals" in sys.modules}))
"""


def test_a_checkout_adds_the_measurement_commands() -> None:
    assert measure.evals_root() == Path(__file__).resolve().parents[2]
    assert {"hash-key", "quality", "reading", "replay-verifier"} <= command_names(app)


def test_the_installed_package_has_the_product_commands_only(tmp_path: Path) -> None:
    # A copy of the package with no evals/ beside it, as `uv sync --no-editable` installs it.
    site = tmp_path / "site-packages"
    shutil.copytree(
        Path(measure.__file__).resolve().parents[2],
        site / "quiztonic",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    result = subprocess.run(  # noqa: S603 - this interpreter, fixed code
        [
            sys.executable,
            "-I",
            "-c",
            f"import sys; sys.path.insert(0, {str(site)!r})\n{LIST_COMMANDS}",
        ],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[2],  # evals/ in the working directory is ignored
        check=True,
    )
    assert json.loads(result.stdout) == {"names": ["hash-key", "config"], "evals": False}
