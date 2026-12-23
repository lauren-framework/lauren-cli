# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-23

First public release.

### Added

- `lauren new`: scaffold a project, `minimal` or `full` (CORS, request logging, response timing, a
  bearer-token guard). A new project passes its own tests, lint and type check.
- `lauren dev` and `lauren run`: development server with reload, and production server with workers and
  TLS. The server replaces the CLI process, so `SIGTERM` stops it cleanly.
- `lauren generate` (alias `lauren g`): modules, controllers, services, guards, interceptors,
  middlewares, extractors, DTOs, exception filters, CRUD resources and WebSocket gateways, with tests.
- `lauren routes`, `graph`, `check`, `doctor`, `openapi export` and `manifest` / `manifest diff`:
  inspect a compiled application without starting it. `check` has JSON and GitHub annotation output, and
  `manifest diff` reports a removed guard as a breaking change.
- `lauren test`, `lint`, `typecheck`, `build`, `info`, `update` and `completion`.
- Commands run in the environment of the project (`.venv` or the activated one), so the CLI can be
  installed once with `uv tool install`.
- Defaults from `[tool.lauren]` in `pyproject.toml` or from `lauren.toml`.
- Python 3.11 to 3.15.

[Unreleased]: https://github.com/lauren-framework/lauren-cli/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/lauren-framework/lauren-cli/releases/tag/v0.1.0
