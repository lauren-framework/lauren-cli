"""``lauren lint`` — run ruff check and ruff format."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import typer

from lauren_cli.errors import LaurenCLIError
from lauren_cli.project_env import module_available

__all__ = ["lint"]


def lint(
    fix: bool = typer.Option(
        False,
        "--fix",
        "-f",
        help="Auto-fix lint issues and format files in-place.",
    ),
) -> None:
    """Lint and format the project with ruff.

    Runs ``ruff check src/ tests/`` followed by ``ruff format --check src/ tests/``.
    Use ``--fix`` to auto-correct issues instead of just reporting them.

    Examples::

        lauren lint
        lauren lint --fix
    """
    if not module_available("ruff"):
        raise LaurenCLIError(
            what="ruff is not installed in this project.",
            cause=f"Looked in the environment of {sys.executable}",
            fix="Install it: pip install ruff  or  uv add --dev ruff",
        )

    cwd = Path.cwd()
    targets: list[str] = []
    for candidate in ("src", "tests"):
        if (cwd / candidate).is_dir():
            targets.append(candidate)

    if not targets:
        targets = ["."]

    exit_code = 0

    # ruff check
    check_cmd = [sys.executable, "-m", "ruff", "check"]
    if fix:
        check_cmd.append("--fix")
    check_cmd.extend(targets)
    result = subprocess.run(check_cmd)
    if result.returncode != 0:
        exit_code = result.returncode

    # ruff format
    fmt_cmd = [sys.executable, "-m", "ruff", "format"]
    if not fix:
        fmt_cmd.append("--check")
    fmt_cmd.extend(targets)
    result = subprocess.run(fmt_cmd)
    if result.returncode != 0:
        exit_code = result.returncode

    raise typer.Exit(exit_code)
