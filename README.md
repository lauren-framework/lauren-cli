<p align="center">
  <a href="https://lauren-py.dev"><img src="https://raw.githubusercontent.com/lauren-framework/lauren-assets/refs/heads/main/framework/lauren-logo-only.png" alt="Lauren" width="160"></a>
</p>

<h1 align="center"><em>lauren-cli</em></h1>

<p align="center">
    <em>Command-line tools for the Lauren web framework: scaffold, run, inspect and check applications.</em>
</p>

<p align="center">
<a href="https://github.com/lauren-framework/lauren-cli/actions/workflows/tests.yml"><img src="https://github.com/lauren-framework/lauren-cli/actions/workflows/tests.yml/badge.svg?branch=main&event=push" alt="Tests"></a>
<a href="https://github.com/lauren-framework/lauren-cli/actions/workflows/lint.yml"><img src="https://github.com/lauren-framework/lauren-cli/actions/workflows/lint.yml/badge.svg?branch=main&event=push" alt="Lint"></a>
<a href="https://pypi.org/project/lauren-cli/"><img src="https://img.shields.io/pypi/v/lauren-cli" alt="PyPI version"></a>
<a href="https://pypi.org/project/lauren-cli/"><img src="https://img.shields.io/pypi/pyversions/lauren-cli" alt="Python versions"></a>
</p>

---

**Documentation**: [`docs/`](https://github.com/lauren-framework/lauren-cli/tree/main/docs)

**Source Code**: <https://github.com/lauren-framework/lauren-cli>

---

## For AI Agents & Coding Assistants

| Resource | What it contains |
|---|---|
| [`llms.txt`](https://raw.githubusercontent.com/lauren-framework/lauren-cli/main/llms.txt) | Overview and link map |
| [`llms-full.txt`](https://raw.githubusercontent.com/lauren-framework/lauren-cli/main/llms-full.txt) | Every command and option |
| [`AGENTS.md`](https://github.com/lauren-framework/lauren-cli/blob/main/AGENTS.md) | Rules for changing this repository |
| [`CLAUDE.md`](https://github.com/lauren-framework/lauren-cli/blob/main/CLAUDE.md) | Claude Code companion to `AGENTS.md` |
| [`skills/`](https://github.com/lauren-framework/lauren-cli/tree/main/skills/) | Skill for building Lauren applications with the CLI |

## Installation

```bash
uv tool install lauren-cli    # or: pip install lauren-cli
```

Python 3.11 to 3.15. The CLI does not have to be installed in your project: commands run in the project's
own environment (`.venv`, or the activated one).

## Quick start

```bash
lauren new my-api
cd my-api
lauren dev
```

Open <http://localhost:8000/api/health/>. Then add a resource:

```bash
lauren generate resource user
```

This writes a module, controller, service, schemas and tests. Add `UserModule` to `imports=` of your
`AppModule` to serve `/users`.

## Commands

| Command | What it does |
|---|---|
| `lauren new` | Create a project from the `minimal` or `full` template |
| `lauren dev` / `lauren run` | Development server with reload / production server |
| `lauren generate` (`lauren g`) | Generate a module, controller, service, guard, interceptor, middleware, extractor, DTO, exception filter, resource or WebSocket gateway |
| `lauren routes` / `lauren graph` | List routes with their guards / print the module and provider graph |
| `lauren check` / `lauren doctor` | Validate the application without starting it / show advisories |
| `lauren openapi export` | Write the OpenAPI document |
| `lauren manifest` / `lauren manifest diff` | Save the compiled application's contract / find breaking changes, such as a removed guard |
| `lauren test` / `lint` / `typecheck` / `build` | Run pytest, ruff, mypy or pyright, and the package build |
| `lauren info` / `lauren update` / `lauren completion` | Show versions / update the CLI / print a shell completion script |

### In CI

```bash
lauren check --format github --strict
```

This fails on an application that would not start, and annotates the line in the pull request.

## Development

```bash
uv sync --frozen --group dev
uv run nox
```

See [CONTRIBUTING.md](https://github.com/lauren-framework/lauren-cli/blob/main/CONTRIBUTING.md).

### Sessions

| Session | What it does |
|---|---|
| `lint` | Check with ruff |
| `format` | Rewrite files with ruff |
| `format_check` | Check formatting only |
| `typecheck` | `ty check` |
| `tests` | Everything, with the coverage floor, on every supported Python |
| `tests_unit` | `tests/unit` only |
| `tests_integration` | `tests/integration` only |
| `coverage` | The suite with all coverage reports |
| `build` | Build the archives |
| `build_check` | Build, then check what is in the archives |
| `docs` | Build the documentation |
| `prek` | Run every git hook |
| `clean` | Delete generated files |

## License

[MIT](https://github.com/lauren-framework/lauren-cli/blob/main/LICENSE)
