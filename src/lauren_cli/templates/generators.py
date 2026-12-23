"""Code generation templates for ``lauren generate`` subcommands.

Each public function returns a ``dict[str, str]`` mapping relative file paths
to file contents.  All functions accept a common set of arguments:

- ``name`` — raw user input (e.g. ``user``, ``UserService``, ``user-service``)
- ``package_name`` — inferred Python package name (snake_case)
- ``source_root`` — root directory for generated files (default ``src``)
- ``flat`` — if True, skip subdirectory creation
- ``no_spec`` — if True, skip test file generation

Variable conventions inside template strings
--------------------------------------------
- ``${snake}``  — snake_case name
- ``${pascal}`` — PascalCase name
- ``${plural}`` — plural of ``${snake}``, used in URLs
"""

from __future__ import annotations

import keyword
import re
from collections.abc import Callable
from string import Template

from lauren_cli.errors import LaurenCLIError

__all__ = ["generator_files", "normalise_name"]

# ---------------------------------------------------------------------------
# Name normalisation
# ---------------------------------------------------------------------------


def normalise_name(raw: str) -> tuple[str, str]:
    """Return ``(snake_name, PascalName)`` from a raw user-provided name.

    Accepts ``user``, ``User``, ``user-service``, ``UserService``, etc.

    :param raw: The raw name string from the user.
    :type raw: str
    :return: Tuple of ``(snake_case_name, PascalCaseName)``.
    :rtype: tuple[str, str]
    :raises LaurenCLIError: When the name cannot be part of a Python identifier.
    """
    # HTTPClient -> HTTP_Client, UserService -> User_Service
    snake = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])|(?<=[a-z0-9])(?=[A-Z])", "_", raw)
    # Normalise separators (-, space, .) to _
    snake = re.sub(r"[-\s._]+", "_", snake).lower().strip("_")
    # Remove trailing common suffixes for the canonical base name
    # so "UserService" and "user" both yield base "user"
    for suffix in ("_service", "_controller", "_module", "_guard", "_interceptor", "_middleware"):
        if snake.endswith(suffix):
            snake = snake[: -len(suffix)]
            break
    # The name also becomes a path, so "../x" must not get through.
    if not snake.isidentifier() or not snake.isascii() or keyword.iskeyword(snake):
        raise LaurenCLIError(
            what=f"Invalid name {raw!r}.",
            cause="It must start with a letter, contain only letters, digits, '-' and '_', and not be a Python keyword.",
            fix="Choose a name such as user or order-item.",
        )
    pascal = "".join(word.capitalize() for word in snake.split("_"))
    return snake, pascal


def _plural(snake: str) -> str:
    """The collection name for *snake*; a name that ends in ``s`` is one already."""
    return snake if snake.endswith("s") else f"{snake}s"


# ---------------------------------------------------------------------------
# Module
# ---------------------------------------------------------------------------

_MODULE_TPL = """\
from __future__ import annotations

from lauren import module


@module(controllers=[], providers=[], imports=[], exports=[])
class ${pascal}Module:
    pass
"""

_MODULE_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_module import ${pascal}Module


def test_${snake}_module_importable() -> None:
    # TODO: add real tests
    assert ${pascal}Module is not None
"""


def module_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate module <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name (snake_case).
    :type package_name: str
    :param source_root: Project source root (default ``src``).
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal, "package_name": package_name}

    if flat:
        base = f"{source_root}/{package_name}"
        files = {f"{base}/{snake}_module.py": Template(_MODULE_TPL).safe_substitute(**v)}
    else:
        base = f"{source_root}/{package_name}/{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_module.py": Template(_MODULE_TPL).safe_substitute(**v),
        }

    if not no_spec:
        import_path = f"{package_name}.{snake}" if not flat else package_name
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_module.py"] = Template(_MODULE_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Controller
# ---------------------------------------------------------------------------

_CONTROLLER_TPL = """\
from __future__ import annotations

from lauren import controller, delete, get, post, put


@controller("/${plural}")
class ${pascal}Controller:
    @get("/")
    async def find_all(self) -> list:
        return []

    @get("/{id}")
    async def find_one(self, id: int) -> dict:
        return {"id": id}

    @post("/")
    async def create(self) -> dict:
        return {}

    @put("/{id}")
    async def update(self, id: int) -> dict:
        return {"id": id}

    @delete("/{id}")
    async def remove(self, id: int) -> None:
        return None
"""

_CONTROLLER_TEST_TPL = """\
from __future__ import annotations

import pytest
from lauren import LaurenFactory, module
from lauren.testing import TestClient

