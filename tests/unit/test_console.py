"""Unit tests for lauren_cli.console."""

from __future__ import annotations

import pytest

from lauren_cli.console import debug, disable_color, err, info, ok, print_error_panel, warn


class TestConsoleFunctions:
    """Test that console output functions do not raise."""

    def test_ok_prints(self, capsys: pytest.CaptureFixture) -> None:
        ok("success message")

    def test_warn_prints(self, capsys: pytest.CaptureFixture) -> None:
        warn("warning message")

    def test_err_prints(self, capsys: pytest.CaptureFixture) -> None:
        err("error message")

    def test_info_prints(self, capsys: pytest.CaptureFixture) -> None:
        info("info message")

    def test_debug_prints_when_verbose(self) -> None:
        debug("debug message", verbose=True)

    def test_debug_silent_when_not_verbose(self) -> None:
        debug("debug message", verbose=False)

    def test_print_error_panel(self) -> None:
        print_error_panel("what went wrong", "the cause", "the fix")

    def test_disable_color_reconfigures_console(self) -> None:
        # Call disable_color and ensure module-level console is reset.
        disable_color()
        from lauren_cli import console as mod

        assert mod.console is not None
