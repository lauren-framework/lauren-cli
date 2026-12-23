# Inspecting applications

These commands use the framework's compiled `AppManifest`; install a Lauren
version that exports `lauren.reflect.describe_app`. They compile declarations
but **never start lifecycle hooks**, hosted services or an HTTP server.
Module-level side effects still run when Python imports your application.

## Routes and graphs

```bash
lauren routes app.main:app
lauren routes --json --method POST --path /admin app.main:app
lauren routes --with-chain app.main:app
lauren graph --format mermaid app.main:app
lauren graph --format dot --providers app.main:app
lauren graph --format json --focus UsersModule app.main:app
```

The target can be an app, module class or zero-argument factory. If omitted,
`[tool.lauren].app` / `lauren.toml` is consulted before auto-detection.
`routes` includes HTTP and WebSocket gateways, effective guards and their
owning module. Use `--module` to narrow the table or `--tree` for path-oriented
plain output. Graph output can contain module imports, provider dependencies
or both; `--focus` keeps a matching symbol and its neighbours.

## Validate in CI

```bash
lauren check app.main:app
lauren check --format json app.main:app
lauren check --format github app.main:app
lauren check --strict --unguarded-mutations app.main:app
lauren doctor app.main:app
```

`check` exits **0** when compilation succeeds, **1** on a startup validation
error, **2** for a bad target/import, or **3** when `--strict` finds advisories.
Graph-aware errors include help, source locations and stable documentation
links. GitHub format emits escaped workflow annotations suitable for Actions.

Advisories never change `LaurenFactory.create` behavior:

| ID | Advisory |
|---|---|
| W001 | Insecure session cookie outside development/test |
| W002 | Interactive docs exposed in a production profile |
| W003 | Unguarded mutation route (only with `--unguarded-mutations`) |
| W004 | Debug pages enabled outside development/test |
| W005 | Request-scoped controller with many constructor dependencies |

## OpenAPI and manifest snapshots

```bash
lauren openapi export --out openapi.json app.main:app
lauren openapi export --yaml --out openapi.yaml app.main:app
lauren manifest --out before.json app.main:app
lauren manifest --target app.main:app --json
lauren manifest diff before.json after.json --fail-on breaking
```

YAML output requires optional `PyYAML`; JSON requires no extra package.
Manifests contain metadata **keys**, not values or signing secrets. Review
snapshots before publishing them: application class names, route names and
policy chains can reveal internal architecture.

`manifest diff` classifies removed routes/methods, removed guards, new required
parameters, parameter type/source changes, removed module exports and narrower
provider scopes as breaking changes. Additions are listed separately. A schema
version mismatch exits 2; `--fail-on breaking` exits 1 when a breaking change is
found. This is a framework-contract comparison, not a replacement for an
OpenAPI compatibility tool or a security review.

When host routing is enabled, manifests and route JSON retain `host` separately
from `path`. Diffs identify a route by method, path **and host**, so a public
route on another host cannot hide a removed guard on an administrative route.
