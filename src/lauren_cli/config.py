"""``[tool.lauren]`` configuration reader.

Reads project-level defaults from ``lauren.toml`` (checked first) or the
``[tool.lauren]`` section of ``pyproject.toml``.  CLI flags always override
config file values; this module only supplies defaults.

Supported keys::

    [tool.lauren]
    app         = "src.my_app.main:app"  # default for dev/run
    host        = "127.0.0.1"
    port        = 8000
    env_file    = ".env"
    spec        = true                   # generate test files by default
    flat        = false
    source_root = "src"                  # where generators write files

Usage::

    from lauren_cli.config import load_config, LaurenConfig

    cfg = load_config()
    port = cfg.port  # int | None
"""

from __future__ import annotations

import tomllib
import warnings
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["LaurenConfig", "load_config"]

_KNOWN_KEYS: frozenset[str] = frozenset({"app", "host", "port", "env_file", "spec", "flat", "source_root"})


@dataclass
class LaurenConfig:
    """Project-level lauren CLI configuration.

    :param app: Default ASGI app string for ``lauren dev`` / ``lauren run``.
    :type app: str | None
    :param host: Default host for the server.
    :type host: str | None
    :param port: Default port for the server.
    :type port: int | None
    :param env_file: Path to the ``.env`` file to load.
    :type env_file: str
    :param spec: Whether to generate test files for code generation commands.
    :type spec: bool
    :param flat: Whether to skip subdirectory creation in generators.
    :type flat: bool
    :param source_root: Root directory for generated source files.
    :type source_root: str
    """

    app: str | None = None
    host: str | None = None
    port: int | None = None
    env_file: str = ".env"
    spec: bool = True
    flat: bool = False
    source_root: str = "src"
    _extra_keys: list[str] = field(default_factory=list, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> LaurenConfig:
        """Construct a :class:`LaurenConfig` from a raw TOML dictionary.

        Unknown keys produce a :class:`UserWarning` but do not raise.

        :param data: Raw mapping from the ``[tool.lauren]`` TOML section.
        :type data: dict[str, object]
        :return: Populated configuration object.
        :rtype: LaurenConfig
        """
        extra = [k for k in data if k not in _KNOWN_KEYS]
        if extra:
            warnings.warn(
                f"[tool.lauren] contains unknown key(s): {extra!r}. They will be ignored.",
                UserWarning,
                stacklevel=3,
            )

        port_raw = data.get("port")
        port: int | None = None
        if port_raw is not None:
            try:
                port = int(str(port_raw))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                warnings.warn(
                    f"[tool.lauren] 'port' must be an integer, got {port_raw!r}. Ignoring.",
                    UserWarning,
                    stacklevel=3,
                )

        return cls(
            app=str(data["app"]) if "app" in data else None,
            host=str(data["host"]) if "host" in data else None,
            port=port,
            env_file=str(data.get("env_file", ".env")),
            spec=bool(data.get("spec", True)),
            flat=bool(data.get("flat", False)),
            source_root=str(data.get("source_root", "src")),
            _extra_keys=extra,
        )


def load_config(cwd: Path | None = None) -> LaurenConfig:
    """Read ``[tool.lauren]`` configuration from the nearest config file.

    Search order (first found wins):

    1. ``lauren.toml`` in *cwd*
    2. ``[tool.lauren]`` in ``pyproject.toml`` in *cwd*

    If neither file exists or neither contains a ``[tool.lauren]`` section,
    returns a default :class:`LaurenConfig`.

    :param cwd: Directory to search; defaults to the current working directory.
    :type cwd: Path | None
    :return: Populated or default configuration object.
    :rtype: LaurenConfig
    """
    search_dir = cwd or Path.cwd()

    # 1. lauren.toml
    lauren_toml = search_dir / "lauren.toml"
    if lauren_toml.is_file():
        try:
            with lauren_toml.open("rb") as fh:
                data = tomllib.load(fh)
            section = data.get("lauren", {})
            if isinstance(section, dict):
                return LaurenConfig.from_dict(section)
        except (tomllib.TOMLDecodeError, OSError) as exc:
            warnings.warn(f"Failed to read {lauren_toml}: {exc}", UserWarning, stacklevel=2)

    # 2. pyproject.toml [tool.lauren]
    pyproject = search_dir / "pyproject.toml"
    if pyproject.is_file():
        try:
            with pyproject.open("rb") as fh:
                data = tomllib.load(fh)
            section = data.get("tool", {}).get("lauren", {})
            if isinstance(section, dict) and section:
                return LaurenConfig.from_dict(section)
        except (tomllib.TOMLDecodeError, OSError) as exc:
            warnings.warn(f"Failed to read {pyproject}: {exc}", UserWarning, stacklevel=2)

    return LaurenConfig()
