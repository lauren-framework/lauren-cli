"""Lauren CLI entry point.

Defines the root :data:`app` Typer application and wires all subcommands.
The ``lauren`` console script (declared in ``pyproject.toml``) points here.
"""

from __future__ import annotations

import os
import sys

import typer

from lauren_cli import __version__

# ---------------------------------------------------------------------------
# Root application
# ---------------------------------------------------------------------------

app = typer.Typer(
    name="lauren",
    help="[bold cyan]Lauren CLI[/bold cyan] — developer tools for the Lauren web framework.",
    add_completion=True,
    rich_markup_mode="rich",
    no_args_is_help=True,
    pretty_exceptions_enable=False,  # We handle exceptions ourselves
)

# ---------------------------------------------------------------------------
# Version callback
# ---------------------------------------------------------------------------


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"lauren-cli {__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _root(
    version: bool | None = typer.Option(
        None,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show the lauren-cli version and exit.",
    ),
    debug: bool = typer.Option(
        False,
        "--debug",
        envvar="LAUREN_DEBUG",
        is_eager=True,
        help="Show full tracebacks on errors.",
        hidden=True,
    ),
    no_color: bool = typer.Option(
        False,
        "--no-color",
        is_eager=True,
        help="Disable ANSI colour output.",
        hidden=False,
    ),
) -> None:
    """Lauren CLI — developer-experience tools for the Lauren web framework."""
    if no_color:
        from lauren_cli.console import disable_color

        disable_color()


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

from lauren_cli.commands.build import build  # noqa: E402
from lauren_cli.commands.dev import dev  # noqa: E402
from lauren_cli.commands.generate import app as _generate_app  # noqa: E402
from lauren_cli.commands.info import info  # noqa: E402
from lauren_cli.commands.inspection import check, doctor, graph, manifest_app, openapi_app, routes  # noqa: E402
from lauren_cli.commands.lint import lint  # noqa: E402
from lauren_cli.commands.new import new  # noqa: E402
from lauren_cli.commands.run import run_cmd  # noqa: E402
from lauren_cli.commands.testing import test  # noqa: E402
from lauren_cli.commands.typecheck import typecheck  # noqa: E402
from lauren_cli.commands.update import update  # noqa: E402

app.command("new", help="Scaffold a new Lauren project.")(new)
app.command("dev", help="Start a hot-reloading development server.")(dev)
app.command("run", help="Start a production server.")(run_cmd)
app.command("info", help="Show version and environment information.")(info)
app.command("routes", help="List compiled HTTP and WebSocket routes.")(routes)
app.command("graph", help="Print the module and provider graph.")(graph)
app.command("check", help="Validate the app without starting lifecycle hooks.")(check)
app.command("doctor", help="Show non-fatal app advisories.")(doctor)
app.add_typer(openapi_app, name="openapi")
app.add_typer(manifest_app, name="manifest")
app.command("update", help="Self-update lauren-cli to the latest version.")(update)
app.command("test", help="Run the project's pytest suite.")(test)
app.command("lint", help="Lint and format the project with ruff.")(lint)
app.command("typecheck", help="Run static type checking (mypy or pyright).")(typecheck)
app.command("build", help="Build the project as a distributable wheel and sdist.")(build)

# ``lauren generate`` and its alias ``lauren g``
app.add_typer(_generate_app, name="generate")
app.add_typer(_generate_app, name="g")


# ---------------------------------------------------------------------------
# Shell completion helper
# ---------------------------------------------------------------------------


@app.command("completion", help="Print a shell completion script.")
def completion(
    shell: str = typer.Argument(
        ...,
        help="Shell type: bash, zsh, or fish.",
    ),
) -> None:
    """Output a shell completion script.

    Examples::

        lauren completion bash >> ~/.bashrc
        lauren completion zsh  >> ~/.zshrc
        lauren completion fish > ~/.config/fish/completions/lauren.fish
    """
    shell = shell.lower()
    if shell not in ("bash", "zsh", "fish"):
        from lauren_cli.errors import LaurenCLIError

        raise LaurenCLIError(
            what=f"Unknown shell '{shell}'.",
            fix="Supported shells: bash, zsh, fish.",
        )

    from typer.completion import get_completion_script

    typer.echo(get_completion_script(prog_name="lauren", complete_var="_LAUREN_COMPLETE", shell=shell))


# ---------------------------------------------------------------------------
# Console script
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the CLI: in the project's environment, and without tracebacks."""
    from lauren_cli.errors import handle_error
    from lauren_cli.project_env import restart_in_project

    try:
        restart_in_project(sys.argv[1:])
        app()
    except Exception as exc:
        debug = "--debug" in sys.argv or os.environ.get("LAUREN_DEBUG", "") not in ("", "0", "false")
        try:
            handle_error(exc, debug=debug)
        except typer.Exit as done:
            sys.exit(done.exit_code)


if __name__ == "__main__":
    main()
