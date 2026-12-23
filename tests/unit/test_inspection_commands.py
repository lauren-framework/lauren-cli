"""F22 CLI: inspect a compiled app without running lifecycle hooks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lauren_cli.main import app

runner = CliRunner()

_SOURCE = """\
from lauren import LaurenFactory, controller, get, module, post_construct, injectable

@injectable()
class Database:
    @post_construct
    async def connect(self):
        raise RuntimeError("lifecycle hook should not run")

@controller("/items")
class Items:
    @get("/{id}")
    async def show(self, id: int, db: Database) -> dict:
        return {"id": id}

@module(controllers=[Items], providers=[Database], exports=[Database])
class AppModule: ...

app = LaurenFactory.create(AppModule)
"""

_BROKEN = """\
from lauren import LaurenFactory, controller, get, module, injectable

@injectable()
class Repository: ...

@controller("/broken")
class Controller:
    @get("/")
    async def show(self, repo: Repository): ...

@module(providers=[Repository])
class DataModule: ...

@module(imports=[DataModule], controllers=[Controller])
class AppModule: ...

app = LaurenFactory.create(AppModule)
"""


@pytest.fixture
def app_target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    (tmp_path / "sample_app.py").write_text(_SOURCE, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.chdir(tmp_path)
    return "sample_app:app"


def test_routes_json_lists_compiled_path_without_lifecycle(app_target: str) -> None:
    result = runner.invoke(app, ["routes", "--json", app_target])

    assert result.exit_code == 0, result.output
    assert any(r["path"] == "/items/{id}" and r["method"] == "GET" for r in json.loads(result.stdout))


def test_graph_mermaid_lists_module_and_provider_edges(app_target: str) -> None:
    result = runner.invoke(app, ["graph", "--format", "mermaid", app_target])

    assert result.exit_code == 0, result.output
    assert "graph LR" in result.stdout
    assert "Database" in result.stdout


def test_check_reports_actionable_github_annotation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "broken_app.py").write_text(_BROKEN, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.chdir(tmp_path)

    result = runner.invoke(app, ["check", "--format", "github", "broken_app:app"])

    assert result.exit_code == 1
    assert "::error file=" in result.stdout
    assert "exports=[Repository]" in result.stdout


def test_check_returns_zero_for_a_valid_graph(app_target: str) -> None:
    result = runner.invoke(app, ["check", app_target])

    assert result.exit_code == 0, result.output
    assert "passed" in result.stdout.lower()


def test_openapi_export_writes_json_without_starting_lifecycle(app_target: str, tmp_path: Path) -> None:
    output = tmp_path / "openapi.json"

    result = runner.invoke(app, ["openapi", "export", "--out", str(output), app_target])

    assert result.exit_code == 0, result.output
    assert "/items/{id}" in json.loads(output.read_text(encoding="utf-8"))["paths"]


def test_manifest_diff_detects_removed_guard_as_breaking(app_target: str, tmp_path: Path) -> None:
    original = tmp_path / "before.json"
    current = tmp_path / "after.json"
    saved = runner.invoke(app, ["manifest", "--out", str(original), app_target])
    assert saved.exit_code == 0, saved.output
    data = json.loads(original.read_text(encoding="utf-8"))
    route = next(r for r in data["routes"] if r["path"] == "/items/{id}")
    route["guards"] = ["sample_app.Permissions"]
    current.write_text(original.read_text(encoding="utf-8"), encoding="utf-8")
    original.write_text(json.dumps(data), encoding="utf-8")

    result = runner.invoke(app, ["manifest", "diff", str(original), str(current), "--fail-on", "breaking"])

    assert result.exit_code == 1, result.output
    assert "guard" in result.stdout.lower()


def test_doctor_prints_advisories_without_startup(app_target: str) -> None:
    result = runner.invoke(app, ["doctor", app_target])

    assert result.exit_code == 0, result.output
    assert "Lauren" in result.stdout


@pytest.mark.parametrize("format", ["json", "dot", "mermaid"])
def test_graph_formats_are_available(app_target: str, format: str) -> None:
    result = runner.invoke(app, ["graph", "--format", format, app_target])
    assert result.exit_code == 0, result.output
    if format == "json":
        assert json.loads(result.stdout)["modules"]


def test_manifest_explicit_target_and_diff_self(app_target: str, tmp_path: Path) -> None:
    output = tmp_path / "manifest.json"
    saved = runner.invoke(app, ["manifest", "--target", app_target, "--out", str(output)])
    assert saved.exit_code == 0, saved.output
    result = runner.invoke(app, ["manifest", "diff", str(output), str(output), "--fail-on", "breaking"])
    assert result.exit_code == 0, result.output
    assert "no changes" in result.stdout


def test_invalid_target_is_exit_two() -> None:
    result = runner.invoke(app, ["check", "not_a_valid_target"])
    assert result.exit_code == 2


def test_optional_parameter_becoming_required_is_breaking() -> None:
    from lauren_cli.commands.inspection import _diff_manifests

    previous = {"routes": [{"method": "GET", "path": "/", "params": [{"name": "q", "type": "str", "required": False}]}]}
    current = {"routes": [{"method": "GET", "path": "/", "params": [{"name": "q", "type": "str", "required": True}]}]}
    assert _diff_manifests(previous, current)["breaking"] == ["added required parameter q to GET /"]


def test_advisories_respect_profile_and_keep_writes_opt_in() -> None:
    from types import SimpleNamespace

    from lauren_cli.commands.inspection import _advisories

    data = SimpleNamespace(
        app=SimpleNamespace(
            profile="production", debug=True, docs={"docs_url": "/docs"}, sessions={"enabled": True, "secure": False}
        ),
        modules=(),
        providers=(),
        routes=(),
    )
    assert {a["id"] for a in _advisories(data)} == {"W001", "W002", "W004"}
    data.app.profile = "development"
    assert _advisories(data) == []


@pytest.mark.parametrize(
    "flags",
    [
        ["--tree"],
        ["--with-chain"],
        ["--json", "--path", "items"],
        ["--json", "--method", "POST"],
        ["--json", "--module", "absent"],
    ],
)
def test_routes_display_modes_and_filters(app_target: str, flags: list[str]) -> None:
    result = runner.invoke(app, ["routes", *flags, app_target])
    assert result.exit_code == 0, result.output


@pytest.mark.parametrize("flags", [["--modules"], ["--providers"], ["--focus", "Database"], ["--focus", "absent"]])
def test_graph_focus_and_dimensions(app_target: str, flags: list[str]) -> None:
    result = runner.invoke(app, ["graph", *flags, app_target])
    assert result.exit_code == 0, result.output


def test_json_startup_failure_keeps_framework_error(app_target: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from unittest.mock import AsyncMock

    import lauren._commands._runner as core
    from lauren import StartupError

    monkeypatch.setattr(
        core, "load_context", AsyncMock(side_effect=StartupError("bad graph", detail={"hints": ["fix it"]}))
    )
    result = runner.invoke(app, ["check", "--format", "json", app_target])
    assert result.exit_code == 1
    assert json.loads(result.stdout)["error"]["detail"]["hints"] == ["fix it"]


@pytest.mark.parametrize("format", ["text", "github", "json"])
def test_check_success_formats(app_target: str, format: str) -> None:
    result = runner.invoke(app, ["check", "--format", format, app_target])
    assert result.exit_code == 0, result.output


def test_manifest_can_print_and_write_at_once(app_target: str, tmp_path: Path) -> None:
    output = tmp_path / "snapshot.json"
    result = runner.invoke(app, ["manifest", "--json", "--out", str(output), app_target])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == json.loads(output.read_text(encoding="utf-8"))


def test_diff_classifies_removed_routes_exports_and_narrower_scopes() -> None:
    from lauren_cli.commands.inspection import _diff_manifests

    before = {
        "routes": [{"method": "GET", "path": "/old"}],
        "modules": [{"name": "App", "exports": ["Repo"]}],
        "providers": [{"token": "Repo", "module": "App", "scope": "singleton"}],
    }
    after = {
        "routes": [{"method": "POST", "path": "/new"}],
        "modules": [{"name": "App", "exports": []}],
        "providers": [{"token": "Repo", "module": "App", "scope": "request"}],
    }
    difference = _diff_manifests(before, after)
    assert len(difference["breaking"]) == 3
    assert difference["added"] == ["added route POST /new"]


def test_diff_rejects_mismatched_manifest_versions(tmp_path: Path) -> None:
    before, after = tmp_path / "a.json", tmp_path / "b.json"
    before.write_text('{"manifest_version":1}', encoding="utf-8")
    after.write_text('{"manifest_version":2}', encoding="utf-8")
    result = runner.invoke(app, ["manifest", "diff", str(before), str(after)])
    assert result.exit_code == 2


def test_unguarded_mutations_are_opt_in_and_heavy_controllers_are_reported() -> None:
    from types import SimpleNamespace

    from lauren_cli.commands.inspection import _advisories

    data = SimpleNamespace(
        app=SimpleNamespace(profile="test", debug=False, sessions={}, docs={}),
        routes=[SimpleNamespace(method="POST", path="/write", guards=())],
        modules=[SimpleNamespace(controllers=("Controller",))],
        providers=[SimpleNamespace(token="Controller", scope="request", deps=tuple(range(6)))],
    )
    assert [a["id"] for a in _advisories(data)] == ["W005"]
    assert {a["id"] for a in _advisories(data, unguarded_mutations=True)} == {"W003", "W005"}


def test_configured_app_target_is_used(app_target: str, tmp_path: Path) -> None:
    (tmp_path / "lauren.toml").write_text(f'[lauren]\napp="{app_target}"\n', encoding="utf-8")
    result = runner.invoke(app, ["check"])
    assert result.exit_code == 0, result.output


def test_missing_detectable_app_is_exit_two(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["check"])
    assert result.exit_code == 2


def test_check_text_startup_failure_is_actionable(app_target: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from unittest.mock import AsyncMock

    import lauren._commands._runner as core
    from lauren import StartupError

    monkeypatch.setattr(
        core,
        "load_context",
        AsyncMock(
            side_effect=StartupError("bad", detail={"hints": ["export"], "docs_url": "https://example.test/error"})
        ),
    )
    result = runner.invoke(app, ["check", app_target])
    assert result.exit_code == 1
    assert "export" in result.output


def test_openapi_can_print_json_to_stdout(app_target: str) -> None:
    result = runner.invoke(app, ["openapi", "export", app_target])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["openapi"] == "3.1.0"


def test_openapi_yaml_is_optional(app_target: str, monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    monkeypatch.setitem(sys.modules, "yaml", None)
    result = runner.invoke(app, ["openapi", "export", "--yaml", app_target])
    assert result.exit_code == 2
    assert "PyYAML" in result.output


def test_doctor_prints_reported_advisories(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    import lauren_cli.commands.inspection as commands

    data = SimpleNamespace(lauren_version="test", modules=(), routes=())
    monkeypatch.setattr(commands, "_manifest", lambda target: data)
    monkeypatch.setattr(
        commands, "_advisories", lambda data, **kwargs: [{"id": "W001", "name": "insecure", "message": "fix secure"}]
    )
    result = runner.invoke(app, ["doctor", "sample:app"])
    assert result.exit_code == 0
    assert "W001" in result.stdout


def test_strict_check_advisory_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:

    import lauren_cli.commands.inspection as commands

    monkeypatch.setattr(commands, "_load", lambda *args, **kwargs: None)
    import lauren.reflect

    monkeypatch.setattr(
        lauren.reflect, "describe_app", lambda app: type("Manifest", (), {"routes": (), "websocket_gateways": ()})()
    )
    monkeypatch.setattr(
        commands, "_advisories", lambda *args, **kwargs: [{"id": "W003", "name": "unguarded", "message": "review"}]
    )
    for format in ("json", "github", "text"):
        result = runner.invoke(app, ["check", "--strict", "--format", format, "sample:app"])
        assert result.exit_code == 3, result.output


def test_manifest_diff_does_not_collapse_routes_on_different_hosts() -> None:
    from copy import deepcopy

    from lauren_cli.commands.inspection import _diff_manifests

    before = {
        "routes": [
            {"method": "GET", "path": "/items", "host": "admin.example.test", "guards": ["AdminGuard"]},
            {"method": "GET", "path": "/items", "host": "public.example.test", "guards": []},
        ]
    }
    after = deepcopy(before)
    after["routes"][0]["guards"] = []

    assert _diff_manifests(before, after)["breaking"] == [
        "removed guard AdminGuard from GET /items on admin.example.test"
    ]
