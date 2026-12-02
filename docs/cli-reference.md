# CLI reference

The installed `continuvault --help` and subcommand `--help` output is authoritative for the current alpha. Place global `--database PATH` before the command. All commands emit structured JSON where implemented.

## Core commands

```text
continuvault init
continuvault status
continuvault memory add CONTENT [--category CATEGORY] [--source SOURCE] [--trust TRUST]
continuvault memory search QUERY [--limit N]
continuvault memory correct MEMORY_ID CONTENT [--source SOURCE]
continuvault memory delete MEMORY_ID --confirm MEMORY_ID
continuvault memory export PATH [--include-history]
continuvault memory import PATH [--preserve-trust]
continuvault backup [--destination PATH | --destination-dir DIR] [--retention-days N]
continuvault restore --source PATH [--overwrite]
continuvault maintenance
continuvault worklog add ...
continuvault worklog list ...
continuvault reset --confirm 'RESET ALL MEMORY'
continuvault mcp serve
```

Confirm current options with `continuvault <command> --help`; this guide is a concise index, not a substitute for parser output. Reset is destructive and also clears database-adjacent reviewed knowledge, but does not delete backups or separate exports.

## Reviewed knowledge

The `knowledge` command supports explicit draft creation, review, listing, and retrieval. Drafts are not returned by reviewed retrieval. Approval binds to a content digest; editing approved content invalidates that approval. Inspect `continuvault knowledge --help` and each subcommand's help before use.

## Database location

Use `continuvault --database /private/path/continuvault.sqlite3 <command>` for a chosen database. `CONTINUVAULT_HOME` selects a directory. Keep the database and knowledge directory outside the Git working tree.

## Integration commands

- Hermes: use the isolated profile/provider workflow in [Hermes integration](hermes-integration.md).
- MCP: run `continuvault --database /private/path/continuvault.sqlite3 mcp serve`; see [MCP integration](mcp-integration.md).
- OpenClaw: see [OpenClaw integration](openclaw-integration.md). The runtime has not been tested.

This CLI is alpha software. Do not run destructive commands on a production store without a verified backup and explicit owner authorization.
