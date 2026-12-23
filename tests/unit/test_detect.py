"""Unit tests for lauren_cli.detect."""

from __future__ import annotations

from pathlib import Path

import pytest

from lauren_cli.detect import (
    AppNotFoundError,
    MultipleAppsError,
    detect_app,
    path_to_import,
)

_APP_CONTENT = "from lauren import LaurenFactory\napp = LaurenFactory.create(AppModule)\n"
_NO_APP_CONTENT = "x = 1\n"


class TestPathToImport:
    def test_simple_main(self, tmp_path: Path) -> None:
        p = tmp_path / "main.py"
        result = path_to_import(p, tmp_path)
        assert result == "main:app"

    def test_nested_path(self, tmp_path: Path) -> None:
        p = tmp_path / "src" / "myapp" / "main.py"
        result = path_to_import(p, tmp_path)
        assert result == "src.myapp.main:app"

    def test_raises_if_not_under_cwd(self, tmp_path: Path) -> None:
        other = tmp_path / "other"
        p = Path("/absolute/path/main.py")
        with pytest.raises(ValueError):
            path_to_import(p, other)


class TestDetectApp:
    def test_detects_root_main(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        result = detect_app(tmp_path)
        assert result == "main:app"

    def test_detects_src_package_main(self, tmp_path: Path) -> None:
        (tmp_path / "src" / "myapp").mkdir(parents=True)
        (tmp_path / "src" / "myapp" / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        result = detect_app(tmp_path)
        assert result == "src.myapp.main:app"

    def test_raises_when_no_app_found(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text(_NO_APP_CONTENT, encoding="utf-8")
        with pytest.raises(AppNotFoundError) as exc_info:
            detect_app(tmp_path)
        assert exc_info.value.searched

    def test_raises_app_not_found_empty_dir(self, tmp_path: Path) -> None:
        with pytest.raises(AppNotFoundError):
            detect_app(tmp_path)

    def test_raises_when_multiple_found(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        (tmp_path / "src" / "api").mkdir(parents=True)
        (tmp_path / "src" / "api" / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        with pytest.raises(MultipleAppsError) as exc_info:
            detect_app(tmp_path)
        assert len(exc_info.value.candidates) >= 2

    def test_ignores_files_without_factory(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text("app = Flask(__name__)\n", encoding="utf-8")
        with pytest.raises(AppNotFoundError):
            detect_app(tmp_path)

    def test_app_main_py_candidate(self, tmp_path: Path) -> None:
        (tmp_path / "app").mkdir()
        (tmp_path / "app" / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        result = detect_app(tmp_path)
        assert result == "app.main:app"

    def test_app_not_found_error_message(self, tmp_path: Path) -> None:
        with pytest.raises(AppNotFoundError) as exc_info:
            detect_app(tmp_path)
        assert "lauren dev" in str(exc_info.value)

    def test_multiple_apps_error_message(self, tmp_path: Path) -> None:
        (tmp_path / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        (tmp_path / "src" / "x").mkdir(parents=True)
        (tmp_path / "src" / "x" / "main.py").write_text(_APP_CONTENT, encoding="utf-8")
        with pytest.raises(MultipleAppsError) as exc_info:
            detect_app(tmp_path)
        assert "lauren dev" in str(exc_info.value)
