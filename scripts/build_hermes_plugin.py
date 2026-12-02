#!/usr/bin/env python3
"""Build a self-contained Hermes user-directory provider without touching Hermes home."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SOURCE = ROOT / "src" / "continuvault"

PLUGIN_INIT = '''"""Self-contained user-directory provider for Hermes Agent."""

# This directory implements the Hermes MemoryProvider contract; register() delegates to
# the vendored provider and calls ctx.register_memory_provider(...).

from pathlib import Path
import sys

_vendor = str(Path(__file__).resolve().parent / "vendor")
if _vendor not in sys.path:
    sys.path.insert(0, _vendor)

from continuvault.hermes_provider import register

__all__ = ["register"]
'''

PLUGIN_YAML = """name: continuvault
version: {version}
description: "Local-first profile-scoped memory with explicit-first capture."
hooks:
  - sync_turn
  - prefetch
  - shutdown
"""

PLUGIN_README = """# ContinuVault Hermes provider (generated)

This directory is a self-contained Hermes **user-directory memory provider**. It vendors the
ContinuVault core source so Hermes PM does not need to pip-install anything into its managed
Python environment. The build script copies source and static metadata only; it never copies a
SQLite database, backup, `.env`, cache, or user memory.

## Isolated test-profile install

Build this directory from a clean ContinuVault source checkout:

```bash
python scripts/build_hermes_plugin.py --output /private/build/continuvault-hermes
```

Stop the Hermes process that will use the profile. Choose a new isolated Hermes home, not the
production home, and copy the generated directory under its `plugins/` directory as
`continuvault`. Then run `hermes memory setup`, select `continuvault`, and verify with
`hermes memory status`. For a first smoke test, use only synthetic text beginning with
`Remember:`. The provider database is stored at `$HERMES_HOME/continuvault/continuvault.sqlite3`;
its non-secret config is `$HERMES_HOME/continuvault/config.json`.

Hermes supports one external memory provider at a time; selecting this provider changes the
active provider for that profile. The default capture policy stores only explicit `Remember:`
requests. `all_primary_turns` is a separate opt-in; it stores eligible primary-context user turns
as untrusted memory and should be enabled only after a privacy/retention review.

## Disable and remove

Run `hermes memory off` for the exact profile before removing this provider directory. Preserve
`$HERMES_HOME/continuvault/` (database/config) and any backups unless the owner separately
approves data deletion. Verify the active provider is off and the exact plugin directory belongs
to this installation before removing its code.

## Limits

This source-tree build is intended for an isolated test profile. It has not been installed into a
production Hermes home, and this project does not automate production activation.
The standalone MCP server is a separate integration and does not capture conversations automatically.

The ContinuVault project is licensed under the MIT License. This generated directory is intended for local testing. If redistributed, include the project license and any required notices.
"""


def _copy_ignore(_directory: str, names: list[str]) -> set[str]:
    excluded = {"__pycache__", ".pytest_cache", ".ruff_cache", ".DS_Store"}
    return {name for name in names if name in excluded or name.endswith((".pyc", ".pyo"))}


def _set_private_modes(root: Path) -> None:
    for path in sorted(root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        os.chmod(path, 0o700 if path.is_dir() else 0o600)
    os.chmod(root, 0o700)


def build_plugin(destination: Path) -> Path:
    """Build into a new directory; refuse to overwrite any existing path."""
    output = destination.expanduser().resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing plugin output: {output}")
    if output in {ROOT, PACKAGE_SOURCE}:
        raise ValueError("Plugin output must not replace the project or source package.")
    if not PACKAGE_SOURCE.is_dir() or not (PACKAGE_SOURCE / "hermes_provider.py").is_file():
        raise FileNotFoundError(f"ContinuVault package source is missing: {PACKAGE_SOURCE}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(mode=0o700)
    try:
        with (ROOT / "pyproject.toml").open("rb") as file:
            version = tomllib.load(file)["project"]["version"]
        (output / "vendor").mkdir(mode=0o700)
        shutil.copytree(
            PACKAGE_SOURCE,
            output / "vendor" / "continuvault",
            ignore=_copy_ignore,
        )
        (output / "__init__.py").write_text(PLUGIN_INIT, encoding="utf-8")
        (output / "plugin.yaml").write_text(PLUGIN_YAML.format(version=version), encoding="utf-8")
        (output / "README.md").write_text(PLUGIN_README, encoding="utf-8")
        shutil.copy2(PACKAGE_SOURCE / "config_schema.py", output / "config_schema.py")
        _set_private_modes(output)
    except BaseException:
        shutil.rmtree(output, ignore_errors=True)
        raise
    return output


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "build" / "hermes-plugin" / "continuvault",
        help="new output directory (must not already exist)",
    )
    args = parser.parse_args(argv)
    try:
        output = build_plugin(args.output)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ContinuVault Hermes plugin build failed: {exc}", file=sys.stderr)
        return 2
    print(f"Hermes user-directory provider built: {output}")
    print("No Hermes profile was modified; no data or credentials were copied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
