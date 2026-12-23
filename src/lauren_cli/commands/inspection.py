"""Inspect a Lauren app's compiled graph without starting its lifecycle."""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Literal

import typer
from rich.table import Table
from typer.core import TyperGroup

from lauren_cli.config import load_config
from lauren_cli.console import console, stderr_console
from lauren_cli.detect import AppNotFoundError, MultipleAppsError, detect_app


class _ManifestGroup(TyperGroup):
    """Accept a positional TARGET without consuming the ``diff`` subcommand."""

    def parse_args(self, ctx: Any, args: list[str]) -> list[str]:
        if args and args[0] != "diff":
            for index, token in enumerate(args):
                if re.fullmatch(r"[\w.]+:[\w.]+", token) and (
                    index == 0 or args[index - 1] not in ("--out", "--target", "-t")
                ):
                    args = [*args[:index], "--target", token, *args[index + 1 :]]
                    break
        return super().parse_args(ctx, args)


openapi_app = typer.Typer(help="Export the application's OpenAPI document.")
manifest_app = typer.Typer(
    help="Snapshot or compare compiled application manifests.",
    invoke_without_command=True,
    cls=_ManifestGroup,
)


def _resolve_target(spec: str | None) -> str:
    """Resolve an explicit target, project configuration, then auto-detection."""
    if spec:
        return spec
    configured = load_config().app
    if configured:
        return configured
    try:
        return detect_app()
    except (AppNotFoundError, MultipleAppsError) as exc:
        stderr_console.print(f"error: {exc}", markup=False)
        raise typer.Exit(2) from exc


def _load(spec: str | None, *, output_format: str = "text") -> Any:
    """Compile the target via Lauren's common loader, but never start it."""
    try:
        from lauren._commands._runner import _TargetError, load_context
        from lauren.exceptions import StartupError
    except ImportError as exc:
        stderr_console.print(
            f"error: lauren 1.15 or newer is not installed in the environment of {sys.executable}", markup=False
        )
        raise typer.Exit(2) from exc
    target = _resolve_target(spec)
    cwd = os.getcwd()
    for entry in (os.path.join(cwd, "src"), cwd):
        if entry not in sys.path:
            sys.path.insert(0, entry)
    try:
        return asyncio.run(load_context(target)).app
    except StartupError as exc:
        if output_format == "json":
            typer.echo(json.dumps({"ok": False, "error": exc.to_payload()["error"]}, sort_keys=True))
        elif output_format == "github":
            source = exc.detail.get("source", {})
            filename = source.get("file", "")
            if filename:
                with contextlib.suppress(ValueError):
                    filename = str(Path(filename).resolve().relative_to(Path.cwd().resolve()))
            filename = _github_escape(filename, property_value=True)
            msg = exc.code + ": " + exc.message
            hints = exc.detail.get("hints", ())
            if hints:
                msg += "; help: " + "; ".join(hints)
            typer.echo(f"::error file={filename},line={source.get('line', 1)}::{_github_escape(msg)}")
        else:
            stderr_console.print(f"error[{exc.code}]: {exc.message}", markup=False)
            for hint in exc.detail.get("hints", ()):
                stderr_console.print(f"help: {hint}", markup=False)
            if exc.detail.get("docs_url"):
                stderr_console.print(f"docs: {exc.detail['docs_url']}")
        raise typer.Exit(1) from exc
    except (_TargetError, ImportError, AttributeError, ValueError) as exc:
        stderr_console.print(f"error: could not import app {target!r}: {exc}", markup=False)
        raise typer.Exit(2) from exc


def _github_escape(value: Any, *, property_value: bool = False) -> str:
    text = str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return text.replace(":", "%3A").replace(",", "%2C") if property_value else text


def _manifest(spec: str | None, *, output_format: str = "text") -> Any:
    app = _load(spec, output_format=output_format)
    from lauren.reflect import describe_app

    return describe_app(app)


