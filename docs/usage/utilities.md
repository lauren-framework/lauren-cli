# Developer Utilities

## `lauren test`

Run the project's pytest suite with the correct `PYTHONPATH`.

```bash
lauren test
lauren test --coverage
lauren test -- -k auth -x   # pass extra args to pytest
```

Automatically adds `src/` to `PYTHONPATH` so package imports resolve.  Loads `.env.test` if it exists.

## `lauren lint`

Lint and format the project with ruff, using the rules in its own configuration.

```bash
lauren lint          # check only
lauren lint --fix    # auto-fix and format in-place
```

## `lauren typecheck`

Run static type checking.

```bash
lauren typecheck          # auto-detect mypy or pyright
lauren typecheck --mypy   # force mypy
lauren typecheck --pyright # force pyright
```

## `lauren build`

Build the project as a distributable wheel and sdist.

```bash
lauren build          # both wheel + sdist
lauren build --wheel  # wheel only
lauren build --sdist  # sdist only
```

Artifacts are placed in `dist/` with file sizes and SHA-256 checksums printed.

## `lauren info`

Show environment information useful for bug reports.

```bash
lauren info
lauren info --json   # machine-readable output
```

## `lauren update`

Self-update to the latest PyPI release.

```bash
lauren update
lauren update --yes     # skip confirmation
lauren update --dry-run # show the installed version only
```
