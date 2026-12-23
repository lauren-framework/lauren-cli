"""``lauren info`` — display system and framework environment information."""

from __future__ import annotations

import json
import platform
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version

import typer
from rich.table import Table

from lauren_cli.console import console

__all__ = ["info"]

_PACKAGES: tuple[tuple[str, str], ...] = (
    ("lauren-cli", "lauren-cli"),
    ("lauren", "lauren"),
    ("uvicorn", "uvicorn"),
    ("pydantic", "pydantic"),
    ("anyio", "anyio"),
    ("typer", "typer"),
    ("lauren-ai", "lauren-ai"),
    ("lauren-guards", "lauren-guards"),
    ("lauren-jobs", "lauren-jobs"),
    ("lauren-mcp", "lauren-mcp"),
)


def _get_version(pkg: str) -> str:
    """Return the installed version of *pkg* or ``'not installed'``.

    :param pkg: PyPI package name.
    :type pkg: str
    :return: Version string or ``'not installed'``.
    :rtype: str
    """
    try:
        return pkg_version(pkg)
    except PackageNotFoundError:
        return "not installed"


def info(
    output_json: bool = typer.Option(
        False,
        "--json",
        help="Output machine-readable JSON instead of a table.",
    ),
) -> None:
    """Display version and environment information.

    Useful for bug reports and diagnosing version mismatches.

    Examples::

        lauren info
        lauren info --json
    """
    data: dict[str, str] = {}

    # Package versions
    for label, pkg in _PACKAGES:
        data[label] = _get_version(pkg)

    # Runtime info
    data["Python"] = sys.version.split()[0]
    data["Platform"] = platform.platform(terse=True)

    if output_json:
        console.print_json(json.dumps(data, indent=2))
        return

    table = Table(title="Lauren Environment Info", show_header=True, header_style="bold cyan")
    table.add_column("Package / Component", style="bold", no_wrap=True)
    table.add_column("Version", style="green")

    for label, value in data.items():
        style = "dim" if value == "not installed" else ""
        table.add_row(label, value, style=style)

    console.print(table)
