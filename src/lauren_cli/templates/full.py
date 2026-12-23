"""Full project template — extends the minimal template with middleware, logging, and auth.

Variables used
--------------
- ``${project_name}`` — project directory / README title
- ``${package_name}`` — Python package name (snake_case)
- ``${lauren_version}`` — ``lauren`` version constraint
"""

from __future__ import annotations

from string import Template

from lauren_cli.templates.minimal import minimal_project_files

__all__ = ["full_project_files"]

# ---------------------------------------------------------------------------
# Extra file templates
# ---------------------------------------------------------------------------

_CORS_MIDDLEWARE = """\
from __future__ import annotations

import os

from lauren.middlewares import cors

# Browsers may call this API from these origins only, for example
# ALLOWED_ORIGINS=https://app.example.com,https://admin.example.com
_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000")

CorsMiddleware = cors(allow_origins=[origin.strip() for origin in _ORIGINS.split(",") if origin.strip()])
"""

_LOGGING_MIDDLEWARE = """\
from __future__ import annotations

import logging
from typing import Any

from lauren.middlewares import request_log

logger = logging.getLogger("${package_name}.requests")


def _emit(record: dict[str, Any]) -> None:
    logger.info("%(method)s %(path)s -> %(status)s (%(duration_ms).1f ms)", record)


LoggingMiddleware = request_log(emit=_emit)
"""

_TIMING_INTERCEPTOR = """\
from __future__ import annotations

import time

from lauren import interceptor
from lauren.types import CallHandler, ExecutionContext, Response


@interceptor()
class TimingInterceptor:
    \"\"\"Add an X-Response-Time header to every response.\"\"\"

    async def intercept(self, ctx: ExecutionContext, call_handler: CallHandler) -> Response:
        start = time.perf_counter()
        response = await call_handler.handle()
        elapsed_ms = (time.perf_counter() - start) * 1000
        return response.with_header("X-Response-Time", f"{elapsed_ms:.1f}ms")
"""

_AUTH_MODULE = """\
from __future__ import annotations

from lauren import module

from ${package_name}.auth.auth_guard import AuthGuard


@module(providers=[AuthGuard], exports=[AuthGuard])
class AuthModule:
    pass
"""

_AUTH_GUARD = """\
from __future__ import annotations

import hmac
import os

from lauren import Scope, injectable
from lauren.exceptions import UnauthorizedError
from lauren.types import ExecutionContext


# Attach to a controller or route with:
#   from lauren import use_guards
#   @use_guards(AuthGuard)
@injectable(scope=Scope.SINGLETON)
class AuthGuard:
    \"\"\"Accept requests whose bearer token equals API_TOKEN; refuse all when it is not set.

    One shared token suits internal services. For user accounts, use the JWT, OAuth2 or
    session guards of the lauren-guards package instead.
    \"\"\"

    async def can_activate(self, ctx: ExecutionContext) -> bool:
        expected = os.environ.get("API_TOKEN", "")
        scheme, _, token = (ctx.request.headers.get("authorization") or "").partition(" ")
        if not expected or scheme.lower() != "bearer" or not hmac.compare_digest(token.encode(), expected.encode()):
            raise UnauthorizedError("missing or invalid bearer token")
        return True
"""

_FULL_APP_MODULE = """\
from __future__ import annotations

from lauren import module

from ${package_name}.auth.auth_module import AuthModule
from ${package_name}.health.health_module import HealthModule


@module(imports=[HealthModule, AuthModule])
class AppModule:
    pass
"""

_FULL_MAIN = """\
from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from lauren import LaurenFactory

load_dotenv()  # before the application's modules, which read os.environ

from ${package_name}.app_module import AppModule  # noqa: E402
from ${package_name}.interceptors.timing_interceptor import TimingInterceptor  # noqa: E402
from ${package_name}.middlewares.cors_middleware import CorsMiddleware  # noqa: E402
from ${package_name}.middlewares.logging_middleware import LoggingMiddleware  # noqa: E402

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))

app = LaurenFactory.create(
    AppModule,
    global_middlewares=[LoggingMiddleware, CorsMiddleware],
    global_interceptors=[TimingInterceptor],
)
"""

