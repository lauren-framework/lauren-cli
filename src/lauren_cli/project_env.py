"""Run commands in the environment of the user's project.

``uv tool install lauren-cli`` gives the CLI an environment of its own, where
neither the project nor ``lauren`` is installed. Commands that need the project
therefore restart themselves with the interpreter of the project's virtual
environment. The CLI's own packages are appended to ``sys.path`` there, so the
project does not have to install them and its own versions always win.
"""

from __future__ import annotations

import importlib.machinery
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

__all__ = ["module_available", "project_python", "python_path", "restart_in_project", "run_server"]

#: Commands that import the project or run its tools.
PROJECT_COMMANDS = frozenset(
    {
        "build",
        "check",
        "dev",
        "doctor",
        "graph",
        "info",
        "lint",
        "manifest",
        "openapi",
        "routes",
        "run",
        "test",
        "typecheck",
    }
)

#: Set in the restarted process: the paths that belong to the CLI, not the project.
_CLI_PATHS = "_LAUREN_CLI_PATHS"

# Dropping "" keeps a rich.py or typer.py in the current directory from being
# imported in place of the real package.
_BOOTSTRAP = """\
import os, sys
if sys.version_info < (3, 11):
    sys.exit("error: the project's virtual environment needs Python 3.11 or newer")
sys.path[:] = [p for p in sys.path if p] + os.environ["_LAUREN_CLI_PATHS"].split(os.pathsep)
sys.argv[0] = "lauren"
from lauren_cli.main import main
main()
"""


def project_python(cwd: Path) -> Path | None:
    """Return the interpreter of the project's virtual environment, if it has one.

    ``.venv`` (or ``UV_PROJECT_ENVIRONMENT``) comes before an activated
    environment, as it does for ``uv run``.
    """
    candidates = [cwd / os.environ.get("UV_PROJECT_ENVIRONMENT", ".venv")]
    if active := os.environ.get("VIRTUAL_ENV"):
        candidates.append(Path(active))
    for env in candidates:
        for relative in ("bin/python", "Scripts/python.exe"):
            if (env / relative).is_file():
                return env / relative
    return None


def restart_in_project(argv: Sequence[str]) -> None:
    """Restart the CLI in the project's environment when *argv* needs it.

    Returns when there is nothing to do; otherwise it does not return.
    """
    command = next((arg for arg in argv if not arg.startswith("-")), None)
    if command not in PROJECT_COMMANDS or "--help" in argv or _CLI_PATHS in os.environ:
        return
    python = project_python(Path.cwd())
    if python is None or python.parent.parent.resolve() == Path(sys.prefix).resolve():
        return

    import typer

    import lauren_cli

    own = {str(Path(module.__file__).resolve().parents[1]) for module in (lauren_cli, typer) if module.__file__}
    os.environ[_CLI_PATHS] = os.pathsep.join(sorted(own))
    _replace_process([str(python), "-c", _BOOTSTRAP, *argv])


def module_available(name: str) -> bool:
    """Whether the project can import *name*; the CLI's own packages do not count."""
    if name in sys.builtin_module_names:
        return True
    own = os.environ.get(_CLI_PATHS, "").split(os.pathsep)
    path = [entry for entry in sys.path if entry == "" or entry not in own]
    return importlib.machinery.PathFinder.find_spec(name, path) is not None


def python_path(cwd: Path) -> str:
    """``PYTHONPATH`` with ``src/`` in front, so imports work without an install."""
    existing = os.environ.get("PYTHONPATH", "")
    return os.pathsep.join(filter(None, [str(cwd / "src"), existing]))


def run_server(cmd: list[str]) -> None:
    """Run a server command in place of this process.

    Replacing the process matters in containers: ``SIGTERM`` then reaches the
    server itself, which can finish its requests before it stops.
    """
    os.environ["PYTHONPATH"] = python_path(Path.cwd())
    _replace_process(cmd)


def _replace_process(cmd: list[str]) -> None:
    if sys.platform == "win32":  # exec would return to the shell at once
        sys.exit(subprocess.run(cmd).returncode)
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(cmd[0], cmd)
