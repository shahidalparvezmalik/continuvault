# Installation

## Scope

The project is available as the GitHub pre-release alpha [`v0.1.0a1`](https://github.com/shahidalparvezmalik/continuvault/releases/tag/v0.1.0a1), which provides source archives. No wheel or PyPI/other package-registry release has been made. Windows, macOS, and Docker installation have not been verified.

## Standalone source install

Use Python 3.11 or later as declared in metadata. GitHub Actions run `46869611201` passed the Ubuntu matrix on Python 3.11 and 3.14, including tests, dependency audit, source/wheel secret scans, and a fresh wheel/CLI smoke test. The README CI badge shows current branch status. Other versions and platforms remain unverified.

```bash
python -m venv .venv
# Linux (POSIX shell)
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
continuvault init
continuvault status
```

The base installation has no required third-party runtime dependency. Core persistence uses the Python standard library's SQLite binding and requires SQLite built with FTS5; `continuvault init` will fail with a clear SQLite error if FTS5 is unavailable. Use a per-user data directory for private information, or set `CONTINUVAULT_HOME` before initialization. The first run creates an empty database and does not import any existing memories.

For development and tests:

```bash
python -m pip install '.[dev]'
python -m ruff format --check src tests scripts
python -m ruff check src tests scripts
python -m pytest -q
```

## Optional MCP installation

The MCP SDK is optional:

```bash
python -m pip install '.[mcp]'
continuvault mcp serve
```

The server uses local stdio, reads the selected database, and does not bind a network port. The MCP command has no user-facing setup wizard; configure the host to launch `continuvault --database <path> mcp serve` (global options precede the command) or set `CONTINUVAULT_HOME` for the process.

## Hermes Agent

The repository contains an optional provider entry point tested against the installed Hermes `MemoryManager` in an isolated synthetic lifecycle. A turnkey package-install/activation/uninstall workflow for PM-managed Hermes installations has not yet been verified. Do not install it into a production Hermes profile as part of this alpha. See [Hermes integration](hermes-integration.md) for scope and safe test guidance.

## OpenClaw and other agents

OpenClaw has a documented third-party MCP stdio client path; ContinuVault includes a local-stdio MCP server, so its tool interface can be configured through that route. The configuration example and tool-filter guidance are in [OpenClaw integration](openclaw-integration.md). No OpenClaw runtime was available for an end-to-end test, and this path provides manual tool calls, not automatic conversation capture.

## Safe uninstall

For a source checkout installed into a dedicated virtual environment:

1. Stop any MCP/agent process using ContinuVault.
2. Remove the project package from that environment with `python -m pip uninstall continuvault`.
3. Keep the data directory unless the user explicitly authorizes permanent deletion. Uninstalling software does not imply permission to erase memories, Markdown knowledge, backups, or exports.
4. Remove the MCP server entry from the agent host only after confirming its exact command and configuration file.

The Hermes provider currently lacks a verified turnkey uninstaller; do not remove a production provider configuration by guesswork.

## Upgrade

Before an upgrade, make and verify a backup, stop concurrent clients, install the new code in the same isolated environment, then run `continuvault status` and `continuvault maintenance`. Writable store startup applies versioned SQLite migrations. A newer database schema is refused rather than silently downgraded. For recovery, see [backup and recovery](backup-recovery.md).

## Installation alongside other software

ContinuVault uses a separate per-user data directory by default and does not edit Hermes configuration during standalone installation. Use a dedicated virtual environment and unique `CONTINUVAULT_HOME`; do not point it at another agent's database. Hermes provider activation is an explicit administrator action and can replace the single selected external memory provider, so it must be planned and tested separately.
