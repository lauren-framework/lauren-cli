"""Unit tests for finding and entering the project's environment."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from lauren_cli.commands.dev import _env_port
from lauren_cli.commands.new import _check_project_name
from lauren_cli.errors import LaurenCLIError
from lauren_cli.main import main
from lauren_cli.project_env import module_available, project_python, restart_in_project
from lauren_cli.templates.generators import normalise_name, resource_files


def _env(root: Path, relative: str = "bin/python") -> Path:
    python = root / relative
    python.parent.mkdir(parents=True)
    python.touch()
    return python


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "_LAUREN_CLI_PATHS", "PORT", "LAUREN_DEBUG"):
        # setenv first: monkeypatch then also undoes what the code under test sets.
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)


class TestProjectPython:
    def test_none_without_environment(self, tmp_path: Path) -> None:
        assert project_python(tmp_path) is None

    @pytest.mark.parametrize("relative", ["bin/python", "Scripts/python.exe"])
    def test_finds_dot_venv(self, tmp_path: Path, relative: str) -> None:
        python = _env(tmp_path / ".venv", relative)
        assert project_python(tmp_path) == python

    def test_dot_venv_wins_over_active_environment(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        active = _env(tmp_path / "active")
        monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "active"))
        assert project_python(tmp_path) == active
        own = _env(tmp_path / ".venv")
        assert project_python(tmp_path) == own

    def test_honours_uv_project_environment(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", "elsewhere")
        python = _env(tmp_path / "elsewhere")
        assert project_python(tmp_path) == python


class TestRestart:
    @pytest.mark.parametrize("argv", [["dev"], ["--debug", "check", "--strict"], ["info", "--json"]])
    def test_project_commands_restart(self, tmp_path: Path, argv: list[str]) -> None:
        python = _env(tmp_path / ".venv")
        with patch("lauren_cli.project_env._replace_process") as replace:
            restart_in_project(argv)
        cmd = replace.call_args[0][0]
        assert cmd[0] == str(python)
        assert cmd[3:] == argv
        assert os.environ["_LAUREN_CLI_PATHS"]

    @pytest.mark.parametrize("argv", [[], ["new", "x"], ["update"], ["dev", "--help"], ["--version"]])
    def test_other_commands_do_not(self, tmp_path: Path, argv: list[str]) -> None:
        _env(tmp_path / ".venv")
        with patch("lauren_cli.project_env._replace_process") as replace:
            restart_in_project(argv)
        assert not replace.called

    def test_not_when_already_inside(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        _env(tmp_path / ".venv")
        monkeypatch.setattr(sys, "prefix", str(tmp_path / ".venv"))
        with patch("lauren_cli.project_env._replace_process") as replace:
            restart_in_project(["dev"])
        assert not replace.called

    def test_cli_packages_do_not_count_as_the_projects(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import typer

        assert module_available("typer")
        monkeypatch.setenv("_LAUREN_CLI_PATHS", str(Path(typer.__file__).parents[1]))
        assert not module_available("typer")


class TestMain:
    def _run(self, monkeypatch: pytest.MonkeyPatch, *argv: str) -> int | str | None:
        monkeypatch.setattr(sys, "argv", ["lauren", *argv])
        with pytest.raises(SystemExit) as stopped:
            main()
        return stopped.value.code

    def test_errors_are_readable(self, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]) -> None:
        assert self._run(monkeypatch, "dev") == 1
        err = capfd.readouterr().err
        assert "Could not auto-detect" in err
        assert "Traceback" not in err

    def test_debug_shows_the_traceback(
        self, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
    ) -> None:
        assert self._run(monkeypatch, "--debug", "dev") == 1
        assert "Traceback" in capfd.readouterr().err

    def test_success(self, monkeypatch: pytest.MonkeyPatch) -> None:
        assert self._run(monkeypatch, "--version") == 0


@pytest.mark.parametrize("raw", ["abc", "-1", "65536", "8000.5"])
def test_invalid_port_is_refused(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("PORT", raw)
    with pytest.raises(LaurenCLIError, match="PORT"):
        _env_port()


@pytest.mark.parametrize(
    "name", ["../evil", "a/b", "/abs", ".", "123", "class", "my app", 'x"y', "json", "lauren", "a-"]
)
def test_unusable_project_names_are_refused(name: str) -> None:
    with pytest.raises(LaurenCLIError):
        _check_project_name(name)


@pytest.mark.parametrize("name", ["../evil", "a/b", "123", "class", "", "caf\u00e9"])
def test_unusable_generator_names_are_refused(name: str) -> None:
    with pytest.raises(LaurenCLIError):
        normalise_name(name)


@pytest.mark.parametrize(("name", "path"), [("user", "/users"), ("users", "/users"), ("OrderItem", "/order_items")])
def test_resource_url(name: str, path: str) -> None:
    files = resource_files(name, "app")
    assert any(f'@controller("{path}")' in text for text in files.values())
