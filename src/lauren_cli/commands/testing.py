"""``lauren test`` — run the project test suite via pytest."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import typer

from lauren_cli.console import debug
from lauren_cli.errors import LaurenCLIError
from lauren_cli.project_env import module_available, python_path

__all__ = ["test"]


def test(
    extra_args: list[str] | None = typer.Argument(
        None,
        help="Extra arguments passed verbatim to pytest (after --).",
    ),
    coverage: bool = typer.Option(
        False,
        "--coverage",
        "-c",
        help="Enable coverage reporting (requires pytest-cov).",
    ),
    env_file: str = typer.Option(
        ".env.test",
        "--env-file",
        help="Path to a test-specific .env file.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print debug output."),
) -> None:
    """Run the project's pytest suite with the correct PYTHONPATH.

    Sets ``src/`` on ``PYTHONPATH`` before invoking pytest so that package
    imports resolve correctly without an editable install.  Pass additional
    pytest arguments after ``--``.

    Examples::

        lauren test
        lauren test --coverage
        lauren test -- -k auth -x
    """
    cwd = Path.cwd()
    if not module_available("pytest"):
        raise LaurenCLIError(
            what="pytest is not installed in this project.",
            cause=f"Looked in the environment of {sys.executable}",
            fix="Install it: uv add --dev pytest  or  pip install pytest",
        )

    env = dict(os.environ)
    env["PYTHONPATH"] = python_path(cwd)

    # Load .env.test if it exists (takes precedence over .env)
    test_env_path = cwd / env_file
    if test_env_path.is_file():
        from dotenv import dotenv_values

        for k, v in dotenv_values(test_env_path).items():
            env[k] = v or ""
        debug(f"Loaded {env_file}", verbose)

    # Build pytest command
    cmd: list[str] = [sys.executable, "-m", "pytest"]

    if coverage:
        cmd.extend(["--cov=src", "--cov-report=term-missing"])

    if extra_args:
        cmd.extend(extra_args)

    debug(f"Running: {' '.join(cmd)}", verbose)
    result = subprocess.run(cmd, env=env, cwd=cwd)
    raise typer.Exit(result.returncode)