def routes(
    target: str | None = typer.Argument(None, help="module:app or module:factory (auto-detected if omitted)."),
    output_json: bool = typer.Option(False, "--json", help="Print JSON instead of a table."),
    path: str | None = typer.Option(None, "--path", help="Filter by path substring."),
    method: str | None = typer.Option(None, "--method", help="Filter by HTTP method or WS."),
    module: str | None = typer.Option(None, "--module", help="Filter by owning module."),
    with_chain: bool = typer.Option(False, "--with-chain", help="Show the effective policy chain."),
    tree: bool = typer.Option(False, "--tree", help="Print indented paths instead of a table."),
    factory: bool = typer.Option(False, "--factory", help="Explicitly mark TARGET as a zero-argument factory."),
) -> None:
    """List compiled HTTP routes and WebSocket gateways without app startup."""
    del factory  # The common loader already accepts a zero-argument factory.
    data = _manifest(target)
    rows: list[dict[str, Any]] = [
        {
            "method": r.method,
            "path": r.path,
            "host": getattr(r, "host", None),
            "name": r.name,
            "handler": r.handler,
            "module": r.module,
            "guards": list(r.guards),
            "middlewares": list(r.middlewares),
            "interceptors": list(r.interceptors),
        }
        for r in data.routes
    ]
    rows.extend(
        {
            "method": "WS",
            "path": g.path,
            "host": getattr(g, "host", None),
            "name": None,
            "handler": g.cls,
            "module": g.module,
            "guards": list(g.guards),
            "middlewares": list(g.middlewares),
            "interceptors": list(g.interceptors),
            "events": len(g.events),
        }
        for g in data.websocket_gateways
    )
    if path:
        rows = [row for row in rows if path in row["path"]]
    if method:
        rows = [row for row in rows if row["method"] == method.upper()]
    if module:
        rows = [row for row in rows if module in (row["module"] or "")]
    if output_json:
        typer.echo(json.dumps(rows, sort_keys=True, ensure_ascii=False))
        return
    if tree:
        for row in rows:
            typer.echo(f"{row['path']}\n  {row['method']} {row['handler']}")
        return
    table = Table("Method", "Path", "Name", "Handler", "Guards", "Module")
    for row in rows:
        guard_names = ", ".join(name.rsplit(".", 1)[-1] for name in row["guards"])
        table.add_row(
            row["method"],
            row["path"],
            row["name"] or "-",
            row["handler"].rsplit(".", 1)[-1],
            guard_names or "-",
            (row["module"] or "-").rsplit(".", 1)[-1],
        )
        if with_chain:
            chain = row["middlewares"] + row["guards"] + row["interceptors"]
            table.add_row("", "  chain: " + (" -> ".join(chain) if chain else "-"), "", "", "", "")
    console.print(table)


def _graph(data: Any, *, format: str, modules: bool, providers: bool, focus: str | None) -> Any:
    """Render the manifest's declared module and provider edges."""
    module_names = {m.name for m in data.modules}
    provider_names = {p.token for p in data.providers}
    module_edges = sorted(
        (m.name, imported) for m in data.modules for imported in m.imports if imported in module_names
    )
    provider_edges = sorted(
        (p.token, dep.token) for p in data.providers for dep in p.deps if dep.token in provider_names
    )
    owner_edges = sorted((p.module, p.token) for p in data.providers if p.module in module_names)
    if focus:
        matches = {name for name in module_names | provider_names if focus in name}
        matches |= {b for a, b in (*module_edges, *provider_edges, *owner_edges) if a in matches}
        matches |= {a for a, b in (*module_edges, *provider_edges, *owner_edges) if b in matches}
        module_edges = [(a, b) for a, b in module_edges if a in matches and b in matches]
        provider_edges = [(a, b) for a, b in provider_edges if a in matches and b in matches]
        owner_edges = [(a, b) for a, b in owner_edges if a in matches and b in matches]
        module_names &= matches
        provider_names &= matches
    if modules and not providers:
        provider_names.clear()
        provider_edges = owner_edges = []
    elif providers and not modules:
        module_names.clear()
        module_edges = owner_edges = []
    result = {
        "modules": sorted(module_names),
        "providers": sorted(provider_names),
        "module_imports": module_edges,
        "provider_dependencies": provider_edges,
        "module_providers": owner_edges,
    }
    if format == "json":
        return result
    ids = {name: f"n{i}" for i, name in enumerate(result["modules"] + result["providers"])}
    edges = module_edges + provider_edges + owner_edges
    if format == "dot":
        lines = ["digraph lauren {"]
        lines += [f"  {ident} [label={json.dumps(name)}];" for name, ident in ids.items()]
        lines += [f"  {ids[a]} -> {ids[b]};" for a, b in edges]
        return "\n".join([*lines, "}"])
    lines = ["graph LR"]
    lines += [f"  {ident}[{json.dumps(name)}]" for name, ident in ids.items()]
    lines += [f"  {ids[a]} --> {ids[b]}" for a, b in edges]
    return "\n".join(lines)


def graph(
    target: str | None = typer.Argument(None, help="module:app (auto-detected if omitted)."),
    format: Literal["mermaid", "dot", "json"] = typer.Option("mermaid", "--format"),
    modules: bool = typer.Option(False, "--modules", help="Only module imports."),
    providers: bool = typer.Option(False, "--providers", help="Only provider dependencies."),
    focus: str | None = typer.Option(None, "--focus", help="Show a symbol and its neighbours."),
) -> None:
    """Print the module and provider dependency graph."""
    result = _graph(_manifest(target), format=format, modules=modules, providers=providers, focus=focus)
    typer.echo(json.dumps(result, indent=2, sort_keys=True) if format == "json" else result)


