# Troubleshooting

## CLI command is not found

Activate the virtual environment where ContinuVault was installed or invoke its executable by absolute path. Check `python -m pip show continuvault` in that same environment.

## MCP server exits during startup

Confirm that the selected environment installed the optional extra with `python -m pip install 'continuvault[mcp]'`. Check the exact executable and argument list in the host configuration; the database option precedes the `mcp serve` subcommand. The MCP server sends diagnostics to stderr and reserves stdout for the protocol. Run `continuvault --database <path> status` outside the host before probing it.

## MCP tool inventory is empty

Run the host's live probe (`openclaw mcp doctor continuvault --probe` for OpenClaw) and inspect the server's enabled state and tool filter. A saved server definition alone does not prove a connection.

## Database is locked

Close stale processes and ensure each writer uses a `MemoryStore` with normal SQLite access. WAL mode supports concurrent readers and a writer, but a long-running transaction or filesystem/network-share behavior can still block progress. Keep the store on a local filesystem unless shared-storage semantics have been tested.

## Database integrity or FTS check fails

Stop writes, preserve the database and sidecars as a set, and copy the files to a separate recovery location. Do not delete `-wal` or `-shm` files manually. Run a read-only health check on a copy, verify the most recent hash-verified backup, and restore only after reviewing `backup-recovery.md`.

## Hermes provider is not discovered

For package entry points, verify that the project is installed in the exact Hermes Python environment; entry-point discovery does not install the package. For the tested user-directory package, verify the complete generated plugin directory is in the active `$HERMES_HOME/plugins/` and that `plugin.yaml` and `__init__.py` are present. Use a disposable profile first; see [Hermes integration](hermes-integration.md).

## Reset or restore refuses to run

Destructive operations require explicit confirmation and safe target checks. Review the precise target and backup before repeating. Do not bypass confirmation or remove SQLite sidecars to force a restore.

## More diagnostics

Capture command output and version information without including database contents, tokens, private paths, or other sensitive data. Report reproducible issues with synthetic data only; see `SECURITY.md` for private-alpha reporting guidance.
