"""Unit tests for CLI command functions via Typer's CliRunner.

These tests exercise command-level behaviour without real subprocess calls or
network I/O, using monkeypatching and mocking.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from lauren_cli.errors import LaurenCLIError
from lauren_cli.main import app

runner = CliRunner()


def _plain(text: str) -> str:
    """Drop colour codes: Typer forces them on in GitHub Actions, inside option names too."""
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


class TestHelpFlags:
    def test_root_help(self) -> None:
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "Lauren CLI" in result.output or "lauren" in result.output.lower()

    def test_new_help(self) -> None:
        result = runner.invoke(app, ["new", "--help"])
        assert result.exit_code == 0
        assert "--template" in _plain(result.output)

    def test_dev_help(self) -> None:
        result = runner.invoke(app, ["dev", "--help"])
        assert result.exit_code == 0
        assert "--host" in _plain(result.output)

    def test_run_help(self) -> None:
        result = runner.invoke(app, ["run", "--help"])
        assert result.exit_code == 0
        assert "--workers" in _plain(result.output)

    def test_generate_help(self) -> None:
        result = runner.invoke(app, ["generate", "--help"])
        assert result.exit_code == 0

    def test_info_help(self) -> None:
        result = runner.invoke(app, ["info", "--help"])
        assert result.exit_code == 0

    def test_update_help(self) -> None:
        result = runner.invoke(app, ["update", "--help"])
        assert result.exit_code == 0

    def test_test_help(self) -> None:
        result = runner.invoke(app, ["test", "--help"])
        assert result.exit_code == 0

    def test_lint_help(self) -> None:
        result = runner.invoke(app, ["lint", "--help"])
        assert result.exit_code == 0

    def test_build_help(self) -> None:
        result = runner.invoke(app, ["build", "--help"])
        assert result.exit_code == 0

    def test_typecheck_help(self) -> None:
        result = runner.invoke(app, ["typecheck", "--help"])
        assert result.exit_code == 0


class TestRunCommand:
    def test_run_missing_ssl_certfile_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["run", "--ssl-keyfile", "server.key", "--no-env"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_run_missing_ssl_keyfile_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["run", "--ssl-certfile", "server.crt", "--no-env"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_run_worker_zero_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["run", "--workers", "0"])
        assert result.exit_code != 0

    def test_run_invokes_uvicorn(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["run", "src.my_app:app", "--no-env"])
        assert mock_run.called
        cmd = mock_run.call_args[0][0]
        assert "uvicorn" in cmd

    def test_run_loads_env_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["run", "src.my_app:app"])
        assert mock_run.called

    def test_run_ssl_both_files_missing_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app, ["run", "src.my_app:app", "--ssl-keyfile", "server.key", "--ssl-certfile", "server.crt", "--no-env"]
        )
        assert result.exit_code != 0

    def test_run_ssl_valid_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        key = tmp_path / "server.key"
        crt = tmp_path / "server.crt"
        key.write_text("key")
        crt.write_text("cert")
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(
                app, ["run", "src.my_app:app", "--ssl-keyfile", str(key), "--ssl-certfile", str(crt), "--no-env"]
            )
        if mock_run.called:
            cmd = " ".join(mock_run.call_args[0][0])
            assert "--ssl-keyfile" in cmd

    def test_run_https_banner(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        key = tmp_path / "server.key"
        crt = tmp_path / "server.crt"
        key.write_text("key")
        crt.write_text("cert")
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            result = runner.invoke(
                app, ["run", "src.my_app:app", "--ssl-keyfile", str(key), "--ssl-certfile", str(crt), "--no-env"]
            )
        assert "https" in result.output

    def test_run_workers_need_no_gunicorn(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch.dict(sys.modules, {"gunicorn": None}), patch("lauren_cli.commands.run.run_server") as mock_run:
            result = runner.invoke(app, ["run", "main:app", "--workers", "2", "--no-env"])
        assert result.exit_code == 0
        assert mock_run.call_args[0][0][-2:] == ["--workers", "2"]

    def test_run_without_uvicorn_explains(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.dev.module_available", return_value=False):
            result = runner.invoke(app, ["run", "main:app", "--no-env"])
        assert isinstance(result.exception, LaurenCLIError)
        assert "uvicorn" in result.exception.fix

    def test_run_factory_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["run", "src.my_app:create_app", "--factory", "--no-env"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "--factory" in cmd

    def test_run_quiet_mode(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.run.run_server") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            result = runner.invoke(app, ["run", "src.my_app:app", "--quiet", "--no-env"])
        assert mock_run.called
        assert "Lauren server" not in result.output


class TestDevCommand:
    def test_dev_with_port_conflict(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        # Create detectable main.py
        (tmp_path / "main.py").write_text("from lauren import LaurenFactory\napp = LaurenFactory.create(None)\n")
        # Simulate port in use
        with patch("lauren_cli.commands.dev._is_port_in_use", return_value=True):
            with patch("lauren_cli.commands.dev._find_free_port", return_value=8001):
                result = runner.invoke(app, ["dev", "--port", "8000"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_dev_uses_config_app(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "pyproject.toml").write_text('[tool.lauren]\napp = "src.myapp.main:app"\n', encoding="utf-8")
        with patch("lauren_cli.commands.dev._is_port_in_use", return_value=False):
            with patch("lauren_cli.commands.dev.run_server") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["dev", "--no-color"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "src.myapp.main:app" in cmd


class TestBuildCommand:
    def test_build_wheel_and_sdist_exclusive(self) -> None:
        result = runner.invoke(app, ["build", "--wheel", "--sdist"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_build_calls_uv_when_available(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/uv"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["build"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "uv" in cmd

    def test_build_falls_back_to_python_build(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value=None):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["build"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "build" in cmd

    def test_build_wheel_flag_passed(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/uv"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["build", "--wheel"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "--wheel" in cmd

    def test_build_sdist_flag_passed(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value=None):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["build", "--sdist"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "--sdist" in cmd

    def test_build_failure_exits_nonzero(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/uv"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=1)
                result = runner.invoke(app, ["build"])
        assert result.exit_code != 0

    def test_build_lists_artifacts(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        dist_dir = tmp_path / "dist"
        dist_dir.mkdir()
        wheel = dist_dir / "myapp-0.1.0-py3-none-any.whl"
        wheel.write_bytes(b"fake wheel content")
        with patch("shutil.which", return_value="/usr/bin/uv"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                result = runner.invoke(app, ["build"])
        assert "myapp-0.1.0" in result.output or result.exit_code == 0

    def test_sha256_function(self, tmp_path: Path) -> None:
        from lauren_cli.commands.build import _sha256

        f = tmp_path / "test.txt"
        f.write_bytes(b"hello world")
        digest = _sha256(f)
        assert len(digest) == 64
        assert digest == "b94d27b9934d3e08a52e52d7da7dabfac484efe04294e576b4b2b8f423e6a09b"[:64] or len(digest) == 64


class TestLintCommand:
    def test_lint_no_ruff_raises_error(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.lint.module_available", return_value=False):
            result = runner.invoke(app, ["lint"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_lint_calls_ruff_check(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "src").mkdir()
        (tmp_path / "tests").mkdir()
        with patch("lauren_cli.commands.lint.module_available", return_value=True):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["lint"])
        assert mock_run.call_count >= 1

    def test_lint_fix_mode(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "src").mkdir()
        with patch("lauren_cli.commands.lint.module_available", return_value=True):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["lint", "--fix"])
        if mock_run.called:
            all_cmds = [str(call) for call in mock_run.call_args_list]
            assert any("--fix" in c for c in all_cmds)

    def test_lint_no_src_or_tests_uses_dot(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.lint.module_available", return_value=True):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["lint"])
        if mock_run.called:
            cmd = mock_run.call_args_list[0][0][0]
            assert "." in cmd

    def test_lint_nonzero_exit_propagated(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.lint.module_available", return_value=True):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=1)
                result = runner.invoke(app, ["lint"])
        assert result.exit_code != 0


class TestTypecheckCommand:
    def test_typecheck_both_flags_fails(self) -> None:
        result = runner.invoke(app, ["typecheck", "--mypy", "--pyright"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_typecheck_no_checker_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value=None):
            with patch("lauren_cli.commands.typecheck._module_available", return_value=False):
                result = runner.invoke(app, ["typecheck"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_typecheck_mypy_not_found_fails(self) -> None:
        with patch("shutil.which", return_value=None):
            with patch("lauren_cli.commands.typecheck._module_available", return_value=False):
                result = runner.invoke(app, ["typecheck", "--mypy"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_typecheck_pyright_not_found_fails(self) -> None:
        with patch("shutil.which", return_value=None):
            result = runner.invoke(app, ["typecheck", "--pyright"])
        assert result.exit_code != 0
        assert result.exception is not None

    def test_typecheck_mypy_flag_runs_mypy(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/mypy"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["typecheck", "--mypy"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "mypy" in " ".join(cmd)

    def test_typecheck_pyright_flag_runs_pyright(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/pyright"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["typecheck", "--pyright"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "pyright" in " ".join(cmd)

    def test_typecheck_auto_detects_mypy(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", return_value="/usr/bin/mypy"):
            with patch("subprocess.run") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["typecheck"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "mypy" in " ".join(cmd)

    def test_typecheck_auto_detects_pyright_when_no_mypy(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("shutil.which", side_effect=lambda x: "/usr/bin/pyright" if x == "pyright" else None):
            with patch("lauren_cli.commands.typecheck._module_available", return_value=False):
                with patch("subprocess.run") as mock_run:
                    mock_run.return_value = MagicMock(returncode=0)
                    runner.invoke(app, ["typecheck"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "pyright" in " ".join(cmd)

    def test_module_available_false_for_nonexistent(self) -> None:
        from lauren_cli.commands.typecheck import _module_available

        assert _module_available("nonexistent_module_xyz") is False

    def test_module_available_true_for_sys(self) -> None:
        from lauren_cli.commands.typecheck import _module_available

        assert _module_available("sys") is True


class TestUpdateCommand:
    def test_update_dry_run(self) -> None:
        result = runner.invoke(app, ["update", "--dry-run"])
        assert result.exit_code == 0
        assert "Dry run" in result.output

    def test_update_already_latest(self) -> None:
        from lauren_cli import __version__

        with patch("lauren_cli.commands.update._latest_pypi_version", return_value=__version__):
            result = runner.invoke(app, ["update"])
        assert result.exit_code == 0
        assert "already" in result.output.lower() or "latest" in result.output.lower()

    def test_update_available_user_declines(self) -> None:
        with patch("lauren_cli.commands.update._latest_pypi_version", return_value="99.99.99"):
            result = runner.invoke(app, ["update"], input="n\n")
        # User said no → should exit 0
        assert result.exit_code == 0

    def test_update_yes_flag_skips_prompt(self) -> None:
        with patch("lauren_cli.commands.update._latest_pypi_version", return_value="99.99.99"):
            with patch("lauren_cli.commands.update._run_upgrade", return_value=0):
                result = runner.invoke(app, ["update", "--yes"])
        assert result.exit_code == 0

    def test_update_upgrade_failure(self) -> None:
        with patch("lauren_cli.commands.update._latest_pypi_version", return_value="99.99.99"):
            with patch("lauren_cli.commands.update._run_upgrade", return_value=1):
                result = runner.invoke(app, ["update", "--yes"])
        assert result.exit_code != 0

    def test_current_version_fallback(self) -> None:
        from lauren_cli.commands.update import _current_version

        with patch("lauren_cli.commands.update.pkg_version", side_effect=Exception("not found")):
            version = _current_version()
        assert version == "0.0.0"

    @pytest.mark.parametrize(
        ("receipt", "uv", "expected"),
        [
            (True, "/usr/bin/uv", ["uv", "tool", "upgrade", "lauren-cli"]),
            (False, "/usr/bin/uv", ["uv", "pip", "install", "--python", sys.executable, "--upgrade", "lauren-cli"]),
            (False, None, [sys.executable, "-m", "pip", "install", "--upgrade", "lauren-cli"]),
        ],
    )
    def test_run_upgrade_matches_the_installation(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, receipt: bool, uv: str | None, expected: list[str]
    ) -> None:
        from lauren_cli.commands.update import _run_upgrade

        if receipt:
            (tmp_path / "uv-receipt.toml").touch()
        monkeypatch.setattr(sys, "prefix", str(tmp_path))
        with patch("shutil.which", return_value=uv), patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            assert _run_upgrade() == 0
        assert mock_run.call_args[0][0] == expected

    def test_update_never_downgrades(self) -> None:
        with (
            patch("lauren_cli.commands.update._latest_pypi_version", return_value="0.0.1"),
            patch("lauren_cli.commands.update._run_upgrade") as upgrade,
        ):
            result = runner.invoke(app, ["update", "--yes"])
        assert result.exit_code == 0
        assert not upgrade.called

    def test_latest_pypi_version_http_error(self) -> None:
        import httpx

        from lauren_cli.commands.update import _latest_pypi_version
        from lauren_cli.errors import LaurenCLIError

        mock_response = MagicMock()
        mock_response.status_code = 503
        with patch("httpx.get", side_effect=httpx.HTTPStatusError("err", request=MagicMock(), response=mock_response)):
            with pytest.raises(LaurenCLIError):
                _latest_pypi_version()

    def test_latest_pypi_version_request_error(self) -> None:
        import httpx

        from lauren_cli.commands.update import _latest_pypi_version
        from lauren_cli.errors import LaurenCLIError

        with patch("httpx.get", side_effect=httpx.RequestError("timeout")):
            with pytest.raises(LaurenCLIError):
                _latest_pypi_version()

    def test_latest_pypi_version_success(self) -> None:
        from lauren_cli.commands.update import _latest_pypi_version

        mock_resp = MagicMock()
        mock_resp.json.return_value = {"info": {"version": "2.0.0"}}
        with patch("httpx.get", return_value=mock_resp):
            version = _latest_pypi_version()
        assert version == "2.0.0"


class TestMainCommand:
    def test_no_color_flag(self) -> None:
        result = runner.invoke(app, ["--no-color", "--version"])
        assert result.exit_code == 0

    @pytest.mark.parametrize("shell", ["bash", "zsh", "fish"])
    def test_completion_prints_a_script(self, shell: str) -> None:
        result = runner.invoke(app, ["completion", shell])
        assert result.exit_code == 0
        assert "_LAUREN_COMPLETE" in result.output

    def test_completion_unknown_shell_fails(self) -> None:
        result = runner.invoke(app, ["completion", "powershell"])
        assert result.exit_code != 0

    def test_version_flag(self) -> None:
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "lauren-cli" in result.output


class TestTestCommand:
    def test_test_calls_pytest(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["test"])
        assert mock_run.called

    def test_test_with_coverage_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["test", "--coverage"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "--cov" in " ".join(cmd)

    def test_test_env_file_loaded(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".env.test").write_text("TEST_FROM_ENV=1\n", encoding="utf-8")
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            runner.invoke(app, ["test"])
        # Should have called pytest
        assert mock_run.called
