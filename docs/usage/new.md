# `lauren new`

Scaffold a new Lauren project.

## Usage

```bash
lauren new [PROJECT_NAME] [OPTIONS]
```

## Arguments

| Argument | Description |
|---|---|
| `PROJECT_NAME` | Directory name for the new project: letters, digits, `-` and `_`. Prompted interactively if omitted. |

## Options

| Flag | Default | Description |
|---|---|---|
| `--template`, `-t` | `minimal` | Project template: `minimal` or `full` |
| `--package-manager`, `-p` | auto-detected | `uv` or `pip` |
| `--skip-install` | False | Skip dependency installation |
| `--no-git` | False | Skip `git init` |
| `--verbose`, `-v` | False | Print debug output |

## Examples

```bash
# Minimal project with auto-detected package manager
lauren new my-api

# Full template, skip dependency install for CI
lauren new my-api --template full --skip-install --no-git

# Specify package manager
lauren new my-api --package-manager pip
```

## Generated Structure (minimal)

```
my-api/
├── src/
│   └── my_api/
│       ├── __init__.py
│       ├── app_module.py
│       ├── health/
│       │   ├── __init__.py
│       │   ├── health_module.py
│       │   └── health_controller.py
│       └── main.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   └── test_health.py
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

## Generated Structure (full)

Includes everything in `minimal` plus:

```
src/my_api/
├── middlewares/
│   ├── cors_middleware.py
│   └── logging_middleware.py
├── interceptors/
│   └── timing_interceptor.py
└── auth/
    ├── auth_module.py
    └── auth_guard.py
tests/test_app.py
```

The middlewares and the interceptor are active. `AuthGuard` is ready but not attached: put
`@use_guards(AuthGuard)` on a controller or route. It accepts one bearer token, `API_TOKEN` from the
environment, and refuses every request while that is empty. `ALLOWED_ORIGINS` lists the websites that
may call the API from a browser.
