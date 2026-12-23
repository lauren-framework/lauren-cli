"""Integration tests for the ``lauren generate`` command family.

Each test runs the CLI via Typer's test runner against a temporary project
tree, then asserts that the expected files are created with the correct
content.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from lauren_cli.main import app

runner = CliRunner()


def _setup_project(tmp_path: Path, package: str = "myapp") -> Path:
    """Create a minimal project skeleton with an existing package ``__init__.py``.

    :param tmp_path: Temporary directory provided by pytest.
    :type tmp_path: Path
    :param package: Package name to create.
    :type package: str
    :return: Project root directory.
    :rtype: Path
    """
    (tmp_path / "src" / package).mkdir(parents=True)
    (tmp_path / "src" / package / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    return tmp_path


@pytest.mark.integration
class TestGenerateModule:
    def test_creates_module_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        result = runner.invoke(app, ["generate", "module", "auth"], catch_exceptions=False)
        assert result.exit_code == 0
        assert (root / "src" / "myapp" / "auth" / "auth_module.py").exists()

    def test_creates_init_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "module", "auth"], catch_exceptions=False)
        assert (root / "src" / "myapp" / "auth" / "__init__.py").exists()

    def test_creates_test_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "module", "auth"], catch_exceptions=False)
        assert (root / "tests" / "unit" / "test_auth_module.py").exists()

    def test_no_spec_skips_test(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "module", "auth", "--no-spec"], catch_exceptions=False)
        assert not (root / "tests" / "unit" / "test_auth_module.py").exists()

    def test_flat_no_subdirectory(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "module", "auth", "--flat", "--no-spec"], catch_exceptions=False)
        assert (root / "src" / "myapp" / "auth_module.py").exists()
        assert not (root / "src" / "myapp" / "auth" / "__init__.py").exists()

    def test_dry_run_no_files_written(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "module", "auth", "--dry-run"], catch_exceptions=False)
        assert not (root / "src" / "myapp" / "auth" / "auth_module.py").exists()

    def test_alias_g_works(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        result = runner.invoke(app, ["g", "module", "billing"], catch_exceptions=False)
        assert result.exit_code == 0
        assert (root / "src" / "myapp" / "billing" / "billing_module.py").exists()


@pytest.mark.integration
class TestGenerateController:
    def test_creates_controller_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        result = runner.invoke(app, ["generate", "controller", "user"], catch_exceptions=False)
        assert result.exit_code == 0
        assert (root / "src" / "myapp" / "user" / "user_controller.py").exists()

    def test_force_overwrites_existing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        # First generate
        runner.invoke(app, ["generate", "controller", "user", "--no-spec"], catch_exceptions=False)
        # Second generate without force should fail
        result = runner.invoke(app, ["generate", "controller", "user", "--no-spec"])
        assert result.exit_code != 0
        # With --force --yes should succeed
        result = runner.invoke(
            app, ["generate", "controller", "user", "--no-spec", "--force", "--yes"], catch_exceptions=False
        )
        assert result.exit_code == 0


@pytest.mark.integration
class TestGenerateResource:
    def test_creates_all_resource_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        result = runner.invoke(app, ["generate", "resource", "order", "--no-spec"], catch_exceptions=False)
        assert result.exit_code == 0
        assert (root / "src" / "myapp" / "order" / "order_module.py").exists()
        assert (root / "src" / "myapp" / "order" / "order_controller.py").exists()
        assert (root / "src" / "myapp" / "order" / "order_service.py").exists()
        assert (root / "src" / "myapp" / "order" / "schemas.py").exists()

    def test_resource_with_spec_creates_tests(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "resource", "product"], catch_exceptions=False)
        assert (root / "tests" / "unit" / "test_product_controller.py").exists()
        assert (root / "tests" / "unit" / "test_product_service.py").exists()


@pytest.mark.integration
class TestGenerateConflicts:
    def test_conflict_no_force_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        # Generate once successfully
        runner.invoke(app, ["generate", "service", "payment", "--no-spec"], catch_exceptions=False)
        # Second time without --force should fail
        result = runner.invoke(app, ["generate", "service", "payment", "--no-spec"])
        assert result.exit_code != 0

    def test_conflict_force_with_confirmation_abort(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "service", "payment", "--no-spec"], catch_exceptions=False)
        # With --force but user says no
        result = runner.invoke(app, ["generate", "service", "payment", "--no-spec", "--force"], input="n\n")
        assert result.exit_code == 0
        assert "Aborted" in result.output

    def test_conflict_force_with_yes_auto_confirms(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        root = _setup_project(tmp_path)
        monkeypatch.chdir(root)
        runner.invoke(app, ["generate", "service", "payment", "--no-spec"], catch_exceptions=False)
        result = runner.invoke(
            app, ["generate", "service", "payment", "--no-spec", "--force", "--yes"], catch_exceptions=False
        )
        assert result.exit_code == 0


@pytest.mark.integration
class TestGenerateInferPackageName:
    def test_infer_package_name_no_src_dir(self) -> None:
        from pathlib import Path

        from lauren_cli.commands.generate import _infer_package_name

        # Non-existent dir → falls back to "app"
        result = _infer_package_name(Path("/tmp/nonexistent_xyzabc_123"))
        assert result == "app"

    def test_infer_package_name_empty_src_dir(self, tmp_path: Path) -> None:
        from lauren_cli.commands.generate import _infer_package_name

        # Existing dir but no packages
        src = tmp_path / "src"
        src.mkdir()
        result = _infer_package_name(src)
        assert result == "app"

    def test_infer_package_name_hidden_dir_skipped(self, tmp_path: Path) -> None:
        from lauren_cli.commands.generate import _infer_package_name

        src = tmp_path / "src"
        hidden = src / ".hidden_pkg"
        hidden.mkdir(parents=True)
        (hidden / "__init__.py").write_text("")
        result = _infer_package_name(src)
        assert result == "app"

    def test_infer_package_name_no_init_skipped(self, tmp_path: Path) -> None:
        from lauren_cli.commands.generate import _infer_package_name

        src = tmp_path / "src"
        pkg = src / "myapp"
        pkg.mkdir(parents=True)
        # No __init__.py
        result = _infer_package_name(src)
        assert result == "app"


@pytest.mark.integration
class TestGenerateHelp:
    def test_generate_help_exits_zero(self) -> None:
        result = runner.invoke(app, ["generate", "--help"])
        assert result.exit_code == 0

    def test_generate_lists_subcommands(self) -> None:
        result = runner.invoke(app, ["generate", "--help"])
        assert "module" in result.output
        assert "controller" in result.output
        assert "service" in result.output
        assert "resource" in result.output
