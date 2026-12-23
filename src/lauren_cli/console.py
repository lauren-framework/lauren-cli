"""Rich console singleton and output helpers for lauren-cli.

All CLI output goes through :data:`console` so that ``--no-color`` and
``NO_COLOR`` are respected everywhere without per-call configuration.

Usage::

    from lauren_cli.console import console, ok, warn, err, info

    ok("File created: src/app/app_module.py")
    warn("Overwriting existing file.")
    err("Port 8000 is already in use.")
"""

from __future__ import annotations

import os
import sys

from rich.console import Console
from rich.markup import escape
from rich.theme import Theme

__all__ = ["console", "debug", "err", "info", "ok", "print_error_panel", "warn"]

_THEME = Theme(
    {
        "ok": "bold green",
        "warn": "bold yellow",
        "error": "bold red",
        "info": "cyan",
        "debug": "dim white",
        "path": "bold blue",
        "cmd": "bold magenta",
    }
)

# Detect whether colour should be suppressed.
# Priority: --no-color flag (set via environment by main.py) > NO_COLOR env var > CI env > TTY.
_force_no_color: bool = (
    os.environ.get("NO_COLOR", "") != ""
    or os.environ.get("LAUREN_NO_COLOR", "") != ""
    or (os.environ.get("CI", "") != "" and not sys.stdout.isatty())
)

console: Console = Console(
    theme=_THEME,
    highlight=False,
    no_color=_force_no_color,
)
"""Module-level Rich console.  Import and use this everywhere instead of
creating ad-hoc ``Console()`` instances."""

stderr_console: Console = Console(
    theme=_THEME,
    highlight=False,
    no_color=_force_no_color,
    stderr=True,
)
"""Stderr-bound Rich console for error output."""


def ok(message: str) -> None:
    """Print a success line with a green tick.

    :param message: The success message to display.
    :type message: str
    """
    console.print(f"[ok]✔[/ok]  {message}")


def warn(message: str) -> None:
    """Print a warning line with a yellow arrow.

    :param message: The warning message to display.
    :type message: str
    """
    console.print(f"[warn]⚠[/warn]  {message}")


def err(message: str) -> None:
    """Print an error line with a red cross to stderr.

    :param message: The error message to display.
    :type message: str
    """
    stderr_console.print(f"[error]✘[/error]  {message}")


def info(message: str) -> None:
    """Print an informational line in cyan.

    :param message: The informational message to display.
    :type message: str
    """
    console.print(f"[info]{message}[/info]")


def debug(message: str, verbose: bool = False) -> None:
    """Print a debug line only when verbose mode is active.

    :param message: The debug message to display.
    :type message: str
    :param verbose: Whether verbose mode is active.
    :type verbose: bool
    """
    if verbose:
        console.print(f"[debug]  {message}[/debug]")


def print_error_panel(what: str, cause: str, fix: str) -> None:
    """Print a structured three-line error to stderr in the standard format.

    All CLI errors should use this function to present actionable information::

        ✘  Error: <what went wrong>
           Cause: <why it happened>
           Fix:   <what to do>

    :param what: A short description of what went wrong.
    :type what: str
    :param cause: The probable cause of the error.
    :type cause: str
    :param fix: The corrective action the user should take.
    :type fix: str
    """
    stderr_console.print(f"[error]✘[/error]  [bold]Error:[/bold] {escape(what)}")
    if cause:
        stderr_console.print(f"   [dim]Cause:[/dim] {escape(cause)}")
    if fix:
        stderr_console.print(f"   [dim]Fix:[/dim]   {escape(fix)}")


def disable_color() -> None:
    """Reconfigure the module-level consoles to suppress ANSI codes.

    Called when ``--no-color`` is passed on the command line so that output
    produced before flag parsing (banner lines, etc.) also loses colour.
    """
    # Change the shared objects: every command module has imported them by name.
    console.no_color = True
    stderr_console.no_color = True
