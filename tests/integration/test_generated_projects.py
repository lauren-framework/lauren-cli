"""Run what the CLI generates. Checking only that files exist hid broken templates."""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import venv
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lauren_cli.commands.generate import _COMMANDS
from lauren_cli.main import app

pytestmark = pytest.mark.integration


def _lauren(cwd: Path, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
    clean = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PORT", "UV_PROJECT_ENVIRONMENT")}
    return subprocess.run(
        [sys.executable, "-m", "lauren_cli", *args],
        cwd=cwd,
        env={**clean, "PYTHONIOENCODING": "utf-8", **env},
        capture_output=True,
        encoding="utf-8",
        timeout=120,
    )


def _passes(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.fixture(params=["minimal", "full"])
def project(request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["new", "my-api", "-t", request.param, "--skip-install", "--no-git"])
    assert result.exit_code == 0, result.output
    monkeypatch.chdir(tmp_path / "my-api")
    return tmp_path / "my-api"


@pytest.mark.parametrize("generate", [False, True], ids=["fresh", "with-every-generator"])
def test_project_passes_its_own_checks(project: Path, generate: bool) -> None:
    if generate:
        for kind, _ in _COMMANDS:
            for args in ([f"{kind}-thing"], [f"flat-{kind}", "--flat"]):
                result = CliRunner().invoke(app, ["generate", kind, *args])
                assert result.exit_code == 0, result.output
        # A second generator in a package that exists must not trip over __init__.py.
        assert CliRunner().invoke(app, ["generate", "guard", "service-thing"]).exit_code == 0
    _passes(_lauren(project, "check"))
    _passes(_lauren(project, "test"))
    _passes(_lauren(project, "lint"))
    _passes(_lauren(project, "typecheck", "--mypy"))


def test_commands_use_the_projects_environment(tmp_path: Path) -> None:
    """As after ``uv tool install``: only the project's environment has its modules."""
    venv.create(tmp_path / ".venv", with_pip=False)
    [site] = [p for p in (tmp_path / ".venv").rglob("site-packages") if p.is_dir()]
    (site / "only_in_project.py").write_text("")
    (tmp_path / "main.py").write_text(
        "import only_in_project\n"
        "from lauren import LaurenFactory, module\n"
        "@module()\n"
        "class AppModule: ...\n"
        "app = LaurenFactory.create(AppModule)\n"
    )
    _passes(_lauren(tmp_path, "check"))


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX signals")
def test_server_answers_and_stops_cleanly_on_sigterm(project: Path) -> None:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    log = project / "server.log"
    with log.open("w") as out:
        server = subprocess.Popen(
            [sys.executable, "-m", "lauren_cli", "run", "--host", "127.0.0.1", "--port", str(port)],
            cwd=project,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
    try:
        for _ in range(150):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health/", timeout=1) as response:
                    assert response.read() == b'{"status":"ok"}'
                break
            except OSError:
                assert server.poll() is None, log.read_text()
                time.sleep(0.2)
        else:
            pytest.fail(log.read_text())
        server.send_signal(signal.SIGTERM)
        server.wait(timeout=20)
    finally:
        server.kill()
    assert "Application shutdown complete" in log.read_text()
