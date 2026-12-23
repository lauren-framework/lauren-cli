# Configuration

## `[tool.lauren]` in `pyproject.toml`

Set project-wide defaults so you don't have to repeat flags on every command.

```toml
[tool.lauren]
app         = "src.my_api.main:app"  # default for lauren dev / lauren run
host        = "127.0.0.1"
port        = 8000
env_file    = ".env"
spec        = true                   # generate test files by default
flat        = false                  # create subdirectories by default
source_root = "src"                  # where generators write files
```

## `lauren.toml` (standalone)

Alternatively, create a `lauren.toml` at the project root:

```toml
[lauren]
app = "src.my_api.main:app"
port = 9000
```

`lauren.toml` is checked first; `pyproject.toml` is used as a fallback.

## Priority Order

1. CLI flags (highest priority)
2. `lauren.toml` / `[tool.lauren]`
3. Environment variables (`$PORT`, `$NO_COLOR`, …)
4. Built-in defaults (lowest priority)

## Supported Keys

| Key | Type | Description |
|---|---|---|
| `app` | string | Default ASGI app import string |
| `host` | string | Default bind host |
| `port` | integer | Default bind port |
| `env_file` | string | Path to `.env` file (default: `.env`) |
| `spec` | boolean | Generate test files for `generate` commands (default: `true`) |
| `flat` | boolean | Skip subdirectory creation in generators (default: `false`) |
| `source_root` | string | Source root directory for generators (default: `src`) |

Unknown keys in `[tool.lauren]` produce a warning but do not fail the command.