_FULL_APP_TEST = """\
from __future__ import annotations

import pytest
from lauren import LaurenFactory, controller, get, module, use_guards
from lauren.testing import TestClient

from ${package_name}.auth.auth_guard import AuthGuard
from ${package_name}.main import app


def test_response_time_and_cors_headers() -> None:
    response = TestClient(app).get("/api/health/", headers={"origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert response.headers["x-response-time"].endswith("ms")
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


@use_guards(AuthGuard)
@controller("/private")
class _PrivateController:
    @get("/")
    async def index(self) -> dict:
        return {"ok": True}


@module(controllers=[_PrivateController], providers=[AuthGuard])
class _PrivateModule:
    pass


@pytest.mark.parametrize(
    ("configured", "sent", "status"),
    [("s3cret", "Bearer s3cret", 200), ("s3cret", "Bearer wrong", 401), ("s3cret", "", 401), ("", "Bearer ", 401)],
)
def test_auth_guard(monkeypatch: pytest.MonkeyPatch, configured: str, sent: str, status: int) -> None:
    monkeypatch.setenv("API_TOKEN", configured)
    client = TestClient(LaurenFactory.create(_PrivateModule))
    assert client.get("/private/", headers={"authorization": sent}).status_code == status
"""

_ENV_EXAMPLE_FULL = """\
PORT=8000
LOG_LEVEL=INFO
# Bearer token accepted by AuthGuard; while it is empty, every request is refused.
API_TOKEN=
ALLOWED_ORIGINS=http://localhost:3000
"""


def full_project_files(project_name: str, package_name: str, lauren_version: str = "") -> dict[str, str]:
    """Return a mapping of relative paths to file contents for the full template.

    Includes all files from :func:`~lauren_cli.templates.minimal.minimal_project_files`
    plus CORS middleware, logging middleware, timing interceptor, and auth guard.

    :param project_name: The human-readable project / directory name.
    :type project_name: str
    :param package_name: The Python package name (snake_case).
    :type package_name: str
    :param lauren_version: Version constraint appended to the ``lauren`` dependency.
    :type lauren_version: str
    :return: Mapping of ``{relative_path: file_content}``.
    :rtype: dict[str, str]
    """
    files = minimal_project_files(project_name, package_name, lauren_version)

    v: dict[str, str] = {
        "project_name": project_name,
        "package_name": package_name,
        "lauren_version": lauren_version,
    }

    def r(tmpl: str) -> str:
        return Template(tmpl).safe_substitute(**v)

    # Override app_module to import auth module.
    files[f"src/{package_name}/app_module.py"] = r(_FULL_APP_MODULE)

    files[f"src/{package_name}/main.py"] = r(_FULL_MAIN)
    files["tests/test_app.py"] = r(_FULL_APP_TEST)

    # Override .env.example
    files[".env.example"] = r(_ENV_EXAMPLE_FULL)

    # Add extra files
    files.update(
        {
            f"src/{package_name}/middlewares/__init__.py": "",
            f"src/{package_name}/middlewares/cors_middleware.py": r(_CORS_MIDDLEWARE),
            f"src/{package_name}/middlewares/logging_middleware.py": r(_LOGGING_MIDDLEWARE),
            f"src/{package_name}/interceptors/__init__.py": "",
            f"src/{package_name}/interceptors/timing_interceptor.py": r(_TIMING_INTERCEPTOR),
            f"src/{package_name}/auth/__init__.py": "",
            f"src/{package_name}/auth/auth_module.py": r(_AUTH_MODULE),
            f"src/{package_name}/auth/auth_guard.py": r(_AUTH_GUARD),
        }
    )

    return files
