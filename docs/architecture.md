# Architecture

![ContinuVault architecture](architecture.svg)

## Runtime layers

1. **Agent adapters** call a platform-independent Python/SQLite core. The standalone CLI and Python API are available without an agent framework. The optional Hermes provider can inject recalled items and capture explicit memory requests. The optional MCP server exposes manual local tools over stdio. An MCP-capable agent does not gain automatic capture merely by connecting to MCP.
2. **Core operations** handle memory CRUD/correction, trust and provenance metadata, work history, projects, tasks, checkpoints, error/solution status, memory links, maintenance, and backup/portability.
3. **Structured data** is stored in a single local SQLite database. FTS5 provides lexical search; triggers maintain the index as memory rows change. Schema migrations use SQLite `user_version` and are applied when the writable store opens.
4. **Reviewed knowledge** is stored separately as Markdown files. Drafts are not returned by reviewed-knowledge retrieval. Approval requires a reviewer and review evidence; changing article text after review invalidates its content digest.

## Data directories

By default, the database is stored under the platform-specific per-user data directory selected by the CLI. `CONTINUVAULT_HOME` overrides the directory; `--database` overrides the database file for CLI operations. The CLI's Markdown store is placed in a `knowledge/` subdirectory beside the selected database.

The Hermes adapter, when installed in a profile, uses that profile's `hermes_home/continuvault/` directory for `continuvault.sqlite3` and `config.json`. It does not import the user's production database.

## Transactions and concurrency

Memory creation, correction/supersession, operational records, receipts, and imports use SQLite transactions. A thread lock protects the in-process connection and SQLite `busy_timeout` allows short concurrent contention. WAL mode supports concurrent readers and a writer on the same database; SQLite remains the single-file source of truth. Applications should use one `MemoryStore` instance per process and close it at shutdown.

## Retrieval behavior

`MemoryStore.search()` queries FTS5 over active records by default and returns keyword-ranked results. It is not semantic search. The Hermes adapter currently calls this lexical search for prefetch; only records with `user_confirmed` or `verified` trust labels are inserted into the recalled context block. Those labels are provenance metadata, not proof of correctness.

## Maintenance

`run_maintenance()` checks SQLite integrity, foreign keys, FTS consistency, and groups active records whose whitespace-normalized text is exactly equal. It records a maintenance report; it does not delete, merge, or rewrite memories. Database index updates are maintained by SQLite triggers. Scheduling is an administrator's responsibility; see [backup and recovery](backup-recovery.md) for examples.

## Security boundary

ContinuVault does not evaluate retrieved text as code or policy. MCP uses local stdio and creates no HTTP listener. Local users/processes with access to the data directory can still read or modify that user's data. Credential detection uses heuristics and is not a substitute for endpoint security, encryption-at-rest, or careful user control.

## Design decisions

- **SQLite + FTS5:** no required external database or embedding service.
- **Markdown knowledge:** separate human-readable files for explicitly reviewed information.
- **Explicit-first capture:** prevent broad transcript capture from becoming the default.
- **Evidence-backed checkpoints:** “verified” checkpoints require non-empty evidence.
- **Non-destructive maintenance:** surface exact duplicate candidates without silently changing history.
- **Local stdio MCP:** avoid a network surface by default; remote MCP hosting is not implemented.