def _advisories(data: Any, *, unguarded_mutations: bool = False) -> list[dict[str, str]]:
    """Non-fatal, stable-ID checks (security-sensitive ones are opt-in)."""
    result: list[dict[str, str]] = []
    profile = data.app.profile
    development = profile in {"development", "test"}
    if data.app.sessions.get("enabled") and not data.app.sessions.get("secure", True) and not development:
        result.append(
            {
                "id": "W001",
                "name": "sessions.insecure_cookie",
                "message": "Session cookie secure=False outside development/test",
            }
        )
    if profile == "production" and any(data.app.docs.get(key) for key in ("docs_url", "redoc_url")):
        result.append(
            {"id": "W002", "name": "docs.exposed", "message": "Interactive documentation is enabled in production"}
        )
    if data.app.debug and not development:
        result.append(
            {"id": "W004", "name": "debug.enabled", "message": "Debug error pages are enabled outside development/test"}
        )
    if unguarded_mutations:
        for route in data.routes:
            if route.method in {"POST", "PUT", "PATCH", "DELETE"} and not route.guards:
                result.append(
                    {
                        "id": "W003",
                        "name": "routes.unguarded_mutation",
                        "message": f"{route.method} {route.path} has no guard",
                    }
                )
    controllers = {c for module in data.modules for c in module.controllers}
    for provider in data.providers:
        if provider.token in controllers and provider.scope == "request" and len(provider.deps) > 5:
            result.append(
                {
                    "id": "W005",
                    "name": "di.request_scoped_controller_heavy",
                    "message": f"{provider.token} has {len(provider.deps)} constructor dependencies",
                }
            )
    return result


def check(
    target: str | None = typer.Argument(None, help="module:app (auto-detected if omitted)."),
    format: Literal["text", "json", "github"] = typer.Option("text", "--format"),
    strict: bool = typer.Option(False, "--strict", help="Exit 3 when an advisory is reported."),
    unguarded_mutations: bool = typer.Option(False, "--unguarded-mutations", help="Audit unguarded writes."),
) -> None:
    """Compile and validate the app, with CI-friendly diagnostic output."""
    app = _load(target, output_format=format)
    from lauren.reflect import describe_app

    data = describe_app(app)
    advisories = _advisories(data, unguarded_mutations=unguarded_mutations)
    if format == "json":
        typer.echo(json.dumps({"ok": True, "advisories": advisories, "routes": len(data.routes)}, sort_keys=True))
    elif format == "github":
        for item in advisories:
            typer.echo(f"::warning::{item['id']} {item['name']}: {_github_escape(item['message'])}")
        typer.echo(f"OK: {len(data.routes)} routes compiled")
    else:
        console.print(
            f"Lauren check passed: {len(data.routes)} HTTP route(s), {len(data.websocket_gateways)} WS gateway(s)"
        )
        for item in advisories:
            console.print(f"{item['id']} {item['name']}: {item['message']}")
    if strict and advisories:
        raise typer.Exit(3)


