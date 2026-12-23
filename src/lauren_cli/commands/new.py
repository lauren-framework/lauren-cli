"""``lauren new`` — interactive project scaffold command.

Creates a new Lauren project directory with a chosen template (minimal or full),
initialises a virtual environment, runs ``git init``, and prints a styled welcome
panel with next-step instructions.
"""

from __future__ import annotations

import keyword
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import typer

from lauren_cli.console import console, debug, err, ok, stderr_console, warn
from lauren_cli.errors import LaurenCLIError

__all__ = ["new"]

#: Modules that a generated project imports.
_RESERVED = frozenset({"dotenv", "lauren", "pydantic", "pytest", "tests", "uvicorn"})

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _slugify(name: str) -> str:
    """Convert *name* to a valid Python package name (snake_case, no hyphens).

    :param name: Raw project name.
    :type name: str
    :return: Normalised package name.
    :rtype: str
    """
    return re.sub(r"[-\s]+", "_", name).lower()


def _check_project_name(name: str) -> str:
    """Return the package name for *name*, or raise when it cannot work.

    The name becomes a directory, a distribution name and an import name.
    """
    package = _slugify(name)
    if not re.fullmatch(r"[A-Za-z](?:[A-Za-z0-9_-]*[A-Za-z0-9])?", name) or keyword.iskeyword(package):
        raise LaurenCLIError(
            what=f"Invalid project name {name!r}.",
            cause="It must start with a letter, contain only letters, digits, '-' and '_', and not be a Python keyword.",
            fix="Choose a name such as my-api.",
        )
    if package in sys.stdlib_module_names or package in _RESERVED:
        raise LaurenCLIError(
            what=f"The project name {name!r} is taken by an existing Python module.",
            cause=f"'import {package}' would no longer find that module.",
            fix=f"Choose another name, such as {name}-api.",
        )
    return package


def _detect_package_manager() -> str:
    """Return ``'uv'`` if uv is on PATH, otherwise ``'pip'``.

    :return: Package manager identifier string.
    :rtype: str
    """
    return "uv" if shutil.which("uv") else "pip"


def _get_lauren_version() -> str:
    """Return an ``>=x.y`` version constraint for the installed ``lauren`` package.

    The CLI is usually installed without lauren; the constraint is then the
    oldest version the templates work with.

    :return: Version constraint string.
    :rtype: str
    """
    try:
        from importlib.metadata import version as pkg_version

        v = pkg_version("lauren")
        # Keep only major.minor for the constraint (e.g. ">=1.0")
        parts = v.split(".")[:2]
        return f">={''.join([parts[0], '.', parts[1]])}" if len(parts) >= 2 else f">={v}"
    except Exception:
        return ">=1.15"


def _write_files(
    files: dict[str, str],
    dest: Path,
    verbose: bool = False,
) -> None:
    """Write all files in *files* under *dest*, creating parent directories as needed.

    :param files: Mapping of relative path → file content.
    :type files: dict[str, str]
    :param dest: Target root directory.
    :type dest: Path
    :param verbose: Print each created path.
    :type verbose: bool
    """
    for rel_path, content in files.items():
        target = dest / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        debug(f"  created {target}", verbose)


