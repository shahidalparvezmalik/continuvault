# Python API reference

The package's supported public surface is exported from `continuvault`. This alpha API may change before a stable release. Signatures and behavior are defined in source; consult `help()` or inspect the installed package version when writing integrations.

## Main classes

- `MemoryStore(path)`: local SQLite/FTS store. Use as a context manager or call `close()`.
- `ReviewedKnowledgeStore(root)`: Markdown draft/review/retrieval operations separate from SQLite memory.
- Dataclasses exported from `continuvault`: memory, project, task, checkpoint, error, solution, receipt, work-history, maintenance, and relationship records.

## Principal operations

`MemoryStore` supports schema/status inspection, memory add/search/get/correct/delete, relationship creation and retrieval, work-history records, projects/tasks/checkpoints, error/solution recording and retrieval (`get_error`, `list_errors`, `list_solutions`, `list_solution_events`), maintenance checks, JSON export/import, and verified backup/restore.

Destructive operations require explicit confirmation. `backup_to` produces a verified local backup and manifest; `restore_from` validates the source and target safety before replacement. Run `health_check()` for integrity diagnostics. Do not access private SQLite tables directly; schema changes require a migration.

For an exact version's method signatures, run:

```bash
python -c 'import continuvault; help(continuvault.MemoryStore)'
python -c 'import continuvault; print(continuvault.__all__)'
```

See [database schema](database-schema.md), [CLI reference](cli-reference.md), and [MCP integration](mcp-integration.md). This document does not promise API stability or compatibility across alpha versions.
