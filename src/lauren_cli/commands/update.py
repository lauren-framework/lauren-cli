"""``lauren update`` — self-update the CLI to the latest PyPI release."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from importlib.metadata import version as pkg_version
from pathlib import Path

import httpx
import typer

from lauren_cli.console import console, ok, warn
from lauren_cli.errors import LaurenCLIError

__all__ = ["update"]

_PYPI_URL = "https://pypi.org/pypi/lauren-cli/json"


def _current_version() -> str:
    """Return the currently installed ``lauren-cli`` version.

    :return: Installed version string.
    :rtype: str
    """
    try:
        return pkg_version("lauren-cli")
    except Exception:
        return "0.0.0"


def _latest_pypi_version(dry_run: bool = False) -> str | None:
    """Fetch the latest ``lauren-cli`` version from PyPI.

    Returns ``None`` when *dry_run* is True (avoids network dependency).

    :param dry_run: Skip network access and return None.
    :type dry_run: bool
    :return: Latest version string, or None.
    :rtype: str | None
    :raises LaurenCLIError: When the PyPI request fails.
    """
    if dry_run:
        return None

    try:
        resp = httpx.get(_PYPI_URL, timeout=10.0)
        resp.raise_for_status()
        return resp.json()["info"]["version"]
    except httpx.HTTPStatusError as exc:
        raise LaurenCLIError(
            what="Failed to fetch version information from PyPI.",
            cause=f"HTTP {exc.response.status_code} from {_PYPI_URL}",
            fix="Check your network connection and try again.",
        ) from exc
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise LaurenCLIError(
            what="Failed to parse PyPI response.",
            cause=str(exc),
            fix="Check your network connection and try again.",
        ) from exc


def _release(version: str) -> tuple[int, ...]:
    """The numeric part of *version*, enough to order releases."""
    match = re.match(r"\d+(?:\.\d+)*", version)
    return tuple(int(part) for part in match.group().split(".")) if match else ()


def _run_upgrade() -> int:
    """Run the appropriate upgrade command and return the exit code.

    A ``uv tool`` installation is upgraded as one; any other is upgraded in
    its own environment, with uv when available and pip otherwise.

    :return: Exit code from the package manager.
    :rtype: int
    """
    # uv writes this file into every environment made by `uv tool install`.
    if (Path(sys.prefix) / "uv-receipt.toml").is_file():
        cmd = ["uv", "tool", "upgrade", "lauren-cli"]
    elif shutil.which("uv"):
        cmd = ["uv", "pip", "install", "--python", sys.executable, "--upgrade", "lauren-cli"]
    else:
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "lauren-cli"]

    result = subprocess.run(cmd)
    return result.returncode


def update(
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Skip the confirmation prompt.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show the installed version only; makes no network request.",
    ),
) -> None:
    """Self-update lauren-cli to the latest version on PyPI.

    Examples::

        lauren update
        lauren update --yes
        lauren update --dry-run
    """
    current = _current_version()

    if dry_run:
        console.print(f"Current version: [bold]{current}[/bold]")
        console.print("[dim]Dry run — no network request made.[/dim]")
        return

    with console.status("[cyan]Checking PyPI for updates…[/cyan]"):
        latest = _latest_pypi_version(dry_run=dry_run)

    if latest is None or _release(latest) <= _release(current):
        ok(f"lauren-cli {current} is already the latest version.")
        return

    console.print(f"Update available: [bold]{current}[/bold] → [bold green]{latest}[/bold green]")

    if not yes:
        confirmed = typer.confirm(f"Update lauren-cli from {current} → {latest}?", default=True)
        if not confirmed:
            warn("Update cancelled.")
            return

    exit_code = _run_upgrade()
    if exit_code != 0:
        raise LaurenCLIError(
            what="Update failed.",
            cause="The package manager returned a non-zero exit code.",
            fix="Try running the upgrade command manually.",
        )

    ok(f"Updated to lauren-cli {latest}.")
