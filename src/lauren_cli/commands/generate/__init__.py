"""``lauren generate`` (alias: ``lauren g``) — code generation subcommands.

All subcommands share a common set of flags:

- ``--dry-run``  — print files without writing them
- ``--flat``     — skip subdirectory creation
- ``--no-spec``  — skip test file generation
- ``--force``    — overwrite existing files (with confirmation)
- ``--path``     — override the target directory

The :func:`_write_generated` helper handles the common write logic so each
subcommand only needs to call a generator function and pass the result here.
"""

from __future__ import annotations

from pathlib import Path

import typer
from rich.syntax import Syntax

from lauren_cli.config import load_config
from lauren_cli.console import console, ok, stderr_console, warn
from lauren_cli.errors import LaurenCLIError
from lauren_cli.templates.generators import generator_files

__all__ = ["app", "write_generated"]

app = typer.Typer(
    name="generate",
    help="Generate Lauren building blocks (module, controller, service, …). Alias: lauren g",
    invoke_without_command=False,
)

# ---------------------------------------------------------------------------
# Shared write helper
# ---------------------------------------------------------------------------


def write_generated(
    files: dict[str, str],
    *,
    base_dir: Path,
    dry_run: bool = False,
    force: bool = False,
    yes: bool = False,
) -> None:
    """Write *files* to disk under *base_dir*.

    :param files: Mapping of relative paths to file contents.
    :type files: dict[str, str]
    :param base_dir: Root directory to resolve relative paths against.
    :type base_dir: Path
    :param dry_run: Print files without writing them.
    :type dry_run: bool
    :param force: Overwrite existing files (with confirmation unless *yes*).
    :type force: bool
    :param yes: Skip confirmation when *force* is True.
    :type yes: bool
    :raises LaurenCLIError: When files exist and *force* is not set.
    """
    # An empty __init__.py only marks a package: one that exists already does.
    files = {rel: text for rel, text in files.items() if text or not (base_dir / rel).exists()}
    conflicts = [rel for rel in files if (base_dir / rel).exists()]

    if conflicts and not dry_run:
        if not force:
            for rel in conflicts:
                stderr_console.print(f"[error]File already exists:[/error] {rel}")
            raise LaurenCLIError(
                what=f"{len(conflicts)} file(s) already exist.",
                cause="Generated files conflict with existing files.",
                fix="Use --force to overwrite, or rename existing files.",
                exit_code=1,
            )

        if not yes:
            confirmed = typer.confirm(f"Overwrite {len(conflicts)} existing file(s)?", default=False)
            if not confirmed:
                warn("Aborted.")
                return

    if dry_run:
        for rel_path, content in files.items():
            console.rule(f"[bold blue]{rel_path}[/bold blue]")
            console.print(Syntax(content, "python", theme="monokai", line_numbers=True))
        console.print("[dim]Dry run — no files written.[/dim]")
        return

    for rel_path, content in files.items():
        target = base_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        ok(f"[path]{rel_path}[/path]")


#: What still has to be wired by hand; the generators never edit existing files.
_NEXT_STEP = {
    "module": "add the module to imports= of your AppModule.",
    "resource": "add the module to imports= of your AppModule.",
    "controller": "add the controller to controllers= of a module.",
    "websocket": "add the gateway to controllers= of a module.",
    "service": "add the service to providers= of a module.",
}


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------


def _make_generate_command(type_name: str, description: str) -> None:
    """Register a ``generate <type>`` subcommand on :data:`app`.

    :param type_name: The generator type key (e.g. ``"module"``).
    :type type_name: str
    :param description: One-line description for ``--help``.
    :type description: str
    """
    generator_fn = generator_files[type_name]

    def _cmd(
        name: str = typer.Argument(..., help=f"Name of the {type_name} to generate."),
        dry_run: bool = typer.Option(False, "--dry-run", help="Print files without writing them."),
        flat: bool = typer.Option(False, "--flat", help="Skip subdirectory creation."),
        no_spec: bool = typer.Option(False, "--no-spec", help="Skip test file generation."),
        force: bool = typer.Option(False, "--force", help="Overwrite existing files."),
        yes: bool = typer.Option(False, "--yes", "-y", help="Skip overwrite confirmation."),
        path: str | None = typer.Option(None, "--path", help="Override the target directory."),
        source_root: str | None = typer.Option(
            None, "--source-root", help="Project source root (default: from config or 'src')."
        ),
    ) -> None:
        cwd = Path.cwd()
        cfg = load_config(cwd)

        # Resolve flat / no_spec from config defaults
        effective_flat = flat or cfg.flat
        effective_no_spec = no_spec or (not cfg.spec)
        effective_source_root = source_root or cfg.source_root

        # Infer package name from source root
        src_dir = cwd / effective_source_root
        package_name = _infer_package_name(src_dir)

        files = generator_fn(
            name,
            package_name=package_name,
            source_root=effective_source_root,
            flat=effective_flat,
            no_spec=effective_no_spec,
        )

        base_dir = Path(path) if path else cwd
        write_generated(files, base_dir=base_dir, dry_run=dry_run, force=force, yes=yes)
        if hint := _NEXT_STEP.get(type_name):
            console.print(f"[dim]Next: {hint}[/dim]")

    _cmd.__name__ = type_name.replace("-", "_")
    _cmd.__doc__ = description
    app.command(name=type_name, help=description)(_cmd)


def _infer_package_name(src_dir: Path) -> str:
    """Infer the primary package name from the source directory.

    Returns the name of the first non-hidden directory under *src_dir* that
    contains an ``__init__.py``, falling back to ``"app"``.

    :param src_dir: Project source directory.
    :type src_dir: Path
    :return: Package name string.
    :rtype: str
    """
    if not src_dir.is_dir():
        return "app"
    for candidate in sorted(src_dir.iterdir()):
        if not candidate.name.startswith((".", "_")) and (candidate / "__init__.py").exists():
            return candidate.name
    return "app"


# Register all generator subcommands
_COMMANDS: tuple[tuple[str, str], ...] = (
    ("module", "Generate a module."),
    ("controller", "Generate a controller with stub CRUD routes."),
    ("service", "Generate a singleton injectable service."),
    ("guard", "Generate a guard skeleton."),
    ("interceptor", "Generate an interceptor skeleton."),
    ("middleware", "Generate a middleware skeleton."),
    ("extractor", "Generate a custom extractor skeleton."),
    ("dto", "Generate Pydantic DTO schemas."),
    ("exception-filter", "Generate an exception filter."),
    ("resource", "Generate a full CRUD resource (module + controller + service + DTOs)."),
    ("websocket", "Generate a WebSocket gateway."),
)

for _type_name, _description in _COMMANDS:
    _make_generate_command(_type_name, _description)
