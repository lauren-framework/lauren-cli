"""Shared pytest fixtures for lauren-cli tests."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture()
def tmp_project(tmp_path: Path) -> Path:
    """Return a fresh temporary directory that acts as a project root.

    :param tmp_path: pytest built-in temporary directory fixture.
    :type tmp_path: Path
    :return: The temporary project directory.
    :rtype: Path
    """
    return tmp_path


@pytest.fixture()
def minimal_src(tmp_path: Path) -> Path:
    """Create a minimal ``src/<pkg>/__init__.py`` tree for generator tests.

    :param tmp_path: pytest built-in temporary directory fixture.
    :type tmp_path: Path
    :return: The source root directory (``tmp_path/src``).
    :rtype: Path
    """
    src = tmp_path / "src" / "myapp"
    src.mkdir(parents=True)
    (src / "__init__.py").write_text("", encoding="utf-8")
    return tmp_path / "src"


@pytest.fixture()
def project_with_app(tmp_path: Path) -> Path:
    """Create a minimal project with a detectable ``main.py``.

    :param tmp_path: pytest built-in temporary directory fixture.
    :type tmp_path: Path
    :return: The project root directory.
    :rtype: Path
    """
    main = tmp_path / "main.py"
    main.write_text(
        "from lauren import LaurenFactory\napp = LaurenFactory.create(None)\n",
        encoding="utf-8",
    )
    return tmp_path


@pytest.fixture(autouse=True)
def _isolate_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent test-side environment changes from leaking between tests."""
    # Patch is automatically reverted after each test by monkeypatch.
    pass


@pytest.fixture(autouse=True)
def _no_exec(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail instead of replacing the test run with a server when a test forgets to patch it."""

    def refuse(cmd: list[str]) -> None:
        raise AssertionError(f"would have replaced the test process with {cmd}")

    monkeypatch.setattr("lauren_cli.project_env._replace_process", refuse)
