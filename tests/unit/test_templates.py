"""Unit tests for project scaffold templates."""

from __future__ import annotations

import re
from pathlib import Path

import lauren_cli
from lauren_cli.templates import render
from lauren_cli.templates.full import full_project_files
from lauren_cli.templates.minimal import minimal_project_files


class TestRender:
    def test_basic_substitution(self) -> None:
        result = render("Hello, ${name}!", name="World")
        assert result == "Hello, World!"

    def test_unknown_variables_left_as_is(self) -> None:
        result = render("Hello, ${unknown}!", name="World")
        assert "${unknown}" in result

    def test_empty_template(self) -> None:
        assert render("") == ""

    def test_no_substitutions(self) -> None:
        assert render("no vars here") == "no vars here"


class TestMinimalProjectFiles:
    def test_returns_dict(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        assert isinstance(files, dict)
        assert len(files) > 0

    def test_expected_files_present(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        paths = list(files.keys())
        assert "src/my_api/app_module.py" in paths
        assert "src/my_api/main.py" in paths
        assert "src/my_api/health/health_controller.py" in paths
        assert "pyproject.toml" in paths
        assert "README.md" in paths
        assert ".env.example" in paths
        assert ".gitignore" in paths
        assert "tests/__init__.py" in paths
        assert "tests/conftest.py" in paths

    def test_project_name_substituted_in_readme(self) -> None:
        files = minimal_project_files("awesome-app", "awesome_app")
        assert "awesome-app" in files["README.md"]

    def test_package_name_in_app_module(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files["src/my_api/app_module.py"]
        assert "my_api" in content

    def test_main_has_lauren_factory(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files["src/my_api/main.py"]
        assert "LaurenFactory.create" in content
        assert "app =" in content

    def test_health_controller_returns_ok(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files["src/my_api/health/health_controller.py"]
        assert '"status"' in content or "'status'" in content
        assert "ok" in content

    def test_pyproject_has_lauren_dep(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files["pyproject.toml"]
        assert "lauren" in content

    def test_lauren_version_pinned(self) -> None:
        files = minimal_project_files("my-api", "my_api", lauren_version=">=1.0")
        content = files["pyproject.toml"]
        assert "lauren>=1.0" in content

    def test_gitignore_excludes_env(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files[".gitignore"]
        assert ".env" in content
        assert ".venv" in content

    def test_env_example_has_port(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files[".env.example"]
        assert "PORT=8000" in content

    def test_conftest_has_fixtures(self) -> None:
        files = minimal_project_files("my-api", "my_api")
        content = files["tests/conftest.py"]
        assert "TestClient" in content
        assert "LaurenFactory" in content


class TestFullProjectFiles:
    def test_includes_minimal_files(self) -> None:
        minimal = minimal_project_files("my-api", "my_api")
        full = full_project_files("my-api", "my_api")
        for key in minimal:
            assert key in full

    def test_extra_middleware_files(self) -> None:
        files = full_project_files("my-api", "my_api")
        paths = list(files.keys())
        assert "src/my_api/middlewares/cors_middleware.py" in paths
        assert "src/my_api/middlewares/logging_middleware.py" in paths

    def test_extra_interceptor_files(self) -> None:
        files = full_project_files("my-api", "my_api")
        assert "src/my_api/interceptors/timing_interceptor.py" in files

    def test_auth_module_files(self) -> None:
        files = full_project_files("my-api", "my_api")
        assert "src/my_api/auth/auth_module.py" in files
        assert "src/my_api/auth/auth_guard.py" in files

    def test_env_example_has_extra_vars(self) -> None:
        files = full_project_files("my-api", "my_api")
        content = files[".env.example"]
        assert "API_TOKEN" in content
        assert "ALLOWED_ORIGINS" in content

    def test_cors_is_limited_to_named_origins(self) -> None:
        files = full_project_files("my-api", "my_api")
        content = files["src/my_api/middlewares/cors_middleware.py"]
        assert "cors(allow_origins=" in content
        assert '"*"' not in content

    def test_timing_interceptor_uses_decorator(self) -> None:
        files = full_project_files("my-api", "my_api")
        content = files["src/my_api/interceptors/timing_interceptor.py"]
        assert "@interceptor()" in content


def test_no_package_by_strangers_is_named() -> None:
    """``lauren-logging`` and ``lauren-middlewares`` on PyPI are not ours: never suggest them."""
    source = Path(lauren_cli.__file__).parent
    for path in source.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"lauren[-_](logging|middlewares)", text), path