from ${import_path}.${snake}_controller import ${pascal}Controller


@module(controllers=[${pascal}Controller])
class _TestModule:
    pass


@pytest.fixture(scope="module")
def client():
    return TestClient(LaurenFactory.create(_TestModule))


def test_find_all_returns_list(client: TestClient) -> None:
    resp = client.get("/${plural}/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_find_one_returns_dict(client: TestClient) -> None:
    resp = client.get("/${plural}/1")
    assert resp.status_code == 200
    assert resp.json()["id"] == 1
"""


def controller_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate controller <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    plural = _plural(snake)
    v = {"snake": snake, "pascal": pascal, "plural": plural, "package_name": package_name}

    if flat:
        base = f"{source_root}/{package_name}"
        files: dict[str, str] = {f"{base}/{snake}_controller.py": Template(_CONTROLLER_TPL).safe_substitute(**v)}
        import_path = package_name
    else:
        base = f"{source_root}/{package_name}/{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_controller.py": Template(_CONTROLLER_TPL).safe_substitute(**v),
        }
        import_path = f"{package_name}.{snake}"

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_controller.py"] = Template(_CONTROLLER_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

_SERVICE_TPL = """\
from __future__ import annotations

from lauren import Scope, injectable


@injectable(scope=Scope.SINGLETON)
class ${pascal}Service:
    def find_all(self) -> list:
        return []

    def find_one(self, id: int) -> dict | None:
        return None

    def create(self, data: dict) -> dict:
        return {}

    def update(self, id: int, data: dict) -> dict | None:
        return None

    def remove(self, id: int) -> None:
        return None
"""

_SERVICE_TEST_TPL = """\
from __future__ import annotations

import pytest

from ${import_path}.${snake}_service import ${pascal}Service


@pytest.fixture
def service():
    return ${pascal}Service()


def test_find_all_returns_list(service: ${pascal}Service) -> None:
    assert isinstance(service.find_all(), list)


def test_find_one_returns_none_for_missing(service: ${pascal}Service) -> None:
    assert service.find_one(9999) is None
"""


def service_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate service <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal, "package_name": package_name}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
        files: dict[str, str] = {f"{base}/{snake}_service.py": Template(_SERVICE_TPL).safe_substitute(**v)}
    else:
        base = f"{source_root}/{package_name}/{snake}"
        import_path = f"{package_name}.{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_service.py": Template(_SERVICE_TPL).safe_substitute(**v),
        }

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_service.py"] = Template(_SERVICE_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Guard
# ---------------------------------------------------------------------------

_GUARD_TPL = """\
from __future__ import annotations

from lauren import Scope, injectable
from lauren.exceptions import UnauthorizedError
from lauren.types import ExecutionContext


# Attach to a controller or route with:
#   from lauren import use_guards
#   @use_guards(${pascal}Guard)
@injectable(scope=Scope.SINGLETON)
class ${pascal}Guard:
    \"\"\"Authorization guard — implement can_activate to enforce access rules.\"\"\"

    def can_activate(self, ctx: ExecutionContext) -> bool:
        # TODO: implement authorization logic
        raise UnauthorizedError("not implemented")
"""

_GUARD_TEST_TPL = """\
from __future__ import annotations

import pytest
from lauren.exceptions import UnauthorizedError

from ${import_path}.${snake}_guard import ${pascal}Guard


@pytest.fixture
def guard():
    return ${pascal}Guard()


def test_can_activate_raises_when_not_implemented(guard: ${pascal}Guard) -> None:
    with pytest.raises(UnauthorizedError):
        guard.can_activate(None)  # type: ignore[arg-type]
"""


def guard_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate guard <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
        files: dict[str, str] = {f"{base}/{snake}_guard.py": Template(_GUARD_TPL).safe_substitute(**v)}
    else:
        base = f"{source_root}/{package_name}/{snake}"
        import_path = f"{package_name}.{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_guard.py": Template(_GUARD_TPL).safe_substitute(**v),
        }

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_guard.py"] = Template(_GUARD_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Interceptor
# ---------------------------------------------------------------------------

_INTERCEPTOR_TPL = """\
from __future__ import annotations

from lauren import interceptor
from lauren.types import CallHandler, ExecutionContext, Response


@interceptor()
class ${pascal}Interceptor:
    \"\"\"Pass-through interceptor stub.  Wrap the result below to add behaviour.\"\"\"

    async def intercept(self, ctx: ExecutionContext, call_handler: CallHandler) -> Response:
        # Before the handler, the request is available as ctx.request.
        response = await call_handler.handle()

        # Responses are immutable; return a changed copy:
        #   return response.with_header("X-Custom", "value")
        return response
"""

_INTERCEPTOR_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_interceptor import ${pascal}Interceptor


def test_interceptor_importable() -> None:
    assert ${pascal}Interceptor is not None
"""


def interceptor_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate interceptor <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
        files: dict[str, str] = {f"{base}/{snake}_interceptor.py": Template(_INTERCEPTOR_TPL).safe_substitute(**v)}
    else:
        base = f"{source_root}/{package_name}/{snake}"
        import_path = f"{package_name}.{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_interceptor.py": Template(_INTERCEPTOR_TPL).safe_substitute(**v),
        }

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_interceptor.py"] = Template(_INTERCEPTOR_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

