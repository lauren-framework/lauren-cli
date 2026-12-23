"""Minimal project template file definitions.

Variables used across templates
--------------------------------
- ``${project_name}`` — the project directory / README title
- ``${package_name}`` — the Python package name (snake_case)
- ``${lauren_version}`` — the installed ``lauren`` version constraint (e.g. ``>=1.0``)
"""

from __future__ import annotations

__all__ = ["minimal_project_files"]

# ---------------------------------------------------------------------------
# Individual file templates
# ---------------------------------------------------------------------------

_APP_MODULE = """\
from __future__ import annotations

from lauren import module

from ${package_name}.health.health_module import HealthModule


@module(imports=[HealthModule])
class AppModule:
    pass
"""

_HEALTH_MODULE = """\
from __future__ import annotations

from lauren import module

from ${package_name}.health.health_controller import HealthController


@module(controllers=[HealthController])
class HealthModule:
    pass
"""

_HEALTH_CONTROLLER = """\
from __future__ import annotations

from lauren import controller, get


@controller("/api/health")
class HealthController:
    @get("/")
    async def health(self) -> dict:
        return {"status": "ok"}
"""

_MAIN = """\
from __future__ import annotations

from dotenv import load_dotenv
from lauren import LaurenFactory

load_dotenv()  # before the application's modules, which may read os.environ

from ${package_name}.app_module import AppModule  # noqa: E402

app = LaurenFactory.create(AppModule)
"""

_PYPROJECT = """\
[build-system]
requires = ["setuptools>=70"]
build-backend = "setuptools.build_meta"

[project]
name = "${project_name}"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "lauren${lauren_version}",
    "uvicorn[standard]>=0.29",
    "python-dotenv>=1.0",
    "pydantic>=2.0",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "pytest-cov>=5.0",
    "ruff>=0.4",
    "mypy>=1.10",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-q"

[tool.ruff]
line-length = 120
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I"]

# [tool.lauren]
# app = "src.${package_name}.main:app"
# host = "127.0.0.1"
# port = 8000
# env_file = ".env"
# spec = true
# flat = false
# source_root = "src"
"""

_ENV_EXAMPLE_MINIMAL = """\
PORT=8000
LOG_LEVEL=INFO
"""

_GITIGNORE = """\
__pycache__/
*.pyc
*.pyo
.venv/
venv/
.env
dist/
build/
*.egg-info/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/
.DS_Store
"""

_README = """\
# ${project_name}

A Lauren web application.

## Getting Started

```bash
# Install dependencies
uv sync
# or
pip install -e . --group dev
```

## Running the Dev Server

```bash
lauren dev
```

Visit http://localhost:8000/api/health/ to verify the server is running.

## Running Tests

```bash
lauren test
```

## Project Structure

```
src/
└── ${package_name}/
    ├── __init__.py
    ├── app_module.py
    ├── health/
    │   ├── __init__.py
    │   ├── health_module.py
    │   └── health_controller.py
    └── main.py
tests/
    ├── __init__.py
    ├── conftest.py
    └── test_health.py
```
"""

_CONFTEST = """\
from __future__ import annotations

import pytest
from lauren import LaurenFactory
from lauren.testing import TestClient

from ${package_name}.app_module import AppModule


@pytest.fixture(scope="session")
def app():
    return LaurenFactory.create(AppModule)


@pytest.fixture(scope="session")
def client(app):
    return TestClient(app)
"""

_PKG_INIT = """\
"""

_HEALTH_TEST = """\
from __future__ import annotations


def test_health(client) -> None:
    response = client.get("/api/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
"""

_TESTS_INIT = """\
"""


def minimal_project_files(project_name: str, package_name: str, lauren_version: str = "") -> dict[str, str]:
    """Return a mapping of relative paths to file contents for the minimal template.

    :param project_name: The human-readable project / directory name.
    :type project_name: str
    :param package_name: The Python package name (snake_case).
    :type package_name: str
    :param lauren_version: Version constraint appended to the ``lauren`` dependency
        (e.g. ``>=1.0``).  Empty string means no pin.
    :type lauren_version: str
    :return: Mapping of ``{relative_path: file_content}``.
    :rtype: dict[str, str]
    """
    v: dict[str, str] = {
        "project_name": project_name,
        "package_name": package_name,
        "lauren_version": lauren_version,
    }

    from string import Template

    def r(tmpl: str) -> str:
        return Template(tmpl).safe_substitute(**v)

    return {
        f"src/{package_name}/__init__.py": r(_PKG_INIT),
        f"src/{package_name}/app_module.py": r(_APP_MODULE),
        f"src/{package_name}/health/__init__.py": r(_PKG_INIT),
        f"src/{package_name}/health/health_module.py": r(_HEALTH_MODULE),
        f"src/{package_name}/health/health_controller.py": r(_HEALTH_CONTROLLER),
        f"src/{package_name}/main.py": r(_MAIN),
        "tests/__init__.py": r(_TESTS_INIT),
        "tests/conftest.py": r(_CONFTEST),
        "tests/test_health.py": r(_HEALTH_TEST),
        ".env.example": r(_ENV_EXAMPLE_MINIMAL),
        ".gitignore": r(_GITIGNORE),
        "pyproject.toml": r(_PYPROJECT),
        "README.md": r(_README),
    }
