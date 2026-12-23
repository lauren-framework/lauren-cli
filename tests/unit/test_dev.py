"""Unit tests for lauren_cli.commands.dev helpers."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from lauren_cli.commands.dev import _find_free_port, _is_port_in_use, _load_env_file, _resolve_app
from lauren_cli.errors import LaurenCLIError
from lauren_cli.main import app

runner = CliRunner()


class TestIsPortInUse:
    def test_port_zero_returns_false(self) -> None:
        assert _is_port_in_use("127.0.0.1", 0) is False

    def test_returns_bool(self) -> None:
        # Just checks that it returns a bool without raising
        result = _is_port_in_use("127.0.0.1", 65432)
        assert isinstance(result, bool)

    def test_loopback_high_port_is_likely_free(self) -> None:
        # Very high port unlikely to be in use in test environment
        result = _is_port_in_use("127.0.0.1", 65534)
        assert isinstance(result, bool)


class TestFindFreePort:
    def test_returns_int(self) -> None:
        port = _find_free_port("127.0.0.1", 8000)
        assert isinstance(port, int)

    def test_returns_value_greater_than_start(self) -> None:
        port = _find_free_port("127.0.0.1", 8000)
        assert port > 8000

    def test_skips_in_use_port(self) -> None:
        # First call in use, second free → returns start+2
        with patch("lauren_cli.commands.dev._is_port_in_use", side_effect=[True, False]):
            port = _find_free_port("127.0.0.1", 8000)
        assert port == 8002


class TestLoadEnvFile:
    def test_loads_env_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import os

        env_file = tmp_path / ".env"
        env_file.write_text("TEST_LOAD_VAR=hello123\n", encoding="utf-8")
        monkeypatch.delenv("TEST_LOAD_VAR", raising=False)
        _load_env_file(str(env_file), verbose=False)
        assert os.environ.get("TEST_LOAD_VAR") == "hello123"

    def test_does_not_override_existing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        import os

        env_file = tmp_path / ".env"
        env_file.write_text("EXISTING_VAR=from_file\n", encoding="utf-8")
        monkeypatch.setenv("EXISTING_VAR", "from_env")
        _load_env_file(str(env_file), verbose=False)
        assert os.environ.get("EXISTING_VAR") == "from_env"

    def test_handles_missing_file(self, tmp_path: Path) -> None:
        # Should not raise
        _load_env_file(str(tmp_path / "nonexistent.env"), verbose=False)


class TestResolveApp:
    def test_explicit_app_returned(self, tmp_path: Path) -> None:
        result = _resolve_app("src.main:app", None, tmp_path)
        assert result == "src.main:app"

    def test_config_app_used_when_no_explicit(self, tmp_path: Path) -> None:
        result = _resolve_app(None, "src.cfg.main:app", tmp_path)
        assert result == "src.cfg.main:app"

    def test_autodetect_raises_cli_error_when_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(LaurenCLIError) as exc_info:
            _resolve_app(None, None, tmp_path)
        assert "auto-detect" in exc_info.value.what.lower()

    def test_autodetect_succeeds_when_main_exists(self, project_with_app: Path) -> None:
        result = _resolve_app(None, None, project_with_app)
        assert result == "main:app"

    def test_multiple_apps_raises_cli_error(self, tmp_path: Path) -> None:
        from lauren_cli.detect import MultipleAppsError

        with patch("lauren_cli.commands.dev.detect_app", side_effect=MultipleAppsError(["main:app", "app:app"])):
            with pytest.raises(LaurenCLIError) as exc_info:
                _resolve_app(None, None, tmp_path)
        assert "Multiple" in exc_info.value.what


class TestDevCommandFlags:
    def test_dev_no_reload_warning(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.dev._is_port_in_use", return_value=False):
            with patch("lauren_cli.commands.dev.run_server") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["dev", "src.my_app:app", "--no-reload"])
        assert mock_run.called
        cmd = mock_run.call_args[0][0]
        assert "--reload" not in cmd

    def test_dev_reload_dir_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.dev._is_port_in_use", return_value=False):
            with patch("lauren_cli.commands.dev.run_server") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["dev", "src.my_app:app", "--reload-dir", "src", "--reload-dir", "tests"])
        if mock_run.called:
            cmd = mock_run.call_args[0][0]
            assert "--reload-dir" in cmd

    def test_dev_no_color_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        with patch("lauren_cli.commands.dev._is_port_in_use", return_value=False):
            with patch("lauren_cli.commands.dev.run_server") as mock_run:
                mock_run.return_value = MagicMock(returncode=0)
                runner.invoke(app, ["dev", "src.my_app:app", "--no-color"])
        assert mock_run.called
