"""Unit tests for lauren_cli.commands.info."""

from __future__ import annotations

from typer.testing import CliRunner

from lauren_cli.main import app

runner = CliRunner()


class TestInfoCommand:
    def test_info_exits_zero(self) -> None:
        result = runner.invoke(app, ["info"])
        assert result.exit_code == 0

    def test_info_shows_python_version(self) -> None:
        result = runner.invoke(app, ["info"])
        assert "Python" in result.output

    def test_info_shows_lauren_cli(self) -> None:
        result = runner.invoke(app, ["info"])
        assert "lauren-cli" in result.output

    def test_info_json_flag(self) -> None:
        import json

        result = runner.invoke(app, ["info", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "Python" in data
        assert "lauren-cli" in data

    def test_info_shows_platform(self) -> None:
        result = runner.invoke(app, ["info", "--json"])
        import json

        data = json.loads(result.output)
        assert "Platform" in data


class TestVersionFlag:
    def test_version_flag(self) -> None:
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "lauren-cli" in result.output

    def test_version_flag_short(self) -> None:
        result = runner.invoke(app, ["-V"])
        assert result.exit_code == 0
        assert "lauren-cli" in result.output
