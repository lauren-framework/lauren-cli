"""Unit tests for lauren_cli.errors."""

from __future__ import annotations

import pytest
import typer

from lauren_cli.errors import LaurenCLIError, handle_error


class TestLaurenCLIError:
    def test_attributes(self) -> None:
        exc = LaurenCLIError("what", "cause", "fix", exit_code=2)
        assert exc.what == "what"
        assert exc.cause == "cause"
        assert exc.fix == "fix"
        assert exc.exit_code == 2

    def test_default_exit_code(self) -> None:
        exc = LaurenCLIError("what")
        assert exc.exit_code == 1

    def test_str_representation(self) -> None:
        exc = LaurenCLIError("something broke")
        assert "something broke" in str(exc)


class TestHandleError:
    def test_lauren_cli_error_raises_exit(self) -> None:
        exc = LaurenCLIError("oops", "cause", "fix", exit_code=3)
        with pytest.raises(typer.Exit) as exc_info:
            handle_error(exc)
        assert exc_info.value.exit_code == 3

    def test_generic_exception_raises_exit_1(self) -> None:
        with pytest.raises(typer.Exit) as exc_info:
            handle_error(RuntimeError("boom"))
        assert exc_info.value.exit_code == 1

    def test_debug_mode_does_not_swallow(self, capsys: pytest.CaptureFixture) -> None:
        with pytest.raises(typer.Exit):
            handle_error(LaurenCLIError("err"), debug=False)

    def test_typer_exit_reraises(self) -> None:
        with pytest.raises(typer.Exit):
            handle_error(typer.Exit(42))