_MIDDLEWARE_TPL = """\
from __future__ import annotations

from collections.abc import Awaitable, Callable

from lauren import middleware
from lauren.types import Request, Response

CallNext = Callable[[Request], Awaitable[Response]]


# Attach as a global middleware:
#   LaurenFactory.create(AppModule, global_middlewares=[${pascal}Middleware])
@middleware()
class ${pascal}Middleware:
    \"\"\"Middleware stub — inspect/mutate request before and after the handler.\"\"\"

    async def dispatch(self, request: Request, call_next: CallNext) -> Response:
        # Inspect or modify the request here:
        #   auth = request.headers.get("Authorization")

        response = await call_next(request)

        # Responses are immutable; return a changed copy:
        #   return response.with_header("X-Processed-By", "${pascal}Middleware")
        return response
"""

_MIDDLEWARE_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_middleware import ${pascal}Middleware


def test_middleware_importable() -> None:
    assert ${pascal}Middleware is not None
"""


def middleware_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate middleware <name>``.

    Middleware files are placed in ``<package>/middlewares/`` by convention.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: If True, write to source root instead of ``middlewares/``.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
    else:
        base = f"{source_root}/{package_name}/middlewares"
        import_path = f"{package_name}.middlewares"

    files: dict[str, str] = {f"{base}/{snake}_middleware.py": Template(_MIDDLEWARE_TPL).safe_substitute(**v)}
    if not flat:
        # Ensure __init__.py exists
        files[f"{base}/__init__.py"] = ""

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_middleware.py"] = Template(_MIDDLEWARE_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Extractor
# ---------------------------------------------------------------------------

_EXTRACTOR_TPL = """\
\"\"\"Custom extractor for ${pascal}.

Usage::

    from ${package_name}.extractors.${snake}_extractor import ${pascal}Extractor

    @get("/")
    async def my_route(self, value: Annotated[str, ${pascal}Extractor()]) -> dict:
        ...
\"\"\"

from __future__ import annotations

from typing import Any

from lauren.extractors import Extraction, ExtractionMarker
from lauren.types import ExecutionContext


class ${pascal}Extractor(ExtractionMarker):
    \"\"\"Extract a value from the request context.

    Implement :meth:`extract` to return the desired value.
    \"\"\"

    source = "${package_name}.${snake}"

    async def extract(self, execution_context: ExecutionContext, extraction: Extraction) -> Any:
        # TODO: implement extraction logic
        raise NotImplementedError(
            "${pascal}Extractor.extract() is not implemented. "
            "Override this method to return the desired value from the request."
        )
"""

_EXTRACTOR_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_extractor import ${pascal}Extractor


def test_extractor_importable() -> None:
    assert ${pascal}Extractor is not None
"""


def extractor_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate extractor <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal, "package_name": package_name}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
    else:
        base = f"{source_root}/{package_name}/extractors"
        import_path = f"{package_name}.extractors"

    files: dict[str, str] = {f"{base}/{snake}_extractor.py": Template(_EXTRACTOR_TPL).safe_substitute(**v)}
    if not flat:
        files[f"{base}/__init__.py"] = ""

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_extractor.py"] = Template(_EXTRACTOR_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# DTO
# ---------------------------------------------------------------------------

_DTO_TPL = """\
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Create${pascal}Dto(BaseModel):
    name: str = Field(..., description="The name of the ${snake}.")


class ${pascal}ResponseDto(Create${pascal}Dto):
    id: int
    created_at: datetime
"""


def dto_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate dto <name>``.

    No test file is generated for DTOs by default (data-only classes).

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Use ``<name>_dto.py`` filename instead of ``schemas.py``.
    :type flat: bool
    :param no_spec: Unused (no test file for DTOs).
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    content = Template(_DTO_TPL).safe_substitute(**v)
    if flat:
        return {f"{source_root}/{package_name}/{snake}_dto.py": content}
    base = f"{source_root}/{package_name}/{snake}"
    return {f"{base}/__init__.py": "", f"{base}/schemas.py": content}


