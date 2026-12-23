"""Lauren CLI — developer tools for the Lauren web framework.

This package provides the ``lauren`` command-line interface for scaffolding,
code generation, and running Lauren applications.

Public API
----------
The public API for programmatic use is minimal; most callers invoke the
:func:`lauren_cli.main.app` Typer application directly.

:data:`__version__`
    The installed package version (from PEP 566 metadata).
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__"]

try:
    __version__: str = version("lauren-cli")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0+dev"
