"""Auto-detection of the ASGI app entry point.

Searches the project tree for a module-level ``app = LaurenFactory.create(...)``
assignment and converts the file path to a dotted import string suitable for
uvicorn (e.g. ``src.my_app.main:app``).

Usage::

    from lauren_cli.detect import detect_app, AppNotFoundError

    try:
        app_str = detect_app()
    except AppNotFoundError as exc:
        # show error to user
        ...
"""

from __future__ import annotations

import re
from pathlib import Path

__all__ = ["AppNotFoundError", "MultipleAppsError", "detect_app", "path_to_import"]

# Pattern that matches `app = LaurenFactory.create(` at the start of a line.
_APP_PATTERN: re.Pattern[str] = re.compile(
    r"^app\s*=\s*LaurenFactory\.create\s*\(",
    re.MULTILINE,
)

# Candidate search order (glob patterns relative to cwd).
_CANDIDATES: tuple[str, ...] = (
    "main.py",
    "src/*/main.py",
    "app/main.py",
    "src/main.py",
)


class AppNotFoundError(Exception):
    """Raised when no Lauren app entry point can be detected.

    :param searched: The list of glob patterns that were searched.
    :type searched: list[str]
    """

    def __init__(self, searched: list[str]) -> None:
        self.searched = searched
        super().__init__(
            "Could not auto-detect a Lauren app.\nPass the app explicitly:\n  lauren dev src.my_app.main:app"
        )


class MultipleAppsError(Exception):
    """Raised when more than one Lauren app entry point is found.

    :param candidates: The list of matching import strings.
    :type candidates: list[str]
    """

    def __init__(self, candidates: list[str]) -> None:
        self.candidates = candidates
        super().__init__(
            f"Multiple Lauren app entry points found: {candidates!r}\n"
            "Pass the app explicitly:\n"
            "  lauren dev src.my_app.main:app"
        )


def path_to_import(path: Path, cwd: Path) -> str:
    """Convert a filesystem path to a dotted ``module:attr`` import string.

    Given ``cwd=/project`` and ``path=/project/src/my_app/main.py`` returns
    ``src.my_app.main:app``.

    :param path: Absolute or cwd-relative path to the Python file.
    :type path: Path
    :param cwd: Project root / working directory.
    :type cwd: Path
    :return: Dotted import string like ``src.my_app.main:app``.
    :rtype: str
    :raises ValueError: If *path* is not under *cwd*.
    """
    relative = path.relative_to(cwd)
    parts = list(relative.with_suffix("").parts)
    module = ".".join(parts)
    return f"{module}:app"


def _file_contains_app(path: Path) -> bool:
    """Return *True* if *path* contains a module-level ``app = LaurenFactory.create(`` line.

    :param path: Path to the Python source file.
    :type path: Path
    :rtype: bool
    """
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
        return bool(_APP_PATTERN.search(text))
    except OSError:
        return False


def detect_app(cwd: Path | None = None) -> str:
    """Detect the ASGI app entry point and return its uvicorn import string.

    Searches the candidate locations in order and returns the first match.
    Raises :class:`MultipleAppsError` when more than one candidate matches,
    and :class:`AppNotFoundError` when none match.

    :param cwd: Project root directory; defaults to the current working directory.
    :type cwd: Path | None
    :return: Import string like ``src.my_app.main:app``.
    :rtype: str
    :raises AppNotFoundError: When no entry point is found.
    :raises MultipleAppsError: When multiple entry points are found.
    """
    root = (cwd or Path.cwd()).resolve()
    found: list[str] = []

    for pattern in _CANDIDATES:
        for match in sorted(root.glob(pattern)):
            if match.is_file() and _file_contains_app(match):
                import_str = path_to_import(match, root)
                if import_str not in found:
                    found.append(import_str)

    if not found:
        raise AppNotFoundError(list(_CANDIDATES))

    if len(found) > 1:
        raise MultipleAppsError(found)

    return found[0]
