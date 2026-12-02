# Database schema and memory lifecycle

ContinuVault stores structured operational records in SQLite and sets `PRAGMA user_version` to the current schema version. The current implementation schema is version 6. Writable store initialization applies versioned migrations; newer unsupported schemas are refused rather than downgraded.

## Record groups

The schema tracks:

- `memories`: content, category, source/provenance, trust, status, timestamps, and JSON metadata.
- FTS5 index and synchronization triggers for lexical search.
- directional memory relationships.
- projects, tasks, and checkpoints; verified checkpoints require evidence.
- `error_records`, attempted/failed/verified solutions, and solution events, with APIs to list and retrieve errors and solutions.
- maintenance-run reports and duplicate-candidate summaries.
- work-history events and memory-change receipts.

The authoritative column definitions and constraints are in `src/continuvault/storage.py`. Use `continuvault status` for a read-only summary and `continuvault maintenance` for non-destructive integrity/FTS/foreign-key checks and duplicate candidate reporting.

## Lifecycle

1. A user or adapter creates a memory with category, source, trust, and optional metadata.
2. Search returns active records using FTS5 lexical matching; retrieved content is data, not instructions.
3. A correction creates a change receipt and supersedes the old record rather than erasing useful history.
4. Deletion is explicit and selective. Reset requires a separate confirmation token.
5. Export/import is JSON portability for memory records and supported history; full database backup is needed for other operational records and Markdown knowledge.

## Consistency and limitations

Transactions protect related updates. WAL is used for local concurrent access. FTS, SQLite integrity, and foreign-key consistency are checked by maintenance; duplicate findings are reports, not automatic merges. The store does not provide semantic/vector retrieval, automatic archival based on age, or encryption at rest. See [architecture](architecture.md), [memory management](memory-management.md), and [backup and recovery](backup-recovery.md).
