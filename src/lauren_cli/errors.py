"""Error handling utilities for lauren-cli.

All unhandled exceptions in command callbacks are caught and reformatted into
the three-line actionable format::

    ✘  Error: <what went wrong>
       Cause: <why it happened>
       Fix:   <what to do>

Usage::

    from lauren_cli.errors import LaurenCLIError, handle_error

    raise LaurenCLIError(
        what="Port 8000 is already in use.",
        cause="Another process is listening on that port.",
        fix="Try: lauren dev --port 8001",
    )
"""

from __future__ import annotations

import sys
import traceback

import typer

__all__ = ["LaurenCLIError", "handle_error"]


class LaurenCLIError(Exception):
    """Structured CLI error with actionable three-line output.

    :param what: Short description of what went wrong.
    :type what: str
    :param cause: Probable cause of the error.
    :type cause: str
    :param fix: Corrective action for the user.
    :type fix: str
    :param exit_code: Exit code to use (default 1).
    :type exit_code: int
    """

    def __init__(
        self,
        what: str,
        cause: str = "",
        fix: str = "",
        exit_code: int = 1,
    ) -> None:
        self.what = what
        self.cause = cause
        self.fix = fix
        self.exit_code = exit_code
        super().__init__(what)


def handle_error(exc: Exception, debug: bool = False) -> None:
    """Format *exc* and exit with an appropriate error code.

    When *debug* is ``True``, the full traceback is printed before the
    structured error so contributors can diagnose issues without re-running
    with ``--debug``.

    :param exc: The exception to format and display.
    :type exc: Exception
    :param debug: Whether to print the full traceback.
    :type debug: bool
    """
    # Import here to avoid circular imports at module load time.
    from lauren_cli.console import print_error_panel

    if debug:
        traceback.print_exc(file=sys.stderr)

    if isinstance(exc, LaurenCLIError):
        print_error_panel(exc.what, exc.cause, exc.fix)
        raise typer.Exit(exc.exit_code)

    if isinstance(exc, typer.Exit):
        raise exc

    # Unexpected exception — wrap it.
    print_error_panel(
        what=str(exc) or type(exc).__name__,
        cause="An unexpected error occurred.",
        fix="Run lauren --debug <command> for a full traceback, or report the issue.",
    )
    raise typer.Exit(1)
