# Backup and recovery

ContinuVault backups are local files. The project does not schedule backups or select a retention period for the owner. A same-device backup is useful for a logical recovery test but does not protect against device loss or storage failure.

## Create a verified backup

```bash
continuvault --database /private/continuvault/continuvault.sqlite3 \
  backup --destination-dir /private/continuvault-backups --retention-days 30
```

The tool creates a timestamped `continuvault-backup-*.sqlite3` file and a JSON manifest containing integrity/count/hash metadata. Retention is optional; when used, the CLI accepts 1–3650 days and only prunes expired ContinuVault-named backup files with manifests that pass hash verification. Keep the directory private and separate from the live database.

To verify an existing backup without replacing anything, run `continuvault status` or `continuvault maintenance` against a copy of it. Record the path, SHA-256, and the resulting integrity/count checks in the recovery runbook. Keep at least one encrypted off-device copy if your risk assessment requires recovery after device loss; ContinuVault itself does not encrypt backups.

## Restore

1. Stop all ContinuVault CLI, MCP, and agent processes that use the target database.
2. Preserve the current database and its SQLite `-wal` / `-shm` sidecars as a separate recovery point.
3. Validate the source manifest and backup; do not restore an untrusted file.
4. Restore to a **new empty path** first and run `continuvault status` and `continuvault maintenance` against that restored file.
5. Compare expected memory and operational-record counts, integrity result, FTS state, foreign-key state, and the backup manifest hash.
6. Switch consumers to the verified recovered path only after review.

Example:

```bash
continuvault --database /private/recovery/continuvault.sqlite3 \
  restore --source /private/backups/continuvault-backup-<timestamp>.sqlite3
continuvault --database /private/recovery/continuvault.sqlite3 status
continuvault --database /private/recovery/continuvault.sqlite3 maintenance
```

Restore refuses an existing destination unless `--overwrite` is supplied, and refuses unsafe destination sidecar states. Do not use `--overwrite` until the exact target, current backup, and stopped consumers are confirmed. The restore operation replaces the SQLite database only; Markdown knowledge is a separate directory and must be backed up/restored separately by the administrator. A CLI reset also leaves backups and exports in place.

## JSON portability

```bash
continuvault memory export /private/exports/memories.json
continuvault memory import /private/exports/memories.json
```

Imports default to untrusted records. Use any option to preserve imported trust only after source validation. JSON memory export/import preserves memory records, relationships, and change receipts; it is not a complete database backup and does not include project/task/error/solution/work-history tables or Markdown knowledge.

## Scheduling example

Choose a schedule and retention based on your data and recovery objectives. Example only (Linux cron, daily at 03:15 UTC, 30 days):

```cron
15 3 * * * /path/to/venv/bin/continuvault --database /private/continuvault/continuvault.sqlite3 backup --destination-dir /private/continuvault-backups --retention-days 30
```

Use a scheduler-specific job account with access only to the database and backup directory. Capture exit status/output, monitor failures, and periodically restore into a fresh directory. This example is not enabled by installation and does not imply a default schedule.

## Recovery record template

- Incident/date/time and operator:
- Database path and schema version:
- Backup file and manifest path:
- SHA-256 reported by manifest:
- SQLite integrity / FTS / foreign-key result:
- Memory + operational record counts:
- Test restore target and verification result:
- Decision to switch consumers and reviewer:
- Remaining gaps or data loss:
