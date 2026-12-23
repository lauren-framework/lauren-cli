"""Write ``llms-full.txt`` from the documentation, or check it with ``--check``."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [
    "getting-started",
    *(f"usage/{n}" for n in ("new", "dev", "run", "generate", "inspection", "utilities", "config")),
]


def main() -> int:
    parts = [
        "# lauren-cli: full documentation\n\n"
        "Generated from `docs/` by `scripts/build_llms_full.py`. Contributors: see `AGENTS.md`; "
        "`uv run nox` runs every check.\n"
    ]
    parts += [(ROOT / "docs" / f"{page}.md").read_text(encoding="utf-8").strip() + "\n" for page in PAGES]
    text = "\n".join(parts)
    target = ROOT / "llms-full.txt"
    if "--check" in sys.argv:
        if target.read_text(encoding="utf-8") != text:
            print("llms-full.txt is out of date: run python scripts/build_llms_full.py", file=sys.stderr)
            return 1
        return 0
    target.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
