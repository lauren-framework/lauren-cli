# `lauren generate`

Generate Lauren building blocks. Alias: `lauren g`.

## Usage

```bash
lauren generate <TYPE> <NAME> [OPTIONS]
lauren g <TYPE> <NAME> [OPTIONS]
```

## Supported Types

| Type | Description |
|---|---|
| `module` | Module with `@module()` decorator |
| `controller` | Controller with stub CRUD routes |
| `service` | Injectable singleton service |
| `guard` | Guard skeleton with `can_activate` |
| `interceptor` | Interceptor with `intercept` method |
| `middleware` | Middleware with `dispatch` method |
| `extractor` | Custom extractor skeleton |
| `dto` | Pydantic DTO schemas |
| `exception-filter` | Exception filter with `handle` method |
| `resource` | Full CRUD resource (module + controller + service + DTOs) |
| `websocket` | WebSocket gateway skeleton |

## Common Flags

| Flag | Description |
|---|---|
| `--dry-run` | Print files without writing them |
| `--flat` | Skip subdirectory creation |
| `--no-spec` | Skip test file generation |
| `--force` | Overwrite existing files (prompts for confirmation) |
| `--force --yes` | Overwrite without prompting (CI mode) |
| `--path <dir>` | Override the target directory |
| `--source-root <dir>` | Override the source root (default: `src`) |

## Examples

```bash
# Generate a module
lauren g module auth

# Generate a full CRUD resource
lauren g resource users

# Dry-run to preview output
lauren g controller product --dry-run

# Flat layout (no subdirectory)
lauren g service auth --flat --no-spec

# Force overwrite
lauren g module auth --force --yes
```

## Connecting the Generated Code

Generators never edit existing files. The command prints what is left to do, for example to add
`UsersModule` to `imports=` of your `AppModule`. Until then a new route is not served; `lauren routes`
shows what is.

## Name Normalisation

The `<NAME>` argument is normalised automatically. It must start with a letter and may contain letters,
digits, `-` and `_`:

| Input | snake_case | PascalCase |
|---|---|---|
| `user` | `user` | `User` |
| `UserService` | `user` | `User` |
| `user-service` | `user` | `User` |
| `my-great-module` | `my_great` | `MyGreat` |

## Generated File Locations

| Type | Location |
|---|---|
| module | `src/<pkg>/<name>/<name>_module.py` |
| controller | `src/<pkg>/<name>/<name>_controller.py` |
| service | `src/<pkg>/<name>/<name>_service.py` |
| middleware | `src/<pkg>/middlewares/<name>_middleware.py` |
| extractor | `src/<pkg>/extractors/<name>_extractor.py` |
| exception-filter | `src/<pkg>/filters/<name>_filter.py` |
