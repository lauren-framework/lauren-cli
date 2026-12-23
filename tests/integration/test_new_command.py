"""Integration tests for the ``lauren new`` command.

These tests write real files to a temporary directory and verify the output
matches the expected project structure.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from lauren_cli.main import app

runner = CliRunner()


@pytest.mark.integration
class TestLaurenNew:
    def test_new_creates_project_directory(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "my-api", "--skip-install", "--no-git"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        assert (tmp_path / "my-api").is_dir()

    def test_new_with_existing_dir_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "existing-project").mkdir()
        result = runner.invoke(
            app,
            ["new", "existing-project", "--skip-install", "--no-git"],
        )
        assert result.exit_code != 0
        # Exception message contains "already exists"
        assert result.exception is not None
        assert "already exists" in str(result.exception)

    def test_new_minimal_template_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "test-api", "--template", "minimal", "--skip-install", "--no-git"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        project_dir = tmp_path / "test-api"
        assert (project_dir / "pyproject.toml").exists()
        assert (project_dir / "README.md").exists()
        assert (project_dir / ".env.example").exists()
        assert (project_dir / ".gitignore").exists()
        assert (project_dir / "src" / "test_api" / "main.py").exists()
        assert (project_dir / "src" / "test_api" / "app_module.py").exists()
        assert (project_dir / "src" / "test_api" / "health" / "health_controller.py").exists()

    def test_new_full_template_extra_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "full-api", "--template", "full", "--skip-install", "--no-git"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        project_dir = tmp_path / "full-api"
        assert (project_dir / "src" / "full_api" / "middlewares" / "cors_middleware.py").exists()
        assert (project_dir / "src" / "full_api" / "auth" / "auth_guard.py").exists()

    def test_new_prints_next_steps(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "my-proj", "--skip-install", "--no-git"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        # Check next-step hints are in output
        assert "lauren dev" in result.output
        assert "my-proj" in result.output

    def test_new_invalid_template_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "proj", "--template", "invalid", "--skip-install", "--no-git"],
        )
        assert result.exit_code != 0
        assert result.exception is not None

    def test_new_with_skip_install_prints_reminder(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "no-install-proj", "--skip-install", "--no-git"],
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        assert "install" in result.output.lower()

    def test_new_empty_name_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["new", "   ", "--skip-install", "--no-git"])
        assert result.exit_code != 0

    def test_new_invalid_package_manager_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "my-proj", "--package-manager", "conda", "--skip-install", "--no-git"],
        )
        assert result.exit_code != 0

    def test_new_install_failure_exits_nonzero(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        from unittest.mock import patch

        with patch("lauren_cli.commands.new._install_deps", return_value=False):
            result = runner.invoke(app, ["new", "my-proj", "--no-git"])
        assert result.exit_code != 0

    def test_new_with_git_init(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        from unittest.mock import patch

        with patch("lauren_cli.commands.new._install_deps", return_value=True):
            with patch("lauren_cli.commands.new._git_init", return_value=True) as mock_git:
                result = runner.invoke(app, ["new", "git-proj"], catch_exceptions=False)
        assert result.exit_code == 0
        assert mock_git.called

    def test_new_prompts_for_name_when_omitted(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app,
            ["new", "--skip-install", "--no-git"],
            input="prompted-api\n",
            catch_exceptions=False,
        )
        assert result.exit_code == 0
        assert (tmp_path / "prompted-api").is_dir()
