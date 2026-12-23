"""``lauren typecheck`` — run static type checking via mypy or pyright."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import typer

from lauren_cli.errors import LaurenCLIError
from lauren_cli.project_env import module_available as _module_available
from lauren_cli.project_env import python_path

__all__ = ["typecheck"]


def typecheck(
    use_mypy: bool = typer.Option(
        False,
        "--mypy",
        help="Force use of mypy regardless of availability.",
    ),
    use_pyright: bool = typer.Option(
        False,
        "--pyright",
        help="Force use of pyright regardless of availability.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print debug output."),
) -> None:
    """Run static type checking on the project source.

    Uses mypy if installed, otherwise falls back to pyright.  Use ``--mypy``
    or ``--pyright`` to force a specific checker.

    Examples::

        lauren typecheck
        lauren typecheck --mypy
        lauren typecheck --pyright
    """
    if use_mypy and use_pyright:
        raise LaurenCLIError(
            what="Cannot use both --mypy and --pyright simultaneously.",
            fix="Choose one: lauren typecheck --mypy  or  lauren typecheck --pyright",
        )

    cwd = Path.cwd()
    env = dict(os.environ)
    env["PYTHONPATH"] = python_path(cwd)

    def _run_mypy() -> int:
        cmd = [sys.executable, "-m", "mypy", "src/"]
        return subprocess.run(cmd, env=env).returncode

    def _run_pyright() -> int:
        cmd = ["pyright", "--pythonpath", sys.executable, "src/"]
        return subprocess.run(cmd, env=env).returncode

    if use_mypy:
        if not _module_available("mypy"):
            raise LaurenCLIError(
                what="mypy is not installed.",
                fix="Install it: pip install mypy  or  uv add --dev mypy",
            )
        raise typer.Exit(_run_mypy())

    if use_pyright:
        if not shutil.which("pyright"):
            raise LaurenCLIError(
                what="pyright is not installed.",
                fix="Install it: npm install -g pyright  or  pip install pyright",
            )
        raise typer.Exit(_run_pyright())

    # Auto-detect
    has_mypy = _module_available("mypy")
    has_pyright = shutil.which("pyright")

    if has_mypy:
        raise typer.Exit(_run_mypy())
    if has_pyright:
        raise typer.Exit(_run_pyright())

    raise LaurenCLIError(
        what="No type checker found.",
        cause="Neither mypy nor pyright is installed.",
        fix=("Install mypy:    pip install mypy\n   Install pyright: pip install pyright"),
    )