# ---------------------------------------------------------------------------
# Exception filter
# ---------------------------------------------------------------------------

_FILTER_TPL = """\
from __future__ import annotations

# Replace SomeException below with the exception type this filter handles.
from lauren import exception_handler
from lauren.types import Request, Response


class SomeException(Exception):
    \"\"\"Replace this with the real exception type.\"\"\"


# Attach at global scope:
#   LaurenFactory.create(AppModule, global_exception_handlers=[${pascal}Filter])
# Or at controller / route scope with @use_exception_handlers.
@exception_handler(SomeException)
class ${pascal}Filter:
    \"\"\"Map SomeException to a structured JSON error response.\"\"\"

    async def catch(self, exc: SomeException, request: Request) -> Response:
        return Response.json({"error": str(exc)}, status=400)
"""

_FILTER_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_filter import ${pascal}Filter


def test_filter_importable() -> None:
    assert ${pascal}Filter is not None
"""


def filter_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate exception-filter <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
    else:
        base = f"{source_root}/{package_name}/filters"
        import_path = f"{package_name}.filters"

    files: dict[str, str] = {f"{base}/{snake}_filter.py": Template(_FILTER_TPL).safe_substitute(**v)}
    if not flat:
        files[f"{base}/__init__.py"] = ""

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_filter.py"] = Template(_FILTER_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Resource (module + controller + service + DTOs wired together)
# ---------------------------------------------------------------------------

_RESOURCE_MODULE_TPL = """\
from __future__ import annotations

from lauren import module

from ${import_prefix}.${snake}_controller import ${pascal}Controller
from ${import_prefix}.${snake}_service import ${pascal}Service


@module(controllers=[${pascal}Controller], providers=[${pascal}Service])
class ${pascal}Module:
    pass
"""

_RESOURCE_CONTROLLER_TPL = """\
from __future__ import annotations

from lauren import controller, delete, get, post, put

${controller_imports}


@controller("/${plural}")
class ${pascal}Controller:
    def __init__(self, service: ${pascal}Service) -> None:
        self._service = service

    @get("/")
    async def find_all(self) -> list:
        return self._service.find_all()

    @get("/{id}")
    async def find_one(self, id: int) -> dict | None:
        return self._service.find_one(id)

    @post("/")
    async def create(self, body: Create${pascal}Dto) -> dict:
        return self._service.create(body.model_dump())

    @put("/{id}")
    async def update(self, id: int, body: Create${pascal}Dto) -> dict | None:
        return self._service.update(id, body.model_dump())

    @delete("/{id}")
    async def remove(self, id: int) -> None:
        self._service.remove(id)
"""

_RESOURCE_SERVICE_TPL = """\
from __future__ import annotations

from lauren import Scope, injectable


@injectable(scope=Scope.SINGLETON)
class ${pascal}Service:
    def find_all(self) -> list:
        return []

    def find_one(self, id: int) -> dict | None:
        return None

    def create(self, data: dict) -> dict:
        return {**data, "id": 1}

    def update(self, id: int, data: dict) -> dict | None:
        return {**data, "id": id}

    def remove(self, id: int) -> None:
        return None
"""

_RESOURCE_SCHEMAS_TPL = """\
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Create${pascal}Dto(BaseModel):
    name: str = Field(..., description="The name of the ${snake}.")


class ${pascal}ResponseDto(Create${pascal}Dto):
    id: int
    created_at: datetime
"""

_RESOURCE_CONTROLLER_TEST_TPL = """\
from __future__ import annotations

import pytest
from lauren import LaurenFactory
from lauren.testing import TestClient

from ${import_prefix}.${snake}_module import ${pascal}Module


@pytest.fixture(scope="module")
def client():
    return TestClient(LaurenFactory.create(${pascal}Module))


