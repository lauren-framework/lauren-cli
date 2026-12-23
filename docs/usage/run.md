# `lauren run`

Start a production-grade uvicorn server.

## Usage

```bash
lauren run [APP] [OPTIONS]
```

## Options

| Flag | Default | Description |
|---|---|---|
| `--host`, `-H` | `0.0.0.0` | Host to bind |
| `--port`, `-p` | `$PORT` or `8000` | Port to bind |
| `--workers`, `-w` | `1` | Number of worker processes |
| `--ssl-keyfile` | — | SSL private key file path |
| `--ssl-certfile` | — | SSL certificate file path |
| `--factory` | False | Treat the app string as a factory callable |
| `--no-env` | False | Skip `.env` file loading |
| `--env-file` | `.env` | Path to a `.env` file |

## Examples

```bash
# Basic production start
lauren run

# Several worker processes
lauren run --workers 4

# HTTPS termination
lauren run --ssl-keyfile server.key --ssl-certfile server.crt

# Factory pattern
lauren run src.my_api.main:create_app --factory
```

## Dockerfile Example

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install . lauren-cli
CMD ["lauren", "run"]
```

The server replaces the CLI process, so it receives the `SIGTERM` of `docker stop` itself and finishes
open requests before it exits.
