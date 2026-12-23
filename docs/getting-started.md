# Getting Started

## Installation

The recommended way to install the CLI as a global tool is with `uv`:

```bash
uv tool install lauren-cli
```

Or with pip:

```bash
pip install lauren-cli
```

The CLI does not have to be installed in your project. Commands such as `lauren dev` and `lauren check`
run in the project's own environment: `.venv` in the current directory, or the activated one.

Verify the installation:

```bash
lauren --version
# lauren-cli 0.1.0
```

## Creating Your First Project

```bash
lauren new my-api
```

You'll see the project being scaffolded:

```
✔  src/my_api/__init__.py
✔  src/my_api/app_module.py
✔  src/my_api/health/health_controller.py
...
✔ Created project my-api in 1.2s

Next steps:
  1. cd my-api
  2. lauren dev
  3. Visit http://localhost:8000/api/health/
```

### Template Options

Choose between two templates:

| Template | Description |
|---|---|
| `minimal` (default) | Single module + health check, minimal dependencies |
| `full` | CORS, request logging, response timing and a bearer-token guard |

```bash
lauren new my-api --template full
```

## Running the Dev Server

```bash
cd my-api
lauren dev
```

The server starts at `http://127.0.0.1:8000` with hot-reloading enabled.

## Generating Code

```bash
# Generate a full CRUD resource
lauren generate resource users

# Short alias
lauren g resource users

# Only the files, no test spec
lauren g resource users --no-spec
```

## Environment Info

```bash
lauren info
```

Prints a table of installed package versions — useful for bug reports.
