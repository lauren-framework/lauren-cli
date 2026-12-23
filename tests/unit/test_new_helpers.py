"""Unit tests for lauren_cli.commands.new helper functions."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

from lauren_cli.commands.new import _detect_package_manager, _get_lauren_version, _git_init, _install_deps, _slugify


class TestSlugify:
    def test_converts_hyphens_to_underscores(self) -> None:
        assert _slugify("my-project") == "my_project"

    def test_lowercases(self) -> None:
        assert _slugify("MyProject") == "myproject"

    def test_spaces_become_underscores(self) -> None:
        assert _slugify("my project") == "my_project"

    def test_already_valid(self) -> None:
        assert _slugify("myproject") == "myproject"


class TestDetectPackageManager:
    def test_returns_uv_when_available(self) -> None:
        with patch("shutil.which", return_value="/usr/bin/uv"):
            assert _detect_package_manager() == "uv"

    def test_returns_pip_when_uv_missing(self) -> None:
        with patch("shutil.which", return_value=None):
            assert _detect_package_manager() == "pip"


class TestGetLaurenVersion:
    def test_returns_constraint_string(self) -> None:
        with patch("importlib.metadata.version", return_value="1.2.3"):
            result = _get_lauren_version()
        assert result == ">=1.2"

    def test_single_part_version(self) -> None:
        with patch("importlib.metadata.version", return_value="1"):
            result = _get_lauren_version()
        assert result.startswith(">=")

    def test_returns_oldest_supported_when_not_installed(self) -> None:
        with patch("importlib.metadata.version", side_effect=Exception("not found")):
            result = _get_lauren_version()
        assert result == ">=1.15"


class TestInstallDeps:
    def test_uv_sync_called(self, tmp_path: Path) -> None:
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            result = _install_deps(tmp_path, "uv")
        assert result is True
        cmd = mock_run.call_args[0][0]
        assert "uv" in cmd
        assert "sync" in cmd

    def test_uv_failure_returns_false(self, tmp_path: Path) -> None:
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr="error")
            result = _install_deps(tmp_path, "uv")
        assert result is False

    def test_pip_creates_venv_and_installs(self, tmp_path: Path) -> None:
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            result = _install_deps(tmp_path, "pip")
        assert result is True
        # First call should be venv creation
        first_cmd = mock_run.call_args_list[0][0][0]
        assert "venv" in first_cmd

    def test_pip_subprocess_error_returns_false(self, tmp_path: Path) -> None:
        with patch("subprocess.run", side_effect=subprocess.CalledProcessError(1, "venv")):
            result = _install_deps(tmp_path, "pip")
        assert result is False

    def test_pip_oserror_returns_false(self, tmp_path: Path) -> None:
        with patch("subprocess.run", side_effect=OSError("not found")):
            result = _install_deps(tmp_path, "pip")
        assert result is False


class TestGitInit:
    def test_git_not_found_returns_false(self, tmp_path: Path) -> None:
        with patch("shutil.which", return_value=None):
            result = _git_init(tmp_path)
        assert result is False

    def test_git_init_success(self, tmp_path: Path) -> None:
        with patch("shutil.which", return_value="/usr/bin/git"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                result = _git_init(tmp_path)
        assert result is True

    def test_git_init_failure_returns_false(self, tmp_path: Path) -> None:
        with patch("shutil.which", return_value="/usr/bin/git"):
            with patch("subprocess.run", side_effect=subprocess.CalledProcessError(128, "git")):
                result = _git_init(tmp_path)
        assert result is False

    def test_git_adds_all_and_commits(self, tmp_path: Path) -> None:
        with patch("shutil.which", return_value="/usr/bin/git"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                _git_init(tmp_path)
        calls = [c[0][0] for c in mock_run.call_args_list]
        assert any("init" in c for c in calls)
        assert any("add" in c for c in calls)
        assert any("commit" in c for c in calls)
