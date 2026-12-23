---
name: lauren-cli
description: "Create, run, inspect and check Lauren applications with the lauren command: scaffold a project, generate modules, controllers, services, guards and CRUD resources, start the server, list routes, validate an application in CI and compare manifests. Use when asked to start a new Lauren project, add a resource or guard to one, find out why a route is not served, or add a Lauren check to a CI pipeline."
---

# lauren-cli

```bash
uv tool install lauren-cli
lauren new my-api --template full   # or minimal, the default
cd my-api
lauren dev                          # http://127.0.0.1:8000/api/health/
```

## Everyday commands

| Goal | Command |
|---|---|
| Add a CRUD resource | `lauren g resource user`, then add `UserModule` to `imports=` of `AppModule` |
| Preview generated files | `lauren g controller user --dry-run` |
| See which routes are served, with guards | `lauren routes --with-chain` |
| Validate without starting | `lauren check` (exit 1 on a startup error, 2 on a bad target) |
| Validate in GitHub Actions | `lauren check --format github --strict` |
| Detect a removed guard or route | `lauren manifest --out new.json`, then `lauren manifest diff old.json new.json --fail-on breaking` |
| Run in production | `lauren run --workers 4` |

## What to know

- Commands run in the project's environment: `.venv` in the current directory, or the activated one. Run
  them from the project root.
- Generators never edit existing files. A generated route is not served until its module is imported.
- URLs are plural: both `user` and `users` give `/users`.
- `AuthGuard` of the `full` template is not attached to anything, and refuses every request until
  `API_TOKEN` is set.
- Never add `lauren-logging` or `lauren-middlewares` from PyPI. They are not by the Lauren project; use
  `lauren.logging` and `lauren.middlewares`.

To change this repository itself, read `AGENTS.md`.
