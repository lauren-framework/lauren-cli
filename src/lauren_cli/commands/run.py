"""``lauren run`` — production server command."""

from __future__ import annotations

import sys
from pathlib import Path

import typer

from lauren_cli.commands.dev import _env_port, _load_env_file, _require_uvicorn, _resolve_app
from lauren_cli.config import load_config
from lauren_cli.console import console, debug
from lauren_cli.errors import LaurenCLIError
from lauren_cli.project_env import run_server

__all__ = ["run_cmd"]


def run_cmd(
    app: str | None = typer.Argument(
        None,
        help="ASGI app import string. Auto-detected when omitted.",
    ),
    host: str | None = typer.Option(
        None,
        "--host",
        "-H",
        help="Host to bind. Defaults to 0.0.0.0.",
    ),
    port: int | None = typer.Option(
        None,
        "--port",
        "-p",
        help="Port to bind. Defaults to $PORT or 8000.",
        min=1,
        max=65535,
    ),
    workers: int = typer.Option(
        1,
        "--workers",
        "-w",
        help="Number of worker processes.",
        min=1,
    ),
    ssl_keyfile: str | None = typer.Option(
        None,
        "--ssl-keyfile",
        help="Path to the SSL private key file. Must be used with --ssl-certfile.",
    ),
    ssl_certfile: str | None = typer.Option(
        None,
        "--ssl-certfile",
        help="Path to the SSL certificate file. Must be used with --ssl-keyfile.",
    ),
    factory: bool = typer.Option(
        False,
        "--factory",
        help="Treat the app string as a factory callable.",
    ),
    no_env: bool = typer.Option(
        False,
        "--no-env",
        help="Skip .env file loading.",
    ),
    env_file: str | None = typer.Option(
        None,
        "--env-file",
        help="Path to a .env file to load.",
    ),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress banner."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print debug-level output."),
) -> None:
    """Start a production uvicorn server.

    Does not enable hot-reloading.  Suitable for use as a Dockerfile CMD.

    Examples::

        lauren run
        lauren run src.my_app.main:app --workers 4
        lauren run --ssl-keyfile server.key --ssl-certfile server.crt
    """
    cwd = Path.cwd()
    cfg = load_config(cwd)

    # Load .env
    if not no_env:
        effective_env_file = env_file or cfg.env_file
        _load_env_file(effective_env_file, verbose)

    # Validate SSL flag pairing
    if bool(ssl_keyfile) != bool(ssl_certfile):
        raise LaurenCLIError(
            what="--ssl-keyfile and --ssl-certfile must be used together.",
            cause="Only one SSL file was provided.",
            fix="Provide both --ssl-keyfile and --ssl-certfile.",
        )

    if ssl_keyfile and ssl_certfile:
        for label, path_str in [("ssl-keyfile", ssl_keyfile), ("ssl-certfile", ssl_certfile)]:
            p = Path(path_str)
            if not p.is_file():
                raise LaurenCLIError(
                    what=f"--{label} file not found: {path_str}",
                    cause="The file does not exist or is not readable.",
                    fix=f"Check the path: {path_str}",
                )

    # Worker validation
    if workers < 1:
        raise LaurenCLIError(
            what=f"Invalid worker count: {workers}",
            fix="Use --workers with a value >= 1.",
        )

    # Resolve host / port
    effective_host = host or cfg.host or "0.0.0.0"
    effective_port = port or cfg.port or _env_port()

    # Resolve app
    app_str = _resolve_app(app, cfg.app, cwd)

    # Factory hint
    if app and not factory and ":" in app:
        attr = app.split(":")[-1]
        if attr != "app":
            debug(f"Hint: did you mean to pass --factory?  ('{attr}' is not 'app')", verbose=True)

    # Banner
    if not quiet:
        protocol = "https" if ssl_certfile else "http"
        console.print(f"[info]  Lauren server — {protocol}://{effective_host}:{effective_port}[/info]")

    debug(f"App: {app_str}", verbose)

    _require_uvicorn()

    # Build uvicorn command
    cmd: list[str] = [
        sys.executable,
        "-m",
        "uvicorn",
        app_str,
        "--host",
        effective_host,
        "--port",
        str(effective_port),
    ]

    if workers > 1:
        cmd.extend(["--workers", str(workers)])

    if ssl_keyfile and ssl_certfile:
        cmd.extend(["--ssl-keyfile", ssl_keyfile, "--ssl-certfile", ssl_certfile])

    if factory:
        cmd.append("--factory")

    run_server(cmd)
