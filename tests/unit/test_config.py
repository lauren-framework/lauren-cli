"""Unit tests for lauren_cli.config."""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest

from lauren_cli.config import LaurenConfig, load_config


class TestLaurenConfig:
    def test_defaults(self) -> None:
        cfg = LaurenConfig()
        assert cfg.app is None
        assert cfg.host is None
        assert cfg.port is None
        assert cfg.env_file == ".env"
        assert cfg.spec is True
        assert cfg.flat is False
        assert cfg.source_root == "src"

    def test_from_dict_all_keys(self) -> None:
        cfg = LaurenConfig.from_dict(
            {
                "app": "src.main:app",
                "host": "0.0.0.0",
                "port": 9000,
                "env_file": ".env.prod",
                "spec": False,
                "flat": True,
                "source_root": "app",
            }
        )
        assert cfg.app == "src.main:app"
        assert cfg.host == "0.0.0.0"
        assert cfg.port == 9000
        assert cfg.env_file == ".env.prod"
        assert cfg.spec is False
        assert cfg.flat is True
        assert cfg.source_root == "app"

    def test_from_dict_empty(self) -> None:
        cfg = LaurenConfig.from_dict({})
        assert cfg.app is None
        assert cfg.port is None

    def test_from_dict_unknown_key_warns(self) -> None:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cfg = LaurenConfig.from_dict({"unknown_key": "value"})
        assert any("unknown_key" in str(warning.message) for warning in w)
        assert cfg._extra_keys == ["unknown_key"]

    def test_from_dict_invalid_port_warns(self) -> None:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cfg = LaurenConfig.from_dict({"port": "not-a-number"})
        assert any("port" in str(warning.message).lower() for warning in w)
        assert cfg.port is None

    def test_from_dict_port_string_number(self) -> None:
        cfg = LaurenConfig.from_dict({"port": "8080"})
        assert cfg.port == 8080


class TestLoadConfig:
    def test_returns_default_when_no_files(self, tmp_path: Path) -> None:
        cfg = load_config(tmp_path)
        assert cfg.app is None
        assert cfg.source_root == "src"

    def test_reads_pyproject_toml(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            '[tool.lauren]\napp = "src.main:app"\nport = 9000\n',
            encoding="utf-8",
        )
        cfg = load_config(tmp_path)
        assert cfg.app == "src.main:app"
        assert cfg.port == 9000

    def test_reads_lauren_toml(self, tmp_path: Path) -> None:
        (tmp_path / "lauren.toml").write_text(
            '[lauren]\nhost = "0.0.0.0"\n',
            encoding="utf-8",
        )
        cfg = load_config(tmp_path)
        assert cfg.host == "0.0.0.0"

    def test_lauren_toml_takes_priority_over_pyproject(self, tmp_path: Path) -> None:
        (tmp_path / "lauren.toml").write_text('[lauren]\nhost = "1.2.3.4"\n', encoding="utf-8")
        (tmp_path / "pyproject.toml").write_text('[tool.lauren]\nhost = "9.9.9.9"\n', encoding="utf-8")
        cfg = load_config(tmp_path)
        assert cfg.host == "1.2.3.4"

    def test_invalid_pyproject_warns(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text("not valid toml ::::", encoding="utf-8")
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cfg = load_config(tmp_path)
        assert cfg.app is None  # Fallback to defaults
        # A warning should have been issued
        assert any("pyproject.toml" in str(warning.message) for warning in w)

    def test_no_tool_lauren_section(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text('[project]\nname = "myapp"\n', encoding="utf-8")
        cfg = load_config(tmp_path)
        assert cfg.app is None

    def test_defaults_when_cwd_is_none(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.chdir(tmp_path)
        cfg = load_config(None)
        assert cfg is not None

    def test_invalid_lauren_toml_warns(self, tmp_path: Path) -> None:
        (tmp_path / "lauren.toml").write_text("not valid toml ::::", encoding="utf-8")
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            cfg = load_config(tmp_path)
        assert cfg.app is None
        assert any("lauren.toml" in str(warning.message) for warning in w)
