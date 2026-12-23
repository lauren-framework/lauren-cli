"""``lauren dev`` — hot-reloading development server command."""

from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

import typer
from dotenv import dotenv_values

from lauren_cli.config import load_config
from lauren_cli.console import console, debug, warn
from lauren_cli.detect import AppNotFoundError, MultipleAppsError, detect_app
from lauren_cli.errors import LaurenCLIError
from lauren_cli.project_env import module_available, run_server

__all__ = ["dev"]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _is_port_in_use(host: str, port: int) -> bool:
    """Return *True* if *host:port* is already bound.

    :param host: Hostname or IP address to probe.
    :type host: str
    :param port: TCP port number.
    :type port: int
    :return: Whether the port is in use.
    :rtype: bool
    """
    if port == 0:
        return False
    try:
        with socket.create_connection((host, port), timeout=0.2):
            return True
    except OSError:
        return False


def _find_free_port(host: str, start: int) -> int:
    """Find the next free port starting at *start*.

    :param host: Host to check.
    :type host: str
    :param start: Starting port number.
    :type start: int
    :return: First free port >= *start*.
    :rtype: int
    """
    port = start + 1
    while port < 65536:
        if not _is_port_in_use(host, port):
            return port
        port += 1
    return start + 1


def _load_env_file(env_file: str, verbose: bool) -> None:
    """Load *env_file* into :data:`os.environ` (non-overriding).

    :param env_file: Path to the ``.env`` file.
    :type env_file: str
    :param verbose: Print debug output.
    :type verbose: bool
    """
    path = Path(env_file)
    if not path.is_file():
        debug(f"No {env_file} found — skipping.", verbose)
        return

    values = dotenv_values(path)
    count = 0
    for k, v in values.items():
        if k not in os.environ:
            os.environ[k] = v or ""
            count += 1

    debug(f"Loaded {env_file} — {count} variable(s) exported.", verbose)


def _env_port() -> int:
    """Return ``$PORT``, or 8000 when it is not set."""
    raw = os.environ.get("PORT") or "8000"
    if raw.isascii() and raw.isdigit() and int(raw) < 65536:
        return int(raw)
    raise LaurenCLIError(
        what=f"Invalid PORT: {raw!r}.",
        cause="The PORT environment variable must be a number from 0 to 65535.",
        fix="Correct PORT in your shell or .env file, or pass --port.",
    )


def _require_uvicorn() -> None:
    """Fail with instructions when the project cannot run a server."""
    if not module_available("uvicorn"):
        raise LaurenCLIError(
            what="uvicorn is not installed in this project.",
            cause=f"Looked in the environment of {sys.executable}",
            fix="Install it: uv add 'uvicorn[standard]'  or  pip install 'uvicorn[standard]'",
        )


def _resolve_app(
    app: str | None,
    cfg_app: str | None,
    cwd: Path,
) -> str:
    """Resolve the ASGI app import string from explicit arg, config, or auto-detection.

    :param app: Explicit app string from command line (may be None).
    :type app: str | None
    :param cfg_app: App string from ``[tool.lauren]`` config (may be None).
    :type cfg_app: str | None
    :param cwd: Current working directory for auto-detection.
    :type cwd: Path
    :return: Resolved app import string.
    :rtype: str
    :raises LaurenCLIError: When detection fails.
    """
    if app:
        return app
    if cfg_app:
        return cfg_app
    try:
        return detect_app(cwd)
    except AppNotFoundError as exc:
        raise LaurenCLIError(
            what="Could not auto-detect a Lauren app.",
            cause="No file containing `app = LaurenFactory.create(...)` was found.",
            fix="Pass the app explicitly: lauren dev src.my_app.main:app",
        ) from exc
    except MultipleAppsError as exc:
        raise LaurenCLIError(
            what="Multiple Lauren app entry points found.",
            cause=f"Found: {exc.candidates!r}",
            fix="Pass the app explicitly: lauren dev src.my_app.main:app",
        ) from exc


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------


def dev(
    app: str | None = typer.Argument(
        None,
        help="ASGI app import string, e.g. 'src.my_app.main:app'. Auto-detected when omitted.",
    ),
    host: str | None = typer.Option(
        None,
        "--host",
        "-H",
        help="Host to bind. Defaults to 127.0.0.1.",
    ),
    port: int | None = typer.Option(
        None,
        "--port",
        "-p",
        help="Port to bind. Defaults to $PORT or 8000.",
        min=1,
        max=65535,
    ),
    reload: bool = typer.Option(
        True,
        "--reload/--no-reload",
        help="Enable hot-reloading (default: enabled).",
    ),
    reload_dir: list[str] | None = typer.Option(
        None,
        "--reload-dir",
        help="Additional directories to watch for changes (repeatable).",
    ),
    env_file: str | None = typer.Option(
        None,
        "--env-file",
        help="Path to a .env file to load. Defaults to .env.",
    ),
    no_color: bool = typer.Option(False, "--no-color", help="Disable ANSI colour codes."),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress banner; show only warnings."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print debug-level output."),
) -> None:
    """Start a hot-reloading development server.

    Auto-detects the app entry point unless provided.  Loads ``.env`` before
    spawning uvicorn so environment variables are available inside the app.

    Examples::

        lauren dev
        lauren dev src.my_app.main:app --port 9000
        lauren dev --no-reload
    """
    if no_color:
        from lauren_cli.console import disable_color

        disable_color()

    cwd = Path.cwd()
    cfg = load_config(cwd)

    # Resolve .env
    effective_env_file = env_file or cfg.env_file
    _load_env_file(effective_env_file, verbose)

    # Resolve host / port
    effective_host = host or cfg.host or "127.0.0.1"
    effective_port = port or cfg.port or _env_port()

    # Validate host
    if not effective_host:
        raise LaurenCLIError(
            what="Invalid host value.",
            fix="Provide a valid IP address or hostname via --host.",
        )

    # Port conflict detection
    if effective_port != 0 and _is_port_in_use(effective_host, effective_port):
        suggestion = _find_free_port(effective_host, effective_port)
        raise LaurenCLIError(
            what=f"Port {effective_port} is already in use.",
            cause=f"Another process is listening on {effective_host}:{effective_port}.",
            fix=f"Try: lauren dev --port {suggestion}",
        )

    # Resolve app
    app_str = _resolve_app(app, cfg.app, cwd)

    # Banner
    if not quiet:
        protocol = "http"
        console.print(f"[info]  Lauren dev server — {protocol}://{effective_host}:{effective_port}[/info]")
        if not reload:
            warn("Reload disabled — the server will not restart on file changes.")

    debug(f"App: {app_str}", verbose)
    debug(f"Env file: {effective_env_file}", verbose)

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

    if reload:
        cmd.append("--reload")
        # Add reload directories
        if reload_dir:
            for d in reload_dir:
                cmd.extend(["--reload-dir", d])

    run_server(cmd)
