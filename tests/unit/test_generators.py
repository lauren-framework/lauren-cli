"""Unit tests for lauren_cli.templates.generators."""

from __future__ import annotations

import pytest

from lauren_cli.templates.generators import (
    controller_files,
    dto_files,
    extractor_files,
    filter_files,
    generator_files,
    guard_files,
    interceptor_files,
    middleware_files,
    module_files,
    normalise_name,
    resource_files,
    service_files,
    websocket_files,
)


class TestNormaliseName:
    @pytest.mark.parametrize(
        "raw, expected_snake, expected_pascal",
        [
            ("user", "user", "User"),
            ("User", "user", "User"),
            ("user-service", "user", "User"),
            ("UserService", "user", "User"),
            ("my-great-module", "my_great", "MyGreat"),
            ("MyGreatModule", "my_great", "MyGreat"),
            ("auth", "auth", "Auth"),
            ("auth_guard", "auth", "Auth"),
        ],
    )
    def test_normalise(self, raw: str, expected_snake: str, expected_pascal: str) -> None:
        snake, pascal = normalise_name(raw)
        assert snake == expected_snake
        assert pascal == expected_pascal


class TestModuleGenerator:
    def test_creates_module_and_init(self) -> None:
        files = module_files("auth", "myapp")
        assert "src/myapp/auth/__init__.py" in files
        assert "src/myapp/auth/auth_module.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = module_files("auth", "myapp", flat=True)
        assert "src/myapp/auth_module.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_generates_spec_by_default(self) -> None:
        files = module_files("auth", "myapp")
        assert any("test_auth_module.py" in k for k in files)

    def test_no_spec_skips_test_file(self) -> None:
        files = module_files("auth", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_module_file_content(self) -> None:
        files = module_files("auth", "myapp")
        content = files["src/myapp/auth/auth_module.py"]
        assert "@module" in content
        assert "AuthModule" in content
        assert "from lauren import module" in content


class TestControllerGenerator:
    def test_creates_controller_file(self) -> None:
        files = controller_files("user", "myapp")
        assert "src/myapp/user/user_controller.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = controller_files("user", "myapp", flat=True)
        assert "src/myapp/user_controller.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_no_spec_skips_test(self) -> None:
        files = controller_files("user", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_controller_has_crud_routes(self) -> None:
        files = controller_files("user", "myapp")
        content = files["src/myapp/user/user_controller.py"]
        assert "find_all" in content
        assert "find_one" in content
        assert "create" in content
        assert "update" in content
        assert "remove" in content

    def test_controller_uses_plural_prefix(self) -> None:
        files = controller_files("user", "myapp")
        content = files["src/myapp/user/user_controller.py"]
        assert "/users" in content

    def test_generates_test_file(self) -> None:
        files = controller_files("user", "myapp")
        assert "tests/unit/test_user_controller.py" in files

    def test_test_file_has_test_fixture(self) -> None:
        files = controller_files("user", "myapp")
        content = files["tests/unit/test_user_controller.py"]
        assert "TestClient" in content
        assert "LaurenFactory" in content


class TestServiceGenerator:
    def test_creates_service_file(self) -> None:
        files = service_files("user", "myapp")
        assert "src/myapp/user/user_service.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = service_files("user", "myapp", flat=True)
        assert "src/myapp/user_service.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_no_spec_skips_test(self) -> None:
        files = service_files("user", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_service_is_injectable_singleton(self) -> None:
        files = service_files("user", "myapp")
        content = files["src/myapp/user/user_service.py"]
        assert "@injectable" in content
        assert "SINGLETON" in content

    def test_service_has_crud_methods(self) -> None:
        files = service_files("user", "myapp")
        content = files["src/myapp/user/user_service.py"]
        assert "find_all" in content
        assert "find_one" in content
        assert "create" in content

    def test_nullable_return_type(self) -> None:
        files = service_files("user", "myapp")
        content = files["src/myapp/user/user_service.py"]
        assert "dict | None" in content


class TestGuardGenerator:
    def test_creates_guard_file(self) -> None:
        files = guard_files("auth", "myapp")
        assert "src/myapp/auth/auth_guard.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = guard_files("auth", "myapp", flat=True)
        assert "src/myapp/auth_guard.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_no_spec_skips_test(self) -> None:
        files = guard_files("auth", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_guard_raises_unauthorized(self) -> None:
        files = guard_files("auth", "myapp")
        content = files["src/myapp/auth/auth_guard.py"]
        assert "UnauthorizedError" in content
        assert "can_activate" in content

    def test_guard_is_injectable(self) -> None:
        files = guard_files("auth", "myapp")
        content = files["src/myapp/auth/auth_guard.py"]
        assert "@injectable" in content

    def test_guard_test_checks_unauthorized(self) -> None:
        files = guard_files("auth", "myapp")
        content = files["tests/unit/test_auth_guard.py"]
        assert "UnauthorizedError" in content


class TestInterceptorGenerator:
    def test_creates_interceptor_file(self) -> None:
        files = interceptor_files("timing", "myapp")
        assert "src/myapp/timing/timing_interceptor.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = interceptor_files("timing", "myapp", flat=True)
        assert "src/myapp/timing_interceptor.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_no_spec_skips_test(self) -> None:
        files = interceptor_files("timing", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_interceptor_uses_decorator(self) -> None:
        files = interceptor_files("timing", "myapp")
        content = files["src/myapp/timing/timing_interceptor.py"]
        assert "@interceptor()" in content

    def test_intercept_method_signature(self) -> None:
        files = interceptor_files("timing", "myapp")
        content = files["src/myapp/timing/timing_interceptor.py"]
        assert "call_handler" in content
        assert "await call_handler.handle()" in content


class TestMiddlewareGenerator:
    def test_creates_in_middlewares_dir(self) -> None:
        files = middleware_files("cors", "myapp")
        assert "src/myapp/middlewares/cors_middleware.py" in files
        assert "src/myapp/middlewares/__init__.py" in files

    def test_flat_writes_to_package_root(self) -> None:
        files = middleware_files("cors", "myapp", flat=True)
        assert "src/myapp/cors_middleware.py" in files

    def test_no_spec_skips_test(self) -> None:
        files = middleware_files("cors", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_middleware_uses_decorator(self) -> None:
        files = middleware_files("cors", "myapp")
        content = files["src/myapp/middlewares/cors_middleware.py"]
        assert "@middleware()" in content

    def test_dispatch_calls_call_next(self) -> None:
        files = middleware_files("cors", "myapp")
        content = files["src/myapp/middlewares/cors_middleware.py"]
        assert "call_next" in content
        assert "await call_next" in content


class TestExtractorGenerator:
    def test_creates_in_extractors_dir(self) -> None:
        files = extractor_files("bearer", "myapp")
        assert "src/myapp/extractors/bearer_extractor.py" in files

    def test_flat_skips_extractors_subdir(self) -> None:
        files = extractor_files("bearer", "myapp", flat=True)
        assert "src/myapp/bearer_extractor.py" in files
        assert not any("extractors" in k for k in files if "__init__" in k)

    def test_no_spec_skips_test(self) -> None:
        files = extractor_files("bearer", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_inherits_extraction_marker(self) -> None:
        files = extractor_files("bearer", "myapp")
        content = files["src/myapp/extractors/bearer_extractor.py"]
        assert "ExtractionMarker" in content

    def test_raises_not_implemented(self) -> None:
        files = extractor_files("bearer", "myapp")
        content = files["src/myapp/extractors/bearer_extractor.py"]
        assert "NotImplementedError" in content


class TestDtoGenerator:
    def test_creates_schemas_file(self) -> None:
        files = dto_files("product", "myapp")
        assert "src/myapp/product/schemas.py" in files

    def test_flat_uses_dto_filename(self) -> None:
        files = dto_files("product", "myapp", flat=True)
        assert "src/myapp/product_dto.py" in files

    def test_create_and_response_dtos(self) -> None:
        files = dto_files("product", "myapp")
        content = files["src/myapp/product/schemas.py"]
        assert "CreateProductDto" in content
        assert "ProductResponseDto" in content
        assert "BaseModel" in content

    def test_no_test_file_generated(self) -> None:
        files = dto_files("product", "myapp")
        assert not any("test_" in k for k in files)


class TestFilterGenerator:
    def test_creates_in_filters_dir(self) -> None:
        files = filter_files("not_found", "myapp")
        assert "src/myapp/filters/not_found_filter.py" in files

    def test_flat_skips_filters_subdir(self) -> None:
        files = filter_files("not_found", "myapp", flat=True)
        assert "src/myapp/not_found_filter.py" in files
        assert not any("filters" in k for k in files if "__init__" in k)

    def test_no_spec_skips_test(self) -> None:
        files = filter_files("not_found", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_uses_exception_handler_decorator(self) -> None:
        files = filter_files("not_found", "myapp")
        content = files["src/myapp/filters/not_found_filter.py"]
        assert "@exception_handler" in content

    def test_handle_method_present(self) -> None:
        files = filter_files("not_found", "myapp")
        content = files["src/myapp/filters/not_found_filter.py"]
        assert "async def catch" in content


class TestResourceGenerator:
    def test_creates_all_files(self) -> None:
        files = resource_files("order", "myapp")
        paths = list(files.keys())
        assert any("order_module.py" in p for p in paths)
        assert any("order_controller.py" in p for p in paths)
        assert any("order_service.py" in p for p in paths)
        assert any("schemas.py" in p for p in paths)

    def test_module_imports_controller_and_service(self) -> None:
        files = resource_files("order", "myapp")
        module_content = files["src/myapp/order/order_module.py"]
        assert "OrderController" in module_content
        assert "OrderService" in module_content

    def test_controller_injects_service(self) -> None:
        files = resource_files("order", "myapp")
        ctrl_content = files["src/myapp/order/order_controller.py"]
        assert "OrderService" in ctrl_content
        assert "__init__" in ctrl_content

    def test_controller_calls_service_methods(self) -> None:
        files = resource_files("order", "myapp")
        ctrl_content = files["src/myapp/order/order_controller.py"]
        assert "self._service.find_all" in ctrl_content
        assert "self._service.find_one" in ctrl_content
        assert "self._service.create" in ctrl_content

    def test_creates_test_files(self) -> None:
        files = resource_files("order", "myapp")
        assert any("test_order_controller" in k for k in files)
        assert any("test_order_service" in k for k in files)


class TestWebSocketGenerator:
    def test_creates_gateway_file(self) -> None:
        files = websocket_files("chat", "myapp")
        assert "src/myapp/chat/chat_gateway.py" in files

    def test_flat_skips_subdirectory(self) -> None:
        files = websocket_files("chat", "myapp", flat=True)
        assert "src/myapp/chat_gateway.py" in files
        assert not any("__init__.py" in k for k in files)

    def test_no_spec_skips_test(self) -> None:
        files = websocket_files("chat", "myapp", no_spec=True)
        assert not any("test_" in k for k in files)

    def test_gateway_uses_ws_controller(self) -> None:
        files = websocket_files("chat", "myapp")
        content = files["src/myapp/chat/chat_gateway.py"]
        assert "@ws_controller" in content

    def test_has_connect_message_disconnect(self) -> None:
        files = websocket_files("chat", "myapp")
        content = files["src/myapp/chat/chat_gateway.py"]
        assert "@on_connect" in content
        assert "@on_message" in content
        assert "@on_disconnect" in content


class TestGeneratorRegistry:
    def test_all_generator_types_registered(self) -> None:
        expected = {
            "module",
            "controller",
            "service",
            "guard",
            "interceptor",
            "middleware",
            "extractor",
            "dto",
            "exception-filter",
            "resource",
            "websocket",
        }
        assert set(generator_files.keys()) == expected

    def test_all_generators_callable(self) -> None:
        for name, fn in generator_files.items():
            assert callable(fn), f"Generator '{name}' is not callable"