def test_find_all_returns_list(client: TestClient) -> None:
    resp = client.get("/${plural}/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
"""

_RESOURCE_SERVICE_TEST_TPL = """\
from __future__ import annotations

import pytest

from ${import_prefix}.${snake}_service import ${pascal}Service


@pytest.fixture
def service():
    return ${pascal}Service()


def test_find_all_returns_list(service: ${pascal}Service) -> None:
    assert isinstance(service.find_all(), list)


def test_create_returns_dict(service: ${pascal}Service) -> None:
    result = service.create({"name": "test"})
    assert isinstance(result, dict)
"""


def resource_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate resource <name>``.

    Produces module, controller, service, and schemas, wired together with
    cross-references already filled in.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    plural = _plural(snake)
    base = f"{source_root}/{package_name}/{snake}"
    import_prefix = f"{package_name}.{snake}"
    v = {
        "snake": snake,
        "pascal": pascal,
        "plural": plural,
        "import_prefix": import_prefix,
        "package_name": package_name,
        # Which of the two comes first depends on the name.
        "controller_imports": "\n".join(
            sorted(
                [
                    f"from {import_prefix}.schemas import Create{pascal}Dto",
                    f"from {import_prefix}.{snake}_service import {pascal}Service",
                ]
            )
        ),
    }

    files: dict[str, str] = {
        f"{base}/__init__.py": "",
        f"{base}/{snake}_module.py": Template(_RESOURCE_MODULE_TPL).safe_substitute(**v),
        f"{base}/{snake}_controller.py": Template(_RESOURCE_CONTROLLER_TPL).safe_substitute(**v),
        f"{base}/{snake}_service.py": Template(_RESOURCE_SERVICE_TPL).safe_substitute(**v),
        f"{base}/schemas.py": Template(_RESOURCE_SCHEMAS_TPL).safe_substitute(**v),
    }

    if not no_spec:
        files[f"tests/unit/test_{snake}_controller.py"] = Template(_RESOURCE_CONTROLLER_TEST_TPL).safe_substitute(**v)
        files[f"tests/unit/test_{snake}_service.py"] = Template(_RESOURCE_SERVICE_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# WebSocket gateway
# ---------------------------------------------------------------------------

_WS_GATEWAY_TPL = """\
from __future__ import annotations

from lauren import on_connect, on_disconnect, on_message, ws_controller
from lauren.websockets import WebSocket


# Add to a @module(controllers=[${pascal}Gateway]) to activate.
# Use BroadcastGroup for room-based broadcasts:
#   from lauren import Scope, injectable
#   from lauren.websockets import BroadcastGroup
@ws_controller("/${snake}")
class ${pascal}Gateway:
    @on_connect
    async def handle_connect(self, ws: WebSocket) -> None:
        pass  # Client connected

    @on_message("message")
    async def handle_message(self, ws: WebSocket, data: dict) -> None:
        # Echo the payload back to the sender
        await ws.send_json({"echo": data})

    @on_disconnect
    async def handle_disconnect(self, ws: WebSocket) -> None:
        pass  # Client disconnected
"""

_WS_GATEWAY_TEST_TPL = """\
from __future__ import annotations

from ${import_path}.${snake}_gateway import ${pascal}Gateway


def test_gateway_importable() -> None:
    assert ${pascal}Gateway is not None
"""


def websocket_files(
    name: str,
    package_name: str,
    source_root: str = "src",
    flat: bool = False,
    no_spec: bool = False,
) -> dict[str, str]:
    """Generate files for ``lauren generate websocket <name>``.

    :param name: Raw user-provided name.
    :type name: str
    :param package_name: Python package name.
    :type package_name: str
    :param source_root: Project source root.
    :type source_root: str
    :param flat: Skip subdirectory creation.
    :type flat: bool
    :param no_spec: Skip test file generation.
    :type no_spec: bool
    :return: Mapping of relative file paths to contents.
    :rtype: dict[str, str]
    """
    snake, pascal = normalise_name(name)
    v = {"snake": snake, "pascal": pascal}

    if flat:
        base = f"{source_root}/{package_name}"
        import_path = package_name
        files: dict[str, str] = {f"{base}/{snake}_gateway.py": Template(_WS_GATEWAY_TPL).safe_substitute(**v)}
    else:
        base = f"{source_root}/{package_name}/{snake}"
        import_path = f"{package_name}.{snake}"
        files = {
            f"{base}/__init__.py": "",
            f"{base}/{snake}_gateway.py": Template(_WS_GATEWAY_TPL).safe_substitute(**v),
        }

    if not no_spec:
        v["import_path"] = import_path
        files[f"tests/unit/test_{snake}_gateway.py"] = Template(_WS_GATEWAY_TEST_TPL).safe_substitute(**v)

    return files


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

#: Maps ``lauren generate <type>`` subcommand names to their generator functions.
generator_files: dict[
    str,
    Callable[..., dict[str, str]],
] = {
    "module": module_files,
    "controller": controller_files,
    "service": service_files,
    "guard": guard_files,
    "interceptor": interceptor_files,
    "middleware": middleware_files,
    "extractor": extractor_files,
    "dto": dto_files,
    "exception-filter": filter_files,
    "resource": resource_files,
    "websocket": websocket_files,
}