def _install_deps(dest: Path, package_manager: str) -> bool:
    """Run dependency installation inside *dest*.

    Returns *True* on success, *False* on failure.

    :param dest: Project directory.
    :type dest: Path
    :param package_manager: ``'uv'`` or ``'pip'``.
    :type package_manager: str
    :return: Whether installation succeeded.
    :rtype: bool
    """
    with console.status("[cyan]Installing dependencies…[/cyan]"):
        try:
            if package_manager == "uv":
                result = subprocess.run(
                    ["uv", "sync"],
                    cwd=dest,
                    capture_output=True,
                    text=True,
                )
            else:
                venv = dest / ".venv"
                subprocess.run(
                    [sys.executable, "-m", "venv", str(venv)],
                    cwd=dest,
                    check=True,
                    capture_output=True,
                )
                python = str(venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python"))
                # --group needs pip 25.1, newer than the one bundled with older Pythons.
                subprocess.run(
                    [python, "-m", "pip", "install", "--upgrade", "pip>=25.1"],
                    cwd=dest,
                    check=True,
                    capture_output=True,
                )
                result = subprocess.run(
                    [python, "-m", "pip", "install", "-e", ".", "--group", "dev"],
                    cwd=dest,
                    capture_output=True,
                    text=True,
                )
        except (OSError, subprocess.CalledProcessError) as exc:
            err(f"Installation failed: {exc}")
            return False

    if result.returncode != 0:
        stderr_console.print(result.stderr)
        return False

    return True


def _git_init(dest: Path) -> bool:
    """Run ``git init`` and create an initial commit inside *dest*.

    Returns *True* on success, *False* when git is unavailable or fails.

    :param dest: Project directory.
    :type dest: Path
    :return: Whether git init succeeded.
    :rtype: bool
    """
    if not shutil.which("git"):
        warn("git not found on PATH — skipping git init.")
        return False

    try:
        subprocess.run(["git", "init"], cwd=dest, check=True, capture_output=True)
        subprocess.run(["git", "add", "-A"], cwd=dest, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-m", "chore: initial lauren project scaffold"],
            cwd=dest,
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or b"").decode(errors="replace").strip().splitlines()
        warn(f"Git setup is incomplete ({' '.join(exc.cmd)}): {detail[0] if detail else exc}")
        return False

    return True


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------


def new(
    project_name: str | None = typer.Argument(
        None,
        help="Name of the new project. Prompted interactively when omitted.",
    ),
    template: str = typer.Option(
        "minimal",
        "--template",
        "-t",
        help="Project template: 'minimal' or 'full'.",
        show_default=True,
    ),
    package_manager: str | None = typer.Option(
        None,
        "--package-manager",
        "-p",
        help="Package manager: 'uv' or 'pip'. Auto-detected when omitted.",
    ),
    skip_install: bool = typer.Option(
        False,
        "--skip-install",
        help="Skip dependency installation (useful in CI).",
    ),
    no_git: bool = typer.Option(
        False,
        "--no-git",
        help="Skip git init and initial commit.",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Print debug-level output.",
    ),
) -> None:
    """Scaffold a new Lauren project.

    Creates a new directory with the chosen template, sets up a virtual
    environment, and initialises a git repository.

    Examples::

        lauren new my-api
        lauren new my-api --template full
        lauren new my-api --skip-install --no-git
    """
    start = time.perf_counter()

    # Prompt for project name if not provided
    if not project_name:
        project_name = typer.prompt("Project name")

    project_name = project_name.strip()
    if not project_name:
        raise LaurenCLIError("Project name cannot be empty.", fix="Provide a non-empty project name.")

    package_name = _check_project_name(project_name)
    dest = Path.cwd() / project_name

    if dest.exists():
        raise LaurenCLIError(
            what=f"Directory '{project_name}' already exists.",
            cause="A file or directory with that name exists in the current directory.",
            fix="Remove it first or choose a different project name.",
            exit_code=1,
        )

    # Resolve template
    template_lower = template.lower()
    if template_lower not in ("minimal", "full"):
        raise LaurenCLIError(
            what=f"Unknown template '{template}'.",
            cause="Only 'minimal' and 'full' are supported.",
            fix="Use --template minimal or --template full.",
        )

    # Resolve package manager
    pm = package_manager or _detect_package_manager()
    if pm not in ("uv", "pip"):
        raise LaurenCLIError(
            what=f"Unknown package manager '{pm}'.",
            fix="Use --package-manager uv or --package-manager pip.",
        )

    # Generate files
    lauren_version = _get_lauren_version()

    if template_lower == "full":
        from lauren_cli.templates.full import full_project_files

        files = full_project_files(project_name, package_name, lauren_version)
    else:
        from lauren_cli.templates.minimal import minimal_project_files

        files = minimal_project_files(project_name, package_name, lauren_version)

    # Write project tree
    dest.mkdir(parents=True, exist_ok=False)
    _write_files(files, dest, verbose=verbose)

    for rel_path in files:
        ok(f"[path]{project_name}/{rel_path}[/path]")

    # Install dependencies
    if skip_install:
        install = "uv sync" if pm == "uv" else "pip install -e . --group dev"
        warn(f"Skipping install — run 'cd {project_name} && {install}' to install manually.")
    else:
        success = _install_deps(dest, pm)
        if not success:
            err("Dependency installation failed. Project directory is intact for debugging.")
            raise typer.Exit(1)
        ok("Dependencies installed.")

    # Git init
    if not no_git and _git_init(dest):
        ok("Git repository initialised.")

    elapsed = time.perf_counter() - start

    # Welcome panel
    console.print()
    console.print(f"[bold green]✔ Created project [cyan]{project_name}[/cyan] in {elapsed:.1f}s[/bold green]")
    console.print()
    console.print("[bold]Next steps:[/bold]")
    console.print(f"  [bold cyan]1.[/bold cyan] [cmd]cd {project_name}[/cmd]")
    console.print("  [bold cyan]2.[/bold cyan] [cmd]lauren dev[/cmd]")
    console.print("  [bold cyan]3.[/bold cyan] Visit [link]http://localhost:8000/api/health/[/link]")
    console.print()
