"""``lauren build`` — build wheel and sdist."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import typer

from lauren_cli.console import console, ok
from lauren_cli.errors import LaurenCLIError

__all__ = ["build"]


def _sha256(path: Path) -> str:
    """Return the hex SHA-256 digest of *path*.

    :param path: File to hash.
    :type path: Path
    :return: Hex digest string.
    :rtype: str
    """
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build(
    wheel_only: bool = typer.Option(
        False,
        "--wheel",
        help="Build only a wheel (skip sdist).",
    ),
    sdist_only: bool = typer.Option(
        False,
        "--sdist",
        help="Build only an sdist (skip wheel).",
    ),
    outdir: str = typer.Option(
        "dist",
        "--outdir",
        "-o",
        help="Output directory for built artifacts.",
    ),
) -> None:
    """Build the project as a distributable Python package.

    Uses ``uv build`` when uv is available, otherwise falls back to
    ``python -m build``.  Artifacts land in ``dist/`` by default.

    Examples::

        lauren build
        lauren build --wheel
        lauren build --sdist
    """
    if wheel_only and sdist_only:
        raise LaurenCLIError(
            what="Cannot use --wheel and --sdist together.",
            fix="Use --wheel for wheel-only or --sdist for sdist-only.",
        )

    # Build command
    if shutil.which("uv"):
        cmd: list[str] = ["uv", "build", "--out-dir", outdir]
        if wheel_only:
            cmd.append("--wheel")
        elif sdist_only:
            cmd.append("--sdist")
    else:
        # Check python build is available
        cmd = [sys.executable, "-m", "build", "--outdir", outdir]
        if wheel_only:
            cmd.append("--wheel")
        elif sdist_only:
            cmd.append("--sdist")

    with console.status("[cyan]Building…[/cyan]"):
        result = subprocess.run(cmd)

    if result.returncode != 0:
        raise typer.Exit(result.returncode)

    # List produced artifacts
    dist_dir = Path(outdir)
    if dist_dir.is_dir():
        artifacts = sorted(dist_dir.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
        for artifact in artifacts:
            if not artifact.is_file():
                continue
            size_kb = artifact.stat().st_size / 1024
            sha = _sha256(artifact)[:16]
            ok(f"[path]{artifact}[/path]  ({size_kb:.1f} KB)  sha256:{sha}…")

    raise typer.Exit(0)
