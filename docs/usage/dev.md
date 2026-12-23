# `lauren dev`

Start a hot-reloading development server.

## Usage

```bash
lauren dev [APP] [OPTIONS]
```

## Arguments

| Argument | Description |
|---|---|
| `APP` | ASGI app import string (e.g. `src.my_api.main:app`). Auto-detected when omitted. |

## Options

| Flag | Default | Description |
|---|---|---|
| `--host`, `-H` | `127.0.0.1` | Host to bind |
| `--port`, `-p` | `$PORT` or `8000` | Port to bind |
| `--reload/--no-reload` | `--reload` | Enable/disable hot-reloading |
| `--reload-dir` | auto | Additional directories to watch (repeatable) |
| `--env-file` | `.env` | Path to a `.env` file |
| `--no-color` | False | Disable ANSI colour codes |
| `--quiet`, `-q` | False | Suppress banner; show only warnings |
| `--verbose`, `-v` | False | Print debug output |

## Auto-Detection

When no `APP` is provided, the CLI searches for `app = LaurenFactory.create(...)` in:

1. `main.py`
2. `src/*/main.py`
3. `app/main.py`
4. `src/main.py`

## Examples

```bash
# Auto-detect the app and start with defaults
lauren dev

# Explicit app, custom port
lauren dev src.my_api.main:app --port 9000

# Disable reload (useful for profiling)
lauren dev --no-reload

# Load a custom .env file
lauren dev --env-file .env.local
```

## Port Conflict Detection

If the chosen port is already in use, the CLI prints a helpful error before
attempting to start uvicorn:

```
✘  Error: Port 8000 is already in use.
   Cause: Another process is listening on 127.0.0.1:8000.
   Fix:   Try: lauren dev --port 8001
```