@openapi_app.command("export")
def openapi_export(
    target: str | None = typer.Argument(None, help="module:app (auto-detected if omitted)."),
    out: Path | None = typer.Option(None, "--out", help="Write to PATH (stdout if omitted)."),
    yaml: bool = typer.Option(False, "--yaml", help="Emit YAML (requires PyYAML)."),
) -> None:
    """Export the compiled OpenAPI document without starting the app."""
    spec = _load(target).openapi()
    if yaml:
        try:
            import yaml as _yaml  # ty: ignore[import-not-found]
        except ImportError as exc:
            stderr_console.print("error: --yaml requires PyYAML; install pyyaml")
            raise typer.Exit(2) from exc
        text = _yaml.safe_dump(spec, sort_keys=True, allow_unicode=True)
    else:
        text = json.dumps(spec, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    if out is None:
        typer.echo(text, nl=False)
    else:
        out.write_text(text, encoding="utf-8")
        typer.echo(f"wrote {out}")


@manifest_app.callback(invoke_without_command=True)
def manifest(
    ctx: typer.Context,
    target: str | None = typer.Option(None, "--target", "-t", help="module:app (or positional TARGET)."),
    out: Path | None = typer.Option(None, "--out", help="Save manifest JSON to PATH."),
    output_json: bool = typer.Option(False, "--json", help="Print JSON even when --out is set."),
) -> None:
    """Write the compiled app manifest (or compare two snapshots)."""
    if ctx.invoked_subcommand is not None:
        return
    data = _manifest(target)
    text = data.to_json() + "\n"
    if out is not None:
        out.write_text(text, encoding="utf-8")
        if not output_json:
            typer.echo(f"wrote {out}")
    if out is None or output_json:
        typer.echo(text, nl=False)


def _diff_manifests(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    """Classify removed contracts and guards as breaking changes."""
    breaking: list[str] = []
    added: list[str] = []
    old_routes = {(r["method"], r["path"], r.get("host")): r for r in old.get("routes", [])}
    new_routes = {(r["method"], r["path"], r.get("host")): r for r in new.get("routes", [])}
    for key, route in old_routes.items():
        label = " ".join(key[:2]) + (f" on {key[2]}" if key[2] else "")
        updated = new_routes.get(key)
        if updated is None:
            breaking.append(f"removed route {label}")
            continue
        removed_guards = set(route.get("guards", ())) - set(updated.get("guards", ()))
        for guard in sorted(removed_guards):
            breaking.append(f"removed guard {guard} from {label}")
        previous = {p["name"]: p for p in route.get("params", ())}
        current = {p["name"]: p for p in updated.get("params", ())}
        for name, param in current.items():
            if param.get("required") and (name not in previous or not previous[name].get("required")):
                breaking.append(f"added required parameter {name} to {label}")
            if name in previous and (
                param.get("type") != previous[name].get("type") or param.get("source") != previous[name].get("source")
            ):
                breaking.append(f"changed parameter {name} type/source on {label}")
    for key in new_routes.keys() - old_routes.keys():
        label = " ".join(key[:2]) + (f" on {key[2]}" if key[2] else "")
        added.append(f"added route {label}")
    old_modules = {m["name"]: m for m in old.get("modules", ())}
    new_modules = {m["name"]: m for m in new.get("modules", ())}
    for name, module in old_modules.items():
        updated = new_modules.get(name, {})
        for token in sorted(set(module.get("exports", ())) - set(updated.get("exports", ()))):
            breaking.append(f"removed export {token} from {name}")
    scope_rank = {"singleton": 3, "request": 2, "transient": 1}
    old_providers = {(p["token"], p.get("module")): p for p in old.get("providers", ())}
    new_providers = {(p["token"], p.get("module")): p for p in new.get("providers", ())}
    for key, provider in old_providers.items():
        updated = new_providers.get(key)
        if updated is not None and scope_rank.get(updated.get("scope"), 0) < scope_rank.get(provider.get("scope"), 0):
            breaking.append(f"narrowed provider scope for {key[0]}")
    return {"breaking": sorted(breaking), "added": sorted(added)}


@manifest_app.command("diff")
def manifest_diff(
    before: Path = typer.Argument(..., exists=True, readable=True),
    after: Path = typer.Argument(..., exists=True, readable=True),
    fail_on: Literal["breaking", "none"] = typer.Option("none", "--fail-on"),
    output_json: bool = typer.Option(False, "--json"),
) -> None:
    """Diff two manifests, detecting removed routes, guards and exports."""
    old = json.loads(before.read_text(encoding="utf-8"))
    new = json.loads(after.read_text(encoding="utf-8"))
    if old.get("manifest_version") != new.get("manifest_version"):
        stderr_console.print("error: incompatible manifest schema versions")
        raise typer.Exit(2)
    result = _diff_manifests(old, new)
    if output_json:
        typer.echo(json.dumps(result, sort_keys=True))
    else:
        for kind in ("breaking", "added"):
            for item in result[kind]:
                typer.echo(f"{kind}: {item}")
        if not any(result.values()):
            typer.echo("no changes")
    if fail_on == "breaking" and result["breaking"]:
        raise typer.Exit(1)


def doctor(
    target: str | None = typer.Argument(None, help="module:app (auto-detected if omitted)."),
    unguarded_mutations: bool = typer.Option(False, "--unguarded-mutations", help="Audit unguarded writes."),
) -> None:
    """Show framework version, app shape and non-fatal advisories."""
    data = _manifest(target)
    console.print(f"Lauren {data.lauren_version}: {len(data.modules)} modules, {len(data.routes)} routes")
    items = _advisories(data, unguarded_mutations=unguarded_mutations)
    for item in items:
        console.print(f"{item['id']} {item['name']}: {item['message']}")
    if not items:
        console.print("no advisories")


__all__ = [
    "_advisories",
    "_diff_manifests",
    "check",
    "doctor",
    "graph",
    "manifest_app",
    "openapi_app",
    "routes",
]
