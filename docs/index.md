# Lauren CLI

**Developer-experience CLI for the [Lauren](https://github.com/lauren-framework/lauren-framework) Python web framework.**

Lauren CLI eliminates boilerplate from your daily workflow:

- Scaffold a complete new project in seconds
- Hot-reloading dev server without configuration
- Code generation for every Lauren building block
- Integrated test runner, linter, and type checker

## Quick Start

```bash
pip install lauren-cli
lauren new my-api
cd my-api
lauren dev
```

Visit [http://localhost:8000/api/health/](http://localhost:8000/api/health/) to verify the server is running.

## Commands at a Glance

| Command | Description |
|---|---|
| `lauren new <project>` | Scaffold a new Lauren project |
| `lauren dev` | Start a hot-reloading dev server |
| `lauren run` | Start a production server |
| `lauren generate <type> <name>` | Generate a building block |
| `lauren test` | Run the project's test suite |
| `lauren lint` | Lint and format with ruff |
| `lauren typecheck` | Run mypy or pyright |
| `lauren build` | Build wheel and sdist |
| `lauren routes` / `graph` | Inspect compiled routes, modules and providers |
| `lauren check` / `doctor` | Startup diagnostics and deployment advisories |
| `lauren openapi export` | Export an API specification without serving |
| `lauren manifest` / `manifest diff` | Snapshot and compare framework contracts |
| `lauren info` | Show environment info |
| `lauren update` | Self-update the CLI |
